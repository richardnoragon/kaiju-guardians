/**
 * Puzzle validator implementation with comprehensive validation
 */

import {
    PuzzleSolvingError,
    PuzzleValidationError,
    TimeoutError
} from '../errors';
import {
    DifficultyLevel,
    IPuzzle,
    IPuzzleValidator,
    LogLevel,
    PuzzleState,
    PuzzleValidatorConfig,
    ValidationIssue,
    ValidationIssueType,
    ValidationReport,
    ValidationSeverity
} from '../types';

/**
 * Solvability checker using multiple solving strategies
 */
class SolvabilityChecker {
    private config: PuzzleValidatorConfig;

    constructor(config: PuzzleValidatorConfig) {
        this.config = config;
    }

    async checkSolvability(puzzle: IPuzzle): Promise<boolean> {
        if (!this.config.enableSolvabilityCheck) {
            return true;
        }

        try {
            // Try multiple solving approaches
            const strategies = [
                () => this.bruteForceSearch(puzzle),
                () => this.heuristicSearch(puzzle),
                () => this.patternMatching(puzzle)
            ];

            for (const strategy of strategies) {
                try {
                    const result = await this.withTimeout(strategy(), this.config.validationTimeout);
                    if (result) {
                        return true;
                    }
                } catch (error) {
                    // Continue with next strategy
                    continue;
                }
            }

            return false;

        } catch (error) {
            throw new PuzzleSolvingError(
                'Failed to check puzzle solvability',
                puzzle.id,
                'solvability_check',
                error as Error
            );
        }
    }

    private async bruteForceSearch(puzzle: IPuzzle): Promise<boolean> {
        // Simple breadth-first search with limited depth
        const maxDepth = 20;
        const maxStates = 1000;
        const visited = new Set<string>();
        const queue: { state: PuzzleState; depth: number }[] = [];

        // Start with current state
        const initialState = puzzle.getState();
        queue.push({ state: initialState, depth: 0 });
        visited.add(this.serializeState(initialState));

        while (queue.length > 0 && visited.size < maxStates) {
            const { state, depth } = queue.shift()!;

            // Check if puzzle is completed in this state
            puzzle.setState(state);
            if (puzzle.isCompleted()) {
                return true;
            }

            // Don't go too deep
            if (depth >= maxDepth) {
                continue;
            }

            // Get valid moves from this state
            const validMoves = puzzle.getValidMoves();

            for (const move of validMoves) {
                try {
                    // Make a copy of the state
                    const newState = { ...state };
                    puzzle.setState(newState);
                    
                    // Try the move
                    const result = await puzzle.makeMove(move);
                    if (result.valid) {
                        const resultState = puzzle.getState();
                        const stateKey = this.serializeState(resultState);
                        
                        if (!visited.has(stateKey)) {
                            visited.add(stateKey);
                            queue.push({ state: resultState, depth: depth + 1 });
                        }
                    }
                } catch (error) {
                    // Skip invalid moves
                    continue;
                }
            }
        }

        return false;
    }

