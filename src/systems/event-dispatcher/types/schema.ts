/**
 * TypeScript Schema Mapper Types
 * Type definitions for cross-language event schema conversion
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-17
 */

/**
 * Universal Event Schema for cross-language communication
 */
export interface IUniversalEventSchema {
  id: string;
  type: string;
  timestamp: number;
  priority: string;
  source?: string;
  target?: string;
  data: Record<string, any>;
  metadata: Record<string, any>;
}

/**
 * Event type mapping for cross-language conversion
 */
export interface IEventTypeMapping {
  pythonClass: string;
  typescriptInterface: string;
}

/**
 * Schema conversion result
 */
export interface ISchemaConversionResult<T> {
  success: boolean;
  data?: T;
  error?: string;
}

/**
 * Type converter interface for cross-language type conversion
 */
export interface ITypeConverter {
  /**
   * Convert TypeScript value to JSON-safe representation
   */
  typescriptToJsonSafe(value: any): any;

  /**
   * Convert JSON value to typed TypeScript value
   */
  jsonToTypescriptTyped(value: any, targetType: string): any;

  /**
   * Get Python type mapping for TypeScript type
   */
  getTypeMapping(typescriptType: string): string | null;

  /**
   * Register a type mapping between TypeScript and Python
   */
  registerTypeMapping(
    typescriptType: string,
    pythonType: string,
    converterFunc?: (value: any) => any
  ): boolean;
}

/**
 * Schema mapper interface for TypeScript
 */
export interface ISchemaMapper {
  /**
   * Convert TypeScript event to universal schema
   */
  typescriptToUniversal(event: any): IUniversalEventSchema;

  /**
   * Convert universal schema to TypeScript event
   */
  universalToTypescript(schema: IUniversalEventSchema): any;

  /**
   * Validate universal event schema
   */
  validateUniversalSchema(schema: IUniversalEventSchema): boolean;

  /**
   * Get list of supported event types
   */
  getSupportedEventTypes(): string[];

  /**
   * Register event type mapping
   */
  registerEventTypeMapping(
    eventType: string,
    typescriptInterface: string,
    pythonClass?: string
  ): boolean;

  /**
   * Get event type mapping
   */
  getEventTypeMapping(eventType: string): IEventTypeMapping | null;
}

/**
 * Schema validation error
 */
export class SchemaValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'SchemaValidationError';
  }
}

/**
 * Schema conversion error
 */
export class SchemaConversionError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'SchemaConversionError';
  }
}

/**
 * Event priority enumeration
 */
export enum EventPriority {
  CRITICAL = 'CRITICAL',
  HIGH = 'HIGH',
  NORMAL = 'NORMAL',
  LOW = 'LOW'
}

/**
 * Common event types
 */
export const EventTypes = {
  // Character Events
  CHARACTER_SPAWNED: 'character.spawned',
  CHARACTER_MOVED: 'character.moved',
  CHARACTER_ABILITY_USED: 'character.ability_used',
  CHARACTER_HEALTH_CHANGED: 'character.health_changed',
  CHARACTER_DEFEATED: 'character.defeated',

  // Puzzle Events
  PUZZLE_STARTED: 'puzzle.started',
  PUZZLE_PIECE_MOVED: 'puzzle.piece_moved',
  PUZZLE_COMPLETED: 'puzzle.completed',
  PUZZLE_FAILED: 'puzzle.failed',
  PUZZLE_HINT_REQUESTED: 'puzzle.hint_requested',

  // Combat Events
  COMBAT_STARTED: 'combat.started',
  COMBAT_ATTACK: 'combat.attack',
  COMBAT_DAMAGE_DEALT: 'combat.damage_dealt',
  COMBAT_ENDED: 'combat.ended',
  COMBAT_ABILITY_ACTIVATED: 'combat.ability_activated',

  // UI Events
  UI_BUTTON_CLICKED: 'ui.button_clicked',
  UI_MENU_OPENED: 'ui.menu_opened',
  UI_MENU_CLOSED: 'ui.menu_closed',
  UI_DIALOG_SHOWN: 'ui.dialog_shown',
  UI_DIALOG_DISMISSED: 'ui.dialog_dismissed',

  // Audio Events
  AUDIO_PLAY: 'audio.play',
  AUDIO_STOP: 'audio.stop',
  AUDIO_VOLUME_CHANGED: 'audio.volume_changed',
  AUDIO_EFFECT_TRIGGERED: 'audio.effect_triggered',

  // System Events
  GAME_STARTED: 'game.started',
  GAME_PAUSED: 'game.paused',
  GAME_RESUMED: 'game.resumed',
  GAME_ENDED: 'game.ended',
  LEVEL_LOADED: 'level.loaded',
  LEVEL_COMPLETED: 'level.completed'
} as const;

export type EventTypeValue = typeof EventTypes[keyof typeof EventTypes];