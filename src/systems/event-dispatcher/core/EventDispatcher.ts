/**
 * TypeScript EventDispatcher Implementation
 * High-performance event dispatcher with bridge communication
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { IEventBridge } from '../types/bridge';
import { IEvent } from '../types/events';
import { EventHandler, FunctionEventHandler, IEventHandler, IEventSubscription } from '../types/handlers';
import { EventFilter, IEventFilterCriteria, IFilterConfig, PriorityQueue } from './EventFilter';

/**
 * EventDispatcher configuration
 */
export interface IEventDispatcherConfig {
  maxQueueSize: number;
  maxHandlersPerType: number;
  enableStatistics: boolean;
  enableErrorRecovery: boolean;
  maxProcessingTimeMs: number;
  enablePriorityProcessing: boolean;
  enableAsyncProcessing: boolean;
  workerThreads: number;
  batchSize: number;
  bridgeEnabled: boolean;
  bridgeConfig?: {
    pythonBridgeUrl: string;
    autoReconnect: boolean;
    heartbeatInterval: number;
  };
  // Event filtering options
  enableEventFiltering: boolean;
  defaultFilters?: IFilterConfig[];
  filteringCriteria?: IEventFilterCriteria;
}

/**
 * EventDispatcher statistics
 */
export interface IEventDispatcherStatistics {
  eventsDispatched: number;
  eventsQueued: number;
  eventsProcessed: number;
  eventsFailed: number;
  eventsFiltered: number;
  handlersRegistered: number;
  totalProcessingTime: number;
  averageProcessingTime: number;
  startTime?: number;
  uptime: number;
  isRunning: boolean;
  bridgeStatistics?: any;
  filterStatistics?: any;
}

/**
 * High-performance TypeScript EventDispatcher
 */
export class EventDispatcher {
  private readonly _config: IEventDispatcherConfig;
  private readonly _handlers = new Map<string, Array<{
    handler: IEventHandler;
    priority: number;
    subscriptionId: string;
  }>>();
  private readonly _subscriptions = new Map<string, IEventSubscription>();
  private readonly _eventQueue: IEvent[] = [];
  private readonly _priorityQueue = new PriorityQueue<IEvent>();
  private readonly _eventFilter = new EventFilter();
  private _subscriptionCounter = 0;
  private _isRunning = false;
  private _processingInterval?: number;
  private _bridge?: IEventBridge;

  // Statistics
  private readonly _statistics: IEventDispatcherStatistics = {
    eventsDispatched: 0,
    eventsQueued: 0,
    eventsProcessed: 0,
    eventsFailed: 0,
    eventsFiltered: 0,
    handlersRegistered: 0,
    totalProcessingTime: 0,
    averageProcessingTime: 0,
    uptime: 0,
    isRunning: false,
  };

  constructor(config?: Partial<IEventDispatcherConfig>) {
    this._config = {
      maxQueueSize: 10000,
      maxHandlersPerType: 100,
      enableStatistics: true,
      enableErrorRecovery: true,
      maxProcessingTimeMs: 1000,
      enablePriorityProcessing: true,
      enableAsyncProcessing: true,
      workerThreads: 4,
      batchSize: 50,
      bridgeEnabled: false,
      enableEventFiltering: false,
      ...config,
    };

    // Setup event filtering if enabled
    if (this._config.enableEventFiltering) {
      this._eventFilter.setEnabled(true);
      
      // Add default filters if configured
      if (this._config.defaultFilters) {
        for (const filterConfig of this._config.defaultFilters) {
          this._eventFilter.addFilter(filterConfig);
        }
      }
    }

    console.log('TypeScript EventDispatcher initialized with filtering:', this._config.enableEventFiltering);
  }

  /**
   * Subscribe a handler to an event type
   */
  subscribe<T extends IEvent = IEvent>(
    eventType: string,
    handler: IEventHandler<T>,
    priority: number = 0
  ): string {
    // Check handler limit
    const existingHandlers = this._handlers.get(eventType) || [];
    if (existingHandlers.length >= this._config.maxHandlersPerType) {
      throw new Error(
        `Maximum handlers (${this._config.maxHandlersPerType}) reached for event type: ${eventType}`
      );
    }

    // Generate subscription ID
    const subscriptionId = `ts_sub_${this._subscriptionCounter++}_${Date.now()}_${Math.random().toString(36).substr(2, 8)}`;

    // Add handler to list
    if (!this._handlers.has(eventType)) {
      this._handlers.set(eventType, []);
    }

    const handlerList = this._handlers.get(eventType)!;
    handlerList.push({ handler, priority, subscriptionId });

    // Sort by priority (higher priority first)
    handlerList.sort((a, b) => b.priority - a.priority);

    // Create subscription
    const subscription: IEventSubscription = {
      id: subscriptionId,
      eventType,
      handler,
      priority,
      createdAt: Date.now(),
      unsubscribe: () => this.unsubscribe(subscriptionId),
    };

    this._subscriptions.set(subscriptionId, subscription);
    this._statistics.handlersRegistered++;

    console.debug(`Subscribed handler '${handler.handlerName}' to '${eventType}' with priority ${priority} (ID: ${subscriptionId})`);
    return subscriptionId;
  }

