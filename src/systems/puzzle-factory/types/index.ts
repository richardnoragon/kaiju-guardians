/**
 * Core types and enums for the Puzzle Factory System
 */

// Core Enums
export enum PuzzleType {
    GravityCollapse = 'gravity_collapse',
    TemporalDistortion = 'temporal_distortion',
    LightSingularity = 'light_singularity',
    VoidUnleashed = 'void_unleashed',
    CelestialHarmony = 'celestial_harmony'
}

export enum DifficultyLevel {
    Tutorial = 'tutorial',
    Easy = 'easy',
    Medium = 'medium',
    Hard = 'hard',
    Expert = 'expert',
    Master = 'master'
}

export enum ElementType {
    Tile = 'tile',
    Obstacle = 'obstacle',
    PowerUp = 'power_up',
    Hazard = 'hazard',
    Target = 'target',
    Trigger = 'trigger'
}

export enum ElementRarity {
    Common = 'common',
    Uncommon = 'uncommon',
    Rare = 'rare',
    Epic = 'epic',
    Legendary = 'legendary'
}

export enum ValidationIssueType {
    Solvability = 'solvability',
    Difficulty = 'difficulty',
    Objectives = 'objectives',
    Balance = 'balance',
    Performance = 'performance'
}

export enum ValidationSeverity {
    Low = 'low',
    Medium = 'medium',
    High = 'high',
    Critical = 'critical'
}

export enum PuzzleEventType {
    PuzzleCreated = 'puzzle_created',
    PuzzleValidated = 'puzzle_validated',
    PuzzleCompleted = 'puzzle_completed',
    PuzzleFailed = 'puzzle_failed',
    DifficultyAdjusted = 'difficulty_adjusted',
    PerformanceRecorded = 'performance_recorded'
}

export enum LogLevel {
    Debug = 'debug',
    Info = 'info',
    Warn = 'warn',
    Error = 'error'
}

// Core Interfaces
export interface Position {
    x: number;
    y: number;
    z?: number;
}

export interface GridSize {
    width: number;
    height: number;
}

export interface PuzzleObjective {
    type: string;
    target: number;
    description?: string;
    priority?: number;
}

export interface ElementProperties {
    color?: string;
    power?: number;
    duration?: number;
    effect?: string;
    value?: number;
    destructible?: boolean;
    moveable?: boolean;
}

export interface PuzzleMove {
    type: string;
    from?: Position;
    to?: Position;
    data?: any;
}

export interface MoveResult {
    valid: boolean;
    scoreChange: number;
    elementsAffected: string[];
    newState?: any;
    completed?: boolean;
}

export interface PuzzleProgress {
    objectivesCompleted: number;
    totalObjectives: number;
    score: number;
    movesUsed: number;
    timeElapsed: number;
    hintsUsed: number;
}

export interface PuzzleHint {
    type: string;
    message: string;
    position?: Position;
    priority: number;
}

export interface PuzzleDebugInfo {
    id: string;
    type: PuzzleType;
    difficulty: DifficultyLevel;
    state: string;
    elementCount: number;
    validMoves: number;
    solvable: boolean;
    estimatedDifficulty: DifficultyLevel;
}

// Configuration Interfaces
export interface PuzzleConfig {
    type: PuzzleType;
    difficulty: DifficultyLevel;
    gridSize: GridSize;
    objectives?: PuzzleObjective[];
    timeLimit?: number;
    theme?: string;
    seed?: number;
    customParameters?: Record<string, any>;
}

export interface ElementConfig {
    id?: string;
    position?: Position;
    properties?: ElementProperties;
    theme?: string;
    rarity?: ElementRarity;
    customData?: Record<string, any>;
}

export interface PuzzleFactoryConfig {
    maxGenerationAttempts: number;
    generationTimeout: number;
    cacheSize: number;
    enablePreGeneration: boolean;
    validationEnabled: boolean;
    performanceTargets: {
        maxGenerationTime: number;
        maxValidationTime: number;
    };
    defaultDifficulty: DifficultyLevel;
    logging: {
        enabled: boolean;
        level: LogLevel;
        includePerformanceMetrics: boolean;
    };
}

export interface ElementFactoryConfig {
    balanceValidation: boolean;
    rarityDistribution: Record<ElementRarity, number>;
    defaultTheme: string;
    elementLimits: Record<ElementType, number>;
    customElementsEnabled: boolean;
}

