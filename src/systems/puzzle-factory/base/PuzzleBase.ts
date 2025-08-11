/**
 * Base class for all puzzle implementations
 */

import { PuzzleSolvingError, SerializationError } from '../errors';
import {
    DifficultyLevel,
    GridSize,
    IPuzzle,
    MoveResult,
    PuzzleConfig,
    PuzzleDebugInfo,
    PuzzleHint,
    PuzzleMove,
    PuzzleObjective,
    PuzzleProgress,
    PuzzleState,
    PuzzleType
} from '../types';

/**
 * Abstract base class providing common functionality for all puzzle types
 */
export abstract class PuzzleBase implements IPuzzle {
    public readonly id: string;
    public readonly type: PuzzleType;
    public readonly difficulty: DifficultyLevel;
    public readonly gridSize: GridSize;
    public readonly objectives: PuzzleObjective[];
    public readonly timeLimit?: number;
    public readonly createdAt: Date;
    
    private _lastAccessTime: number;
    private _state: PuzzleState;
    private _moveHistory: PuzzleMove[] = [];
    private _disposed: boolean = false;

    constructor(config: PuzzleConfig) {
        this.id = this.generateId();
        this.type = config.type;
        this.difficulty = config.difficulty;
        this.gridSize = config.gridSize;
        this.objectives = config.objectives || [];
        this.timeLimit = config.timeLimit;
        this.createdAt = new Date();
        this._lastAccessTime = Date.now();

        // Initialize puzzle state
        this._state = this.initializeState(config);
        
        // Validate the configuration
        this.validateConfiguration(config);
    }

    public get lastAccessTime(): number {
        return this._lastAccessTime;
    }

    // Abstract methods that must be implemented by concrete puzzle types
    protected abstract initializeState(config: PuzzleConfig): PuzzleState;
    protected abstract validateMove(move: PuzzleMove): boolean;
    protected abstract executeMove(move: PuzzleMove): Promise<MoveResult>;
    protected abstract checkCompletion(): boolean;
    protected abstract calculateScore(): number;
    protected abstract generateHint(): Promise<PuzzleHint>;
    protected abstract estimateComplexity(): Promise<number>;

    // State management
    public getState(): PuzzleState {
        this.updateLastAccessTime();
        return { ...this._state };
    }

    public setState(state: PuzzleState): void {
        this.updateLastAccessTime();
        this.validateState(state);
        this._state = { ...state };
    }

    public serialize(): string {
        try {
            const data = {
                id: this.id,
                type: this.type,
                difficulty: this.difficulty,
                gridSize: this.gridSize,
                objectives: this.objectives,
                timeLimit: this.timeLimit,
                createdAt: this.createdAt.toISOString(),
                state: this._state,
                moveHistory: this._moveHistory
            };
            return JSON.stringify(data);
        } catch (error) {
            throw new SerializationError(
                'Failed to serialize puzzle',
                'serialize',
                'PuzzleBase',
                error as Error
            );
        }
    }

    public deserialize(data: string): void {
        try {
            const parsed = JSON.parse(data);
            this._state = parsed.state;
            this._moveHistory = parsed.moveHistory || [];
            this.updateLastAccessTime();
        } catch (error) {
            throw new SerializationError(
                'Failed to deserialize puzzle',
                'deserialize',
                'PuzzleBase',
                error as Error
            );
        }
    }

    // Gameplay methods
    public async makeMove(move: PuzzleMove): Promise<MoveResult> {
        this.updateLastAccessTime();
        this.checkDisposed();

        if (!this.validateMove(move)) {
            return {
                valid: false,
                scoreChange: 0,
                elementsAffected: [],
                completed: false
            };
        }

        try {
            const result = await this.executeMove(move);
            
            if (result.valid) {
                // Update state
                this._state.movesUsed++;
                this._state.score += result.scoreChange;
                this._state.lastMove = move;
                this._moveHistory.push(move);

                // Check if puzzle is completed
                result.completed = this.checkCompletion();
                if (result.completed) {
                    this._state.completed = true;
                }

                // Update objective progress
                this.updateObjectiveProgress(result);
            }

            return result;
        } catch (error) {
            throw new PuzzleSolvingError(
                'Failed to execute move',
                this.id,
                'makeMove',
                error as Error
            );
        }
    }

    public async undoMove(): Promise<boolean> {
        this.updateLastAccessTime();
        this.checkDisposed();

        if (this._moveHistory.length === 0) {
            return false;
        }

        try {
            const lastMove = this._moveHistory.pop()!;
            const success = await this.revertMove(lastMove);
            
            if (success) {
                this._state.movesUsed = Math.max(0, this._state.movesUsed - 1);
                this._state.completed = false; // Reset completion status
            }

            return success;
        } catch (error) {
            throw new PuzzleSolvingError(
                'Failed to undo move',
                this.id,
                'undoMove',
                error as Error
            );
        }
    }

