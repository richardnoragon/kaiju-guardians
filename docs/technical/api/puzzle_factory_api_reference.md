# Puzzle Factory System API Reference

## Overview

This document provides a complete API reference for the Puzzle Factory System in Kaiju Guardians. All interfaces, classes, methods, and types are documented with their signatures, parameters, return values, and usage examples.

## Table of Contents

1. [Core Interfaces](#core-interfaces)
2. [Factory Classes](#factory-classes)
3. [Puzzle Types](#puzzle-types)
4. [Element Types](#element-types)
5. [Configuration Types](#configuration-types)
6. [Error Types](#error-types)
7. [Utility Types](#utility-types)
8. [Events and Callbacks](#events-and-callbacks)

## Core Interfaces

### IPuzzleFactory

Main factory interface for creating puzzles.

```typescript
interface IPuzzleFactory {
    createPuzzle(config: PuzzleConfig): Promise<IPuzzle>;
    createBatch(configs: PuzzleConfig[]): Promise<IPuzzle[]>;
    registerPuzzleType(type: string, puzzleClass: new (config: PuzzleConfig) => IPuzzle): void;
    getAvailableTypes(): string[];
    getFactoryStats(): FactoryStats;
}
```

#### Methods

##### `createPuzzle(config: PuzzleConfig): Promise<IPuzzle>`

Creates a single puzzle based on the provided configuration.

**Parameters:**
- `config: PuzzleConfig` - Configuration object specifying puzzle parameters

**Returns:**
- `Promise<IPuzzle>` - Promise resolving to the created puzzle

**Throws:**
- `PuzzleGenerationError` - When puzzle generation fails
- `PuzzleValidationError` - When generated puzzle fails validation
- `InvalidConfigurationError` - When configuration is invalid

**Example:**
```typescript
const puzzle = await puzzleFactory.createPuzzle({
    type: PuzzleType.GravityCollapse,
    difficulty: DifficultyLevel.Medium,
    gridSize: { width: 10, height: 10 },
    objectives: [{ type: 'clear_blocks', target: 50 }]
});
```

##### `createBatch(configs: PuzzleConfig[]): Promise<IPuzzle[]>`

Creates multiple puzzles in a single operation for improved performance.

**Parameters:**
- `configs: PuzzleConfig[]` - Array of configuration objects

**Returns:**
- `Promise<IPuzzle[]>` - Promise resolving to array of created puzzles

**Throws:**
- `BatchGenerationError` - When batch generation fails
- `InvalidConfigurationError` - When any configuration is invalid

**Example:**
```typescript
const puzzles = await puzzleFactory.createBatch([
    { type: PuzzleType.GravityCollapse, difficulty: DifficultyLevel.Easy },
    { type: PuzzleType.TemporalDistortion, difficulty: DifficultyLevel.Medium }
]);
```

##### `registerPuzzleType(type: string, puzzleClass: new (config: PuzzleConfig) => IPuzzle): void`

Registers a custom puzzle type with the factory.

**Parameters:**
- `type: string` - Unique identifier for the puzzle type
- `puzzleClass: new (config: PuzzleConfig) => IPuzzle` - Constructor for the puzzle class

**Throws:**
- `DuplicateTypeError` - When type is already registered

**Example:**
```typescript
puzzleFactory.registerPuzzleType('CustomPuzzle', CustomPuzzleClass);
```

##### `getAvailableTypes(): string[]`

Returns list of all registered puzzle types.

**Returns:**
- `string[]` - Array of available puzzle type identifiers

##### `getFactoryStats(): FactoryStats`

Returns performance and usage statistics for the factory.

**Returns:**
- `FactoryStats` - Object containing factory statistics

### IElementFactory

Factory interface for creating puzzle elements.

```typescript
interface IElementFactory {
    createElement(type: ElementType, config: ElementConfig): IElement;
    createElementSet(types: ElementType[], config: ElementConfig): IElement[];
    registerElementType(type: string, elementClass: new (config: ElementConfig) => IElement): void;
    validateElementBalance(element: IElement, context: PuzzleContext): boolean;
    getElementStats(): ElementStats;
}
```

#### Methods

##### `createElement(type: ElementType, config: ElementConfig): IElement`

Creates a single puzzle element.

**Parameters:**
- `type: ElementType` - Type of element to create
- `config: ElementConfig` - Configuration for the element

**Returns:**
- `IElement` - Created element instance

**Throws:**
- `ElementCreationError` - When element creation fails
- `UnknownElementTypeError` - When element type is not registered

**Example:**
```typescript
const powerUp = elementFactory.createElement(ElementType.PowerUp, {
    id: 'speed-boost',
    power: 5,
    duration: 10000,
    rarity: ElementRarity.Rare
});
```

##### `createElementSet(types: ElementType[], config: ElementConfig): IElement[]`

Creates multiple elements with shared configuration.

**Parameters:**
- `types: ElementType[]` - Array of element types to create
- `config: ElementConfig` - Shared configuration for all elements

**Returns:**
- `IElement[]` - Array of created elements

**Example:**
```typescript
const elements = elementFactory.createElementSet(
    [ElementType.Obstacle, ElementType.Target, ElementType.PowerUp],
    { theme: 'volcanic', difficulty: DifficultyLevel.Hard }
);
```

### IDifficultyScaler

Interface for managing adaptive difficulty scaling.

```typescript
interface IDifficultyScaler {
    calculateAdaptiveDifficulty(playerId: string, puzzleType: PuzzleType): Promise<DifficultyLevel>;
    recordPerformance(playerId: string, performance: PlayerPerformance): Promise<void>;
    getPlayerStats(playerId: string): Promise<PlayerStats>;
    adjustDifficultyParameters(difficulty: DifficultyLevel, playerStats: PlayerStats): DifficultyParameters;
    resetPlayerProgress(playerId: string): Promise<void>;
}
```

#### Methods

##### `calculateAdaptiveDifficulty(playerId: string, puzzleType: PuzzleType): Promise<DifficultyLevel>`

Calculates appropriate difficulty level based on player performance history.

**Parameters:**
- `playerId: string` - Unique identifier for the player
- `puzzleType: PuzzleType` - Type of puzzle for difficulty calculation

**Returns:**
- `Promise<DifficultyLevel>` - Promise resolving to calculated difficulty level

**Example:**
```typescript
const difficulty = await difficultyScaler.calculateAdaptiveDifficulty(
    'player-123',
    PuzzleType.GravityCollapse
);
```

##### `recordPerformance(playerId: string, performance: PlayerPerformance): Promise<void>`

Records player performance data for future difficulty calculations.

**Parameters:**
- `playerId: string` - Unique identifier for the player
- `performance: PlayerPerformance` - Performance data from completed puzzle

**Returns:**
- `Promise<void>` - Promise that resolves when performance is recorded

**Example:**
```typescript
await difficultyScaler.recordPerformance('player-123', {
    puzzleId: 'puzzle-456',
    puzzleType: PuzzleType.GravityCollapse,
    completionTime: 45000,
    movesUsed: 25,
    hintsUsed: 1,
    completed: true,
    score: 8500
});
```

### IPuzzleValidator

Interface for validating puzzle quality and solvability.

```typescript
interface IPuzzleValidator {
    validatePuzzle(puzzle: IPuzzle): Promise<boolean>;
    validateSolvability(puzzle: IPuzzle): Promise<boolean>;
    validateDifficulty(puzzle: IPuzzle, expectedDifficulty: DifficultyLevel): Promise<boolean>;
    validateObjectives(puzzle: IPuzzle): Promise<boolean>;
    getValidationReport(puzzle: IPuzzle): Promise<ValidationReport>;
}
```

#### Methods

##### `validatePuzzle(puzzle: IPuzzle): Promise<boolean>`

Performs comprehensive validation of a puzzle.

**Parameters:**
- `puzzle: IPuzzle` - Puzzle to validate

**Returns:**
- `Promise<boolean>` - Promise resolving to true if puzzle is valid

**Example:**
```typescript
const isValid = await puzzleValidator.validatePuzzle(puzzle);
if (!isValid) {
    console.log('Puzzle failed validation');
}
```

##### `getValidationReport(puzzle: IPuzzle): Promise<ValidationReport>`

Returns detailed validation report with specific issues and recommendations.

**Parameters:**
- `puzzle: IPuzzle` - Puzzle to analyze

**Returns:**
- `Promise<ValidationReport>` - Promise resolving to detailed validation report

**Example:**
```typescript
const report = await puzzleValidator.getValidationReport(puzzle);
console.log(`Validation score: ${report.score}/100`);
console.log(`Issues found: ${report.issues.length}`);
```

### IPuzzle

Base interface for all puzzle types.

```typescript
interface IPuzzle {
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
```

#### Properties

##### `id: string` (readonly)
Unique identifier for the puzzle instance.

##### `type: PuzzleType` (readonly)
Type of puzzle (GravityCollapse, TemporalDistortion, etc.).

##### `difficulty: DifficultyLevel` (readonly)
Intended difficulty level of the puzzle.

##### `gridSize: GridSize` (readonly)
Dimensions of the puzzle grid.

##### `objectives: PuzzleObjective[]` (readonly)
Array of objectives that must be completed to solve the puzzle.

##### `timeLimit?: number` (readonly)
Optional time limit in milliseconds.

##### `createdAt: Date` (readonly)
Timestamp when the puzzle was created.

##### `lastAccessTime: number` (readonly)
Timestamp of last access for cleanup purposes.

#### Methods

##### `makeMove(move: PuzzleMove): Promise<MoveResult>`

Executes a move in the puzzle and returns the result.

**Parameters:**
- `move: PuzzleMove` - Move to execute

**Returns:**
- `Promise<MoveResult>` - Promise resolving to move result

**Example:**
```typescript
const result = await puzzle.makeMove({
    type: 'swap',
    from: { x: 2, y: 3 },
    to: { x: 2, y: 4 }
});

if (result.valid) {
    console.log(`Score: ${result.scoreChange}`);
}
```

##### `getValidMoves(): PuzzleMove[]`

Returns array of all valid moves in the current state.

**Returns:**
- `PuzzleMove[]` - Array of valid moves

##### `isCompleted(): boolean`

Checks if all puzzle objectives have been completed.

**Returns:**
- `boolean` - True if puzzle is completed

##### `isSolvable(): Promise<boolean>`

Analyzes if the puzzle can be solved from its current state.

**Returns:**
- `Promise<boolean>` - Promise resolving to true if solvable

### IElement

Base interface for all puzzle elements.

```typescript
interface IElement {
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
```

## Factory Classes

### PuzzleFactory

Main implementation of the puzzle factory.

```typescript
class PuzzleFactory implements IPuzzleFactory {
    constructor(
        private elementFactory: IElementFactory,
        private difficultyScaler: IDifficultyScaler,
        private validator: IPuzzleValidator,
        private config: PuzzleFactoryConfig
    );

    async createPuzzle(config: PuzzleConfig): Promise<IPuzzle>;
    async createBatch(configs: PuzzleConfig[]): Promise<IPuzzle[]>;
    registerPuzzleType(type: string, puzzleClass: new (config: PuzzleConfig) => IPuzzle): void;
    getAvailableTypes(): string[];
    getFactoryStats(): FactoryStats;
}
```

### ElementFactory

Implementation of the element factory.

```typescript
class ElementFactory implements IElementFactory {
    constructor(private config: ElementFactoryConfig);

    createElement(type: ElementType, config: ElementConfig): IElement;
    createElementSet(types: ElementType[], config: ElementConfig): IElement[];
    registerElementType(type: string, elementClass: new (config: ElementConfig) => IElement): void;
    validateElementBalance(element: IElement, context: PuzzleContext): boolean;
    getElementStats(): ElementStats;
}
```

### DifficultyScaler

Implementation of adaptive difficulty scaling.

```typescript
class DifficultyScaler implements IDifficultyScaler {
    constructor(
        private playerDataService: IPlayerDataService,
        private config: DifficultyScalerConfig
    );

    async calculateAdaptiveDifficulty(playerId: string, puzzleType: PuzzleType): Promise<DifficultyLevel>;
    async recordPerformance(playerId: string, performance: PlayerPerformance): Promise<void>;
    async getPlayerStats(playerId: string): Promise<PlayerStats>;
    adjustDifficultyParameters(difficulty: DifficultyLevel, playerStats: PlayerStats): DifficultyParameters;
    async resetPlayerProgress(playerId: string): Promise<void>;
}
```

### PuzzleValidator

Implementation of puzzle validation.

```typescript
class PuzzleValidator implements IPuzzleValidator {
    constructor(private config: PuzzleValidatorConfig);

    async validatePuzzle(puzzle: IPuzzle): Promise<boolean>;
    async validateSolvability(puzzle: IPuzzle): Promise<boolean>;
    async validateDifficulty(puzzle: IPuzzle, expectedDifficulty: DifficultyLevel): Promise<boolean>;
    async validateObjectives(puzzle: IPuzzle): Promise<boolean>;
    async getValidationReport(puzzle: IPuzzle): Promise<ValidationReport>;
}
```

## Puzzle Types

### PuzzleType Enum

```typescript
enum PuzzleType {
    GravityCollapse = 'gravity_collapse',
    TemporalDistortion = 'temporal_distortion',
    LightSingularity = 'light_singularity',
    VoidUnleashed = 'void_unleashed',
    CelestialHarmony = 'celestial_harmony'
}
```

### DifficultyLevel Enum

```typescript
enum DifficultyLevel {
    Tutorial = 'tutorial',
    Easy = 'easy',
    Medium = 'medium',
    Hard = 'hard',
    Expert = 'expert',
    Master = 'master'
}
```

### PuzzleConfig Interface

```typescript
interface PuzzleConfig {
    type: PuzzleType;
    difficulty: DifficultyLevel;
    gridSize: GridSize;
    objectives?: PuzzleObjective[];
    timeLimit?: number;
    theme?: string;
    seed?: number;
    customParameters?: Record<string, any>;
}
```

### GridSize Interface

```typescript
interface GridSize {
    width: number;
    height: number;
}
```

### PuzzleObjective Interface

```typescript
interface PuzzleObjective {
    type: string;
    target: number;
    description?: string;
    priority?: number;
}
```

## Element Types

### ElementType Enum

```typescript
enum ElementType {
    Tile = 'tile',
    Obstacle = 'obstacle',
    PowerUp = 'power_up',
    Hazard = 'hazard',
    Target = 'target',
    Trigger = 'trigger'
}
```

### ElementRarity Enum

```typescript
enum ElementRarity {
    Common = 'common',
    Uncommon = 'uncommon',
    Rare = 'rare',
    Epic = 'epic',
    Legendary = 'legendary'
}
```

### ElementConfig Interface

```typescript
interface ElementConfig {
    id?: string;
    position?: Position;
    properties?: ElementProperties;
    theme?: string;
    rarity?: ElementRarity;
    customData?: Record<string, any>;
}
```

### Position Interface

```typescript
interface Position {
    x: number;
    y: number;
    z?: number;
}
```

### ElementProperties Interface

```typescript
interface ElementProperties {
    color?: string;
    power?: number;
    duration?: number;
    effect?: string;
    value?: number;
    destructible?: boolean;
    moveable?: boolean;
}
```

## Configuration Types

### PuzzleFactoryConfig Interface

```typescript
interface PuzzleFactoryConfig {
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
```

### ElementFactoryConfig Interface

```typescript
interface ElementFactoryConfig {
    balanceValidation: boolean;
    rarityDistribution: Record<ElementRarity, number>;
    defaultTheme: string;
    elementLimits: Record<ElementType, number>;
    customElementsEnabled: boolean;
}
```

### DifficultyScalerConfig Interface

```typescript
interface DifficultyScalerConfig {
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
```

## Error Types

### PuzzleGenerationError

```typescript
class PuzzleGenerationError extends Error {
    constructor(
        message: string,
        public readonly config: PuzzleConfig,
        public readonly attempt: number,
        public readonly cause?: Error
    );
}
```

### PuzzleValidationError

```typescript
class PuzzleValidationError extends Error {
    constructor(
        message: string,
        public readonly puzzleId: string,
        public readonly validationFailures: ValidationFailure[],
        public readonly cause?: Error
    );
}
```

### ElementCreationError

```typescript
class ElementCreationError extends Error {
    constructor(
        message: string,
        public readonly elementType: ElementType,
        public readonly config: ElementConfig,
        public readonly cause?: Error
    );
}
```

### InvalidConfigurationError

```typescript
class InvalidConfigurationError extends Error {
    constructor(
        message: string,
        public readonly configField: string,
        public readonly providedValue: any,
        public readonly expectedType: string
    );
}
```

## Utility Types

### PlayerPerformance Interface

```typescript
interface PlayerPerformance {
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
```

### PlayerStats Interface

```typescript
interface PlayerStats {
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
```

### ValidationReport Interface

```typescript
interface ValidationReport {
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
```

### ValidationIssue Interface

```typescript
interface ValidationIssue {
    type: ValidationIssueType;
    severity: ValidationSeverity;
    message: string;
    location?: Position;
    suggestedFix?: string;
}
```

### FactoryStats Interface

```typescript
interface FactoryStats {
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
```

## Events and Callbacks

### PuzzleEventType Enum

```typescript
enum PuzzleEventType {
    PuzzleCreated = 'puzzle_created',
    PuzzleValidated = 'puzzle_validated',
    PuzzleCompleted = 'puzzle_completed',
    PuzzleFailed = 'puzzle_failed',
    DifficultyAdjusted = 'difficulty_adjusted',
    PerformanceRecorded = 'performance_recorded'
}
```

### PuzzleEvent Interface

```typescript
interface PuzzleEvent {
    type: PuzzleEventType;
    timestamp: Date;
    data: any;
    source: string;
}
```

### EventCallback Type

```typescript
type EventCallback = (event: PuzzleEvent) => void | Promise<void>;
```

### Event Registration

```typescript
interface IEventEmitter {
    on(eventType: PuzzleEventType, callback: EventCallback): void;
    off(eventType: PuzzleEventType, callback: EventCallback): void;
    emit(event: PuzzleEvent): Promise<void>;
}
```

## Usage Examples

### Basic Factory Setup

```typescript
// Create and configure the factory
const container = new GameSystemContainer();
container.registerPuzzleFactorySystem();

const factory = container.resolve<IPuzzleFactory>('PuzzleFactory');
const validator = container.resolve<IPuzzleValidator>('PuzzleValidator');
const scaler = container.resolve<IDifficultyScaler>('DifficultyScaler');

// Create a puzzle
const puzzle = await factory.createPuzzle({
    type: PuzzleType.GravityCollapse,
    difficulty: DifficultyLevel.Medium,
    gridSize: { width: 10, height: 10 }
});

// Validate the puzzle
const isValid = await validator.validatePuzzle(puzzle);
console.log(`Puzzle is ${isValid ? 'valid' : 'invalid'}`);
```

### Advanced Configuration

```typescript
// Custom factory configuration
const factoryConfig: PuzzleFactoryConfig = {
    maxGenerationAttempts: 5,
    generationTimeout: 10000,
    cacheSize: 100,
    enablePreGeneration: true,
    validationEnabled: true,
    performanceTargets: {
        maxGenerationTime: 500,
        maxValidationTime: 200
    },
    defaultDifficulty: DifficultyLevel.Medium,
    logging: {
        enabled: true,
        level: LogLevel.Info,
        includePerformanceMetrics: true
    }
};

// Register with custom configuration
container.register<PuzzleFactoryConfig>('PuzzleFactoryConfig', factoryConfig);
```

### Error Handling

```typescript
try {
    const puzzle = await factory.createPuzzle(config);
    const isValid = await validator.validatePuzzle(puzzle);
    
    if (!isValid) {
        const report = await validator.getValidationReport(puzzle);
        console.error('Validation failed:', report.issues);
    }
} catch (error) {
    if (error instanceof PuzzleGenerationError) {
        console.error(`Generation failed after ${error.attempt} attempts`);
    } else if (error instanceof PuzzleValidationError) {
        console.error(`Validation failed: ${error.validationFailures}`);
    } else {
        console.error('Unexpected error:', error);
    }
}
```

## Version Information

- **API Version**: 1.0.0
- **Last Updated**: 2025-08-10
- **Compatibility**: Kaiju Guardians v2.0+

For implementation examples and best practices, see the [Developer Guide](../development/guides/puzzle_factory_developer_guide.md).