    private async heuristicSearch(puzzle: IPuzzle): Promise<boolean> {
        // A* search with puzzle-specific heuristics
        const maxIterations = 500;
        let iterations = 0;

        interface SearchNode {
            state: PuzzleState;
            gCost: number; // Cost from start
            hCost: number; // Heuristic cost to goal
            fCost: number; // Total cost
            parent?: SearchNode;
        }

        const openSet: SearchNode[] = [];
        const closedSet = new Set<string>();

        // Start node
        const startState = puzzle.getState();
        const startNode: SearchNode = {
            state: startState,
            gCost: 0,
            hCost: this.calculateHeuristic(puzzle, startState),
            fCost: 0
        };
        startNode.fCost = startNode.gCost + startNode.hCost;
        openSet.push(startNode);

        while (openSet.length > 0 && iterations < maxIterations) {
            iterations++;

            // Get node with lowest f cost
            openSet.sort((a, b) => a.fCost - b.fCost);
            const currentNode = openSet.shift()!;

            const stateKey = this.serializeState(currentNode.state);
            if (closedSet.has(stateKey)) {
                continue;
            }
            closedSet.add(stateKey);

            // Check if goal reached
            puzzle.setState(currentNode.state);
            if (puzzle.isCompleted()) {
                return true;
            }

            // Explore neighbors
            const validMoves = puzzle.getValidMoves();
            for (const move of validMoves.slice(0, 10)) { // Limit moves to explore
                try {
                    puzzle.setState(currentNode.state);
                    const result = await puzzle.makeMove(move);
                    
                    if (result.valid) {
                        const newState = puzzle.getState();
                        const newStateKey = this.serializeState(newState);
                        
                        if (!closedSet.has(newStateKey)) {
                            const newNode: SearchNode = {
                                state: newState,
                                gCost: currentNode.gCost + 1,
                                hCost: this.calculateHeuristic(puzzle, newState),
                                fCost: 0,
                                parent: currentNode
                            };
                            newNode.fCost = newNode.gCost + newNode.hCost;
                            
                            openSet.push(newNode);
                        }
                    }
                } catch (error) {
                    // Skip invalid moves
                    continue;
                }
            }
        }

        return false;
    }

    private async patternMatching(puzzle: IPuzzle): Promise<boolean> {
        // Check for known solvable patterns
        const state = puzzle.getState();
        
        // Basic pattern checks
        if (this.hasValidObjectiveTargets(puzzle, state)) {
            if (this.hasReachableElements(puzzle, state)) {
                if (this.hasValidMoveSequences(puzzle, state)) {
                    return true;
                }
            }
        }

        return false;
    }

    private calculateHeuristic(puzzle: IPuzzle, state: PuzzleState): number {
        // Simple heuristic: distance to completion
        const progress = puzzle.getProgress();
        const completionRatio = progress.objectivesCompleted / progress.totalObjectives;
        return (1 - completionRatio) * 100;
    }

    private hasValidObjectiveTargets(puzzle: IPuzzle, state: PuzzleState): boolean {
        // Check if objectives can potentially be completed
        const objectives = puzzle.objectives;
        
        for (const objective of objectives) {
            const currentProgress = state.objectiveProgress[objective.type] || 0;
            if (currentProgress >= objective.target) {
                continue; // Already completed
            }
            
            // Check if there are enough elements to complete this objective
            if (!this.canCompleteObjective(objective, state)) {
                return false;
            }
        }
        
        return true;
    }

    private hasReachableElements(puzzle: IPuzzle, state: PuzzleState): boolean {
        // Check if key elements are reachable
        const validMoves = puzzle.getValidMoves();
        return validMoves.length > 0;
    }

    private hasValidMoveSequences(puzzle: IPuzzle, state: PuzzleState): boolean {
        // Check if there are valid move sequences available
        const validMoves = puzzle.getValidMoves();
        return validMoves.length >= 3; // Minimum moves for meaningful progress
    }

    private canCompleteObjective(objective: any, state: PuzzleState): boolean {
        // Simplified check - in real implementation, this would be more sophisticated
        return true;
    }

    private serializeState(state: PuzzleState): string {
        // Create a compact representation of the state for comparison
        return JSON.stringify({
            elements: state.elements.map(e => ({ id: e.id, position: e.position, active: e.active })),
            score: state.score,
            completed: state.completed
        });
    }

    private async withTimeout<T>(promise: Promise<T>, timeoutMs: number): Promise<T> {
        return Promise.race([
            promise,
            new Promise<never>((_, reject) => {
                setTimeout(() => reject(new TimeoutError('solvability_check', timeoutMs)), timeoutMs);
            })
        ]);
    }
}

/**
 * Difficulty validator for checking if puzzle matches expected difficulty
 */
class DifficultyValidator {
    private config: PuzzleValidatorConfig;

    constructor(config: PuzzleValidatorConfig) {
        this.config = config;
    }