export interface DifficultyScalerConfig {
    adaptationRate: number;
    performanceWindow: number;
    minimumSamples: number;
    difficultyBounds: {
        min: DifficultyLevel;
        max: DifficultyLevel;
    };
    playerSegmentation: {
        enabled: boolean;
        segments: PlayerSegment[];
    };
}

export interface PuzzleValidatorConfig {
    enableSolvabilityCheck: boolean;
    enableDifficultyValidation: boolean;
    enableObjectiveValidation: boolean;
    enableBalanceValidation: boolean;
    validationTimeout: number;
    maxSolverAttempts: number;
}

// Player and Performance Types
export interface PlayerPerformance {
    puzzleId: string;
    puzzleType: PuzzleType;
    difficulty: DifficultyLevel;
    completionTime: number;
    movesUsed: number;
    hintsUsed: number;
    completed: boolean;
    score: number;
    timestamp: Date;
}

export interface PlayerStats {
    playerId: string;
    totalPuzzlesSolved: number;
    averageCompletionTime: number;
    averageMovesPerPuzzle: number;
    successRate: number;
    preferredDifficulty: DifficultyLevel;
    skillLevel: number;
    performanceHistory: PlayerPerformance[];
    lastPlayed: Date;
}

export interface PlayerSegment {
    name: string;
    criteria: {
        minSkillLevel: number;
        maxSkillLevel: number;
        minSuccessRate: number;
        preferredTypes: PuzzleType[];
    };
    adjustments: {
        difficultyMultiplier: number;
        adaptationRate: number;
    };
}

export interface DifficultyParameters {
    complexity: number;
    timeMultiplier: number;
    objectiveMultiplier: number;
    elementDensity: number;
    specialElementRatio: number;
}

// Validation Types
export interface ValidationIssue {
    type: ValidationIssueType;
    severity: ValidationSeverity;
    message: string;
    location?: Position;
    suggestedFix?: string;
}

export interface ValidationReport {
    puzzleId: string;
    isValid: boolean;
    score: number;
    issues: ValidationIssue[];
    recommendations: string[];
    performance: {
        validationTime: number;
        solvabilityCheckTime: number;
    };
    metadata: {
        validatedAt: Date;
        validatorVersion: string;
    };
}

// Statistics and Monitoring Types
export interface FactoryStats {
    totalPuzzlesCreated: number;
    averageGenerationTime: number;
    successRate: number;
    cacheHitRate: number;
    typeDistribution: Record<PuzzleType, number>;
    difficultyDistribution: Record<DifficultyLevel, number>;
    performance: {
        fastestGeneration: number;
        slowestGeneration: number;
        averageValidationTime: number;
    };
    errors: {
        generationErrors: number;
        validationErrors: number;
        configurationErrors: number;
    };
}

export interface ElementStats {
    totalElementsCreated: number;
    typeDistribution: Record<ElementType, number>;
    rarityDistribution: Record<ElementRarity, number>;
    averageCreationTime: number;
    balanceValidationFailures: number;
}

// Event Types
export interface PuzzleEvent {
    type: PuzzleEventType;
    timestamp: Date;
    data: any;
    source: string;
}

export type EventCallback = (event: PuzzleEvent) => void | Promise<void>;

// State Management Types
export interface PuzzleState {
    id: string;
    elements: ElementState[];
    score: number;
    movesUsed: number;
    timeElapsed: number;
    objectiveProgress: Record<string, number>;
    completed: boolean;
    lastMove?: PuzzleMove;
}

export interface ElementState {
    id: string;
    type: ElementType;
    position: Position;
    properties: ElementProperties;
    active: boolean;
    animationState?: AnimationState;
}

export interface AnimationState {
    type: string;
    progress: number;
    duration: number;
    startTime: number;
}

// Interaction Types
export interface InteractionContext {
    playerId: string;
    puzzleState: PuzzleState;
    currentMove: PuzzleMove;
    gameTime: number;
}

export interface ElementAction {
    type: string;
    parameters: Record<string, any>;
    source: string;
}

export interface ElementResult {
    success: boolean;
    effects: ElementEffect[];
    scoreChange: number;
    stateChanges: Partial<ElementState>;
}

export interface ElementEffect {
    type: string;
    target: string;
    magnitude: number;
    duration: number;
}

