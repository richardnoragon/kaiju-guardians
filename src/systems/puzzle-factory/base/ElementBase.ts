/**
 * Base class for all puzzle element implementations
 */

import { ElementCreationError } from '../errors';
import {
    AnimationState,
    ElementAction,
    ElementConfig,
    ElementEffect,
    ElementProperties,
    ElementRenderData,
    ElementResult,
    ElementState,
    ElementType,
    IElement,
    InteractionContext,
    Position,
    RenderEffect
} from '../types';

/**
 * Abstract base class providing common functionality for all element types
 */
export abstract class ElementBase implements IElement {
    public readonly id: string;
    public readonly type: ElementType;
    public readonly position: Position;
    public readonly properties: ElementProperties;

    private _state: ElementState;
    private _animationState: AnimationState;
    private _disposed: boolean = false;
    private _lastUpdateTime: number = 0;

    constructor(config: ElementConfig) {
        this.id = config.id || this.generateId();
        this.type = this.getElementType();
        this.position = config.position || { x: 0, y: 0 };
        this.properties = { ...this.getDefaultProperties(), ...config.properties };

        // Initialize element state
        this._state = this.initializeState(config);
        this._animationState = this.initializeAnimation();
        
        // Validate the configuration
        this.validateConfiguration(config);
    }

    // Abstract methods that must be implemented by concrete element types
    protected abstract getElementType(): ElementType;
    protected abstract getDefaultProperties(): ElementProperties;
    protected abstract initializeState(config: ElementConfig): ElementState;
    protected abstract validateInteraction(context: InteractionContext): boolean;
    protected abstract executeInteraction(action: ElementAction): Promise<ElementResult>;
    protected abstract updateBehavior(deltaTime: number): void;
    protected abstract getRenderSprite(): string;
    protected abstract cleanup(): void;

    // State management
    public getState(): ElementState {
        return { ...this._state };
    }

    public setState(state: ElementState): void {
        this.validateState(state);
        this._state = { ...state };
    }

    // Behavior methods
    public canInteract(context: InteractionContext): boolean {
        this.checkDisposed();
        
        if (!this._state.active) {
            return false;
        }

        return this.validateInteraction(context);
    }

    public async interact(action: ElementAction): Promise<ElementResult> {
        this.checkDisposed();

        if (!this._state.active) {
            return {
                success: false,
                effects: [],
                scoreChange: 0,
                stateChanges: {}
            };
        }

        try {
            const result = await this.executeInteraction(action);
            
            if (result.success) {
                // Apply state changes
                this.applyStateChanges(result.stateChanges);
                
                // Process effects
                this.processEffects(result.effects);
            }

            return result;
        } catch (error) {
            throw new ElementCreationError(
                'Failed to execute interaction',
                this.type,
                { id: this.id },
                error as Error
            );
        }
    }

    public update(deltaTime: number): void {
        this.checkDisposed();
        
        const currentTime = Date.now();
        const actualDelta = this._lastUpdateTime > 0 ? currentTime - this._lastUpdateTime : deltaTime;
        this._lastUpdateTime = currentTime;

        // Update animation
        this.updateAnimation(actualDelta);
        
        // Update element-specific behavior
        this.updateBehavior(actualDelta);
        
        // Update effects
        this.updateEffects(actualDelta);
    }

    // Rendering methods
    public getRenderData(): ElementRenderData {
        this.checkDisposed();
        
        return {
            id: this.id,
            type: this.type,
            position: this.position,
            sprite: this.getRenderSprite(),
            color: this.properties.color || '#FFFFFF',
            scale: this.calculateScale(),
            rotation: this.calculateRotation(),
            opacity: this.calculateOpacity(),
            effects: this.getRenderEffects()
        };
    }

    public getAnimationState(): AnimationState {
        return { ...this._animationState };
    }

    // Lifecycle
    public dispose(): void {
        if (this._disposed) {
            return;
        }

        this._disposed = true;
        this._state.active = false;
        
        // Clean up any resources
        this.cleanup();
    }

    // Protected helper methods
    protected checkDisposed(): void {
        if (this._disposed) {
            throw new Error('Element has been disposed');
        }
    }

    protected validateConfiguration(config: ElementConfig): void {
        if (config.position) {
            if (typeof config.position.x !== 'number' || typeof config.position.y !== 'number') {
                throw new ElementCreationError(
                    'Invalid position coordinates',
                    this.type,
                    config
                );
            }
        }
    }