    async validateDifficulty(puzzle: IPuzzle, expectedDifficulty: DifficultyLevel): Promise<boolean> {
        if (!this.config.enableDifficultyValidation) {
            return true;
        }

        try {
            const estimatedDifficulty = await puzzle.estimateDifficulty();
            return this.isDifficultyMatch(estimatedDifficulty, expectedDifficulty);
        } catch (error) {
            throw new PuzzleSolvingError(
                'Failed to validate puzzle difficulty',
                puzzle.id,
                'difficulty_validation',
                error as Error
            );
        }
    }

    private isDifficultyMatch(estimated: DifficultyLevel, expected: DifficultyLevel): boolean {
        const levels = [
            DifficultyLevel.Tutorial,
            DifficultyLevel.Easy,
            DifficultyLevel.Medium,
            DifficultyLevel.Hard,
            DifficultyLevel.Expert,
            DifficultyLevel.Master
        ];

        const estimatedIndex = levels.indexOf(estimated);
        const expectedIndex = levels.indexOf(expected);

        // Allow one level difference
        return Math.abs(estimatedIndex - expectedIndex) <= 1;
    }
}

/**
 * Objective validator for checking puzzle objectives
 */
class ObjectiveValidator {
    private config: PuzzleValidatorConfig;

    constructor(config: PuzzleValidatorConfig) {
        this.config = config;
    }

    async validateObjectives(puzzle: IPuzzle): Promise<boolean> {
        if (!this.config.enableObjectiveValidation) {
            return true;
        }

        const objectives = puzzle.objectives;
        
        // Check if objectives are achievable
        for (const objective of objectives) {
            if (!this.isObjectiveAchievable(puzzle, objective)) {
                return false;
            }
        }

        // Check if objectives are balanced
        if (!this.areObjectivesBalanced(objectives)) {
            return false;
        }

        return true;
    }

    private isObjectiveAchievable(puzzle: IPuzzle, objective: any): boolean {
        // Check if the objective can be completed given the puzzle state
        const state = puzzle.getState();
        
        switch (objective.type) {
            case 'clear_blocks':
                return this.countClearableBlocks(state) >= objective.target;
            case 'score':
                return this.estimateMaxScore(state) >= objective.target;
            case 'time':
                return puzzle.timeLimit ? puzzle.timeLimit >= objective.target : true;
            default:
                return true; // Unknown objective types are assumed valid
        }
    }

    private areObjectivesBalanced(objectives: any[]): boolean {
        // Check if objectives are reasonably balanced
        if (objectives.length === 0) {
            return false;
        }

        if (objectives.length > 5) {
            return false; // Too many objectives
        }

        // Check for conflicting objectives
        const hasTimeObjective = objectives.some(o => o.type === 'time');
        const hasScoreObjective = objectives.some(o => o.type === 'score');
        
        if (hasTimeObjective && hasScoreObjective) {
            // Time and score objectives can conflict
            return this.checkTimeScoreBalance(objectives);
        }

        return true;
    }

    private countClearableBlocks(state: PuzzleState): number {
        return state.elements.filter(e => 
            e.type === 'tile' && e.properties.destructible
        ).length;
    }

    private estimateMaxScore(state: PuzzleState): number {
        // Estimate maximum possible score
        const elements = state.elements;
        let maxScore = 0;

        for (const element of elements) {
            if (element.properties.value) {
                maxScore += element.properties.value;
            }
        }

        return maxScore * 2; // Add some buffer for combos/bonuses
    }

    private checkTimeScoreBalance(objectives: any[]): boolean {
        const timeObjective = objectives.find(o => o.type === 'time');
        const scoreObjective = objectives.find(o => o.type === 'score');
        
        if (!timeObjective || !scoreObjective) {
            return true;
        }

        // Check if time limit allows for score achievement
        const timePerPoint = timeObjective.target / scoreObjective.target;
        return timePerPoint >= 0.1; // At least 0.1 seconds per point
    }
}

/**
 * Main puzzle validator implementation
 */
