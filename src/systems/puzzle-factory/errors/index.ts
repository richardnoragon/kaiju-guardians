/**
 * Error classes for the Puzzle Factory System
 */

import { ElementConfig, ElementType, PuzzleConfig } from '../types';

/**
 * Base error class for all puzzle factory errors
 */
export abstract class PuzzleFactoryError extends Error {
    public readonly timestamp: Date;
    public readonly errorCode: string;

    constructor(message: string, errorCode: string, cause?: Error) {
        super(message);
        this.name = this.constructor.name;
        this.errorCode = errorCode;
        this.timestamp = new Date();
        
        if (cause) {
            this.stack = `${this.stack}\nCaused by: ${cause.stack}`;
        }

        // Maintains proper stack trace for where our error was thrown (only available on V8)
        if ((Error as any).captureStackTrace) {
            (Error as any).captureStackTrace(this, this.constructor);
        }
    }

    /**
     * Returns a JSON representation of the error
     */
    toJSON(): Record<string, any> {
        return {
            name: this.name,
            message: this.message,
            errorCode: this.errorCode,
            timestamp: this.timestamp.toISOString(),
            stack: this.stack
        };
    }
}

/**
 * Error thrown when puzzle generation fails
 */
export class PuzzleGenerationError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly config: PuzzleConfig,
        public readonly attempt: number,
        public readonly cause?: Error
    ) {
        super(message, 'PUZZLE_GENERATION_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            config: this.config,
            attempt: this.attempt,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when puzzle validation fails
 */
export class PuzzleValidationError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly puzzleId: string,
        public readonly validationFailures: ValidationFailure[],
        public readonly cause?: Error
    ) {
        super(message, 'PUZZLE_VALIDATION_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            puzzleId: this.puzzleId,
            validationFailures: this.validationFailures,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when element creation fails
 */
export class ElementCreationError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly elementType: ElementType,
        public readonly config: ElementConfig,
        public readonly cause?: Error
    ) {
        super(message, 'ELEMENT_CREATION_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            elementType: this.elementType,
            config: this.config,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when configuration is invalid
 */
export class InvalidConfigurationError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly configField: string,
        public readonly providedValue: any,
        public readonly expectedType: string
    ) {
        super(message, 'INVALID_CONFIGURATION');
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            configField: this.configField,
            providedValue: this.providedValue,
            expectedType: this.expectedType
        };
    }
}

/**
 * Error thrown when batch generation fails
 */
export class BatchGenerationError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly failedConfigs: PuzzleConfig[],
        public readonly errors: Error[]
    ) {
        super(message, 'BATCH_GENERATION_FAILED');
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            failedConfigs: this.failedConfigs,
            errors: this.errors.map(e => e.message)
        };
    }
}

/**
 * Error thrown when a puzzle type is already registered
 */
export class DuplicateTypeError extends PuzzleFactoryError {
    constructor(
        public readonly typeName: string
    ) {
        super(`Puzzle type '${typeName}' is already registered`, 'DUPLICATE_TYPE');
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            typeName: this.typeName
        };
    }
}

/**
 * Error thrown when an unknown puzzle type is requested
 */
export class UnknownPuzzleTypeError extends PuzzleFactoryError {
    constructor(
        public readonly typeName: string,
        public readonly availableTypes: string[]
    ) {
        super(`Unknown puzzle type '${typeName}'. Available types: ${availableTypes.join(', ')}`, 'UNKNOWN_PUZZLE_TYPE');
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            typeName: this.typeName,
            availableTypes: this.availableTypes
        };
    }
}

/**
 * Error thrown when an unknown element type is requested
 */
export class UnknownElementTypeError extends PuzzleFactoryError {
    constructor(
        public readonly typeName: string,
        public readonly availableTypes: string[]
    ) {
        super(`Unknown element type '${typeName}'. Available types: ${availableTypes.join(', ')}`, 'UNKNOWN_ELEMENT_TYPE');
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            typeName: this.typeName,
            availableTypes: this.availableTypes
        };
    }
}

/**
 * Error thrown when difficulty scaling fails
 */
export class DifficultyScalingError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly playerId: string,
        public readonly cause?: Error
    ) {
        super(message, 'DIFFICULTY_SCALING_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            playerId: this.playerId,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when performance recording fails
 */
export class PerformanceRecordingError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly playerId: string,
        public readonly puzzleId: string,
        public readonly cause?: Error
    ) {
        super(message, 'PERFORMANCE_RECORDING_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            playerId: this.playerId,
            puzzleId: this.puzzleId,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when puzzle solving/analysis fails
 */
export class PuzzleSolvingError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly puzzleId: string,
        public readonly operation: string,
        public readonly cause?: Error
    ) {
        super(message, 'PUZZLE_SOLVING_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            puzzleId: this.puzzleId,
            operation: this.operation,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when operations timeout
 */
export class TimeoutError extends PuzzleFactoryError {
    constructor(
        public readonly operation: string,
        public readonly timeoutMs: number
    ) {
        super(`Operation '${operation}' timed out after ${timeoutMs}ms`, 'OPERATION_TIMEOUT');
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            operation: this.operation,
            timeoutMs: this.timeoutMs
        };
    }
}

/**
 * Error thrown when cache operations fail
 */
export class CacheError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly operation: string,
        public readonly key: string,
        public readonly cause?: Error
    ) {
        super(message, 'CACHE_OPERATION_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            operation: this.operation,
            key: this.key,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when serialization/deserialization fails
 */
export class SerializationError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly operation: 'serialize' | 'deserialize',
        public readonly dataType: string,
        public readonly cause?: Error
    ) {
        super(message, 'SERIALIZATION_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            operation: this.operation,
            dataType: this.dataType,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when dependency injection fails
 */
export class DependencyInjectionError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly serviceName: string,
        public readonly cause?: Error
    ) {
        super(message, 'DEPENDENCY_INJECTION_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            serviceName: this.serviceName,
            cause: this.cause?.message
        };
    }
}

/**
 * Error thrown when file operations fail
 */
export class FileOperationError extends PuzzleFactoryError {
    constructor(
        message: string,
        public readonly operation: string,
        public readonly filePath: string,
        public readonly cause?: Error
    ) {
        super(message, 'FILE_OPERATION_FAILED', cause);
    }

    toJSON(): Record<string, any> {
        return {
            ...super.toJSON(),
            operation: this.operation,
            filePath: this.filePath,
            cause: this.cause?.message
        };
    }
}

// Type for validation failures
export interface ValidationFailure {
    field: string;
    value: any;
    reason: string;
    severity: 'low' | 'medium' | 'high' | 'critical';
}

/**
 * Utility function to check if an error is a puzzle factory error
 */
export function isPuzzleFactoryError(error: any): error is PuzzleFactoryError {
    return error instanceof PuzzleFactoryError;
}

/**
 * Utility function to extract error information for logging
 */
export function extractErrorInfo(error: any): Record<string, any> {
    if (isPuzzleFactoryError(error)) {
        return error.toJSON();
    }

    return {
        name: error.name || 'Unknown',
        message: error.message || 'No message',
        stack: error.stack || 'No stack trace',
        timestamp: new Date().toISOString()
    };
}

/**
 * Utility function to create a standardized error response
 */
export function createErrorResponse(error: any, context?: Record<string, any>): {
    success: false;
    error: Record<string, any>;
    context?: Record<string, any>;
} {
    return {
        success: false,
        error: extractErrorInfo(error),
        context
    };
}