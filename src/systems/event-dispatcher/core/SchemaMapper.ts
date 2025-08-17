/**
 * TypeScript Schema Mapper Implementation
 * Concrete implementation for mapping events between TypeScript and universal schemas
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-17
 */

import { IEvent } from '../types/events';
import {
    EventPriority,
    EventTypes,
    IEventTypeMapping,
    ISchemaMapper,
    ITypeConverter,
    IUniversalEventSchema,
    SchemaConversionError,
    SchemaValidationError,
} from '../types/schema';

/**
 * Type converter for TypeScript to JSON/Python conversion
 */
export class TypeConverter implements ITypeConverter {
  private readonly _typeMappings = new Map<string, string>();
  private readonly _converterFunctions = new Map<string, (value: any) => any>();

  constructor() {
    this._initializeDefaultMappings();
  }

  private _initializeDefaultMappings(): void {
    // TypeScript type to Python type mappings
    this._typeMappings.set('string', 'str');
    this._typeMappings.set('number', 'float');
    this._typeMappings.set('boolean', 'bool');
    this._typeMappings.set('Array', 'list');
    this._typeMappings.set('object', 'dict');
    this._typeMappings.set('null', 'NoneType');
    this._typeMappings.set('undefined', 'NoneType');
    this._typeMappings.set('Date', 'datetime');

    // Custom converter functions
    this._converterFunctions.set('Date', (date: Date) => 
      date ? date.toISOString() : null
    );
    this._converterFunctions.set('undefined', () => null);
  }

  typescriptToJsonSafe(value: any): any {
    if (value === null || value === undefined) {
      return null;
    }

    const valueType = typeof value;

    // Handle primitive types
    if (valueType === 'string' || valueType === 'number' || valueType === 'boolean') {
      return value;
    }

    // Handle Date objects
    if (value instanceof Date) {
      return value.toISOString();
    }

    // Handle arrays
    if (Array.isArray(value)) {
      return value.map(item => this.typescriptToJsonSafe(item));
    }

    // Handle objects
    if (valueType === 'object') {
      const result: Record<string, any> = {};
      for (const [key, val] of Object.entries(value)) {
        result[key] = this.typescriptToJsonSafe(val);
      }
      return result;
    }

    // Fallback to string representation
    return String(value);
  }

  jsonToTypescriptTyped(value: any, targetType: string): any {
    if (value === null || value === undefined) {
      return null;
    }

    switch (targetType) {
      case 'string':
        return String(value);
      case 'number':
        return Number(value);
      case 'boolean':
        if (typeof value === 'boolean') return value;
        if (typeof value === 'string') {
          return value.toLowerCase() === 'true' || value === '1';
        }
        return Boolean(value);
      case 'Date':
        if (typeof value === 'string') {
          return new Date(value);
        }
        if (typeof value === 'number') {
          return new Date(value * 1000); // Assume Unix timestamp
        }
        return new Date(value);
      case 'Array':
        return Array.isArray(value) ? value : [];
      case 'object':
        return typeof value === 'object' ? value : {};
      default:
        return value;
    }
  }

  getTypeMapping(typescriptType: string): string | null {
    return this._typeMappings.get(typescriptType) || null;
  }

  registerTypeMapping(
    typescriptType: string,
    pythonType: string,
    converterFunc?: (value: any) => any
  ): boolean {
    try {
      this._typeMappings.set(typescriptType, pythonType);
      
      if (converterFunc) {
        this._converterFunctions.set(typescriptType, converterFunc);
      }

      console.debug(`Registered type mapping: ${typescriptType} -> ${pythonType}`);
      return true;
    } catch (error) {
      console.error('Failed to register type mapping:', error);
      return false;
    }
  }
}

/**
 * Schema mapper for TypeScript events
 */
export class SchemaMapper implements ISchemaMapper {
  private readonly _typeConverter: ITypeConverter;
  private readonly _eventTypeMappings = new Map<string, IEventTypeMapping>();

  constructor(typeConverter?: ITypeConverter) {
    this._typeConverter = typeConverter || new TypeConverter();
    this._initializeDefaultEventMappings();
  }

