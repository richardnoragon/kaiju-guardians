/**
 * TypeScript Schema Mapper Implementation
 * Converts events between TypeScript and universal schemas
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { ISchemaMapper } from '../types/bridge';
import {
    EventPriority,
    EventTypes,
    IEvent,
    IUniversalEvent,
    createCharacterSpawnedEvent,
    createPuzzleCompletedEvent,
    createUIButtonClickedEvent
} from '../types/events';

/**
 * Base event implementation for TypeScript
 */
class BaseEvent implements IEvent {
  private _isProcessed = false;
  private _processingErrors: string[] = [];

  constructor(
    public readonly id: string,
    public readonly type: string,
    public readonly timestamp: number,
    public readonly priority: EventPriority,
    public readonly data: Record<string, any>
  ) {}

  get isProcessed(): boolean {
    return this._isProcessed;
  }

  get processingErrors(): string[] {
    return [...this._processingErrors];
  }

  markProcessed(): void {
    this._isProcessed = true;
  }

  addProcessingError(error: string): void {
    this._processingErrors.push(error);
  }

  validate(): boolean {
    return !!(this.id && this.type && this.timestamp && this.priority);
  }

  toUniversal(): IUniversalEvent {
    return {
      id: this.id,
      type: this.type,
      timestamp: this.timestamp,
      priority: this.priority,
      data: this.data,
      metadata: {
        version: '1.0',
        schema: this.type.replace('.', '_'),
        bridgeVersion: '1.0',
        typescriptInterface: 'IEvent',
      },
    };
  }
}

/**
 * TypeScript Schema Mapper for cross-language event conversion
 */
export class SchemaMapper implements ISchemaMapper {
  private readonly _eventTypeMappings = new Map<string, {
    typescriptInterface?: string;
    pythonClass?: string;
  }>();

  constructor() {
    this._registerDefaultMappings();
    console.log('TypeScript SchemaMapper initialized');
  }

  /**
   * Convert TypeScript event to universal schema
   */
  typescriptToUniversal(event: IEvent): IUniversalEvent {
    try {
      // Use event's built-in conversion if available
      if (typeof event.toUniversal === 'function') {
        const universal = event.toUniversal();
        
        // Enhance with mapping information
        const mapping = this._eventTypeMappings.get(event.type);
        if (mapping) {
          universal.metadata = {
            ...universal.metadata,
            ...mapping,
          };
        }

        return universal;
      }

      // Fallback manual conversion
      const mapping = this._eventTypeMappings.get(event.type);
      return {
        id: event.id,
        type: event.type,
        timestamp: event.timestamp,
        priority: event.priority,
        data: this._convertDataForTransmission(event.data),
        metadata: {
          version: '1.0',
          schema: event.type.replace('.', '_'),
          bridgeVersion: '1.0',
          typescriptInterface: mapping?.typescriptInterface || 'IEvent',
          pythonClass: mapping?.pythonClass,
        },
      };
    } catch (error) {
      throw new Error(`Failed to convert TypeScript event to universal schema: ${error}`);
    }
  }

  /**
   * Convert universal schema to TypeScript event
   */
  universalToTypescript(schema: IUniversalEvent): IEvent {
    try {
      // Validate schema
      this.validateUniversalSchema(schema);

      // Convert priority
      const priority = this._convertPriority(schema.priority);

      // Create event based on type
      const event = this._createEventFromType(schema, priority);
      
      return event;
    } catch (error) {
      throw new Error(`Failed to convert universal schema to TypeScript event: ${error}`);
    }
  }

  /**
   * Validate universal schema
   */
  validateUniversalSchema(schema: IUniversalEvent): boolean {
    const errors: string[] = [];

    if (!schema.id || typeof schema.id !== 'string') {
      errors.push('Event ID must be a non-empty string');
    }

    if (!schema.type || typeof schema.type !== 'string') {
      errors.push('Event type must be a non-empty string');
    }

    if (!schema.timestamp || typeof schema.timestamp !== 'number' || schema.timestamp <= 0) {
      errors.push('Timestamp must be a positive number');
    }

    const validPriorities = Object.values(EventPriority);
    if (!validPriorities.includes(schema.priority as EventPriority)) {
      errors.push(`Priority must be one of: ${validPriorities.join(', ')}`);
    }

    if (!schema.data || typeof schema.data !== 'object') {
      errors.push('Data must be an object');
    }

    if (!schema.metadata || typeof schema.metadata !== 'object') {
      errors.push('Metadata must be an object');
    }

    if (errors.length > 0) {
      throw new Error(`Schema validation failed: ${errors.join(', ')}`);
    }

    return true;
  }

  /**
   * Get supported event types
   */
  getSupportedEventTypes(): string[] {
    return Array.from(this._eventTypeMappings.keys());
  }

  /**
   * Register event type mapping
   */
  registerEventTypeMapping(
    eventType: string,
    typescriptInterface: string,
    pythonClass?: string
  ): boolean {
    try {
      this._eventTypeMappings.set(eventType, {
        typescriptInterface,
        pythonClass,
      });

      console.debug(`Registered event type mapping: ${eventType} -> ${typescriptInterface}`);
      return true;
    } catch (error) {
      console.error(`Failed to register event type mapping: ${error}`);
      return false;
    }
  }