    public getValidMoves(): PuzzleMove[] {
        this.updateLastAccessTime();
        this.checkDisposed();
        
        return this.calculateValidMoves();
    }

    public isCompleted(): boolean {
        this.updateLastAccessTime();
        return this._state.completed;
    }

    public getProgress(): PuzzleProgress {
        this.updateLastAccessTime();
        
        const completedObjectives = Object.values(this._state.objectiveProgress)
            .filter(progress => progress >= 1).length;

        return {
            objectivesCompleted: completedObjectives,
            totalObjectives: this.objectives.length,
            score: this._state.score,
            movesUsed: this._state.movesUsed,
            timeElapsed: this._state.timeElapsed,
            hintsUsed: 0 // TODO: Track hints used
        };
    }

    // Analysis methods
    public async isSolvable(): Promise<boolean> {
        this.updateLastAccessTime();
        
        try {
            return await this.checkSolvability();
        } catch (error) {
            throw new PuzzleSolvingError(
                'Failed to check solvability',
                this.id,
                'isSolvable',
                error as Error
            );
        }
    }

    public async estimateDifficulty(): Promise<DifficultyLevel> {
        this.updateLastAccessTime();
        
        try {
            const complexity = await this.estimateComplexity();
            return this.mapComplexityToDifficulty(complexity);
        } catch (error) {
            throw new PuzzleSolvingError(
                'Failed to estimate difficulty',
                this.id,
                'estimateDifficulty',
                error as Error
            );
        }
    }

    public async getSolutionHint(): Promise<PuzzleHint> {
        this.updateLastAccessTime();
        
        try {
            return await this.generateHint();
        } catch (error) {
            throw new PuzzleSolvingError(
                'Failed to generate hint',
                this.id,
                'getSolutionHint',
                error as Error
            );
        }
    }

    public getDebugInfo(): PuzzleDebugInfo {
        this.updateLastAccessTime();
        
        return {
            id: this.id,
            type: this.type,
            difficulty: this.difficulty,
            state: JSON.stringify(this._state),
            elementCount: this._state.elements.length,
            validMoves: this.getValidMoves().length,
            solvable: false, // Will be updated asynchronously
            estimatedDifficulty: this.difficulty
        };
    }

    // Lifecycle
    public dispose(): void {
        if (this._disposed) {
            return;
        }

        this._disposed = true;
        this._moveHistory = [];
        
        // Clean up any resources
        this.cleanup();
    }

    // Protected helper methods
    protected updateLastAccessTime(): void {
        this._lastAccessTime = Date.now();
    }

    protected checkDisposed(): void {
        if (this._disposed) {
            throw new Error('Puzzle has been disposed');
        }
    }

    protected validateConfiguration(config: PuzzleConfig): void {
        if (!config.type) {
            throw new Error('Puzzle type is required');
        }
        if (!config.difficulty) {
            throw new Error('Difficulty level is required');
        }
        if (!config.gridSize || config.gridSize.width <= 0 || config.gridSize.height <= 0) {
            throw new Error('Valid grid size is required');
        }
    }

    protected validateState(state: PuzzleState): void {
        if (!state.id || state.id !== this.id) {
            throw new Error('Invalid state: ID mismatch');
        }
        if (!Array.isArray(state.elements)) {
            throw new Error('Invalid state: elements must be an array');
        }
    }

    protected generateId(): string {
        return `puzzle_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }

    protected updateObjectiveProgress(result: MoveResult): void {
        // Update objective progress based on move result
        // This is a basic implementation - concrete classes should override
        for (const objective of this.objectives) {
            if (!this._state.objectiveProgress[objective.type]) {
                this._state.objectiveProgress[objective.type] = 0;
            }
            
            // Simple progress calculation - override in concrete classes
            if (result.scoreChange > 0) {
                this._state.objectiveProgress[objective.type] += result.scoreChange / objective.target;
            }
        }
    }

    protected mapComplexityToDifficulty(complexity: number): DifficultyLevel {
        if (complexity < 0.2) return DifficultyLevel.Tutorial;
        if (complexity < 0.4) return DifficultyLevel.Easy;
        if (complexity < 0.6) return DifficultyLevel.Medium;
        if (complexity < 0.8) return DifficultyLevel.Hard;
        if (complexity < 0.95) return DifficultyLevel.Expert;
        return DifficultyLevel.Master;
    }

    // Abstract methods for concrete implementations
    protected abstract revertMove(move: PuzzleMove): Promise<boolean>;
    protected abstract calculateValidMoves(): PuzzleMove[];
    protected abstract checkSolvability(): Promise<boolean>;
    protected abstract cleanup(): void;
}