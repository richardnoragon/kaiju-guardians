/**
 * Element factory implementation for creating puzzle elements
 */

import {
    DuplicateTypeError,
    ElementCreationError,
    InvalidConfigurationError,
    UnknownElementTypeError
} from '../errors';
import {
    ElementConfig,
    ElementConstructor,
    ElementFactoryConfig,
    ElementRarity,
    ElementStats,
    ElementType,
    IElement,
    IElementFactory,
    LogLevel,
    PuzzleContext
} from '../types';

/**
 * Element registry for managing element types
 */
class ElementRegistry {
    private elementTypes = new Map<string, ElementConstructor>();
    private elementCategories = new Map<ElementType, string[]>();

    register(type: string, elementClass: ElementConstructor, category: ElementType): void {
        if (this.elementTypes.has(type)) {
            throw new DuplicateTypeError(type);
        }

        this.elementTypes.set(type, elementClass);
        
        if (!this.elementCategories.has(category)) {
            this.elementCategories.set(category, []);
        }
        this.elementCategories.get(category)!.push(type);
    }

    get(type: string): ElementConstructor | undefined {
        return this.elementTypes.get(type);
    }

    has(type: string): boolean {
        return this.elementTypes.has(type);
    }

    getAvailableTypes(): string[] {
        return Array.from(this.elementTypes.keys());
    }

    getTypesByCategory(category: ElementType): string[] {
        return this.elementCategories.get(category) || [];
    }

    getAllCategories(): ElementType[] {
        return Array.from(this.elementCategories.keys());
    }
}

/**
 * Element balance validator
 */
class ElementBalanceValidator {
    private config: ElementFactoryConfig;

    constructor(config: ElementFactoryConfig) {
        this.config = config;
    }

    validateBalance(element: IElement, context: PuzzleContext): boolean {
        if (!this.config.balanceValidation) {
            return true;
        }

        // Check element limits
        if (!this.checkElementLimits(element.type, context)) {
            return false;
        }

        // Check power scaling
        if (!this.checkPowerScaling(element, context)) {
            return false;
        }

        // Check rarity distribution
        if (!this.checkRarityDistribution(element, context)) {
            return false;
        }

        return true;
    }

    private checkElementLimits(type: ElementType, context: PuzzleContext): boolean {
        const limit = this.config.elementLimits[type];
        if (limit === undefined) {
            return true;
        }

        // This would need to track current element counts in the context
        // For now, we'll assume it's valid
        return context.elementCount < limit;
    }

    private checkPowerScaling(element: IElement, context: PuzzleContext): boolean {
        const power = element.properties.power || 0;
        const maxPowerForDifficulty = this.getMaxPowerForDifficulty(context.difficulty);
        
        return power <= maxPowerForDifficulty;
    }

    private checkRarityDistribution(element: IElement, context: PuzzleContext): boolean {
        // Check if the element's rarity fits within the expected distribution
        // This is a simplified check - real implementation would track actual distribution
        return true;
    }

    private getMaxPowerForDifficulty(difficulty: string): number {
        // Map difficulty to maximum allowed power
        const powerLimits: Record<string, number> = {
            'tutorial': 3,
            'easy': 5,
            'medium': 8,
            'hard': 12,
            'expert': 18,
            'master': 25
        };
        
        return powerLimits[difficulty] || 10;
    }
}

/**
 * Rarity distribution manager
 */
class RarityManager {
    private distribution: Record<ElementRarity, number>;

    constructor(distribution: Record<ElementRarity, number>) {
        this.distribution = distribution;
        this.validateDistribution();
    }

    selectRarity(seed?: number): ElementRarity {
        const random = seed ? this.seededRandom(seed) : Math.random();
        let cumulative = 0;

        for (const [rarity, probability] of Object.entries(this.distribution)) {
            cumulative += probability;
            if (random <= cumulative) {
                return rarity as ElementRarity;
            }
        }

        // Fallback to common if something goes wrong
        return ElementRarity.Common;
    }