// Rendering Types
export interface ElementRenderData {
    id: string;
    type: ElementType;
    position: Position;
    sprite: string;
    color: string;
    scale: number;
    rotation: number;
    opacity: number;
    effects: RenderEffect[];
}

export interface RenderEffect {
    type: string;
    intensity: number;
    color?: string;
    duration?: number;
}

// Utility Types
export type PuzzleConstructor = new (config: PuzzleConfig) => IPuzzle;
export type ElementConstructor = new (config: ElementConfig) => IElement;

// Re-export interfaces from core interfaces file
export interface IPuzzle {
    readonly id: string;
    readonly type: PuzzleType;
    readonly difficulty: DifficultyLevel;
    readonly gridSize: GridSize;
    readonly objectives: PuzzleObjective[];
    readonly timeLimit?: number;
    readonly createdAt: Date;
    readonly lastAccessTime: number;

    // State management
    getState(): PuzzleState;
    setState(state: PuzzleState): void;
    serialize(): string;
    deserialize(data: string): void;

    // Gameplay
    makeMove(move: PuzzleMove): Promise<MoveResult>;
    undoMove(): Promise<boolean>;
    getValidMoves(): PuzzleMove[];
    isCompleted(): boolean;
    getProgress(): PuzzleProgress;

    // Analysis
    isSolvable(): Promise<boolean>;
    estimateDifficulty(): Promise<DifficultyLevel>;
    getSolutionHint(): Promise<PuzzleHint>;
    getDebugInfo(): PuzzleDebugInfo;

    // Lifecycle
    dispose?(): void;
}

export interface IElement {
    readonly id: string;
    readonly type: ElementType;
    readonly position: Position;
    readonly properties: ElementProperties;

    // State management
    getState(): ElementState;
    setState(state: ElementState): void;

    // Behavior
    canInteract(context: InteractionContext): boolean;
    interact(action: ElementAction): Promise<ElementResult>;
    update(deltaTime: number): void;

    // Rendering
    getRenderData(): ElementRenderData;
    getAnimationState(): AnimationState;

    // Lifecycle
    dispose?(): void;
}

export interface IPuzzleFactory {
    createPuzzle(config: PuzzleConfig): Promise<IPuzzle>;
    createBatch(configs: PuzzleConfig[]): Promise<IPuzzle[]>;
    registerPuzzleType(type: string, puzzleClass: PuzzleConstructor): void;
    getAvailableTypes(): string[];
    getFactoryStats(): FactoryStats;
}

export interface IElementFactory {
    createElement(type: ElementType, config: ElementConfig): IElement;
    createElementSet(types: ElementType[], config: ElementConfig): IElement[];
    registerElementType(type: string, elementClass: ElementConstructor): void;
    validateElementBalance(element: IElement, context: PuzzleContext): boolean;
    getElementStats(): ElementStats;
}

export interface IDifficultyScaler {
    calculateAdaptiveDifficulty(playerId: string, puzzleType: PuzzleType): Promise<DifficultyLevel>;
    recordPerformance(playerId: string, performance: PlayerPerformance): Promise<void>;
    getPlayerStats(playerId: string): Promise<PlayerStats>;
    adjustDifficultyParameters(difficulty: DifficultyLevel, playerStats: PlayerStats): DifficultyParameters;
    resetPlayerProgress(playerId: string): Promise<void>;
}

export interface IPuzzleValidator {
    validatePuzzle(puzzle: IPuzzle): Promise<boolean>;
    validateSolvability(puzzle: IPuzzle): Promise<boolean>;
    validateDifficulty(puzzle: IPuzzle, expectedDifficulty: DifficultyLevel): Promise<boolean>;
    validateObjectives(puzzle: IPuzzle): Promise<boolean>;
    getValidationReport(puzzle: IPuzzle): Promise<ValidationReport>;
}

export interface IEventEmitter {
    on(eventType: PuzzleEventType, callback: EventCallback): void;
    off(eventType: PuzzleEventType, callback: EventCallback): void;
    emit(event: PuzzleEvent): Promise<void>;
}

// Context Types
export interface PuzzleContext {
    difficulty: DifficultyLevel;
    puzzleType: PuzzleType;
    gridSize: GridSize;
    elementCount: number;
    specialElementRatio: number;
}