  /**
   * Subscribe a function as an event handler
   */
  subscribeFunction<T extends IEvent = IEvent>(
    eventType: string,
    handlerFunc: EventHandler<T>,
    handlerName: string,
    priority: number = 0
  ): string {
    const isAsync = handlerFunc.constructor.name === 'AsyncFunction' ||
      handlerFunc.toString().includes('async ');
    
    const wrapper = new FunctionEventHandler(
      handlerName,
      [eventType],
      handlerFunc,
      isAsync,
      priority
    );

    return this.subscribe(eventType, wrapper, priority);
  }

  /**
   * Unsubscribe a handler using subscription ID
   */
  unsubscribe(subscriptionId: string): boolean {
    const subscription = this._subscriptions.get(subscriptionId);
    if (!subscription) {
      console.warn(`Subscription ID not found: ${subscriptionId}`);
      return false;
    }

    const handlerList = this._handlers.get(subscription.eventType);
    if (handlerList) {
      const index = handlerList.findIndex(h => h.subscriptionId === subscriptionId);
      if (index !== -1) {
        handlerList.splice(index, 1);
        
        // Clean up empty handler lists
        if (handlerList.length === 0) {
          this._handlers.delete(subscription.eventType);
        }
      }
    }

    this._subscriptions.delete(subscriptionId);
    console.debug(`Unsubscribed handler with ID: ${subscriptionId}`);
    return true;
  }

  /**
   * Unsubscribe all subscriptions for a handler
   */
  unsubscribeHandler(handler: IEventHandler): number {
    let removedCount = 0;

    for (const [eventType, handlerList] of this._handlers.entries()) {
      const originalLength = handlerList.length;
      
      // Remove all instances of this handler
      const filteredHandlers = handlerList.filter(h => {
        if (h.handler === handler) {
          this._subscriptions.delete(h.subscriptionId);
          return false;
        }
        return true;
      });

      this._handlers.set(eventType, filteredHandlers);
      removedCount += originalLength - filteredHandlers.length;

      // Clean up empty handler lists
      if (filteredHandlers.length === 0) {
        this._handlers.delete(eventType);
      }
    }

    console.debug(`Removed ${removedCount} subscriptions for handler: ${handler.handlerName}`);
    return removedCount;
  }

  /**
   * Dispatch an event synchronously to all handlers
   */
  async dispatch<T extends IEvent = IEvent>(event: T): Promise<boolean> {
    if (!this._isRunning) {
      console.warn('Cannot dispatch event - dispatcher not running');
      return false;
    }

    const startTime = performance.now();
    let handlersProcessed = 0;

    try {
      // Apply event filtering if enabled
      if (this._config.enableEventFiltering && this._eventFilter.getEnabled()) {
        const filterResult = this._eventFilter.filterEvent(event);
        if (!filterResult.matched) {
          console.debug(`Event ${event.id} filtered out: ${filterResult.reason}`);
          this._statistics.eventsFiltered++;
          return false;
        }
      }

      // Get handlers for this event type
      const handlers = this.getHandlers(event.type);

      if (handlers.length === 0) {
        console.debug(`No handlers found for event type: ${event.type}`);
        return false;
      }

      // Process handlers in priority order
      for (const handlerInfo of handlers) {
        const { handler } = handlerInfo;
        
        if (!handler.canHandle(event)) {
          continue;
        }

        try {
          // Check processing timeout
          const processingStart = performance.now();
          
          const result = await Promise.resolve(handler.handle(event));
          
          const processingTime = performance.now() - processingStart;
          if (processingTime > this._config.maxProcessingTimeMs) {
            console.warn(
              `Handler '${handler.handlerName}' exceeded processing time limit: ${processingTime.toFixed(2)}ms`
            );
          }

          if (result) {
            handlersProcessed++;
          }

        } catch (error) {
          console.error(`Handler '${handler.handlerName}' failed to process event ${event.id}:`, error);

          if (this._config.enableErrorRecovery) {
            event.addProcessingError(`${handler.handlerName}: ${String(error)}`);
            continue;
          } else {
            throw error;
          }
        }
      }

      // Mark event as processed if any handler succeeded
      if (handlersProcessed > 0) {
        event.markProcessed();
      }

      // Send to bridge if enabled
      if (this._bridge && this._config.bridgeEnabled) {
        try {
          await this._bridge.sendEvent(event, 'python');
        } catch (error) {
          console.warn('Failed to send event to bridge:', error);
        }
      }

      // Update statistics
      const processingTime = performance.now() - startTime;
      if (this._config.enableStatistics) {
        this._statistics.eventsDispatched++;
        this._statistics.totalProcessingTime += processingTime;
        this._statistics.averageProcessingTime = 
          this._statistics.totalProcessingTime / this._statistics.eventsDispatched;

        if (handlersProcessed > 0) {
          this._statistics.eventsProcessed++;
        } else {
          this._statistics.eventsFailed++;
        }
      }

      console.debug(
        `Dispatched event ${event.id} to ${handlersProcessed} handlers in ${processingTime.toFixed(2)}ms`
      );

      return handlersProcessed > 0;

    } catch (error) {
      const processingTime = performance.now() - startTime;
      console.error(`Event dispatch failed after ${processingTime.toFixed(2)}ms:`, error);

      if (this._config.enableStatistics) {
        this._statistics.eventsFailed++;
      }

      if (!this._config.enableErrorRecovery) {
        throw error;
      }

      return false;
    }
  }