    adjustRarityForDifficulty(baseRarity: ElementRarity, difficulty: string): ElementRarity {
        // Adjust rarity based on difficulty
        const rarityOrder = [
            ElementRarity.Common,
            ElementRarity.Uncommon,
            ElementRarity.Rare,
            ElementRarity.Epic,
            ElementRarity.Legendary
        ];

        const currentIndex = rarityOrder.indexOf(baseRarity);
        let adjustment = 0;

        switch (difficulty) {
            case 'tutorial':
                adjustment = -2;
                break;
            case 'easy':
                adjustment = -1;
                break;
            case 'medium':
                adjustment = 0;
                break;
            case 'hard':
                adjustment = 1;
                break;
            case 'expert':
            case 'master':
                adjustment = 2;
                break;
        }

        const newIndex = Math.max(0, Math.min(rarityOrder.length - 1, currentIndex + adjustment));
        return rarityOrder[newIndex];
    }

    private validateDistribution(): void {
        const total = Object.values(this.distribution).reduce((sum, val) => sum + val, 0);
        if (Math.abs(total - 1.0) > 0.001) {
            throw new Error('Rarity distribution must sum to 1.0');
        }
    }

    private seededRandom(seed: number): number {
        // Simple seeded random number generator
        const x = Math.sin(seed) * 10000;
        return x - Math.floor(x);
    }
}

/**
 * Main element factory implementation
 */
export class ElementFactory implements IElementFactory {
    private registry: ElementRegistry;
    private balanceValidator: ElementBalanceValidator;
    private rarityManager: RarityManager;
    private stats: ElementStats;
    private config: ElementFactoryConfig;

    constructor(config: ElementFactoryConfig) {
        this.config = config;
        this.registry = new ElementRegistry();
        this.balanceValidator = new ElementBalanceValidator(config);
        this.rarityManager = new RarityManager(config.rarityDistribution);
        this.stats = this.initializeStats();

        // Register default element types
        this.registerDefaultElementTypes();
    }

    public createElement(type: ElementType, config: ElementConfig): IElement {
        const startTime = Date.now();

        try {
            // Validate configuration
            this.validateElementConfig(type, config);

            // Get element constructor
            const elementClass = this.getElementConstructor(type);

            // Apply theme and rarity if not specified
            const enhancedConfig = this.enhanceConfig(type, config);

            // Create element
            const element = new elementClass(enhancedConfig);

            // Update statistics
            this.updateStats(type, startTime);

            return element;

        } catch (error) {
            this.stats.balanceValidationFailures++;
            throw new ElementCreationError(
                `Failed to create element of type ${type}`,
                type,
                config,
                error as Error
            );
        }
    }

    public createElementSet(types: ElementType[], config: ElementConfig): IElement[] {
        const elements: IElement[] = [];

        for (const type of types) {
            try {
                const element = this.createElement(type, { ...config });
                elements.push(element);
            } catch (error) {
                console.warn(`Failed to create element of type ${type}:`, error);
                // Continue with other elements
            }
        }

        return elements;
    }

    public registerElementType(type: string, elementClass: ElementConstructor): void {
        // Determine category from type name or use a default mapping
        const category = this.determineElementCategory(type);
        this.registry.register(type, elementClass, category);
        
        this.log(LogLevel.Info, `Registered element type: ${type} (category: ${category})`);
    }

    public validateElementBalance(element: IElement, context: PuzzleContext): boolean {
        return this.balanceValidator.validateBalance(element, context);
    }

    public getElementStats(): ElementStats {
        return { ...this.stats };
    }

    private getElementConstructor(type: ElementType): ElementConstructor {
        // For basic types, we'll use a simple mapping
        // In a real implementation, this would use the registry
        const typeString = type.toString();
        const elementClass = this.registry.get(typeString);
        
        if (!elementClass) {
            throw new UnknownElementTypeError(typeString, this.registry.getAvailableTypes());
        }

        return elementClass;
    }

    private enhanceConfig(type: ElementType, config: ElementConfig): ElementConfig {
        const enhanced = { ...config };

        // Apply default theme if not specified
        if (!enhanced.theme) {
            enhanced.theme = this.config.defaultTheme;
        }

        // Apply rarity if not specified
        if (!enhanced.rarity) {
            enhanced.rarity = this.rarityManager.selectRarity();
        }

        // Generate ID if not specified
        if (!enhanced.id) {
            enhanced.id = this.generateElementId(type);
        }

        // Apply default properties based on type
        enhanced.properties = {
            ...this.getDefaultPropertiesForType(type),
            ...enhanced.properties
        };

        return enhanced;
    }

