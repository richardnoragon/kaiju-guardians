/**
 * Difficulty scaler implementation with adaptive algorithms
 */

import {
    DifficultyScalingError,
    PerformanceRecordingError
} from '../errors';
import {
    DifficultyLevel,
    DifficultyParameters,
    DifficultyScalerConfig,
    IDifficultyScaler,
    LogLevel,
    PlayerPerformance,
    PlayerSegment,
    PlayerStats,
    PuzzleType
} from '../types';

/**
 * Player data service interface for persistence
 */
interface IPlayerDataService {
    getPlayerStats(playerId: string): Promise<PlayerStats | null>;
    savePlayerStats(playerId: string, stats: PlayerStats): Promise<void>;
    getPlayerPerformanceHistory(playerId: string, limit?: number): Promise<PlayerPerformance[]>;
    savePlayerPerformance(playerId: string, performance: PlayerPerformance): Promise<void>;
}

/**
 * Simple in-memory implementation of player data service
 */
class InMemoryPlayerDataService implements IPlayerDataService {
    private playerStats = new Map<string, PlayerStats>();
    private performanceHistory = new Map<string, PlayerPerformance[]>();

    async getPlayerStats(playerId: string): Promise<PlayerStats | null> {
        return this.playerStats.get(playerId) || null;
    }

    async savePlayerStats(playerId: string, stats: PlayerStats): Promise<void> {
        this.playerStats.set(playerId, stats);
    }

    async getPlayerPerformanceHistory(playerId: string, limit: number = 100): Promise<PlayerPerformance[]> {
        const history = this.performanceHistory.get(playerId) || [];
        return history.slice(-limit);
    }

    async savePlayerPerformance(playerId: string, performance: PlayerPerformance): Promise<void> {
        if (!this.performanceHistory.has(playerId)) {
            this.performanceHistory.set(playerId, []);
        }
        
        const history = this.performanceHistory.get(playerId)!;
        history.push(performance);
        
        // Keep only recent history
        if (history.length > 1000) {
            history.splice(0, history.length - 1000);
        }
    }
}

/**
 * Adaptive algorithm for difficulty calculation
 */
class AdaptiveAlgorithm {
    private config: DifficultyScalerConfig;

    constructor(config: DifficultyScalerConfig) {
        this.config = config;
    }

    calculateAdaptiveDifficulty(
        playerStats: PlayerStats,
        puzzleType: PuzzleType,
        recentPerformance: PlayerPerformance[]
    ): DifficultyLevel {
        // Calculate base difficulty from player stats
        const baseDifficulty = this.calculateBaseDifficulty(playerStats);
        
        // Calculate trend-based adjustment
        const trendAdjustment = this.calculateTrendAdjustment(recentPerformance);
        
        // Calculate type-specific adjustment
        const typeAdjustment = this.calculateTypeAdjustment(playerStats, puzzleType);
        
        // Calculate segment-based adjustment
        const segmentAdjustment = this.calculateSegmentAdjustment(playerStats);
        
        // Combine adjustments
        const finalDifficulty = this.combineAdjustments(
            baseDifficulty,
            trendAdjustment,
            typeAdjustment,
            segmentAdjustment
        );
        
        // Apply bounds
        return this.applyDifficultyBounds(finalDifficulty);
    }

    private calculateBaseDifficulty(playerStats: PlayerStats): number {
        // Convert skill level and success rate to difficulty score
        const skillWeight = 0.6;
        const successWeight = 0.4;
        
        const skillScore = Math.min(1.0, playerStats.skillLevel / 100);
        const successScore = playerStats.successRate;
        
        return (skillScore * skillWeight) + (successScore * successWeight);
    }

    private calculateTrendAdjustment(recentPerformance: PlayerPerformance[]): number {
        if (recentPerformance.length < 3) {
            return 0; // Not enough data for trend analysis
        }

        // Calculate performance trend over recent games
        const recentGames = recentPerformance.slice(-this.config.performanceWindow);
        let trendSum = 0;
        let trendCount = 0;

        for (let i = 1; i < recentGames.length; i++) {
            const current = this.calculatePerformanceScore(recentGames[i]);
            const previous = this.calculatePerformanceScore(recentGames[i - 1]);
            
            trendSum += (current - previous);
            trendCount++;
        }

        const averageTrend = trendCount > 0 ? trendSum / trendCount : 0;
        
        // Convert trend to difficulty adjustment
        return averageTrend * this.config.adaptationRate;
    }