    protected validateState(state: ElementState): void {
        if (!state.id || state.id !== this.id) {
            throw new Error('Invalid state: ID mismatch');
        }
        if (state.type !== this.type) {
            throw new Error('Invalid state: type mismatch');
        }
    }

    protected generateId(): string {
        return `element_${this.type}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }

    protected initializeAnimation(): AnimationState {
        return {
            type: 'idle',
            progress: 0,
            duration: 1000,
            startTime: Date.now()
        };
    }

    protected applyStateChanges(changes: Partial<ElementState>): void {
        Object.assign(this._state, changes);
    }

    protected processEffects(effects: ElementEffect[]): void {
        // Process immediate effects
        for (const effect of effects) {
            this.applyEffect(effect);
        }
    }

    protected applyEffect(effect: ElementEffect): void {
        // Apply effect to element state
        switch (effect.type) {
            case 'damage':
                if (this.properties.destructible) {
                    this._state.active = false;
                }
                break;
            case 'boost':
                if (this.properties.power) {
                    this.properties.power += effect.magnitude;
                }
                break;
            case 'slow':
                // Reduce movement or animation speed
                this._animationState.duration *= (1 + effect.magnitude);
                break;
            case 'highlight':
                // Visual highlighting effect
                this.startAnimation('highlight', effect.duration);
                break;
            default:
                // Handle custom effects in derived classes
                this.handleCustomEffect(effect);
        }
    }

    protected handleCustomEffect(effect: ElementEffect): void {
        // Override in derived classes for custom effects
    }

    protected updateAnimation(deltaTime: number): void {
        if (this._animationState.duration > 0) {
            this._animationState.progress = Math.min(
                1,
                (Date.now() - this._animationState.startTime) / this._animationState.duration
            );
        }
    }

    protected updateEffects(deltaTime: number): void {
        // Update any ongoing effects
        // Override in derived classes for specific effect handling
    }

    protected startAnimation(type: string, duration: number): void {
        this._animationState = {
            type,
            progress: 0,
            duration,
            startTime: Date.now()
        };
    }

    protected calculateScale(): number {
        // Base scale with animation modifications
        let scale = 1.0;
        
        if (this._animationState.type === 'pulse') {
            scale += Math.sin(this._animationState.progress * Math.PI * 2) * 0.1;
        } else if (this._animationState.type === 'grow') {
            scale += this._animationState.progress * 0.2;
        }
        
        return scale;
    }

    protected calculateRotation(): number {
        // Base rotation with animation modifications
        let rotation = 0;
        
        if (this._animationState.type === 'spin') {
            rotation = this._animationState.progress * 360;
        } else if (this._animationState.type === 'wobble') {
            rotation = Math.sin(this._animationState.progress * Math.PI * 4) * 10;
        }
        
        return rotation;
    }

    protected calculateOpacity(): number {
        // Base opacity with animation modifications
        let opacity = this._state.active ? 1.0 : 0.5;
        
        if (this._animationState.type === 'fade') {
            opacity *= (1 - this._animationState.progress);
        } else if (this._animationState.type === 'blink') {
            opacity *= Math.abs(Math.sin(this._animationState.progress * Math.PI * 6));
        }
        
        return Math.max(0, Math.min(1, opacity));
    }

    protected getRenderEffects(): RenderEffect[] {
        const effects: RenderEffect[] = [];
        
        // Add effects based on current state and animation
        if (this._animationState.type === 'highlight') {
            effects.push({
                type: 'glow',
                intensity: Math.sin(this._animationState.progress * Math.PI * 2) * 0.5 + 0.5,
                color: '#FFD700',
                duration: this._animationState.duration
            });
        }
        
        if (!this._state.active) {
            effects.push({
                type: 'grayscale',
                intensity: 0.8
            });
        }
        
        return effects;
    }

    // Utility methods for common element behaviors
    protected isInRange(target: Position, range: number): boolean {
        const dx = this.position.x - target.x;
        const dy = this.position.y - target.y;
        const distance = Math.sqrt(dx * dx + dy * dy);
        return distance <= range;
    }

    protected calculateDistance(target: Position): number {
        const dx = this.position.x - target.x;
        const dy = this.position.y - target.y;
        return Math.sqrt(dx * dx + dy * dy);
    }

    protected isAdjacent(target: Position): boolean {
        const dx = Math.abs(this.position.x - target.x);
        const dy = Math.abs(this.position.y - target.y);
        return (dx <= 1 && dy <= 1) && (dx + dy > 0);
    }

    protected createEffect(type: string, target: string, magnitude: number, duration: number = 0): ElementEffect {
        return {
            type,
            target,
            magnitude,
            duration
        };
    }
}