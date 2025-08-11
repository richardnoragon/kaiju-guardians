/**
 * Puzzle Factory System - Main Export File
 * 
 * This file exports all the core components of the Puzzle Factory System
 * for easy importing and usage throughout the application.
 */

// Core Types and Interfaces
export * from './types';

// Error Classes
export * from './errors';

// Base Classes
export { ElementBase } from './base/ElementBase';
export { PuzzleBase } from './base/PuzzleBase';

// Factory Implementations
export { DifficultyScaler } from './factories/DifficultyScaler';
export { ElementFactory } from './factories/ElementFactory';
export { PuzzleFactory } from './factories/PuzzleFactory';
export { PuzzleValidator } from './factories/PuzzleValidator';

// Dependency Injection Container
export {
    getDifficultyScaler, getElementFactory, getPuzzleFactory, getPuzzleValidator, PuzzleContainer,
    puzzleContainer,
    registerPuzzleFactorySystem
} from './container/PuzzleContainer';

// Import specific items for internal use
import {
    getDifficultyScaler,
    getElementFactory,
    getPuzzleFactory,
    getPuzzleValidator,
    puzzleContainer,
    registerPuzzleFactorySystem
} from './container/PuzzleContainer';

/**
 * Quick setup function for the Puzzle Factory System
 * 
 * @example
 * ```typescript
 * import { setupPuzzleFactorySystem } from './systems/puzzle-factory';
 * 
 * const { puzzleFactory, elementFactory, difficultyScaler, validator } = setupPuzzleFactorySystem();
 * 
 * // Create a puzzle
 * const puzzle = await puzzleFactory.createPuzzle({
 *     type: PuzzleType.GravityCollapse,
 *     difficulty: DifficultyLevel.Medium,
 *     gridSize: { width: 10, height: 10 }
 * });
 * ```
 */
export function setupPuzzleFactorySystem() {
    // Register the system if not already registered
    if (!puzzleContainer.isServiceRegistered('PuzzleFactory')) {
        registerPuzzleFactorySystem();
    }

    // Return factory instances
    return {
        puzzleFactory: getPuzzleFactory(),
        elementFactory: getElementFactory(),
        difficultyScaler: getDifficultyScaler(),
        validator: getPuzzleValidator(),
        container: puzzleContainer
    };
}

/**
 * System health check function
 * 
 * @example
 * ```typescript
 * import { checkSystemHealth } from './systems/puzzle-factory';
 * 
 * const health = checkSystemHealth();
 * if (!health.isHealthy) {
 *     console.error('Puzzle Factory System issues:', health.issues);
 * }
 * ```
 */
export function checkSystemHealth() {
    return puzzleContainer.getSystemHealth();
}

/**
 * Get system statistics
 * 
 * @example
 * ```typescript
 * import { getSystemStats } from './systems/puzzle-factory';
 * 
 * const stats = getSystemStats();
 * console.log('Puzzles created:', stats.factoryStats?.totalPuzzlesCreated);
 * ```
 */
export function getSystemStats() {
    return puzzleContainer.getSystemStats();
}

/**
 * Version information
 */
export const VERSION = '1.0.0';
export const BUILD_DATE = new Date().toISOString();

/**
 * System information
 */
export const SYSTEM_INFO = {
    name: 'Puzzle Factory System',
    version: VERSION,
    buildDate: BUILD_DATE,
    description: 'Comprehensive puzzle generation and management system for Kaiju Guardians',
    features: [
        'Procedural puzzle generation',
        'Adaptive difficulty scaling',
        'Comprehensive puzzle validation',
        'Multiple puzzle types support',
        'Performance optimization',
        'Dependency injection',
        'Comprehensive error handling',
        'Real-time puzzle creation'
    ],
    supportedPuzzleTypes: [
        'Gravity Collapse',
        'Temporal Distortion',
        'Light Singularity',
        'Void Unleashed',
        'Celestial Harmony'
    ]
};