    private calculateTypeAdjustment(playerStats: PlayerStats, puzzleType: PuzzleType): number {
        // Calculate player's performance on this specific puzzle type
        const typePerformance = playerStats.performanceHistory.filter(p => p.puzzleType === puzzleType);
        
        if (typePerformance.length === 0) {
            return 0; // No data for this type
        }

        const typeSuccessRate = typePerformance.filter(p => p.completed).length / typePerformance.length;
        const overallSuccessRate = playerStats.successRate;
        
        // Adjust based on relative performance on this type
        return (typeSuccessRate - overallSuccessRate) * 0.3;
    }

    private calculateSegmentAdjustment(playerStats: PlayerStats): number {
        if (!this.config.playerSegmentation.enabled) {
            return 0;
        }

        const segment = this.findPlayerSegment(playerStats);
        return segment ? segment.adjustments.difficultyMultiplier - 1.0 : 0;
    }

    private findPlayerSegment(playerStats: PlayerStats): PlayerSegment | null {
        for (const segment of this.config.playerSegmentation.segments) {
            if (this.playerMatchesSegment(playerStats, segment)) {
                return segment;
            }
        }
        return null;
    }

    private playerMatchesSegment(playerStats: PlayerStats, segment: PlayerSegment): boolean {
        const criteria = segment.criteria;
        
        if (playerStats.skillLevel < criteria.minSkillLevel || 
            playerStats.skillLevel > criteria.maxSkillLevel) {
            return false;
        }
        
        if (playerStats.successRate < criteria.minSuccessRate) {
            return false;
        }
        
        // Check if player has played preferred types
        if (criteria.preferredTypes.length > 0) {
            const playedTypes = new Set(playerStats.performanceHistory.map(p => p.puzzleType));
            const hasPreferredType = criteria.preferredTypes.some(type => playedTypes.has(type));
            if (!hasPreferredType) {
                return false;
            }
        }
        
        return true;
    }

    private combineAdjustments(
        base: number,
        trend: number,
        type: number,
        segment: number
    ): number {
        // Weighted combination of adjustments
        const weights = {
            base: 0.5,
            trend: 0.3,
            type: 0.15,
            segment: 0.05
        };
        
        return (base * weights.base) + 
               (trend * weights.trend) + 
               (type * weights.type) + 
               (segment * weights.segment);
    }

    private applyDifficultyBounds(difficulty: number): DifficultyLevel {
        const levels = [
            DifficultyLevel.Tutorial,
            DifficultyLevel.Easy,
            DifficultyLevel.Medium,
            DifficultyLevel.Hard,
            DifficultyLevel.Expert,
            DifficultyLevel.Master
        ];
        
        // Convert difficulty score (0-1) to level index
        const levelIndex = Math.floor(difficulty * levels.length);
        const boundedIndex = Math.max(0, Math.min(levels.length - 1, levelIndex));
        
        const selectedLevel = levels[boundedIndex];
        
        // Apply configured bounds
        const minIndex = levels.indexOf(this.config.difficultyBounds.min);
        const maxIndex = levels.indexOf(this.config.difficultyBounds.max);
        const finalIndex = Math.max(minIndex, Math.min(maxIndex, boundedIndex));
        
        return levels[finalIndex];
    }

    private calculatePerformanceScore(performance: PlayerPerformance): number {
        // Normalize performance metrics to a 0-1 score
        let score = 0;
        
        // Completion bonus
        if (performance.completed) {
            score += 0.4;
        }
        
        // Time efficiency (assuming faster is better, with reasonable bounds)
        const timeScore = Math.max(0, Math.min(1, 1 - (performance.completionTime / 300000))); // 5 minutes max
        score += timeScore * 0.3;
        
        // Move efficiency (fewer moves is better)
        const moveScore = Math.max(0, Math.min(1, 1 - (performance.movesUsed / 100))); // 100 moves max
        score += moveScore * 0.2;
        
        // Hint usage (fewer hints is better)
        const hintScore = Math.max(0, Math.min(1, 1 - (performance.hintsUsed / 10))); // 10 hints max
        score += hintScore * 0.1;
        
        return score;
    }
}

/**
 * Main difficulty scaler implementation
 */
export class DifficultyScaler implements IDifficultyScaler {
    private playerDataService: IPlayerDataService;
    private adaptiveAlgorithm: AdaptiveAlgorithm;
    private config: DifficultyScalerConfig;

    constructor(
        playerDataService: IPlayerDataService | null,
        config: DifficultyScalerConfig
    ) {
        this.playerDataService = playerDataService || new InMemoryPlayerDataService();
        this.config = config;
        this.adaptiveAlgorithm = new AdaptiveAlgorithm(config);
    }

