/**
 * Puzzle Factory Integration Layer
 * Seamless integration between EventDispatcher and Puzzle Factory TypeScript system
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import {
    EventContainer,
    EventDispatcher,
    EventPriority,
    EventTypes,
    FilterPresets,
    ICharacterEvent,
    IEvent,
    IPuzzleEvent,
    ISystemEvent,
    IUIEvent,
    createPuzzleCompletedEvent,
    createUIButtonClickedEvent,
    defaultErrorHandler,
    defaultEventMetrics,
    setupPuzzleFactoryIntegration
} from '../index';

/**
 * Puzzle Factory specific configuration
 */
export interface IPuzzleFactoryConfig {
  // Game configuration
  gameMode: 'single-player' | 'multi-player' | 'tournament';
  difficulty: 'easy' | 'medium' | 'hard' | 'expert';
  enableHints: boolean;
  maxPlayers: number;
  timeLimit?: number;
  
  // Event system configuration
  eventSystem?: {
    enabled: boolean;
    pythonBridgeUrl?: string;
    enableMetrics?: boolean;
    enableFiltering?: boolean;
    enableErrorHandling?: boolean;
    logLevel?: 'debug' | 'info' | 'warn' | 'error';
  };
  
  // Integration settings
  compatibility?: {
    legacyEventSupport: boolean;
    migrateExistingHandlers: boolean;
    preserveEventOrder: boolean;
  };
}

/**
 * Legacy event types for compatibility
 */
export interface ILegacyPuzzleEvent {
  type: string;
  timestamp: number;
  data: any;
  source?: string;
}

/**
 * Event mapping configuration
 */
export interface IEventMapping {
  legacyType: string;
  modernType: string;
  transformer?: (legacyEvent: ILegacyPuzzleEvent) => IEvent;
  priority?: EventPriority;
}

/**
 * Puzzle Factory game state interface
 */
export interface IPuzzleFactoryGameState {
  gameId: string;
  mode: string;
  difficulty: string;
  players: Array<{
    id: string;
    name: string;
    score: number;
    isActive: boolean;
  }>;
  puzzle: {
    id: string;
    type: string;
    pieces: number;
    completed: number;
    startTime: number;
    endTime?: number;
  };
  status: 'initializing' | 'playing' | 'paused' | 'completed' | 'aborted';
}

/**
 * Puzzle Factory integration manager
 */
export class PuzzleFactoryIntegration {
  private eventContainer?: EventContainer;
  private eventDispatcher?: EventDispatcher;
  private gameState?: IPuzzleFactoryGameState;
  private config: IPuzzleFactoryConfig;
  private legacyEventMappings: Map<string, IEventMapping> = new Map();
  private isInitialized = false;
  private legacyHandlers: Map<string, Function[]> = new Map();

  constructor(config: IPuzzleFactoryConfig) {
    this.config = config;
    this.setupDefaultEventMappings();
    console.log('PuzzleFactoryIntegration initialized');
  }

  /**
   * Initialize the integration
   */
  async initialize(): Promise<boolean> {
    if (this.isInitialized) {
      console.warn('PuzzleFactoryIntegration already initialized');
      return true;
    }

    try {
      // Setup event system
      if (this.config.eventSystem?.enabled !== false) {
        this.eventContainer = await setupPuzzleFactoryIntegration({
          pythonBridgeUrl: this.config.eventSystem?.pythonBridgeUrl,
          enableAutoReconnect: true,
        });

        this.eventDispatcher = this.eventContainer.getEventDispatcher();

        // Configure metrics if enabled
        if (this.config.eventSystem?.enableMetrics !== false) {
          defaultEventMetrics.setEnabled(true);
        }

        // Configure error handling if enabled
        if (this.config.eventSystem?.enableErrorHandling !== false) {
          defaultErrorHandler.setEnabled(true);
        }

        // Setup event filtering if enabled
        if (this.config.eventSystem?.enableFiltering) {
          this.setupEventFiltering();
        }

        // Setup puzzle factory specific handlers
        this.setupPuzzleFactoryHandlers();
      }

      // Setup legacy compatibility if enabled
      if (this.config.compatibility?.legacyEventSupport) {
        this.setupLegacyCompatibility();
      }

      this.isInitialized = true;
      console.info('PuzzleFactoryIntegration initialized successfully');
      return true;

    } catch (error) {
      console.error('Failed to initialize PuzzleFactoryIntegration:', error);
      return false;
    }
  }