  /**
   * Queue an event for later processing
   */
  queueEvent(event: IEvent): boolean {
    if (!this._isRunning) {
      console.warn('Cannot queue event - dispatcher not running');
      return false;
    }

    // Apply event filtering if enabled
    if (this._config.enableEventFiltering && this._eventFilter.getEnabled()) {
      const filterResult = this._eventFilter.filterEvent(event);
      if (!filterResult.matched) {
        console.debug(`Event ${event.id} filtered out during queuing: ${filterResult.reason}`);
        this._statistics.eventsFiltered++;
        return false;
      }
    }

    if (this._eventQueue.length >= this._config.maxQueueSize) {
      console.warn(`Event queue full (${this._config.maxQueueSize}), dropping event ${event.id}`);
      return false;
    }

    if (this._config.enablePriorityProcessing) {
      // Use priority queue for priority processing
      const priority = this._eventFilter.getEventPriorityValue ?
        this._eventFilter.getEventPriorityValue(event.priority) : 2;
      this._priorityQueue.enqueue(event, priority);
    } else {
      // Use regular queue
      this._eventQueue.push(event);
    }

    this._statistics.eventsQueued++;
    console.debug(`Queued event ${event.id} (priority: ${this._config.enablePriorityProcessing})`);
    return true;
  }

  /**
   * Process queued events
   */
  async processQueuedEvents(maxEvents?: number): Promise<number> {
    if (!this._isRunning) {
      return 0;
    }

    const totalQueueSize = this._config.enablePriorityProcessing ?
      this._priorityQueue.size() : this._eventQueue.length;

    const batchSize = Math.min(
      maxEvents || this._config.batchSize,
      this._config.batchSize,
      totalQueueSize
    );

    let processedCount = 0;

    for (let i = 0; i < batchSize; i++) {
      let event: IEvent | undefined;
      
      if (this._config.enablePriorityProcessing) {
        event = this._priorityQueue.dequeue();
      } else {
        event = this._eventQueue.shift();
      }
      
      if (!event) break;

      try {
        await this.dispatch(event);
        processedCount++;
      } catch (error) {
        console.error(`Failed to process queued event ${event.id}:`, error);
        if (!this._config.enableErrorRecovery) {
          break;
        }
      }
    }

    if (processedCount > 0) {
      console.debug(`Processed ${processedCount} queued events (priority: ${this._config.enablePriorityProcessing})`);
    }

    return processedCount;
  }

  /**
   * Get all handlers for an event type
   */
  getHandlers(eventType: string): Array<{
    handler: IEventHandler;
    priority: number;
    subscriptionId: string;
  }> {
    return this._handlers.get(eventType) || [];
  }

  /**
   * Get all event types that have subscriptions
   */
  getSubscribedTypes(): string[] {
    return Array.from(this._handlers.keys());
  }

  /**
   * Check if there are handlers for an event type
   */
  hasHandlers(eventType: string): boolean {
    const handlers = this._handlers.get(eventType);
    return handlers !== undefined && handlers.length > 0;
  }

  /**
   * Clear handlers for an event type or all handlers
   */
  clearHandlers(eventType?: string): number {
    let removedCount = 0;

    if (eventType === undefined) {
      // Clear all handlers
      for (const handlerList of this._handlers.values()) {
        removedCount += handlerList.length;
      }
      this._handlers.clear();
      this._subscriptions.clear();
    } else {
      // Clear handlers for specific event type
      const handlerList = this._handlers.get(eventType);
      if (handlerList) {
        removedCount = handlerList.length;
        // Remove subscriptions
        for (const { subscriptionId } of handlerList) {
          this._subscriptions.delete(subscriptionId);
        }
        this._handlers.delete(eventType);
      }
    }

    console.info(`Cleared ${removedCount} handlers`);
    return removedCount;
  }