export class PuzzleValidator implements IPuzzleValidator {
    private solvabilityChecker: SolvabilityChecker;
    private difficultyValidator: DifficultyValidator;
    private objectiveValidator: ObjectiveValidator;
    private config: PuzzleValidatorConfig;

    constructor(config: PuzzleValidatorConfig) {
        this.config = config;
        this.solvabilityChecker = new SolvabilityChecker(config);
        this.difficultyValidator = new DifficultyValidator(config);
        this.objectiveValidator = new ObjectiveValidator(config);
    }

    public async validatePuzzle(puzzle: IPuzzle): Promise<boolean> {
        try {
            const report = await this.getValidationReport(puzzle);
            return report.isValid;
        } catch (error) {
            this.log(LogLevel.Error, `Puzzle validation failed: ${(error as Error).message}`);
            return false;
        }
    }

    public async validateSolvability(puzzle: IPuzzle): Promise<boolean> {
        try {
            return await this.solvabilityChecker.checkSolvability(puzzle);
        } catch (error) {
            this.log(LogLevel.Error, `Solvability check failed: ${(error as Error).message}`);
            return false;
        }
    }

    public async validateDifficulty(puzzle: IPuzzle, expectedDifficulty: DifficultyLevel): Promise<boolean> {
        try {
            return await this.difficultyValidator.validateDifficulty(puzzle, expectedDifficulty);
        } catch (error) {
            this.log(LogLevel.Error, `Difficulty validation failed: ${(error as Error).message}`);
            return false;
        }
    }

    public async validateObjectives(puzzle: IPuzzle): Promise<boolean> {
        try {
            return await this.objectiveValidator.validateObjectives(puzzle);
        } catch (error) {
            this.log(LogLevel.Error, `Objective validation failed: ${(error as Error).message}`);
            return false;
        }
    }

    public async getValidationReport(puzzle: IPuzzle): Promise<ValidationReport> {
        const startTime = Date.now();
        const issues: ValidationIssue[] = [];
        const recommendations: string[] = [];

        try {
            // Solvability check
            let solvabilityTime = 0;
            let isSolvable = true;
            
            if (this.config.enableSolvabilityCheck) {
                const solvabilityStart = Date.now();
                isSolvable = await this.solvabilityChecker.checkSolvability(puzzle);
                solvabilityTime = Date.now() - solvabilityStart;
                
                if (!isSolvable) {
                    issues.push({
                        type: ValidationIssueType.Solvability,
                        severity: ValidationSeverity.Critical,
                        message: 'Puzzle is not solvable',
                        suggestedFix: 'Regenerate puzzle with different parameters'
                    });
                }
            }

            // Difficulty validation
            if (this.config.enableDifficultyValidation) {
                const difficultyMatch = await this.difficultyValidator.validateDifficulty(puzzle, puzzle.difficulty);
                if (!difficultyMatch) {
                    issues.push({
                        type: ValidationIssueType.Difficulty,
                        severity: ValidationSeverity.Medium,
                        message: 'Puzzle difficulty does not match expected level',
                        suggestedFix: 'Adjust puzzle parameters or regenerate'
                    });
                }
            }

            // Objective validation
            if (this.config.enableObjectiveValidation) {
                const objectivesValid = await this.objectiveValidator.validateObjectives(puzzle);
                if (!objectivesValid) {
                    issues.push({
                        type: ValidationIssueType.Objectives,
                        severity: ValidationSeverity.High,
                        message: 'Puzzle objectives are not achievable or balanced',
                        suggestedFix: 'Review and adjust puzzle objectives'
                    });
                }
            }

            // Balance validation
            if (this.config.enableBalanceValidation) {
                const balanceIssues = await this.checkBalance(puzzle);
                issues.push(...balanceIssues);
            }

            // Generate recommendations
            if (issues.length > 0) {
                recommendations.push(...this.generateRecommendations(issues));
            }

            // Calculate validation score
            const score = this.calculateValidationScore(issues);

            const validationTime = Date.now() - startTime;

            return {
                puzzleId: puzzle.id,
                isValid: issues.filter(i => i.severity === ValidationSeverity.Critical).length === 0,
                score,
                issues,
                recommendations,
                performance: {
                    validationTime,
                    solvabilityCheckTime: solvabilityTime
                },
                metadata: {
                    validatedAt: new Date(),
                    validatorVersion: '1.0.0'
                }
            };

        } catch (error) {
            // Convert ValidationIssue to ValidationFailure for error
            const failures = issues.map(issue => ({
                ...issue,
                field: issue.type,
                value: puzzle.id,
                reason: issue.message
            }));
            
            throw new PuzzleValidationError(
                'Failed to generate validation report',
                puzzle.id,
                failures,
                error as Error
            );
        }
    }

