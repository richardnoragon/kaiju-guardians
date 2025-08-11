/**
 * Main puzzle factory implementation
 */

import {
    BatchGenerationError,
    DuplicateTypeError,
    InvalidConfigurationError,
    PuzzleGenerationError,
    TimeoutError,
    UnknownPuzzleTypeError
} from '../errors';
import {
    DifficultyLevel,
    FactoryStats,
    IDifficultyScaler,
    IElementFactory,
    IPuzzle,
    IPuzzleFactory,
    IPuzzleValidator,
    LogLevel,
    PuzzleConfig,
    PuzzleConstructor,
    PuzzleFactoryConfig,
    PuzzleType
} from '../types';

/**
 * Performance monitoring utility
 */
class PerformanceMonitor {
    private metrics = new Map<string, number[]>();

    recordMetric(name: string, value: number): void {
        if (!this.metrics.has(name)) {
            this.metrics.set(name, []);
        }
        
        const values = this.metrics.get(name)!;
        values.push(value);
        
        // Keep only last 100 measurements
        if (values.length > 100) {
            values.shift();
        }
    }

    getAverageMetric(name: string): number {
        const values = this.metrics.get(name);
        if (!values || values.length === 0) return 0;
        
        return values.reduce((sum, val) => sum + val, 0) / values.length;
    }

    getMinMetric(name: string): number {
        const values = this.metrics.get(name);
        if (!values || values.length === 0) return 0;
        return Math.min(...values);
    }

    getMaxMetric(name: string): number {
        const values = this.metrics.get(name);
        if (!values || values.length === 0) return 0;
        return Math.max(...values);
    }

    getMetricCount(name: string): number {
        const values = this.metrics.get(name);
        return values ? values.length : 0;
    }
}

/**
 * Puzzle cache for performance optimization
 */
class PuzzleCache {
    private cache = new Map<string, IPuzzle>();
    private accessTimes = new Map<string, number>();
    private maxSize: number;

    constructor(maxSize: number = 100) {
        this.maxSize = maxSize;
    }

    generateKey(config: PuzzleConfig): string {
        return `${config.type}_${config.difficulty}_${config.gridSize.width}x${config.gridSize.height}_${config.seed || 'random'}`;
    }

    get(key: string): IPuzzle | undefined {
        const puzzle = this.cache.get(key);
        if (puzzle) {
            this.accessTimes.set(key, Date.now());
        }
        return puzzle;
    }

    set(key: string, puzzle: IPuzzle): void {
        // Remove oldest entries if cache is full
        if (this.cache.size >= this.maxSize) {
            this.evictOldest();
        }

        this.cache.set(key, puzzle);
        this.accessTimes.set(key, Date.now());
    }

    has(key: string): boolean {
        return this.cache.has(key);
    }

    delete(key: string): boolean {
        this.accessTimes.delete(key);
        return this.cache.delete(key);
    }

    clear(): void {
        this.cache.clear();
        this.accessTimes.clear();
    }

    size(): number {
        return this.cache.size;
    }

    getHitRate(): number {
        // This would need to be tracked separately in a real implementation
        return 0.8; // Placeholder
    }

    private evictOldest(): void {
        let oldestKey = '';
        let oldestTime = Date.now();

        for (const [key, time] of this.accessTimes) {
            if (time < oldestTime) {
                oldestTime = time;
                oldestKey = key;
            }
        }

        if (oldestKey) {
            this.delete(oldestKey);
        }
    }
}

/**
 * Main puzzle factory implementation
 */
export class PuzzleFactory implements IPuzzleFactory {
    private puzzleTypes = new Map<string, PuzzleConstructor>();
    private cache: PuzzleCache;
    private monitor: PerformanceMonitor;
    private stats: FactoryStats;
    private config: PuzzleFactoryConfig;

    constructor(
        private elementFactory: IElementFactory,
        private difficultyScaler: IDifficultyScaler,
        private validator: IPuzzleValidator,
        config: PuzzleFactoryConfig
    ) {
        this.config = config;
        this.cache = new PuzzleCache(config.cacheSize);
        this.monitor = new PerformanceMonitor();
        this.stats = this.initializeStats();

        // Register default puzzle types
        this.registerDefaultPuzzleTypes();
    }