    public async calculateAdaptiveDifficulty(
        playerId: string,
        puzzleType: PuzzleType
    ): Promise<DifficultyLevel> {
        try {
            // Get player stats
            const playerStats = await this.getPlayerStats(playerId);
            
            // Get recent performance
            const recentPerformance = await this.playerDataService.getPlayerPerformanceHistory(
                playerId,
                this.config.performanceWindow
            );
            
            // Check if we have enough data
            if (recentPerformance.length < this.config.minimumSamples) {
                this.log(LogLevel.Info, `Insufficient data for player ${playerId}, using default difficulty`);
                return DifficultyLevel.Easy; // Default for new players
            }
            
            // Calculate adaptive difficulty
            const difficulty = this.adaptiveAlgorithm.calculateAdaptiveDifficulty(
                playerStats,
                puzzleType,
                recentPerformance
            );
            
            this.log(LogLevel.Debug, `Calculated difficulty ${difficulty} for player ${playerId}, type ${puzzleType}`);
            
            return difficulty;
            
        } catch (error) {
            throw new DifficultyScalingError(
                `Failed to calculate adaptive difficulty for player ${playerId}`,
                playerId,
                error as Error
            );
        }
    }

    public async recordPerformance(
        playerId: string,
        performance: PlayerPerformance
    ): Promise<void> {
        try {
            // Validate performance data
            this.validatePerformance(performance);
            
            // Save performance record
            await this.playerDataService.savePlayerPerformance(playerId, performance);
            
            // Update player stats
            await this.updatePlayerStats(playerId, performance);
            
            this.log(LogLevel.Debug, `Recorded performance for player ${playerId}, puzzle ${performance.puzzleId}`);
            
        } catch (error) {
            throw new PerformanceRecordingError(
                `Failed to record performance for player ${playerId}`,
                playerId,
                performance.puzzleId,
                error as Error
            );
        }
    }

    public async getPlayerStats(playerId: string): Promise<PlayerStats> {
        let stats = await this.playerDataService.getPlayerStats(playerId);
        
        if (!stats) {
            // Create new player stats
            stats = this.createNewPlayerStats(playerId);
            await this.playerDataService.savePlayerStats(playerId, stats);
        }
        
        return stats;
    }

    public adjustDifficultyParameters(
        difficulty: DifficultyLevel,
        playerStats: PlayerStats
    ): DifficultyParameters {
        const baseParameters = this.getBaseDifficultyParameters(difficulty);
        
        // Adjust based on player stats
        const skillMultiplier = Math.max(0.5, Math.min(2.0, playerStats.skillLevel / 50));
        const successMultiplier = Math.max(0.7, Math.min(1.3, playerStats.successRate));
        
        return {
            complexity: baseParameters.complexity * skillMultiplier,
            timeMultiplier: baseParameters.timeMultiplier * successMultiplier,
            objectiveMultiplier: baseParameters.objectiveMultiplier * skillMultiplier,
            elementDensity: baseParameters.elementDensity * skillMultiplier,
            specialElementRatio: baseParameters.specialElementRatio * successMultiplier
        };
    }

    public async resetPlayerProgress(playerId: string): Promise<void> {
        try {
            const newStats = this.createNewPlayerStats(playerId);
            await this.playerDataService.savePlayerStats(playerId, newStats);
            
            this.log(LogLevel.Info, `Reset progress for player ${playerId}`);
            
        } catch (error) {
            throw new DifficultyScalingError(
                `Failed to reset progress for player ${playerId}`,
                playerId,
                error as Error
            );
        }
    }

    private async updatePlayerStats(playerId: string, performance: PlayerPerformance): Promise<void> {
        const stats = await this.getPlayerStats(playerId);
        
        // Update basic stats
        stats.totalPuzzlesSolved += performance.completed ? 1 : 0;
        stats.lastPlayed = performance.timestamp;
        
        // Add to performance history
        stats.performanceHistory.push(performance);
        
        // Keep only recent history
        if (stats.performanceHistory.length > 1000) {
            stats.performanceHistory = stats.performanceHistory.slice(-1000);
        }
        
        // Recalculate derived stats
        this.recalculatePlayerStats(stats);
        
        // Save updated stats
        await this.playerDataService.savePlayerStats(playerId, stats);
    }