  private _initializeDefaultEventMappings(): void {
    // Define event type mappings
    const eventMappings: Array<[string, string, string]> = [
      // Character Events
      [EventTypes.CHARACTER_MOVED, 'ICharacterEvent', 'CharacterEvent'],
      [EventTypes.CHARACTER_ABILITY_USED, 'ICharacterEvent', 'CharacterEvent'],
      [EventTypes.CHARACTER_HEALTH_CHANGED, 'ICharacterEvent', 'CharacterEvent'],
      [EventTypes.CHARACTER_SPAWNED, 'ICharacterEvent', 'CharacterEvent'],
      [EventTypes.CHARACTER_DEFEATED, 'ICharacterEvent', 'CharacterEvent'],

      // Puzzle Events
      [EventTypes.PUZZLE_STARTED, 'IPuzzleEvent', 'PuzzleEvent'],
      [EventTypes.PUZZLE_COMPLETED, 'IPuzzleEvent', 'PuzzleEvent'],
      [EventTypes.PUZZLE_FAILED, 'IPuzzleEvent', 'PuzzleEvent'],
      [EventTypes.PUZZLE_PIECE_MOVED, 'IPuzzleEvent', 'PuzzleEvent'],
      [EventTypes.PUZZLE_HINT_REQUESTED, 'IPuzzleEvent', 'PuzzleEvent'],

      // Combat Events
      [EventTypes.COMBAT_STARTED, 'ICombatEvent', 'CombatEvent'],
      [EventTypes.COMBAT_ENDED, 'ICombatEvent', 'CombatEvent'],
      [EventTypes.COMBAT_DAMAGE_DEALT, 'ICombatEvent', 'CombatEvent'],
      [EventTypes.COMBAT_ATTACK, 'ICombatEvent', 'CombatEvent'],
      [EventTypes.COMBAT_ABILITY_ACTIVATED, 'ICombatEvent', 'CombatEvent'],

      // UI Events
      [EventTypes.UI_BUTTON_CLICKED, 'IUIEvent', 'UIEvent'],
      [EventTypes.UI_MENU_OPENED, 'IUIEvent', 'UIEvent'],
      [EventTypes.UI_MENU_CLOSED, 'IUIEvent', 'UIEvent'],
      [EventTypes.UI_DIALOG_SHOWN, 'IUIEvent', 'UIEvent'],
      [EventTypes.UI_DIALOG_DISMISSED, 'IUIEvent', 'UIEvent'],

      // Audio Events
      [EventTypes.AUDIO_PLAY, 'IAudioEvent', 'AudioEvent'],
      [EventTypes.AUDIO_STOP, 'IAudioEvent', 'AudioEvent'],
      [EventTypes.AUDIO_VOLUME_CHANGED, 'IAudioEvent', 'AudioEvent'],
      [EventTypes.AUDIO_EFFECT_TRIGGERED, 'IAudioEvent', 'AudioEvent'],

      // System Events
      [EventTypes.GAME_STARTED, 'IGameEvent', 'GameEvent'],
      [EventTypes.GAME_PAUSED, 'IGameEvent', 'GameEvent'],
      [EventTypes.GAME_RESUMED, 'IGameEvent', 'GameEvent'],
      [EventTypes.GAME_ENDED, 'IGameEvent', 'GameEvent'],
      [EventTypes.LEVEL_LOADED, 'IGameEvent', 'GameEvent'],
      [EventTypes.LEVEL_COMPLETED, 'IGameEvent', 'GameEvent'],
    ];

    for (const [eventType, tsInterface, pythonClass] of eventMappings) {
      this.registerEventTypeMapping(eventType, tsInterface, pythonClass);
    }
  }

  typescriptToUniversal(event: IEvent): IUniversalEventSchema {
    try {
      // Extract event data (everything except standard IEvent properties)
      const eventData: Record<string, any> = {};
      const standardProps = new Set([
        'id', 'type', 'timestamp', 'priority', 'source', 
        'processed', 'processingErrors', 'addProcessingError', 'markProcessed'
      ]);

      for (const [key, value] of Object.entries(event)) {
        if (!standardProps.has(key) && typeof value !== 'function') {
          eventData[key] = this._typeConverter.typescriptToJsonSafe(value);
        }
      }

      // Create universal schema
      const universalEvent: IUniversalEventSchema = {
        id: event.id,
        type: event.type,
        timestamp: event.timestamp,
        priority: event.priority || EventPriority.NORMAL,
        source: 'typescript',
        target: undefined, // Will be set by bridge
        data: eventData,
        metadata: {
          typescriptInterface: this._getTypescriptInterfaceForType(event.type),
          conversionTimestamp: Date.now(),
          schemaVersion: '1.0',
        },
      };

      // Validate the universal schema
      this.validateUniversalSchema(universalEvent);

      console.debug(`Converted TypeScript event ${event.id} to universal schema`);
      return universalEvent;

    } catch (error) {
      const errorMsg = `Failed to convert TypeScript event to universal schema: ${error}`;
      console.error(errorMsg);
      throw new SchemaConversionError(errorMsg);
    }
  }