  /**
   * Shutdown the integration
   */
  async shutdown(): Promise<boolean> {
    if (!this.isInitialized) {
      return true;
    }

    try {
      if (this.eventContainer) {
        await this.eventContainer.shutdown();
      }

      this.isInitialized = false;
      console.info('PuzzleFactoryIntegration shutdown successfully');
      return true;

    } catch (error) {
      console.error('Failed to shutdown PuzzleFactoryIntegration:', error);
      return false;
    }
  }

  /**
   * Start a new puzzle game
   */
  async startGame(gameConfig: {
    gameId: string;
    puzzleType: string;
    difficulty: string;
    players: string[];
  }): Promise<boolean> {
    if (!this.eventDispatcher) {
      console.warn('Event system not initialized');
      return false;
    }

    try {
      // Create game state
      this.gameState = {
        gameId: gameConfig.gameId,
        mode: this.config.gameMode,
        difficulty: gameConfig.difficulty,
        players: gameConfig.players.map(playerId => ({
          id: playerId,
          name: `Player ${playerId}`,
          score: 0,
          isActive: true,
        })),
        puzzle: {
          id: `puzzle_${gameConfig.gameId}`,
          type: gameConfig.puzzleType,
          pieces: this.calculatePuzzlePieces(gameConfig.difficulty),
          completed: 0,
          startTime: Date.now(),
        },
        status: 'initializing',
      };

      // Dispatch game started event
      const gameStartedEvent = this.createGameStartedEvent();
      await this.eventDispatcher.dispatch(gameStartedEvent);

      this.gameState.status = 'playing';
      console.info(`Game started: ${gameConfig.gameId}`);
      return true;

    } catch (error) {
      console.error('Failed to start game:', error);
      if (this.config.eventSystem?.enableErrorHandling !== false) {
        await defaultErrorHandler.handleEventError(
          error as Error,
          this.createGameStartedEvent()
        );
      }
      return false;
    }
  }

  /**
   * Handle puzzle piece moved
   */
  async handlePuzzlePieceMove(pieceId: string, fromPos: { x: number; y: number }, toPos: { x: number; y: number }): Promise<void> {
    if (!this.eventDispatcher || !this.gameState) {
      return;
    }

    try {
      const event = this.createPuzzlePieceMovedEvent(pieceId, fromPos, toPos);
      await this.eventDispatcher.dispatch(event);

      // Update puzzle progress
      this.updatePuzzleProgress();

    } catch (error) {
      console.error('Failed to handle puzzle piece move:', error);
      if (this.config.eventSystem?.enableErrorHandling !== false) {
        const event = this.createPuzzlePieceMovedEvent(pieceId, fromPos, toPos);
        await defaultErrorHandler.handleEventError(error as Error, event);
      }
    }
  }

  /**
   * Handle puzzle completion
   */
  async handlePuzzleCompletion(completionData: {
    playerId?: string;
    completionTime: number;
    score: number;
    perfect: boolean;
  }): Promise<void> {
    if (!this.eventDispatcher || !this.gameState) {
      return;
    }

    try {
      // Update game state
      this.gameState.puzzle.endTime = Date.now();
      this.gameState.puzzle.completed = this.gameState.puzzle.pieces;
      this.gameState.status = 'completed';

      // Update player score if specified
      if (completionData.playerId) {
        const player = this.gameState.players.find(p => p.id === completionData.playerId);
        if (player) {
          player.score = completionData.score;
        }
      }

      // Dispatch puzzle completed event
      const event = createPuzzleCompletedEvent(
        this.gameState.puzzle.id,
        completionData.completionTime,
        completionData.score,
        completionData.perfect
      );

      await this.eventDispatcher.dispatch(event);

      console.info(`Puzzle completed: ${this.gameState.puzzle.id}`);

    } catch (error) {
      console.error('Failed to handle puzzle completion:', error);
      if (this.config.eventSystem?.enableErrorHandling !== false) {
        const event = createPuzzleCompletedEvent(
          this.gameState?.puzzle.id || 'unknown',
          completionData.completionTime,
          completionData.score,
          completionData.perfect
        );
        await defaultErrorHandler.handleEventError(error as Error, event);
      }
    }
  }

  /**
   * Handle UI button click
   */
  async handleUIButtonClick(buttonId: string, screen: string, userData?: Record<string, any>): Promise<void> {
    if (!this.eventDispatcher) {
      return;
    }

    try {
      const event = createUIButtonClickedEvent(buttonId, screen, userData);
      await this.eventDispatcher.dispatch(event);

    } catch (error) {
      console.error('Failed to handle UI button click:', error);
      if (this.config.eventSystem?.enableErrorHandling !== false) {
        const event = createUIButtonClickedEvent(buttonId, screen, userData);
        await defaultErrorHandler.handleEventError(error as Error, event);
      }
    }
  }