    public async createPuzzle(config: PuzzleConfig): Promise<IPuzzle> {
        const startTime = Date.now();
        
        try {
            // Validate configuration
            this.validatePuzzleConfig(config);

            // Check cache first
            const cacheKey = this.cache.generateKey(config);
            if (this.cache.has(cacheKey)) {
                const cachedPuzzle = this.cache.get(cacheKey)!;
                this.recordSuccess(startTime, true);
                return cachedPuzzle;
            }

            // Generate new puzzle
            const puzzle = await this.generatePuzzle(config);

            // Validate if enabled
            if (this.config.validationEnabled) {
                const isValid = await this.validatePuzzle(puzzle);
                if (!isValid) {
                    throw new PuzzleGenerationError(
                        'Generated puzzle failed validation',
                        config,
                        1
                    );
                }
            }

            // Cache the puzzle
            this.cache.set(cacheKey, puzzle);

            this.recordSuccess(startTime, false);
            return puzzle;

        } catch (error) {
            this.recordError(startTime, error as Error);
            throw error;
        }
    }

    public async createBatch(configs: PuzzleConfig[]): Promise<IPuzzle[]> {
        const startTime = Date.now();
        const puzzles: IPuzzle[] = [];
        const errors: Error[] = [];
        const failedConfigs: PuzzleConfig[] = [];

        try {
            // Process puzzles in parallel with concurrency limit
            const concurrencyLimit = 5;
            const chunks = this.chunkArray(configs, concurrencyLimit);

            for (const chunk of chunks) {
                const chunkPromises = chunk.map(async (config) => {
                    try {
                        return await this.createPuzzle(config);
                    } catch (error) {
                        errors.push(error as Error);
                        failedConfigs.push(config);
                        return null;
                    }
                });

                const chunkResults = await Promise.all(chunkPromises);
                puzzles.push(...chunkResults.filter(p => p !== null) as IPuzzle[]);
            }

            // If any puzzles failed, throw batch error
            if (errors.length > 0) {
                throw new BatchGenerationError(
                    `Failed to generate ${errors.length} out of ${configs.length} puzzles`,
                    failedConfigs,
                    errors
                );
            }

            this.monitor.recordMetric('batch_generation_time', Date.now() - startTime);
            return puzzles;

        } catch (error) {
            this.stats.errors.generationErrors += errors.length;
            throw error;
        }
    }

    public registerPuzzleType(type: string, puzzleClass: PuzzleConstructor): void {
        if (this.puzzleTypes.has(type)) {
            throw new DuplicateTypeError(type);
        }

        this.puzzleTypes.set(type, puzzleClass);
        this.log(LogLevel.Info, `Registered puzzle type: ${type}`);
    }

    public getAvailableTypes(): string[] {
        return Array.from(this.puzzleTypes.keys());
    }

    public getFactoryStats(): FactoryStats {
        // Update performance metrics
        this.stats.averageGenerationTime = this.monitor.getAverageMetric('puzzle_generation_time');
        this.stats.cacheHitRate = this.cache.getHitRate();
        this.stats.performance.fastestGeneration = this.monitor.getMinMetric('puzzle_generation_time');
        this.stats.performance.slowestGeneration = this.monitor.getMaxMetric('puzzle_generation_time');
        this.stats.performance.averageValidationTime = this.monitor.getAverageMetric('validation_time');

        return { ...this.stats };
    }

    private async generatePuzzle(config: PuzzleConfig): Promise<IPuzzle> {
        const puzzleClass = this.puzzleTypes.get(config.type);
        if (!puzzleClass) {
            throw new UnknownPuzzleTypeError(config.type, this.getAvailableTypes());
        }

        let attempt = 0;
        const maxAttempts = this.config.maxGenerationAttempts;

        while (attempt < maxAttempts) {
            attempt++;

            try {
                // Create puzzle with timeout
                const puzzle = await this.createPuzzleWithTimeout(puzzleClass, config);
                
                // Update statistics
                this.updateTypeDistribution(config.type);
                this.updateDifficultyDistribution(config.difficulty);
                
                return puzzle;

            } catch (error) {
                this.log(LogLevel.Warn, `Puzzle generation attempt ${attempt} failed: ${(error as Error).message}`);
                
                if (attempt >= maxAttempts) {
                    throw new PuzzleGenerationError(
                        `Failed to generate puzzle after ${maxAttempts} attempts`,
                        config,
                        attempt,
                        error as Error
                    );
                }
            }
        }

        throw new PuzzleGenerationError(
            'Unexpected error in puzzle generation loop',
            config,
            attempt
        );
    }

    private async createPuzzleWithTimeout(
        puzzleClass: PuzzleConstructor,
        config: PuzzleConfig
    ): Promise<IPuzzle> {
        return new Promise((resolve, reject) => {
            const timeout = setTimeout(() => {
                reject(new TimeoutError('puzzle_generation', this.config.generationTimeout));
            }, this.config.generationTimeout);

            try {
                const puzzle = new puzzleClass(config);
                clearTimeout(timeout);
                resolve(puzzle);
            } catch (error) {
                clearTimeout(timeout);
                reject(error);
            }
        });
    }