  universalToTypescript(schema: IUniversalEventSchema): IEvent {
    try {
      // Validate the universal schema
      this.validateUniversalSchema(schema);

      // Convert priority back to EventPriority enum
      let priority = EventPriority.NORMAL;
      if (Object.values(EventPriority).includes(schema.priority as EventPriority)) {
        priority = schema.priority as EventPriority;
      }

      // Create base event object with mutable internal state
      const processingErrors: string[] = [];
      let isProcessed = false;

      const event: IEvent = {
        id: schema.id,
        type: schema.type,
        timestamp: schema.timestamp,
        priority,
        data: {},
        get isProcessed() { return isProcessed; },
        get processingErrors() { return [...processingErrors]; },
        addProcessingError: function(error: string) {
          processingErrors.push(error);
        },
        markProcessed: function() {
          isProcessed = true;
        },
        validate: function() {
          return !!(this.id && this.type && this.timestamp > 0);
        },
        toUniversal: function() {
          throw new Error('toUniversal not implemented for converted events');
        },
      };

      // Add event-specific data to the data property and as properties
      const eventData: Record<string, any> = {};
      for (const [key, value] of Object.entries(schema.data)) {
        const convertedValue = this._convertToTypescriptType(value, key);
        eventData[key] = convertedValue;
        // Also add as direct property for interface compatibility
        (event as any)[key] = convertedValue;
      }

      // Update the data property
      (event as any).data = eventData;

      console.debug(`Converted universal schema to TypeScript event ${event.id}`);
      return event;

    } catch (error) {
      const errorMsg = `Failed to convert universal schema to TypeScript event: ${error}`;
      console.error(errorMsg);
      throw new SchemaConversionError(errorMsg);
    }
  }

  validateUniversalSchema(schema: IUniversalEventSchema): boolean {
    const errors: string[] = [];

    if (!schema.id || typeof schema.id !== 'string') {
      errors.push('Event ID must be a non-empty string');
    }

    if (!schema.type || typeof schema.type !== 'string') {
      errors.push('Event type must be a non-empty string');
    }

    if (typeof schema.timestamp !== 'number' || schema.timestamp <= 0) {
      errors.push('Timestamp must be a positive number');
    }

    const validPriorities = Object.values(EventPriority);
    if (!validPriorities.includes(schema.priority as EventPriority)) {
      errors.push(`Priority must be one of: ${validPriorities.join(', ')}`);
    }

    if (typeof schema.data !== 'object' || schema.data === null) {
      errors.push('Data must be an object');
    }

    if (typeof schema.metadata !== 'object' || schema.metadata === null) {
      errors.push('Metadata must be an object');
    }

    if (errors.length > 0) {
      throw new SchemaValidationError(`Schema validation failed: ${errors.join(', ')}`);
    }

    return true;
  }

  getSupportedEventTypes(): string[] {
    return Array.from(this._eventTypeMappings.keys());
  }

  registerEventTypeMapping(
    eventType: string,
    typescriptInterface: string,
    pythonClass?: string
  ): boolean {
    try {
      const mapping: IEventTypeMapping = {
        typescriptInterface,
        pythonClass: pythonClass || 'GameEvent',
      };

      this._eventTypeMappings.set(eventType, mapping);
      console.debug(`Registered event type mapping: ${eventType}`);
      return true;
    } catch (error) {
      console.error('Failed to register event type mapping:', error);
      return false;
    }
  }

  getEventTypeMapping(eventType: string): IEventTypeMapping | null {
    return this._eventTypeMappings.get(eventType) || null;
  }

  private _getTypescriptInterfaceForType(eventType: string): string {
    const mapping = this.getEventTypeMapping(eventType);
    if (mapping) {
      return mapping.typescriptInterface;
    }

    // Try to determine interface based on event type prefix
    if (eventType.startsWith('character.')) {
      return 'ICharacterEvent';
    } else if (eventType.startsWith('puzzle.')) {
      return 'IPuzzleEvent';
    } else if (eventType.startsWith('combat.')) {
      return 'ICombatEvent';
    } else if (eventType.startsWith('ui.')) {
      return 'IUIEvent';
    } else if (eventType.startsWith('audio.')) {
      return 'IAudioEvent';
    } else {
      return 'IGameEvent';
    }
  }

  private _convertToTypescriptType(value: any, key: string): any {
    // Try to infer the appropriate TypeScript type based on the value and key
    if (value === null || value === undefined) {
      return null;
    }

    // Handle dates
    if (key.includes('timestamp') || key.includes('time') || key.includes('date')) {
      if (typeof value === 'string' || typeof value === 'number') {
        return this._typeConverter.jsonToTypescriptTyped(value, 'Date');
      }
    }

    // Handle arrays
    if (Array.isArray(value)) {
      return value.map(item => this._convertToTypescriptType(item, key));
    }

    // Handle objects
    if (typeof value === 'object' && value !== null) {
      const result: Record<string, any> = {};
      for (const [k, v] of Object.entries(value)) {
        result[k] = this._convertToTypescriptType(v, k);
      }
      return result;
    }

    // Return as-is for primitive types
    return value;
  }

  /**
   * Get the type converter instance
   */
  getTypeConverter(): ITypeConverter {
    return this._typeConverter;
  }
}

/**
 * Create a default schema mapper instance
 */
export function createSchemaMapper(typeConverter?: ITypeConverter): ISchemaMapper {
  return new SchemaMapper(typeConverter);
}

/**
 * Create a default type converter instance
 */
export function createTypeConverter(): ITypeConverter {
  return new TypeConverter();
}