  /**
   * Subscribe to puzzle events
   */
  subscribeToEvents(config: {
    onPuzzleStart?: (event: IPuzzleEvent) => boolean | Promise<boolean>;
    onPuzzleComplete?: (event: IPuzzleEvent) => boolean | Promise<boolean>;
    onPieceMove?: (event: IPuzzleEvent) => boolean | Promise<boolean>;
    onUIInteraction?: (event: IUIEvent) => boolean | Promise<boolean>;
    onGameEvent?: (event: ISystemEvent) => boolean | Promise<boolean>;
    onCharacterEvent?: (event: ICharacterEvent) => boolean | Promise<boolean>;
  }): string[] {
    if (!this.eventDispatcher) {
      console.warn('Event system not initialized');
      return [];
    }

    const subscriptionIds: string[] = [];

    try {
      // Subscribe to puzzle events
      if (config.onPuzzleStart) {
        const id = this.eventDispatcher.subscribeFunction(
          EventTypes.PUZZLE_STARTED,
          config.onPuzzleStart,
          'puzzle-start-handler',
          1
        );
        subscriptionIds.push(id);
      }

      if (config.onPuzzleComplete) {
        const id = this.eventDispatcher.subscribeFunction(
          EventTypes.PUZZLE_COMPLETED,
          config.onPuzzleComplete,
          'puzzle-complete-handler',
          1
        );
        subscriptionIds.push(id);
      }

      if (config.onPieceMove) {
        const id = this.eventDispatcher.subscribeFunction(
          EventTypes.PUZZLE_PIECE_MOVED,
          config.onPieceMove,
          'piece-move-handler',
          1
        );
        subscriptionIds.push(id);
      }

      // Subscribe to UI events
      if (config.onUIInteraction) {
        const uiEventTypes = [
          EventTypes.UI_BUTTON_CLICKED,
          EventTypes.UI_MENU_OPENED,
          EventTypes.UI_MENU_CLOSED,
          EventTypes.UI_DIALOG_SHOWN,
        ];

        for (const eventType of uiEventTypes) {
          const id = this.eventDispatcher.subscribeFunction(
            eventType,
            config.onUIInteraction,
            `ui-handler-${eventType}`,
            1
          );
          subscriptionIds.push(id);
        }
      }

      // Subscribe to game events
      if (config.onGameEvent) {
        const gameEventTypes = [
          EventTypes.GAME_STARTED,
          EventTypes.GAME_PAUSED,
          EventTypes.GAME_RESUMED,
          EventTypes.GAME_ENDED,
          EventTypes.LEVEL_LOADED,
        ];

        for (const eventType of gameEventTypes) {
          const id = this.eventDispatcher.subscribeFunction(
            eventType,
            config.onGameEvent,
            `game-handler-${eventType}`,
            1
          );
          subscriptionIds.push(id);
        }
      }

      // Subscribe to character events
      if (config.onCharacterEvent) {
        const characterEventTypes = [
          EventTypes.CHARACTER_SPAWNED,
          EventTypes.CHARACTER_MOVED,
          EventTypes.CHARACTER_ABILITY_USED,
          EventTypes.CHARACTER_HEALTH_CHANGED,
        ];

        for (const eventType of characterEventTypes) {
          const id = this.eventDispatcher.subscribeFunction(
            eventType,
            config.onCharacterEvent,
            `character-handler-${eventType}`,
            1
          );
          subscriptionIds.push(id);
        }
      }

      console.info(`Subscribed to events with ${subscriptionIds.length} handlers`);
      return subscriptionIds;

    } catch (error) {
      console.error('Failed to subscribe to events:', error);
      return subscriptionIds;
    }
  }

  /**
   * Legacy event compatibility layer
   */
  emitLegacyEvent(eventType: string, data: any): void {
    if (!this.config.compatibility?.legacyEventSupport) {
      return;
    }

    // Convert legacy event to modern format
    const mapping = this.legacyEventMappings.get(eventType);
    if (mapping && this.eventDispatcher) {
      const legacyEvent: ILegacyPuzzleEvent = {
        type: eventType,
        timestamp: Date.now(),
        data,
      };

      if (mapping.transformer) {
        const modernEvent = mapping.transformer(legacyEvent);
        this.eventDispatcher.dispatch(modernEvent).catch(error => {
          console.error('Failed to dispatch transformed legacy event:', error);
        });
      }
    }

    // Also emit to legacy handlers
    const handlers = this.legacyHandlers.get(eventType) || [];
    handlers.forEach(handler => {
      try {
        handler(data);
      } catch (error) {
        console.error('Legacy handler error:', error);
      }
    });
  }