    private recalculatePlayerStats(stats: PlayerStats): void {
        const history = stats.performanceHistory;
        
        if (history.length === 0) {
            return;
        }
        
        // Calculate success rate
        const completedPuzzles = history.filter(p => p.completed).length;
        stats.successRate = completedPuzzles / history.length;
        
        // Calculate average completion time (only for completed puzzles)
        const completedHistory = history.filter(p => p.completed);
        if (completedHistory.length > 0) {
            stats.averageCompletionTime = completedHistory.reduce((sum, p) => sum + p.completionTime, 0) / completedHistory.length;
            stats.averageMovesPerPuzzle = completedHistory.reduce((sum, p) => sum + p.movesUsed, 0) / completedHistory.length;
        }
        
        // Calculate skill level based on recent performance
        const recentHistory = history.slice(-20); // Last 20 games
        const recentSuccessRate = recentHistory.filter(p => p.completed).length / recentHistory.length;
        const recentAverageScore = recentHistory.reduce((sum, p) => sum + p.score, 0) / recentHistory.length;
        
        // Skill level is a combination of success rate and score
        stats.skillLevel = Math.min(100, (recentSuccessRate * 50) + (recentAverageScore / 1000 * 50));
        
        // Determine preferred difficulty
        stats.preferredDifficulty = this.calculatePreferredDifficulty(stats);
    }

    private calculatePreferredDifficulty(stats: PlayerStats): DifficultyLevel {
        if (stats.skillLevel < 20) return DifficultyLevel.Easy;
        if (stats.skillLevel < 40) return DifficultyLevel.Medium;
        if (stats.skillLevel < 60) return DifficultyLevel.Hard;
        if (stats.skillLevel < 80) return DifficultyLevel.Expert;
        return DifficultyLevel.Master;
    }

    private createNewPlayerStats(playerId: string): PlayerStats {
        return {
            playerId,
            totalPuzzlesSolved: 0,
            averageCompletionTime: 0,
            averageMovesPerPuzzle: 0,
            successRate: 0,
            preferredDifficulty: DifficultyLevel.Easy,
            skillLevel: 25, // Start with beginner level
            performanceHistory: [],
            lastPlayed: new Date()
        };
    }

    private getBaseDifficultyParameters(difficulty: DifficultyLevel): DifficultyParameters {
        const parameterMap: Record<DifficultyLevel, DifficultyParameters> = {
            [DifficultyLevel.Tutorial]: {
                complexity: 0.2,
                timeMultiplier: 2.0,
                objectiveMultiplier: 0.5,
                elementDensity: 0.3,
                specialElementRatio: 0.1
            },
            [DifficultyLevel.Easy]: {
                complexity: 0.4,
                timeMultiplier: 1.5,
                objectiveMultiplier: 0.7,
                elementDensity: 0.5,
                specialElementRatio: 0.2
            },
            [DifficultyLevel.Medium]: {
                complexity: 0.6,
                timeMultiplier: 1.0,
                objectiveMultiplier: 1.0,
                elementDensity: 0.7,
                specialElementRatio: 0.3
            },
            [DifficultyLevel.Hard]: {
                complexity: 0.8,
                timeMultiplier: 0.8,
                objectiveMultiplier: 1.3,
                elementDensity: 0.8,
                specialElementRatio: 0.4
            },
            [DifficultyLevel.Expert]: {
                complexity: 0.9,
                timeMultiplier: 0.6,
                objectiveMultiplier: 1.5,
                elementDensity: 0.9,
                specialElementRatio: 0.5
            },
            [DifficultyLevel.Master]: {
                complexity: 1.0,
                timeMultiplier: 0.5,
                objectiveMultiplier: 2.0,
                elementDensity: 1.0,
                specialElementRatio: 0.6
            }
        };
        
        return parameterMap[difficulty];
    }

    private validatePerformance(performance: PlayerPerformance): void {
        if (!performance.puzzleId) {
            throw new Error('Performance record must have a puzzle ID');
        }
        
        if (!performance.puzzleType) {
            throw new Error('Performance record must have a puzzle type');
        }
        
        if (performance.completionTime < 0) {
            throw new Error('Completion time cannot be negative');
        }
        
        if (performance.movesUsed < 0) {
            throw new Error('Moves used cannot be negative');
        }
        
        if (performance.score < 0) {
            throw new Error('Score cannot be negative');
        }
    }

    private log(level: LogLevel, message: string): void {
        // Simple logging - in a real implementation, this would use a proper logger
        const timestamp = new Date().toISOString();
        console.log(`[${timestamp}] [DifficultyScaler] [${level.toUpperCase()}] ${message}`);
    }
}