  /**
   * Get event type mapping
   */
  getEventTypeMapping(eventType: string): {
    typescriptInterface?: string;
    pythonClass?: string;
  } | null {
    return this._eventTypeMappings.get(eventType) || null;
  }

  /**
   * Convert data for transmission (make JSON-safe)
   */
  private _convertDataForTransmission(data: any): any {
    if (data === null || data === undefined) {
      return data;
    }

    if (typeof data === 'string' || typeof data === 'number' || typeof data === 'boolean') {
      return data;
    }

    if (Array.isArray(data)) {
      return data.map(item => this._convertDataForTransmission(item));
    }

    if (typeof data === 'object') {
      const result: Record<string, any> = {};
      for (const [key, value] of Object.entries(data)) {
        result[key] = this._convertDataForTransmission(value);
      }
      return result;
    }

    // Convert other types to string
    return String(data);
  }

  /**
   * Convert priority string to EventPriority enum
   */
  private _convertPriority(priorityStr: string): EventPriority {
    switch (priorityStr.toUpperCase()) {
      case 'CRITICAL':
        return EventPriority.CRITICAL;
      case 'HIGH':
        return EventPriority.HIGH;
      case 'NORMAL':
        return EventPriority.NORMAL;
      case 'LOW':
        return EventPriority.LOW;
      default:
        console.warn(`Unknown priority '${priorityStr}', using NORMAL`);
        return EventPriority.NORMAL;
    }
  }

  /**
   * Create specific event from universal schema
   */
  private _createEventFromType(schema: IUniversalEvent, priority: EventPriority): IEvent {
    const { type, data } = schema;

    // Handle specific event types with factory functions
    switch (type) {
      case EventTypes.CHARACTER_SPAWNED:
        if (data.characterId && data.position && data.characterType) {
          const event = createCharacterSpawnedEvent(
            data.characterId,
            data.position,
            data.characterType
          );
          // Update with universal schema data
          (event as any)._id = schema.id;
          (event as any)._timestamp = schema.timestamp;
          return event;
        }
        break;

      case EventTypes.PUZZLE_COMPLETED:
        if (data.puzzleId && typeof data.completionTime === 'number' && typeof data.score === 'number') {
          const event = createPuzzleCompletedEvent(
            data.puzzleId,
            data.completionTime,
            data.score,
            data.perfect || false
          );
          (event as any)._id = schema.id;
          (event as any)._timestamp = schema.timestamp;
          return event;
        }
        break;

      case EventTypes.UI_BUTTON_CLICKED:
        if (data.buttonId && data.screen) {
          const event = createUIButtonClickedEvent(
            data.buttonId,
            data.screen,
            data.userData
          );
          (event as any)._id = schema.id;
          (event as any)._timestamp = schema.timestamp;
          return event;
        }
        break;
    }

    // Fallback to generic event
    return new BaseEvent(
      schema.id,
      schema.type,
      schema.timestamp,
      priority,
      schema.data
    );
  }

  /**
   * Register default event type mappings
   */
  private _registerDefaultMappings(): void {
    // Character events
    this.registerEventTypeMapping(
      EventTypes.CHARACTER_SPAWNED,
      'ICharacterSpawnedEvent',
      'CharacterEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.CHARACTER_MOVED,
      'ICharacterMovedEvent',
      'CharacterEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.CHARACTER_ABILITY_USED,
      'ICharacterAbilityUsedEvent',
      'CharacterEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.CHARACTER_HEALTH_CHANGED,
      'ICharacterHealthChangedEvent',
      'CharacterEvent'
    );

    // Puzzle events
    this.registerEventTypeMapping(
      EventTypes.PUZZLE_STARTED,
      'IPuzzleStartedEvent',
      'PuzzleEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.PUZZLE_COMPLETED,
      'IPuzzleCompletedEvent',
      'PuzzleEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.PUZZLE_PIECE_MOVED,
      'IPuzzlePieceMovedEvent',
      'PuzzleEvent'
    );

    // Combat events
    this.registerEventTypeMapping(
      EventTypes.COMBAT_STARTED,
      'ICombatStartedEvent',
      'CombatEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.COMBAT_ATTACK,
      'ICombatAttackEvent',
      'CombatEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.COMBAT_DAMAGE_DEALT,
      'ICombatDamageDealtEvent',
      'CombatEvent'
    );

    // UI events
    this.registerEventTypeMapping(
      EventTypes.UI_BUTTON_CLICKED,
      'IUIButtonClickedEvent',
      'UIEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.UI_MENU_OPENED,
      'IUIMenuOpenedEvent',
      'UIEvent'
    );

    // System events
    this.registerEventTypeMapping(
      EventTypes.GAME_STARTED,
      'IGameStartedEvent',
      'GameEvent'
    );
    this.registerEventTypeMapping(
      EventTypes.GAME_PAUSED,
      'IGamePausedEvent',
      'GameEvent'
    );

    console.info('Registered default TypeScript event type mappings');
  }
}

/**
 * Default schema mapper instance
 */
export const defaultSchemaMapper = new SchemaMapper();

/**
 * Create a new schema mapper instance
 */
export function createSchemaMapper(): SchemaMapper {
  return new SchemaMapper();
}