  /**
   * Get dispatcher statistics
   */
  getStatistics(): IEventDispatcherStatistics {
    const stats = { ...this._statistics };

    // Add runtime statistics
    if (stats.startTime) {
      stats.uptime = Date.now() - stats.startTime;
    }

    stats.isRunning = this._isRunning;

    // Add bridge statistics if available
    if (this._bridge) {
      stats.bridgeStatistics = this._bridge.getStatistics();
    }

    // Add filter statistics if available
    if (this._config.enableEventFiltering) {
      stats.filterStatistics = this._eventFilter.getStatistics();
    }

    return stats;
  }

  /**
   * Set bridge for cross-language communication
   */
  setBridge(bridge: IEventBridge): void {
    this._bridge = bridge;
    
    // Subscribe to bridge events
    this._bridge.subscribeToEvents(['*'], async (event, source) => {
      console.debug(`Received event from bridge (${source}):`, event.type);
      await this.dispatch(event);
      return true;
    });
  }

  /**
   * Start the event dispatcher
   */
  start(): boolean {
    if (this._isRunning) {
      console.warn('Event dispatcher is already running');
      return true;
    }

    try {
      this._isRunning = true;
      this._statistics.startTime = Date.now();

      // Start processing interval for queued events
      if (this._config.enableAsyncProcessing) {
        this._processingInterval = window.setInterval(() => {
          this.processQueuedEvents().catch(error => {
            console.error('Error processing queued events:', error);
          });
        }, 100); // Process every 100ms
      }

      console.info('TypeScript EventDispatcher started successfully');
      return true;

    } catch (error) {
      console.error('Failed to start event dispatcher:', error);
      return false;
    }
  }

  /**
   * Stop the event dispatcher
   */
  stop(): boolean {
    if (!this._isRunning) {
      console.warn('Event dispatcher is not running');
      return true;
    }

    try {
      this._isRunning = false;

      // Clear processing interval
      if (this._processingInterval) {
        clearInterval(this._processingInterval);
        this._processingInterval = undefined;
      }

      console.info('TypeScript EventDispatcher stopped successfully');
      return true;

    } catch (error) {
      console.error('Failed to stop event dispatcher:', error);
      return false;
    }
  }

  /**
   * Check if the dispatcher is running
   */
  isRunning(): boolean {
    return this._isRunning;
  }

  /**
   * Get current queue size
   */
  getQueueSize(): number {
    if (this._config.enablePriorityProcessing) {
      return this._priorityQueue.size();
    }
    return this._eventQueue.length;
  }

  /**
   * Get event filter instance
   */
  getEventFilter(): EventFilter {
    return this._eventFilter;
  }

  /**
   * Enable/disable event filtering
   */
  setEventFilteringEnabled(enabled: boolean): void {
    this._config.enableEventFiltering = enabled;
    this._eventFilter.setEnabled(enabled);
    console.info(`Event filtering ${enabled ? 'enabled' : 'disabled'}`);
  }

  /**
   * Add event filter
   */
  addEventFilter(config: IFilterConfig): boolean {
    return this._eventFilter.addFilter(config);
  }

  /**
   * Remove event filter
   */
  removeEventFilter(name: string): boolean {
    return this._eventFilter.removeFilter(name);
  }

  /**
   * Clear priority queue (for priority processing mode)
   */
  clearPriorityQueue(): void {
    this._priorityQueue.clear();
    console.info('Priority queue cleared');
  }

  /**
   * Get all queued events sorted by priority
   */
  getQueuedEventsByPriority(): IEvent[] {
    if (this._config.enablePriorityProcessing) {
      return this._priorityQueue.getAllItems().map(item => item.item);
    }
    // Since _eventQueue only contains IEvent objects, we can safely cast
    return this._eventFilter.sortEventsByPriority(this._eventQueue) as IEvent[];
  }

  /**
   * String representation
   */
  toString(): string {
    const totalHandlers = Array.from(this._handlers.values())
      .reduce((sum, list) => sum + list.length, 0);
    
    return `EventDispatcher(running=${this._isRunning}, handlers=${totalHandlers}, queue_size=${this._eventQueue.length})`;
  }
}

/**
 * Default configuration factory
 */
export function createDefaultConfig(overrides?: Partial<IEventDispatcherConfig>): IEventDispatcherConfig {
  return {
    maxQueueSize: 10000,
    maxHandlersPerType: 100,
    enableStatistics: true,
    enableErrorRecovery: true,
    maxProcessingTimeMs: 1000,
    enablePriorityProcessing: true,
    enableAsyncProcessing: true,
    workerThreads: 4,
    batchSize: 50,
    bridgeEnabled: false,
    enableEventFiltering: false,
    ...overrides,
  };
}