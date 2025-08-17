/**
 * Event Type Definitions
 * Cross-language event interfaces and types
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

/**
 * Event priority levels (matching Python EventPriority)
 */
export enum EventPriority {
  CRITICAL = 'CRITICAL',
  HIGH = 'HIGH',
  NORMAL = 'NORMAL',
  LOW = 'LOW'
}

/**
 * Universal event interface for cross-language compatibility
 */
export interface IUniversalEvent {
  id: string;
  type: string;
  timestamp: number;
  priority: EventPriority;
  source?: string;
  target?: string;
  data: Record<string, any>;
  metadata: {
    version: string;
    schema: string;
    correlationId?: string;
    pythonClass?: string;
    typescriptInterface?: string;
    bridgeVersion: string;
    [key: string]: any;
  };
}

/**
 * Base event interface for TypeScript events
 */
export interface IEvent {
  readonly id: string;
  readonly type: string;
  readonly timestamp: number;
  readonly priority: EventPriority;
  readonly data: Record<string, any>;
  readonly isProcessed: boolean;
  readonly processingErrors: string[];
  
  markProcessed(): void;
  addProcessingError(error: string): void;
  validate(): boolean;
  toUniversal(): IUniversalEvent;
}

/**
 * Game-specific event interfaces
 */

// Character Events
export interface ICharacterEvent extends IEvent {
  readonly characterId: string;
}

export interface ICharacterSpawnedEvent extends ICharacterEvent {
  readonly position: { x: number; y: number };
  readonly characterType: string;
}

export interface ICharacterMovedEvent extends ICharacterEvent {
  readonly oldPosition: { x: number; y: number };
  readonly newPosition: { x: number; y: number };
}

export interface ICharacterAbilityUsedEvent extends ICharacterEvent {
  readonly abilityId: string;
  readonly target?: string;
  readonly success: boolean;
}

export interface ICharacterHealthChangedEvent extends ICharacterEvent {
  readonly oldHealth: number;
  readonly newHealth: number;
  readonly cause?: string;
}

// Puzzle Events
export interface IPuzzleEvent extends IEvent {
  readonly puzzleId: string;
}

export interface IPuzzleStartedEvent extends IPuzzleEvent {
  readonly puzzleType: string;
  readonly difficulty: string;
}

export interface IPuzzleCompletedEvent extends IPuzzleEvent {
  readonly completionTime: number;
  readonly score: number;
  readonly perfect: boolean;
}

export interface IPuzzlePieceMovedEvent extends IPuzzleEvent {
  readonly pieceId: string;
  readonly fromPosition: { x: number; y: number };
  readonly toPosition: { x: number; y: number };
}

export interface IPuzzleHintRequestedEvent extends IPuzzleEvent {
  readonly hintLevel: number;
}

// Combat Events
export interface ICombatEvent extends IEvent {
  readonly combatId: string;
}

export interface ICombatStartedEvent extends ICombatEvent {
  readonly participants: string[];
}

export interface ICombatAttackEvent extends ICombatEvent {
  readonly attackerId: string;
  readonly targetId: string;
  readonly abilityId: string;
  readonly damage: number;
}

export interface ICombatDamageDealtEvent extends ICombatEvent {
  readonly targetId: string;
  readonly damage: number;
  readonly damageType: string;
}

export interface ICombatEndedEvent extends ICombatEvent {
  readonly winner?: string;
  readonly duration: number;
}

// UI Events
export interface IUIEvent extends IEvent {
  readonly uiElement: string;
}

export interface IUIButtonClickedEvent extends IUIEvent {
  readonly buttonId: string;
  readonly screen: string;
  readonly userData?: Record<string, any>;
}

export interface IUIMenuOpenedEvent extends IUIEvent {
  readonly menuId: string;
  readonly parentMenu?: string;
}

export interface IUIMenuClosedEvent extends IUIEvent {
  readonly menuId: string;
  readonly reason: string;
}

export interface IUIDialogShownEvent extends IUIEvent {
  readonly dialogId: string;
  readonly title: string;
  readonly message: string;
}

// System Events
export interface ISystemEvent extends IEvent {
  readonly system: string;
}

export interface IGameStartedEvent extends ISystemEvent {
  readonly gameMode: string;
  readonly players: number;
}

export interface IGamePausedEvent extends ISystemEvent {
  readonly reason: string;
}

export interface IGameResumedEvent extends ISystemEvent {
  readonly pauseDuration: number;
}