    private async validatePuzzle(puzzle: IPuzzle): Promise<boolean> {
        const startTime = Date.now();
        
        try {
            const isValid = await this.validator.validatePuzzle(puzzle);
            this.monitor.recordMetric('validation_time', Date.now() - startTime);
            return isValid;
        } catch (error) {
            this.stats.errors.validationErrors++;
            throw error;
        }
    }

    private validatePuzzleConfig(config: PuzzleConfig): void {
        if (!config.type) {
            throw new InvalidConfigurationError(
                'Puzzle type is required',
                'type',
                config.type,
                'PuzzleType'
            );
        }

        if (!config.difficulty) {
            throw new InvalidConfigurationError(
                'Difficulty level is required',
                'difficulty',
                config.difficulty,
                'DifficultyLevel'
            );
        }

        if (!config.gridSize || config.gridSize.width <= 0 || config.gridSize.height <= 0) {
            throw new InvalidConfigurationError(
                'Valid grid size is required',
                'gridSize',
                config.gridSize,
                'GridSize'
            );
        }

        if (!this.puzzleTypes.has(config.type)) {
            throw new UnknownPuzzleTypeError(config.type, this.getAvailableTypes());
        }
    }

    private registerDefaultPuzzleTypes(): void {
        // Default puzzle types will be registered here
        // For now, we'll leave this empty as concrete implementations will be added later
        this.log(LogLevel.Info, 'Default puzzle types registration completed');
    }

    private initializeStats(): FactoryStats {
        return {
            totalPuzzlesCreated: 0,
            averageGenerationTime: 0,
            successRate: 1.0,
            cacheHitRate: 0,
            typeDistribution: {} as Record<PuzzleType, number>,
            difficultyDistribution: {} as Record<DifficultyLevel, number>,
            performance: {
                fastestGeneration: 0,
                slowestGeneration: 0,
                averageValidationTime: 0
            },
            errors: {
                generationErrors: 0,
                validationErrors: 0,
                configurationErrors: 0
            }
        };
    }

    private recordSuccess(startTime: number, fromCache: boolean): void {
        const duration = Date.now() - startTime;
        this.monitor.recordMetric('puzzle_generation_time', duration);
        this.stats.totalPuzzlesCreated++;
        
        if (duration > this.config.performanceTargets.maxGenerationTime) {
            this.log(LogLevel.Warn, `Puzzle generation took ${duration}ms, exceeding target of ${this.config.performanceTargets.maxGenerationTime}ms`);
        }
    }

    private recordError(startTime: number, error: Error): void {
        const duration = Date.now() - startTime;
        this.monitor.recordMetric('puzzle_generation_error_time', duration);
        this.stats.errors.generationErrors++;
        
        this.log(LogLevel.Error, `Puzzle generation failed after ${duration}ms: ${error.message}`);
    }

    private updateTypeDistribution(type: PuzzleType): void {
        if (!this.stats.typeDistribution[type]) {
            this.stats.typeDistribution[type] = 0;
        }
        this.stats.typeDistribution[type]++;
    }

    private updateDifficultyDistribution(difficulty: DifficultyLevel): void {
        if (!this.stats.difficultyDistribution[difficulty]) {
            this.stats.difficultyDistribution[difficulty] = 0;
        }
        this.stats.difficultyDistribution[difficulty]++;
    }

    private chunkArray<T>(array: T[], chunkSize: number): T[][] {
        const chunks: T[][] = [];
        for (let i = 0; i < array.length; i += chunkSize) {
            chunks.push(array.slice(i, i + chunkSize));
        }
        return chunks;
    }

    private log(level: LogLevel, message: string): void {
        if (!this.config.logging.enabled) {
            return;
        }

        const shouldLog = this.shouldLog(level);
        if (shouldLog) {
            const timestamp = new Date().toISOString();
            console.log(`[${timestamp}] [PuzzleFactory] [${level.toUpperCase()}] ${message}`);
        }
    }

    private shouldLog(level: LogLevel): boolean {
        const levels = [LogLevel.Debug, LogLevel.Info, LogLevel.Warn, LogLevel.Error];
        const configLevel = this.config.logging.level;
        const currentLevelIndex = levels.indexOf(level);
        const configLevelIndex = levels.indexOf(configLevel);
        
        return currentLevelIndex >= configLevelIndex;
    }
}