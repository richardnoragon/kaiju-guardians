/**
 * Dependency injection container for the Puzzle Factory System
 */

import { DependencyInjectionError } from '../errors';
import { DifficultyScaler } from '../factories/DifficultyScaler';
import { ElementFactory } from '../factories/ElementFactory';
import { PuzzleFactory } from '../factories/PuzzleFactory';
import { PuzzleValidator } from '../factories/PuzzleValidator';
import {
    DifficultyLevel,
    DifficultyScalerConfig,
    ElementFactoryConfig,
    ElementRarity,
    ElementType,
    IDifficultyScaler,
    IElementFactory,
    IPuzzleFactory,
    IPuzzleValidator,
    LogLevel,
    PuzzleFactoryConfig,
    PuzzleValidatorConfig
} from '../types';

/**
 * Service registration interface
 */
interface ServiceRegistration {
    instance?: any;
    factory?: () => any;
    singleton?: boolean;
    dependencies?: string[];
}

/**
 * Enhanced puzzle container for dependency injection
 */
export class PuzzleContainer {
    private services = new Map<string, ServiceRegistration>();
    private instances = new Map<string, any>();
    private isRegistered = false;

    /**
     * Register the complete Puzzle Factory System with default configurations
     */
    public registerPuzzleFactorySystem(): void {
        if (this.isRegistered) {
            throw new DependencyInjectionError(
                'Puzzle Factory System is already registered',
                'PuzzleFactorySystem'
            );
        }

        try {
            // Register configurations
            this.registerConfigurations();

            // Register core services
            this.registerCoreServices();

            // Register factory services
            this.registerFactoryServices();

            this.isRegistered = true;
            this.log(LogLevel.Info, 'Puzzle Factory System registered successfully');

        } catch (error) {
            throw new DependencyInjectionError(
                'Failed to register Puzzle Factory System',
                'PuzzleFactorySystem',
                error as Error
            );
        }
    }

    /**
     * Register a service with the container
     */
    public register<T>(name: string, factory: () => T, singleton: boolean = true): void {
        this.services.set(name, {
            factory,
            singleton
        });
    }

    /**
     * Register a singleton instance
     */
    public registerInstance<T>(name: string, instance: T): void {
        this.services.set(name, {
            instance,
            singleton: true
        });
        this.instances.set(name, instance);
    }

    /**
     * Resolve a service from the container
     */
    public resolve<T>(name: string): T {
        try {
            // Check if already instantiated
            if (this.instances.has(name)) {
                return this.instances.get(name) as T;
            }

            // Get service registration
            const registration = this.services.get(name);
            if (!registration) {
                throw new Error(`Service '${name}' is not registered`);
            }

            // Create instance
            let instance: T;
            if (registration.instance) {
                instance = registration.instance;
            } else if (registration.factory) {
                instance = registration.factory();
            } else {
                throw new Error(`No factory or instance available for service '${name}'`);
            }

            // Cache if singleton
            if (registration.singleton) {
                this.instances.set(name, instance);
            }

            return instance;

        } catch (error) {
            throw new DependencyInjectionError(
                `Failed to resolve service '${name}'`,
                name,
                error as Error
            );
        }
    }

    /**
     * Check if a service is registered
     */
    public isServiceRegistered(name: string): boolean {
        return this.services.has(name);
    }

    /**
     * Get all registered service names
     */
    public getRegisteredServices(): string[] {
        return Array.from(this.services.keys());
    }

    /**
     * Clear all registrations and instances
     */
    public clear(): void {
        this.services.clear();
        this.instances.clear();
        this.isRegistered = false;
    }