    private async checkBalance(puzzle: IPuzzle): Promise<ValidationIssue[]> {
        const issues: ValidationIssue[] = [];
        const state = puzzle.getState();

        // Check element distribution
        const elementCounts = new Map<string, number>();
        for (const element of state.elements) {
            const type = element.type;
            elementCounts.set(type, (elementCounts.get(type) || 0) + 1);
        }

        // Check for imbalanced element distribution
        const totalElements = state.elements.length;
        for (const [type, count] of elementCounts) {
            const ratio = count / totalElements;
            if (ratio > 0.8) {
                issues.push({
                    type: ValidationIssueType.Balance,
                    severity: ValidationSeverity.Medium,
                    message: `Too many elements of type ${type} (${Math.round(ratio * 100)}%)`,
                    suggestedFix: 'Increase element variety'
                });
            }
        }

        // Check grid utilization
        const gridSize = puzzle.gridSize.width * puzzle.gridSize.height;
        const utilization = totalElements / gridSize;
        
        if (utilization < 0.3) {
            issues.push({
                type: ValidationIssueType.Balance,
                severity: ValidationSeverity.Low,
                message: 'Grid is underutilized',
                suggestedFix: 'Add more elements or reduce grid size'
            });
        } else if (utilization > 0.9) {
            issues.push({
                type: ValidationIssueType.Balance,
                severity: ValidationSeverity.Medium,
                message: 'Grid is overcrowded',
                suggestedFix: 'Remove some elements or increase grid size'
            });
        }

        return issues;
    }

    private generateRecommendations(issues: ValidationIssue[]): string[] {
        const recommendations: string[] = [];
        
        const criticalIssues = issues.filter(i => i.severity === ValidationSeverity.Critical);
        const highIssues = issues.filter(i => i.severity === ValidationSeverity.High);
        
        if (criticalIssues.length > 0) {
            recommendations.push('Address critical issues before using this puzzle');
        }
        
        if (highIssues.length > 0) {
            recommendations.push('Consider fixing high-priority issues for better player experience');
        }
        
        if (issues.some(i => i.type === ValidationIssueType.Solvability)) {
            recommendations.push('Regenerate puzzle with adjusted parameters');
        }
        
        if (issues.some(i => i.type === ValidationIssueType.Balance)) {
            recommendations.push('Review element distribution and grid utilization');
        }
        
        return recommendations;
    }

    private calculateValidationScore(issues: ValidationIssue[]): number {
        let score = 100;
        
        for (const issue of issues) {
            switch (issue.severity) {
                case ValidationSeverity.Critical:
                    score -= 30;
                    break;
                case ValidationSeverity.High:
                    score -= 15;
                    break;
                case ValidationSeverity.Medium:
                    score -= 8;
                    break;
                case ValidationSeverity.Low:
                    score -= 3;
                    break;
            }
        }
        
        return Math.max(0, score);
    }

    private log(level: LogLevel, message: string): void {
        // Simple logging - in a real implementation, this would use a proper logger
        const timestamp = new Date().toISOString();
        console.log(`[${timestamp}] [PuzzleValidator] [${level.toUpperCase()}] ${message}`);
    }
}