  /**
   * Add legacy event handler
   */
  addLegacyHandler(eventType: string, handler: Function): void {
    if (!this.legacyHandlers.has(eventType)) {
      this.legacyHandlers.set(eventType, []);
    }
    this.legacyHandlers.get(eventType)!.push(handler);
  }

  /**
   * Get current game state
   */
  getGameState(): IPuzzleFactoryGameState | undefined {
    return this.gameState;
  }

  /**
   * Get integration statistics
   */
  getStatistics(): {
    isInitialized: boolean;
    eventSystemReady: boolean;
    gameState?: IPuzzleFactoryGameState;
    legacyMappings: number;
    legacyHandlers: number;
    eventMetrics?: any;
  } {
    return {
      isInitialized: this.isInitialized,
      eventSystemReady: !!this.eventDispatcher?.isRunning(),
      gameState: this.gameState,
      legacyMappings: this.legacyEventMappings.size,
      legacyHandlers: Array.from(this.legacyHandlers.values()).reduce((sum, handlers) => sum + handlers.length, 0),
      eventMetrics: this.config.eventSystem?.enableMetrics !== false ? 
        defaultEventMetrics.getSnapshot() : undefined,
    };
  }

  /**
   * Setup default event mappings for legacy compatibility
   */
  private setupDefaultEventMappings(): void {
    // Puzzle events
    this.legacyEventMappings.set('puzzleStarted', {
      legacyType: 'puzzleStarted',
      modernType: EventTypes.PUZZLE_STARTED,
      priority: EventPriority.HIGH,
    });

    this.legacyEventMappings.set('puzzleCompleted', {
      legacyType: 'puzzleCompleted',
      modernType: EventTypes.PUZZLE_COMPLETED,
      priority: EventPriority.HIGH,
    });

    this.legacyEventMappings.set('pieceMoved', {
      legacyType: 'pieceMoved',
      modernType: EventTypes.PUZZLE_PIECE_MOVED,
      priority: EventPriority.NORMAL,
    });

    // UI events
    this.legacyEventMappings.set('buttonClick', {
      legacyType: 'buttonClick',
      modernType: EventTypes.UI_BUTTON_CLICKED,
      priority: EventPriority.HIGH,
    });

    // Game events
    this.legacyEventMappings.set('gameStart', {
      legacyType: 'gameStart',
      modernType: EventTypes.GAME_STARTED,
      priority: EventPriority.CRITICAL,
    });
  }

  /**
   * Setup event filtering for puzzle factory
   */
  private setupEventFiltering(): void {
    if (!this.eventDispatcher) return;

    const filter = this.eventDispatcher.getEventFilter();

    // Add puzzle-specific filters
    filter.addFilter(FilterPresets.createHighPriorityFilter());
    filter.addFilter(FilterPresets.createTypeFilter([
      EventTypes.PUZZLE_STARTED,
      EventTypes.PUZZLE_COMPLETED,
      EventTypes.PUZZLE_PIECE_MOVED,
      EventTypes.UI_BUTTON_CLICKED,
      EventTypes.GAME_STARTED,
      EventTypes.GAME_ENDED,
    ], 'puzzle-factory-events'));

    console.info('Event filtering configured for Puzzle Factory');
  }

  /**
   * Setup puzzle factory specific event handlers
   */
  private setupPuzzleFactoryHandlers(): void {
    if (!this.eventDispatcher) return;

    // Handle game lifecycle events
    this.eventDispatcher.subscribeFunction(
      EventTypes.GAME_STARTED,
      (event) => {
        console.info('Game started event received:', event.id);
        if (this.config.eventSystem?.enableMetrics !== false) {
          defaultEventMetrics.incrementCounter('eventsProcessed');
        }
        return true;
      },
      'puzzle-factory-game-lifecycle',
      2
    );

    // Handle puzzle events for progress tracking
    this.eventDispatcher.subscribeFunction(
      EventTypes.PUZZLE_PIECE_MOVED,
      (event) => {
        if (this.config.eventSystem?.enableMetrics !== false) {
          defaultEventMetrics.incrementCounter('eventsProcessed');
        }
        return true;
      },
      'puzzle-factory-progress-tracker',
      1
    );
  }