export interface ILevelLoadedEvent extends ISystemEvent {
  readonly levelId: string;
  readonly loadTime: number;
}

/**
 * Event type constants (matching Python EventTypes)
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

  // System Events
  GAME_STARTED: 'game.started',
  GAME_PAUSED: 'game.paused',
  GAME_RESUMED: 'game.resumed',
  GAME_ENDED: 'game.ended',
  LEVEL_LOADED: 'level.loaded',
  LEVEL_COMPLETED: 'level.completed',
} as const;

/**
 * Event factory functions
 */
export function createCharacterSpawnedEvent(
  characterId: string,
  position: { x: number; y: number },
  characterType: string
): ICharacterSpawnedEvent {
  return {
    id: generateEventId(),
    type: EventTypes.CHARACTER_SPAWNED,
    timestamp: Date.now(),
    priority: EventPriority.NORMAL,
    characterId,
    position,
    characterType,
    data: { characterId, position, characterType },
    isProcessed: false,
    processingErrors: [],
    markProcessed: function() { (this as any)._processed = true; },
    addProcessingError: function(error: string) { this.processingErrors.push(error); },
    validate: function() { return true; },
    toUniversal: function(): IUniversalEvent {
      return {
        id: this.id,
        type: this.type,
        timestamp: this.timestamp,
        priority: this.priority,
        data: this.data,
        metadata: {
          version: '1.0',
          schema: 'character_spawned',
          bridgeVersion: '1.0',
          typescriptInterface: 'ICharacterSpawnedEvent',
        },
      };
    },
  };
}

export function createPuzzleCompletedEvent(
  puzzleId: string,
  completionTime: number,
  score: number,
  perfect: boolean = false
): IPuzzleCompletedEvent {
  return {
    id: generateEventId(),
    type: EventTypes.PUZZLE_COMPLETED,
    timestamp: Date.now(),
    priority: EventPriority.HIGH,
    puzzleId,
    completionTime,
    score,
    perfect,
    data: { puzzleId, completionTime, score, perfect },
    isProcessed: false,
    processingErrors: [],
    markProcessed: function() { (this as any)._processed = true; },
    addProcessingError: function(error: string) { this.processingErrors.push(error); },
    validate: function() { return true; },
    toUniversal: function(): IUniversalEvent {
      return {
        id: this.id,
        type: this.type,
        timestamp: this.timestamp,
        priority: this.priority,
        data: this.data,
        metadata: {
          version: '1.0',
          schema: 'puzzle_completed',
          bridgeVersion: '1.0',
          typescriptInterface: 'IPuzzleCompletedEvent',
        },
      };
    },
  };
}

export function createUIButtonClickedEvent(
  buttonId: string,
  screen: string,
  userData?: Record<string, any>
): IUIButtonClickedEvent {
  return {
    id: generateEventId(),
    type: EventTypes.UI_BUTTON_CLICKED,
    timestamp: Date.now(),
    priority: EventPriority.HIGH,
    uiElement: buttonId,
    buttonId,
    screen,
    userData,
    data: { buttonId, screen, userData },
    isProcessed: false,
    processingErrors: [],
    markProcessed: function() { (this as any)._processed = true; },
    addProcessingError: function(error: string) { this.processingErrors.push(error); },
    validate: function() { return true; },
    toUniversal: function(): IUniversalEvent {
      return {
        id: this.id,
        type: this.type,
        timestamp: this.timestamp,
        priority: this.priority,
        data: this.data,
        metadata: {
          version: '1.0',
          schema: 'ui_button_clicked',
          bridgeVersion: '1.0',
          typescriptInterface: 'IUIButtonClickedEvent',
        },
      };
    },
  };
}

/**
 * Utility functions
 */
function generateEventId(): string {
  return `evt_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

export function isCharacterEvent(event: IEvent): event is ICharacterEvent {
  return event.type.startsWith('character.');
}

export function isPuzzleEvent(event: IEvent): event is IPuzzleEvent {
  return event.type.startsWith('puzzle.');
}

export function isCombatEvent(event: IEvent): event is ICombatEvent {
  return event.type.startsWith('combat.');
}

export function isUIEvent(event: IEvent): event is IUIEvent {
  return event.type.startsWith('ui.');
}

export function isSystemEvent(event: IEvent): event is ISystemEvent {
  return event.type.startsWith('game.') || event.type.startsWith('level.');
}