    /**
     * Register default configurations
     */
    private registerConfigurations(): void {
        // Puzzle Factory Configuration
        const puzzleFactoryConfig: PuzzleFactoryConfig = {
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

        // Element Factory Configuration
        const elementFactoryConfig: ElementFactoryConfig = {
            balanceValidation: true,
            rarityDistribution: {
                [ElementRarity.Common]: 0.5,
                [ElementRarity.Uncommon]: 0.3,
                [ElementRarity.Rare]: 0.15,
                [ElementRarity.Epic]: 0.04,
                [ElementRarity.Legendary]: 0.01
            },
            defaultTheme: 'default',
            elementLimits: {
                [ElementType.Tile]: 100,
                [ElementType.Obstacle]: 20,
                [ElementType.PowerUp]: 10,
                [ElementType.Hazard]: 15,
                [ElementType.Target]: 25,
                [ElementType.Trigger]: 8
            },
            customElementsEnabled: true
        };

        // Difficulty Scaler Configuration
        const difficultyScalerConfig: DifficultyScalerConfig = {
            adaptationRate: 0.1,
            performanceWindow: 10,
            minimumSamples: 3,
            difficultyBounds: {
                min: DifficultyLevel.Tutorial,
                max: DifficultyLevel.Master
            },
            playerSegmentation: {
                enabled: true,
                segments: [
                    {
                        name: 'Beginner',
                        criteria: {
                            minSkillLevel: 0,
                            maxSkillLevel: 25,
                            minSuccessRate: 0,
                            preferredTypes: []
                        },
                        adjustments: {
                            difficultyMultiplier: 0.8,
                            adaptationRate: 0.05
                        }
                    },
                    {
                        name: 'Intermediate',
                        criteria: {
                            minSkillLevel: 25,
                            maxSkillLevel: 75,
                            minSuccessRate: 0.6,
                            preferredTypes: []
                        },
                        adjustments: {
                            difficultyMultiplier: 1.0,
                            adaptationRate: 0.1
                        }
                    },
                    {
                        name: 'Expert',
                        criteria: {
                            minSkillLevel: 75,
                            maxSkillLevel: 100,
                            minSuccessRate: 0.8,
                            preferredTypes: []
                        },
                        adjustments: {
                            difficultyMultiplier: 1.2,
                            adaptationRate: 0.15
                        }
                    }
                ]
            }
        };

        // Puzzle Validator Configuration
        const puzzleValidatorConfig: PuzzleValidatorConfig = {
            enableSolvabilityCheck: true,
            enableDifficultyValidation: true,
            enableObjectiveValidation: true,
            enableBalanceValidation: true,
            validationTimeout: 5000,
            maxSolverAttempts: 3
        };

        // Register configurations
        this.registerInstance('PuzzleFactoryConfig', puzzleFactoryConfig);
        this.registerInstance('ElementFactoryConfig', elementFactoryConfig);
        this.registerInstance('DifficultyScalerConfig', difficultyScalerConfig);
        this.registerInstance('PuzzleValidatorConfig', puzzleValidatorConfig);
    }

    /**
     * Register core services
     */
    private registerCoreServices(): void {
        // Register Element Factory
        this.register<IElementFactory>('ElementFactory', () => {
            const config = this.resolve<ElementFactoryConfig>('ElementFactoryConfig');
            return new ElementFactory(config);
        });

        // Register Difficulty Scaler
        this.register<IDifficultyScaler>('DifficultyScaler', () => {
            const config = this.resolve<DifficultyScalerConfig>('DifficultyScalerConfig');
            return new DifficultyScaler(null, config); // Using in-memory data service
        });

        // Register Puzzle Validator
        this.register<IPuzzleValidator>('PuzzleValidator', () => {
            const config = this.resolve<PuzzleValidatorConfig>('PuzzleValidatorConfig');
            return new PuzzleValidator(config);
        });
    }

    /**
     * Register factory services
     */
    private registerFactoryServices(): void {
        // Register main Puzzle Factory
        this.register<IPuzzleFactory>('PuzzleFactory', () => {
            const config = this.resolve<PuzzleFactoryConfig>('PuzzleFactoryConfig');
            const elementFactory = this.resolve<IElementFactory>('ElementFactory');
            const difficultyScaler = this.resolve<IDifficultyScaler>('DifficultyScaler');
            const validator = this.resolve<IPuzzleValidator>('PuzzleValidator');

            return new PuzzleFactory(elementFactory, difficultyScaler, validator, config);
        });
    }

    /**
     * Create a configured puzzle factory instance
     */
    public createPuzzleFactory(customConfig?: Partial<PuzzleFactoryConfig>): IPuzzleFactory {
        if (customConfig) {
            // Create temporary configuration
            const baseConfig = this.resolve<PuzzleFactoryConfig>('PuzzleFactoryConfig');
            const mergedConfig = { ...baseConfig, ...customConfig };

            // Create factory with custom config
            const elementFactory = this.resolve<IElementFactory>('ElementFactory');
            const difficultyScaler = this.resolve<IDifficultyScaler>('DifficultyScaler');
            const validator = this.resolve<IPuzzleValidator>('PuzzleValidator');

            return new PuzzleFactory(elementFactory, difficultyScaler, validator, mergedConfig);
        }

        return this.resolve<IPuzzleFactory>('PuzzleFactory');
    }

    /**
     * Create a configured element factory instance
     */
    public createElementFactory(customConfig?: Partial<ElementFactoryConfig>): IElementFactory {
        if (customConfig) {
            const baseConfig = this.resolve<ElementFactoryConfig>('ElementFactoryConfig');
            const mergedConfig = { ...baseConfig, ...customConfig };
            return new ElementFactory(mergedConfig);
        }

        return this.resolve<IElementFactory>('ElementFactory');
    }

    /**
     * Create a configured difficulty scaler instance
     */
    public createDifficultyScaler(customConfig?: Partial<DifficultyScalerConfig>): IDifficultyScaler {
        if (customConfig) {
            const baseConfig = this.resolve<DifficultyScalerConfig>('DifficultyScalerConfig');
            const mergedConfig = { ...baseConfig, ...customConfig };
            return new DifficultyScaler(null, mergedConfig);
        }

        return this.resolve<IDifficultyScaler>('DifficultyScaler');
    }

    /**
     * Create a configured puzzle validator instance
     */
    public createPuzzleValidator(customConfig?: Partial<PuzzleValidatorConfig>): IPuzzleValidator {
        if (customConfig) {
            const baseConfig = this.resolve<PuzzleValidatorConfig>('PuzzleValidatorConfig');
            const mergedConfig = { ...baseConfig, ...customConfig };
            return new PuzzleValidator(mergedConfig);
        }

        return this.resolve<IPuzzleValidator>('PuzzleValidator');
    }

    /**
     * Get system health status
     */
    public getSystemHealth(): {
        isHealthy: boolean;
        registeredServices: number;
        instantiatedServices: number;
        issues: string[];
    } {
        const issues: string[] = [];

        // Check if core services are registered
        const requiredServices = ['PuzzleFactory', 'ElementFactory', 'DifficultyScaler', 'PuzzleValidator'];
        for (const service of requiredServices) {
            if (!this.isServiceRegistered(service)) {
                issues.push(`Required service '${service}' is not registered`);
            }
        }

        // Try to resolve core services
        try {
            this.resolve<IPuzzleFactory>('PuzzleFactory');
        } catch (error) {
            issues.push(`Failed to resolve PuzzleFactory: ${(error as Error).message}`);
        }

        return {
            isHealthy: issues.length === 0,
            registeredServices: this.services.size,
            instantiatedServices: this.instances.size,
            issues
        };
    }

    /**
     * Get system statistics
     */
    public getSystemStats(): {
        factoryStats?: any;
        elementStats?: any;
        validationStats?: any;
    } {
        const stats: any = {};

        try {
            const puzzleFactory = this.resolve<IPuzzleFactory>('PuzzleFactory');
            stats.factoryStats = puzzleFactory.getFactoryStats();
        } catch (error) {
            // Factory not available
        }

        try {
            const elementFactory = this.resolve<IElementFactory>('ElementFactory');
            stats.elementStats = elementFactory.getElementStats();
        } catch (error) {
            // Element factory not available
        }

        return stats;
    }

    private log(level: LogLevel, message: string): void {
        const timestamp = new Date().toISOString();
        console.log(`[${timestamp}] [PuzzleContainer] [${level.toUpperCase()}] ${message}`);
    }
}

/**
 * Global container instance
 */
export const puzzleContainer = new PuzzleContainer();

/**
 * Convenience function to register the puzzle factory system
 */
export function registerPuzzleFactorySystem(): void {
    puzzleContainer.registerPuzzleFactorySystem();
}

/**
 * Convenience function to get a puzzle factory instance
 */
export function getPuzzleFactory(): IPuzzleFactory {
    return puzzleContainer.resolve<IPuzzleFactory>('PuzzleFactory');
}

/**
 * Convenience function to get an element factory instance
 */
export function getElementFactory(): IElementFactory {
    return puzzleContainer.resolve<IElementFactory>('ElementFactory');
}

/**
 * Convenience function to get a difficulty scaler instance
 */
export function getDifficultyScaler(): IDifficultyScaler {
    return puzzleContainer.resolve<IDifficultyScaler>('DifficultyScaler');
}

/**
 * Convenience function to get a puzzle validator instance
 */
export function getPuzzleValidator(): IPuzzleValidator {
    return puzzleContainer.resolve<IPuzzleValidator>('PuzzleValidator');
}