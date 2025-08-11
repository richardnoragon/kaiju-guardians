# Puzzle Factory System Developer Guide

## Overview

The Puzzle Factory System is a comprehensive framework for creating, managing, and validating puzzles in the Kaiju Guardians game. This guide provides practical examples, best practices, and implementation patterns for developers working with the system.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Core Concepts](#core-concepts)
3. [Usage Examples](#usage-examples)
4. [Best Practices](#best-practices)
5. [Common Patterns](#common-patterns)
6. [Troubleshooting](#troubleshooting)
7. [Performance Guidelines](#performance-guidelines)
8. [Testing Strategies](#testing-strategies)

## Quick Start

### Basic Setup

```typescript
// 1. Register the Puzzle Factory System with DI container
const container = new GameSystemContainer();
container.registerPuzzleFactorySystem();

// 2. Get the main factory
const puzzleFactory = container.resolve<IPuzzleFactory>('PuzzleFactory');

// 3. Create a simple puzzle
const puzzle = await puzzleFactory.createPuzzle({
    type: PuzzleType.GravityCollapse,
    difficulty: DifficultyLevel.Easy,
    gridSize: { width: 8, height: 8 }
});

// 4. Validate the puzzle
const validator = container.resolve<IPuzzleValidator>('PuzzleValidator');
const isValid = await validator.validatePuzzle(puzzle);

console.log(`Puzzle created: ${puzzle.id}, Valid: ${isValid}`);
```

### Creating Your First Custom Puzzle Type

```typescript
// 1. Define your puzzle configuration
interface CustomPuzzleConfig extends PuzzleConfig {
    specialMechanic: string;
    customParameter: number;
}

// 2. Implement the puzzle class
class CustomPuzzle extends PuzzleBase {
    constructor(config: CustomPuzzleConfig) {
        super(config);
        this.initializeCustomMechanics(config);
    }

    private initializeCustomMechanics(config: CustomPuzzleConfig): void {
        // Custom initialization logic
    }

    async solve(): Promise<boolean> {
        // Custom solving logic
        return true;
    }
}

// 3. Register with the factory
puzzleFactory.registerPuzzleType('Custom', CustomPuzzle);
```

## Core Concepts

### Factory Pattern Architecture

The system uses the Abstract Factory pattern to create related puzzle components:

```typescript
// Main factory orchestrates creation
interface IPuzzleFactory {
    createPuzzle(config: PuzzleConfig): Promise<IPuzzle>;
    createBatch(configs: PuzzleConfig[]): Promise<IPuzzle[]>;
}

// Specialized factories handle specific components
interface IElementFactory {
    createElement(type: ElementType, config: ElementConfig): IElement;
    createElementSet(types: ElementType[], config: ElementConfig): IElement[];
}
```

### Dependency Injection Integration

All components are registered with the DI container for loose coupling:

```typescript
// Registration
container.register<IPuzzleFactory>('PuzzleFactory', PuzzleFactory);
container.register<IElementFactory>('ElementFactory', ElementFactory);
container.register<IDifficultyScaler>('DifficultyScaler', DifficultyScaler);

// Resolution with dependencies
const factory = container.resolve<IPuzzleFactory>('PuzzleFactory');
// Dependencies are automatically injected
```

### Adaptive Difficulty System

The difficulty scaler learns from player performance:

```typescript
// Track player performance
const scaler = container.resolve<IDifficultyScaler>('DifficultyScaler');
await scaler.recordPerformance(playerId, {
    puzzleId: 'puzzle-123',
    completionTime: 45000, // 45 seconds
    movesUsed: 25,
    hintsUsed: 1,
    completed: true
});

// Get adaptive difficulty
const adaptiveDifficulty = await scaler.calculateAdaptiveDifficulty(
    playerId,
    PuzzleType.GravityCollapse
);
```

## Usage Examples

### Example 1: Creating a Progressive Difficulty Campaign

```typescript
class CampaignManager {
    constructor(
        private puzzleFactory: IPuzzleFactory,
        private difficultyScaler: IDifficultyScaler
    ) {}

    async createCampaignLevel(
        playerId: string,
        levelNumber: number
    ): Promise<IPuzzle> {
        // Get player's current skill level
        const playerStats = await this.difficultyScaler.getPlayerStats(playerId);
        
        // Calculate appropriate difficulty
        const baseDifficulty = this.calculateBaseDifficulty(levelNumber);
        const adaptiveDifficulty = await this.difficultyScaler.calculateAdaptiveDifficulty(
            playerId,
            PuzzleType.GravityCollapse
        );
        
        // Blend base and adaptive difficulty
        const finalDifficulty = this.blendDifficulties(baseDifficulty, adaptiveDifficulty);
        
        // Create puzzle with appropriate complexity
        return await this.puzzleFactory.createPuzzle({
            type: PuzzleType.GravityCollapse,
            difficulty: finalDifficulty,
            gridSize: this.getGridSizeForLevel(levelNumber),
            objectives: this.getObjectivesForLevel(levelNumber),
            timeLimit: this.getTimeLimitForLevel(levelNumber)
        });
    }

    private calculateBaseDifficulty(level: number): DifficultyLevel {
        if (level <= 5) return DifficultyLevel.Easy;
        if (level <= 15) return DifficultyLevel.Medium;
        if (level <= 30) return DifficultyLevel.Hard;
        return DifficultyLevel.Expert;
    }

    private blendDifficulties(
        base: DifficultyLevel,
        adaptive: DifficultyLevel
    ): DifficultyLevel {
        // Custom blending logic based on game design
        const baseValue = this.difficultyToValue(base);
        const adaptiveValue = this.difficultyToValue(adaptive);
        const blended = (baseValue * 0.7) + (adaptiveValue * 0.3);
        return this.valueToDifficulty(blended);
    }
}
```

### Example 2: Custom Element Creation with Validation

```typescript
class PowerUpManager {
    constructor(
        private elementFactory: IElementFactory,
        private validator: IPuzzleValidator
    ) {}

    async createBalancedPowerUpSet(
        puzzleType: PuzzleType,
        difficulty: DifficultyLevel
    ): Promise<IElement[]> {
        const powerUpConfigs = this.generatePowerUpConfigs(puzzleType, difficulty);
        const powerUps: IElement[] = [];

        for (const config of powerUpConfigs) {
            try {
                const powerUp = this.elementFactory.createElement(
                    ElementType.PowerUp,
                    config
                );
                
                // Validate power-up balance
                if (await this.validatePowerUpBalance(powerUp, difficulty)) {
                    powerUps.push(powerUp);
                } else {
                    console.warn(`Power-up ${config.id} failed balance validation`);
                }
            } catch (error) {
                console.error(`Failed to create power-up ${config.id}:`, error);
            }
        }

        return powerUps;
    }

    private async validatePowerUpBalance(
        powerUp: IElement,
        difficulty: DifficultyLevel
    ): Promise<boolean> {
        // Custom validation logic
        const maxPowerForDifficulty = this.getMaxPowerForDifficulty(difficulty);
        return powerUp.power <= maxPowerForDifficulty;
    }

    private generatePowerUpConfigs(
        puzzleType: PuzzleType,
        difficulty: DifficultyLevel
    ): ElementConfig[] {
        // Generate appropriate power-up configurations
        const baseConfigs = this.getBasePowerUpConfigs(puzzleType);
        return baseConfigs.map(config => ({
            ...config,
            power: this.scalePowerForDifficulty(config.power, difficulty),
            rarity: this.adjustRarityForDifficulty(config.rarity, difficulty)
        }));
    }
}
```

### Example 3: Real-time Puzzle Generation with Caching

```typescript
class RealTimePuzzleService {
    private puzzleCache = new Map<string, IPuzzle>();
    private generationQueue = new Map<string, Promise<IPuzzle>>();

    constructor(
        private puzzleFactory: IPuzzleFactory,
        private validator: IPuzzleValidator
    ) {
        this.startBackgroundGeneration();
    }

    async getPuzzle(
        playerId: string,
        requirements: PuzzleRequirements
    ): Promise<IPuzzle> {
        const cacheKey = this.generateCacheKey(playerId, requirements);
        
        // Check cache first
        if (this.puzzleCache.has(cacheKey)) {
            const cachedPuzzle = this.puzzleCache.get(cacheKey)!;
            this.puzzleCache.delete(cacheKey); // Remove from cache after use
            return cachedPuzzle;
        }

        // Check if generation is in progress
        if (this.generationQueue.has(cacheKey)) {
            return await this.generationQueue.get(cacheKey)!;
        }

        // Generate new puzzle
        const generationPromise = this.generateValidatedPuzzle(requirements);
        this.generationQueue.set(cacheKey, generationPromise);

        try {
            const puzzle = await generationPromise;
            return puzzle;
        } finally {
            this.generationQueue.delete(cacheKey);
        }
    }

    private async generateValidatedPuzzle(
        requirements: PuzzleRequirements
    ): Promise<IPuzzle> {
        let attempts = 0;
        const maxAttempts = 5;

        while (attempts < maxAttempts) {
            try {
                const puzzle = await this.puzzleFactory.createPuzzle(requirements);
                
                if (await this.validator.validatePuzzle(puzzle)) {
                    return puzzle;
                }
                
                attempts++;
                console.warn(`Puzzle validation failed, attempt ${attempts}/${maxAttempts}`);
            } catch (error) {
                attempts++;
                console.error(`Puzzle generation failed, attempt ${attempts}/${maxAttempts}:`, error);
            }
        }

        throw new PuzzleGenerationError('Failed to generate valid puzzle after maximum attempts');
    }

    private startBackgroundGeneration(): void {
        // Pre-generate common puzzle types
        setInterval(() => {
            this.preGenerateCommonPuzzles();
        }, 30000); // Every 30 seconds
    }

    private async preGenerateCommonPuzzles(): void {
        const commonRequirements = [
            { type: PuzzleType.GravityCollapse, difficulty: DifficultyLevel.Easy },
            { type: PuzzleType.GravityCollapse, difficulty: DifficultyLevel.Medium },
            { type: PuzzleType.TemporalDistortion, difficulty: DifficultyLevel.Easy }
        ];

        for (const requirements of commonRequirements) {
            const cacheKey = this.generateCacheKey('common', requirements);
            if (!this.puzzleCache.has(cacheKey) && this.puzzleCache.size < 50) {
                try {
                    const puzzle = await this.generateValidatedPuzzle(requirements);
                    this.puzzleCache.set(cacheKey, puzzle);
                } catch (error) {
                    console.error('Background puzzle generation failed:', error);
                }
            }
        }
    }
}
```

## Best Practices

### 1. Error Handling

Always wrap puzzle operations in try-catch blocks:

```typescript
async function safePuzzleCreation(config: PuzzleConfig): Promise<IPuzzle | null> {
    try {
        const puzzle = await puzzleFactory.createPuzzle(config);
        
        if (!await validator.validatePuzzle(puzzle)) {
            throw new PuzzleValidationError('Generated puzzle failed validation');
        }
        
        return puzzle;
    } catch (error) {
        if (error instanceof PuzzleGenerationError) {
            console.error('Puzzle generation failed:', error.message);
            // Fallback to simpler puzzle
            return await createFallbackPuzzle(config);
        } else if (error instanceof PuzzleValidationError) {
            console.error('Puzzle validation failed:', error.message);
            // Retry with different parameters
            return await retryWithAdjustedConfig(config);
        } else {
            console.error('Unexpected error:', error);
            return null;
        }
    }
}
```

### 2. Configuration Management

Use configuration objects for flexibility:

```typescript
interface PuzzleFactoryConfig {
    defaultDifficulty: DifficultyLevel;
    maxGenerationAttempts: number;
    cacheSize: number;
    validationTimeout: number;
    performanceTargets: {
        maxGenerationTime: number;
        maxValidationTime: number;
    };
}

class ConfigurablePuzzleFactory implements IPuzzleFactory {
    constructor(private config: PuzzleFactoryConfig) {}

    async createPuzzle(puzzleConfig: PuzzleConfig): Promise<IPuzzle> {
        const startTime = Date.now();
        
        try {
            const puzzle = await this.generatePuzzle(puzzleConfig);
            
            const generationTime = Date.now() - startTime;
            if (generationTime > this.config.performanceTargets.maxGenerationTime) {
                console.warn(`Puzzle generation took ${generationTime}ms, exceeding target`);
            }
            
            return puzzle;
        } catch (error) {
            console.error('Puzzle creation failed:', error);
            throw error;
        }
    }
}
```

### 3. Memory Management

Implement proper cleanup for puzzle objects:

```typescript
class PuzzleManager {
    private activePuzzles = new Map<string, IPuzzle>();
    private cleanupInterval: NodeJS.Timeout;

    constructor() {
        this.cleanupInterval = setInterval(() => {
            this.cleanupInactivePuzzles();
        }, 60000); // Cleanup every minute
    }

    addPuzzle(puzzle: IPuzzle): void {
        this.activePuzzles.set(puzzle.id, puzzle);
        
        // Set automatic cleanup
        setTimeout(() => {
            this.removePuzzle(puzzle.id);
        }, 300000); // Remove after 5 minutes of inactivity
    }

    removePuzzle(puzzleId: string): void {
        const puzzle = this.activePuzzles.get(puzzleId);
        if (puzzle) {
            // Cleanup puzzle resources
            if (typeof puzzle.dispose === 'function') {
                puzzle.dispose();
            }
            this.activePuzzles.delete(puzzleId);
        }
    }

    private cleanupInactivePuzzles(): void {
        const now = Date.now();
        for (const [id, puzzle] of this.activePuzzles) {
            if (now - puzzle.lastAccessTime > 300000) { // 5 minutes
                this.removePuzzle(id);
            }
        }
    }

    dispose(): void {
        if (this.cleanupInterval) {
            clearInterval(this.cleanupInterval);
        }
        
        for (const puzzleId of this.activePuzzles.keys()) {
            this.removePuzzle(puzzleId);
        }
    }
}
```

### 4. Performance Monitoring

Implement comprehensive performance tracking:

```typescript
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

    getMetricReport(): Record<string, any> {
        const report: Record<string, any> = {};
        
        for (const [name, values] of this.metrics) {
            if (values.length > 0) {
                report[name] = {
                    average: this.getAverageMetric(name),
                    min: Math.min(...values),
                    max: Math.max(...values),
                    count: values.length
                };
            }
        }
        
        return report;
    }
}

// Usage in puzzle factory
class MonitoredPuzzleFactory implements IPuzzleFactory {
    constructor(
        private baseFactory: IPuzzleFactory,
        private monitor: PerformanceMonitor
    ) {}

    async createPuzzle(config: PuzzleConfig): Promise<IPuzzle> {
        const startTime = Date.now();
        
        try {
            const puzzle = await this.baseFactory.createPuzzle(config);
            
            const duration = Date.now() - startTime;
            this.monitor.recordMetric('puzzle_generation_time', duration);
            this.monitor.recordMetric('puzzles_created', 1);
            
            return puzzle;
        } catch (error) {
            this.monitor.recordMetric('puzzle_generation_errors', 1);
            throw error;
        }
    }
}
```

## Common Patterns

### 1. Builder Pattern for Complex Puzzles

```typescript
class PuzzleBuilder {
    private config: Partial<PuzzleConfig> = {};

    setType(type: PuzzleType): this {
        this.config.type = type;
        return this;
    }

    setDifficulty(difficulty: DifficultyLevel): this {
        this.config.difficulty = difficulty;
        return this;
    }

    setGridSize(width: number, height: number): this {
        this.config.gridSize = { width, height };
        return this;
    }

    addObjective(objective: PuzzleObjective): this {
        if (!this.config.objectives) {
            this.config.objectives = [];
        }
        this.config.objectives.push(objective);
        return this;
    }

    setTimeLimit(seconds: number): this {
        this.config.timeLimit = seconds * 1000; // Convert to milliseconds
        return this;
    }

    async build(factory: IPuzzleFactory): Promise<IPuzzle> {
        if (!this.isConfigValid()) {
            throw new Error('Invalid puzzle configuration');
        }
        
        return await factory.createPuzzle(this.config as PuzzleConfig);
    }

    private isConfigValid(): boolean {
        return !!(this.config.type && this.config.difficulty && this.config.gridSize);
    }
}

// Usage
const puzzle = await new PuzzleBuilder()
    .setType(PuzzleType.GravityCollapse)
    .setDifficulty(DifficultyLevel.Medium)
    .setGridSize(10, 10)
    .addObjective({ type: 'clear_blocks', target: 50 })
    .addObjective({ type: 'score', target: 10000 })
    .setTimeLimit(120)
    .build(puzzleFactory);
```

### 2. Strategy Pattern for Validation

```typescript
interface ValidationStrategy {
    validate(puzzle: IPuzzle): Promise<boolean>;
    getValidationName(): string;
}

class SolvabilityValidation implements ValidationStrategy {
    async validate(puzzle: IPuzzle): Promise<boolean> {
        // Check if puzzle is solvable
        return await puzzle.isSolvable();
    }

    getValidationName(): string {
        return 'solvability';
    }
}

class DifficultyValidation implements ValidationStrategy {
    constructor(private targetDifficulty: DifficultyLevel) {}

    async validate(puzzle: IPuzzle): Promise<boolean> {
        const estimatedDifficulty = await puzzle.estimateDifficulty();
        return estimatedDifficulty === this.targetDifficulty;
    }

    getValidationName(): string {
        return 'difficulty';
    }
}

class CompositeValidator implements IPuzzleValidator {
    private strategies: ValidationStrategy[] = [];

    addStrategy(strategy: ValidationStrategy): void {
        this.strategies.push(strategy);
    }

    async validatePuzzle(puzzle: IPuzzle): Promise<boolean> {
        for (const strategy of this.strategies) {
            try {
                const isValid = await strategy.validate(puzzle);
                if (!isValid) {
                    console.warn(`Validation failed: ${strategy.getValidationName()}`);
                    return false;
                }
            } catch (error) {
                console.error(`Validation error in ${strategy.getValidationName()}:`, error);
                return false;
            }
        }
        return true;
    }
}
```

### 3. Observer Pattern for Events

```typescript
interface PuzzleEventListener {
    onPuzzleCreated(puzzle: IPuzzle): void;
    onPuzzleValidated(puzzle: IPuzzle, isValid: boolean): void;
    onPuzzleCompleted(puzzle: IPuzzle, performance: PlayerPerformance): void;
}

class EventDrivenPuzzleFactory implements IPuzzleFactory {
    private listeners: PuzzleEventListener[] = [];

    addListener(listener: PuzzleEventListener): void {
        this.listeners.push(listener);
    }

    removeListener(listener: PuzzleEventListener): void {
        const index = this.listeners.indexOf(listener);
        if (index > -1) {
            this.listeners.splice(index, 1);
        }
    }

    async createPuzzle(config: PuzzleConfig): Promise<IPuzzle> {
        const puzzle = await this.generatePuzzle(config);
        
        // Notify listeners
        this.listeners.forEach(listener => {
            try {
                listener.onPuzzleCreated(puzzle);
            } catch (error) {
                console.error('Error in puzzle event listener:', error);
            }
        });

        return puzzle;
    }

    private async generatePuzzle(config: PuzzleConfig): Promise<IPuzzle> {
        // Actual puzzle generation logic
        throw new Error('Not implemented');
    }
}
```

## Troubleshooting

### Common Issues and Solutions

#### 1. Puzzle Generation Timeout

**Problem**: Puzzle generation takes too long or times out.

**Solutions**:
```typescript
// Implement timeout handling
async function createPuzzleWithTimeout(
    factory: IPuzzleFactory,
    config: PuzzleConfig,
    timeoutMs: number = 5000
): Promise<IPuzzle> {
    return Promise.race([
        factory.createPuzzle(config),
        new Promise<never>((_, reject) => {
            setTimeout(() => reject(new Error('Puzzle generation timeout')), timeoutMs);
        })
    ]);
}

// Use simpler fallback configuration
const fallbackConfig: PuzzleConfig = {
    ...config,
    complexity: Math.max(1, (config.complexity || 5) - 2),
    gridSize: {
        width: Math.min(config.gridSize.width, 8),
        height: Math.min(config.gridSize.height, 8)
    }
};
```

#### 2. Memory Leaks

**Problem**: Memory usage increases over time.

**Solutions**:
```typescript
// Implement proper cleanup
class PuzzleFactoryWithCleanup implements IPuzzleFactory {
    private createdPuzzles = new WeakSet<IPuzzle>();

    async createPuzzle(config: PuzzleConfig): Promise<IPuzzle> {
        const puzzle = await this.generatePuzzle(config);
        this.createdPuzzles.add(puzzle);
        
        // Set up automatic cleanup
        this.scheduleCleanup(puzzle);
        
        return puzzle;
    }

    private scheduleCleanup(puzzle: IPuzzle): void {
        // Clean up after puzzle is no longer referenced
        setTimeout(() => {
            if (puzzle.dispose) {
                puzzle.dispose();
            }
        }, 300000); // 5 minutes
    }
}
```

#### 3. Validation Failures

**Problem**: Generated puzzles consistently fail validation.

**Solutions**:
```typescript
// Add detailed validation logging
class DiagnosticValidator implements IPuzzleValidator {
    async validatePuzzle(puzzle: IPuzzle): Promise<boolean> {
        const validations = [
            { name: 'solvability', check: () => puzzle.isSolvable() },
            { name: 'objectives', check: () => this.validateObjectives(puzzle) },
            { name: 'difficulty', check: () => this.validateDifficulty(puzzle) },
            { name: 'balance', check: () => this.validateBalance(puzzle) }
        ];

        for (const validation of validations) {
            try {
                const result = await validation.check();
                if (!result) {
                    console.error(`Validation failed: ${validation.name}`);
                    console.error('Puzzle state:', puzzle.getDebugInfo());
                    return false;
                }
            } catch (error) {
                console.error(`Validation error in ${validation.name}:`, error);
                return false;
            }
        }

        return true;
    }
}
```

## Performance Guidelines

### 1. Generation Performance

- **Target**: < 100ms for simple puzzles, < 500ms for complex puzzles
- **Optimization**: Use caching, pre-generation, and simplified algorithms for real-time scenarios

### 2. Memory Usage

- **Target**: < 10MB per active puzzle
- **Optimization**: Implement proper cleanup, use object pooling, avoid circular references

### 3. Validation Performance

- **Target**: < 50ms for basic validation, < 200ms for complex validation
- **Optimization**: Use early termination, parallel validation, and cached results

### 4. Monitoring Code

```typescript
class PerformanceTracker {
    static async measureAsync<T>(
        name: string,
        operation: () => Promise<T>
    ): Promise<T> {
        const start = performance.now();
        try {
            const result = await operation();
            const duration = performance.now() - start;
            console.log(`${name} completed in ${duration.toFixed(2)}ms`);
            return result;
        } catch (error) {
            const duration = performance.now() - start;
            console.error(`${name} failed after ${duration.toFixed(2)}ms:`, error);
            throw error;
        }
    }
}

// Usage
const puzzle = await PerformanceTracker.measureAsync(
    'Puzzle Generation',
    () => puzzleFactory.createPuzzle(config)
);
```

## Testing Strategies

### 1. Unit Testing

```typescript
describe('PuzzleFactory', () => {
    let factory: IPuzzleFactory;
    let mockValidator: jest.Mocked<IPuzzleValidator>;

    beforeEach(() => {
        mockValidator = {
            validatePuzzle: jest.fn().mockResolvedValue(true)
        };
        factory = new PuzzleFactory(mockValidator);
    });

    test('should create valid puzzle', async () => {
        const config: PuzzleConfig = {
            type: PuzzleType.GravityCollapse,
            difficulty: DifficultyLevel.Easy,
            gridSize: { width: 8, height: 8 }
        };

        const puzzle = await factory.createPuzzle(config);

        expect(puzzle).toBeDefined();
        expect(puzzle.type).toBe(PuzzleType.GravityCollapse);
        expect(mockValidator.validatePuzzle).toHaveBeenCalledWith(puzzle);
    });

    test('should handle generation failure', async () => {
        mockValidator.validatePuzzle.mockResolvedValue(false);

        const config: PuzzleConfig = {
            type: PuzzleType.GravityCollapse,
            difficulty: DifficultyLevel.Expert,
            gridSize: { width: 20, height: 20 }
        };

        await expect(factory.createPuzzle(config)).rejects.toThrow();
    });
});
```

### 2. Integration Testing

```typescript
describe('Puzzle Factory Integration', () => {
    let container: GameSystemContainer;
    let factory: IPuzzleFactory;

    beforeEach(() => {
        container = new GameSystemContainer();
        container.registerPuzzleFactorySystem();
        factory = container.resolve<IPuzzleFactory>('PuzzleFactory');
    });

    test('should create and validate puzzle end-to-end', async () => {
        const config: PuzzleConfig = {
            type: PuzzleType.GravityCollapse,
            difficulty: DifficultyLevel.Medium,
            gridSize: { width: 10, height: 10 }
        };

        const puzzle = await factory.createPuzzle(config);
        const validator = container.resolve<IPuzzleValidator>('PuzzleValidator');
        const isValid = await validator.validatePuzzle(puzzle);

        expect(isValid).toBe(true);
        expect(puzzle.isSolvable()).resolves.toBe(true);
    });
});
```

### 3. Performance Testing

```typescript
describe('Performance Tests', () => {
    test('puzzle generation should complete within time limit', async () => {
        const factory = container.resolve<IPuzzleFactory>('PuzzleFactory');
        const config: PuzzleConfig = {
            type: PuzzleType.GravityCollapse,
            difficulty: DifficultyLevel.Medium,
            gridSize: { width: 12, height: 12 }
        };

        const startTime = Date.now();
        const puzzle = await factory.createPuzzle(config);
        const duration = Date.now() - startTime;

        expect(duration).toBeLessThan(500); // 500ms limit
        expect(puzzle).toBeDefined();
    });

    test('should handle concurrent puzzle generation', async () => {
        const factory = container.resolve<IPuzzleFactory>('PuzzleFactory');
        const configs = Array(10).fill(null).map(() => ({
            type: PuzzleType.GravityCollapse,
            difficulty: DifficultyLevel.Easy,
            gridSize: { width: 8, height: 8 }
        }));

        const startTime = Date.now();
        const puzzles = await Promise.all(
            configs.map(config => factory.createPuzzle(config))
        );
        const duration = Date.now() - startTime;

        expect(puzzles).toHaveLength(10);
        expect(duration).toBeLessThan(2000); // 2 second limit for 10 puzzles
        expect(puzzles.every(p => p !== null)).toBe(true);
    });
});
```

## Conclusion

The Puzzle Factory System provides a robust, extensible framework for puzzle creation in Kaiju Guardians. By following these guidelines and examples, developers can:

- Create high-quality puzzles efficiently
- Implement custom puzzle types and mechanics
- Maintain good performance and memory usage
- Handle errors gracefully
- Test their implementations thoroughly

For additional support, refer to the technical architecture documentation and API references.