    private getDefaultPropertiesForType(type: ElementType): Partial<ElementConfig['properties']> {
        switch (type) {
            case ElementType.Tile:
                return {
                    destructible: true,
                    moveable: true,
                    power: 1
                };
            case ElementType.Obstacle:
                return {
                    destructible: false,
                    moveable: false,
                    power: 0
                };
            case ElementType.PowerUp:
                return {
                    destructible: true,
                    moveable: false,
                    power: 5,
                    duration: 10000
                };
            case ElementType.Hazard:
                return {
                    destructible: false,
                    moveable: false,
                    power: -2
                };
            case ElementType.Target:
                return {
                    destructible: true,
                    moveable: false,
                    power: 0,
                    value: 10
                };
            case ElementType.Trigger:
                return {
                    destructible: false,
                    moveable: false,
                    power: 0
                };
            default:
                return {};
        }
    }

    private validateElementConfig(type: ElementType, config: ElementConfig): void {
        if (!type) {
            throw new InvalidConfigurationError(
                'Element type is required',
                'type',
                type,
                'ElementType'
            );
        }

        if (config.position) {
            if (typeof config.position.x !== 'number' || typeof config.position.y !== 'number') {
                throw new InvalidConfigurationError(
                    'Invalid position coordinates',
                    'position',
                    config.position,
                    'Position'
                );
            }
        }

        if (config.properties) {
            if (config.properties.power !== undefined && typeof config.properties.power !== 'number') {
                throw new InvalidConfigurationError(
                    'Power must be a number',
                    'properties.power',
                    config.properties.power,
                    'number'
                );
            }
        }
    }

    private determineElementCategory(type: string): ElementType {
        // Simple mapping based on type name
        const lowerType = type.toLowerCase();
        
        if (lowerType.includes('tile') || lowerType.includes('block')) {
            return ElementType.Tile;
        } else if (lowerType.includes('obstacle') || lowerType.includes('wall')) {
            return ElementType.Obstacle;
        } else if (lowerType.includes('power') || lowerType.includes('boost')) {
            return ElementType.PowerUp;
        } else if (lowerType.includes('hazard') || lowerType.includes('danger')) {
            return ElementType.Hazard;
        } else if (lowerType.includes('target') || lowerType.includes('goal')) {
            return ElementType.Target;
        } else if (lowerType.includes('trigger') || lowerType.includes('switch')) {
            return ElementType.Trigger;
        }
        
        // Default to tile
        return ElementType.Tile;
    }

    private generateElementId(type: ElementType): string {
        return `element_${type}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }

    private registerDefaultElementTypes(): void {
        // Default element types will be registered here
        // For now, we'll leave this empty as concrete implementations will be added later
        this.log(LogLevel.Info, 'Default element types registration completed');
    }

    private initializeStats(): ElementStats {
        return {
            totalElementsCreated: 0,
            typeDistribution: {} as Record<ElementType, number>,
            rarityDistribution: {} as Record<ElementRarity, number>,
            averageCreationTime: 0,
            balanceValidationFailures: 0
        };
    }

    private updateStats(type: ElementType, startTime: number): void {
        const duration = Date.now() - startTime;
        
        this.stats.totalElementsCreated++;
        
        // Update type distribution
        if (!this.stats.typeDistribution[type]) {
            this.stats.typeDistribution[type] = 0;
        }
        this.stats.typeDistribution[type]++;
        
        // Update average creation time
        const totalTime = this.stats.averageCreationTime * (this.stats.totalElementsCreated - 1) + duration;
        this.stats.averageCreationTime = totalTime / this.stats.totalElementsCreated;
    }

    private log(level: LogLevel, message: string): void {
        // Simple logging - in a real implementation, this would use a proper logger
        const timestamp = new Date().toISOString();
        console.log(`[${timestamp}] [ElementFactory] [${level.toUpperCase()}] ${message}`);
    }
}