  /**
   * Setup legacy compatibility layer
   */
  private setupLegacyCompatibility(): void {
    // Migration support for existing handlers
    if (this.config.compatibility?.migrateExistingHandlers) {
      console.info('Legacy handler migration enabled');
    }

    // Event order preservation
    if (this.config.compatibility?.preserveEventOrder) {
      console.info('Event order preservation enabled');
    }
  }

  /**
   * Create game started event
   */
  private createGameStartedEvent(): IEvent {
    return {
      id: `game_start_${Date.now()}`,
      type: EventTypes.GAME_STARTED,
      timestamp: Date.now(),
      priority: EventPriority.CRITICAL,
      data: {
        gameId: this.gameState?.gameId,
        mode: this.gameState?.mode,
        players: this.gameState?.players.length || 0,
      },
      isProcessed: false,
      processingErrors: [],
      markProcessed: function() { (this as any)._processed = true; },
      addProcessingError: function(error: string) { this.processingErrors.push(error); },
      validate: function() { return true; },
      toUniversal: function() {
        return {
          id: this.id,
          type: this.type,
          timestamp: this.timestamp,
          priority: this.priority,
          data: this.data,
          metadata: {
            version: '1.0',
            schema: 'game_started',
            bridgeVersion: '1.0',
            typescriptInterface: 'IGameStartedEvent',
          },
        };
      },
    };
  }

  /**
   * Create puzzle piece moved event
   */
  private createPuzzlePieceMovedEvent(pieceId: string, fromPos: { x: number; y: number }, toPos: { x: number; y: number }): IEvent {
    return {
      id: `piece_move_${Date.now()}`,
      type: EventTypes.PUZZLE_PIECE_MOVED,
      timestamp: Date.now(),
      priority: EventPriority.NORMAL,
      data: {
        puzzleId: this.gameState?.puzzle.id,
        pieceId,
        fromPosition: fromPos,
        toPosition: toPos,
      },
      isProcessed: false,
      processingErrors: [],
      markProcessed: function() { (this as any)._processed = true; },
      addProcessingError: function(error: string) { this.processingErrors.push(error); },
      validate: function() { return true; },
      toUniversal: function() {
        return {
          id: this.id,
          type: this.type,
          timestamp: this.timestamp,
          priority: this.priority,
          data: this.data,
          metadata: {
            version: '1.0',
            schema: 'puzzle_piece_moved',
            bridgeVersion: '1.0',
            typescriptInterface: 'IPuzzlePieceMovedEvent',
          },
        };
      },
    };
  }

  /**
   * Calculate puzzle pieces based on difficulty
   */
  private calculatePuzzlePieces(difficulty: string): number {
    switch (difficulty) {
      case 'easy': return 12;
      case 'medium': return 24;
      case 'hard': return 48;
      case 'expert': return 96;
      default: return 24;
    }
  }

  /**
   * Update puzzle progress
   */
  private updatePuzzleProgress(): void {
    if (!this.gameState) return;

    // This would integrate with actual puzzle logic
    // For now, just increment completed pieces
    this.gameState.puzzle.completed++;
    
    if (this.gameState.puzzle.completed >= this.gameState.puzzle.pieces) {
      // Puzzle completed
      this.handlePuzzleCompletion({
        completionTime: Date.now() - this.gameState.puzzle.startTime,
        score: this.calculateScore(),
        perfect: true, // This would be calculated based on moves/time
      });
    }
  }

  /**
   * Calculate player score
   */
  private calculateScore(): number {
    if (!this.gameState) return 0;

    const timeBonusRate = 1000;
    const elapsedTime = Date.now() - this.gameState.puzzle.startTime;
    const timeBonus = Math.max(0, timeBonusRate - (elapsedTime / 1000));
    
    return Math.round(timeBonus + (this.gameState.puzzle.pieces * 10));
  }
}

/**
 * Convenience function to create and initialize puzzle factory integration
 */
export async function createPuzzleFactoryIntegration(config: IPuzzleFactoryConfig): Promise<PuzzleFactoryIntegration> {
  const integration = new PuzzleFactoryIntegration(config);
  await integration.initialize();
  return integration;
}

/**
 * Default puzzle factory configuration
 */
export const defaultPuzzleFactoryConfig: IPuzzleFactoryConfig = {
  gameMode: 'single-player',
  difficulty: 'medium',
  enableHints: true,
  maxPlayers: 4,
  eventSystem: {
    enabled: true,
    enableMetrics: true,
    enableFiltering: true,
    enableErrorHandling: true,
    logLevel: 'info',
  },
  compatibility: {
    legacyEventSupport: true,
    migrateExistingHandlers: true,
    preserveEventOrder: true,
  },
};


