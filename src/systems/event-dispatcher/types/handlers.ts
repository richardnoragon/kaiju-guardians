/**
 * Event Handler Type Definitions
 * Handler interfaces and types for event processing
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { IEvent } from './events';

/**
 * Event handler function types
 */
export type EventHandler<T extends IEvent = IEvent> = (event: T) => boolean | Promise<boolean>;
export type AsyncEventHandler<T extends IEvent = IEvent> = (event: T) => Promise<boolean>;
export type SyncEventHandler<T extends IEvent = IEvent> = (event: T) => boolean;

/**
 * Event handler interface
 */
export interface IEventHandler<T extends IEvent = IEvent> {
  readonly handlerName: string;
  readonly handledTypes: string[];
  readonly isAsync: boolean;
  readonly priority: number;
  
  canHandle(event: IEvent): boolean;
  handle(event: T): boolean | Promise<boolean>;
  getStatistics(): IHandlerStatistics;
}

/**
 * Handler statistics interface
 */
export interface IHandlerStatistics {
  eventsProcessed: number;
  eventsSucceeded: number;
  eventsFailed: number;
  averageProcessingTime: number;
  totalProcessingTime: number;
  lastProcessedAt?: number;
  errorRate: number;
}

/**
 * Event subscription interface
 */
export interface IEventSubscription {
  readonly id: string;
  readonly eventType: string;
  readonly handler: IEventHandler;
  readonly priority: number;
  readonly createdAt: number;
  
  unsubscribe(): boolean;
}

/**
 * Handler registration options
 */
export interface IHandlerRegistrationOptions {
  priority?: number;
  filter?: (event: IEvent) => boolean;
  transform?: (event: IEvent) => IEvent;
  errorHandler?: (error: Error, event: IEvent) => void;
  timeout?: number;
  retries?: number;
}

/**
 * Event filter interface
 */
export interface IEventFilter {
  readonly name: string;
  filter(event: IEvent): boolean;
}

/**
 * Event transformer interface
 */
export interface IEventTransformer {
  readonly name: string;
  transform(event: IEvent): IEvent;
}

/**
 * Handler decorator interface
 */
export interface IHandlerDecorator {
  readonly name: string;
  decorate(handler: IEventHandler): IEventHandler;
}

/**
 * Middleware interface for event processing
 */
export interface IEventMiddleware {
  readonly name: string;
  readonly priority: number;
  
  execute(
    event: IEvent,
    next: () => boolean | Promise<boolean>
  ): boolean | Promise<boolean>;
}

/**
 * Event handler registry interface
 */
export interface IEventHandlerRegistry {
  register(
    eventType: string,
    handler: IEventHandler,
    options?: IHandlerRegistrationOptions
  ): string;
  
  registerFunction(
    eventType: string,
    handlerFunction: EventHandler,
    handlerName: string,
    options?: IHandlerRegistrationOptions
  ): string;
  
  unregister(subscriptionId: string): boolean;
  unregisterHandler(handler: IEventHandler): number;
  
  getHandlers(eventType: string): IEventHandler[];
  getSubscriptions(): IEventSubscription[];
  
  clear(): void;
  clearEventType(eventType: string): number;
}

/**
 * Base event handler implementation
 */
export abstract class BaseEventHandler<T extends IEvent = IEvent> implements IEventHandler<T> {
  protected _statistics: IHandlerStatistics = {
    eventsProcessed: 0,
    eventsSucceeded: 0,
    eventsFailed: 0,
    averageProcessingTime: 0,
    totalProcessingTime: 0,
    errorRate: 0,
  };

  constructor(
    public readonly handlerName: string,
    public readonly handledTypes: string[],
    public readonly isAsync: boolean = false,
    public readonly priority: number = 0
  ) {}

  canHandle(event: IEvent): boolean {
    return this.handledTypes.includes(event.type);
  }

  async handle(event: T): Promise<boolean> {
    const startTime = performance.now();
    this._statistics.eventsProcessed++;

    try {
      const result = this.isAsync 
        ? await this.processEventAsync(event)
        : this.processEvent(event);
      
      const endTime = performance.now();
      const processingTime = endTime - startTime;
      
      this._statistics.totalProcessingTime += processingTime;
      this._statistics.averageProcessingTime = 
        this._statistics.totalProcessingTime / this._statistics.eventsProcessed;
      this._statistics.lastProcessedAt = Date.now();
      
      if (result) {
        this._statistics.eventsSucceeded++;
      } else {
        this._statistics.eventsFailed++;
      }
      
      this._statistics.errorRate = 
        this._statistics.eventsFailed / this._statistics.eventsProcessed;
      
      return result;
    } catch (error) {
      const endTime = performance.now();
      const processingTime = endTime - startTime;
      
      this._statistics.totalProcessingTime += processingTime;
      this._statistics.averageProcessingTime = 
        this._statistics.totalProcessingTime / this._statistics.eventsProcessed;
      this._statistics.eventsFailed++;
      this._statistics.errorRate = 
        this._statistics.eventsFailed / this._statistics.eventsProcessed;
      
      console.error(`Handler ${this.handlerName} failed to process event:`, error);
      return false;
    }
  }

  getStatistics(): IHandlerStatistics {
    return { ...this._statistics };
  }

  protected abstract processEvent(event: T): boolean;
  
  protected processEventAsync(event: T): Promise<boolean> {
    return Promise.resolve(this.processEvent(event));
  }
}

/**
 * Function-based event handler
 */
export class FunctionEventHandler<T extends IEvent = IEvent> extends BaseEventHandler<T> {
  constructor(
    handlerName: string,
    handledTypes: string[],
    private readonly handlerFunction: EventHandler<T>,
    isAsync: boolean = false,
    priority: number = 0
  ) {
    super(handlerName, handledTypes, isAsync, priority);
  }

  protected processEvent(event: T): boolean {
    const result = this.handlerFunction(event);
    return result instanceof Promise ? false : result;
  }

  protected async processEventAsync(event: T): Promise<boolean> {
    const result = this.handlerFunction(event);
    return result instanceof Promise ? await result : result;
  }
}

/**
 * Decorators for handlers
 */
export function EventHandlerDecorator(eventTypes: string[], options?: IHandlerRegistrationOptions) {
  return function <T extends new (...args: any[]) => any>(constructor: T) {
    return class extends constructor {
      public readonly handledTypes = eventTypes;
      public readonly priority = options?.priority ?? 0;
      public readonly handlerName = constructor.name;
    };
  };
}

/**
 * Method decorator for event handlers
 */
export function HandleEvent(eventType: string, options?: IHandlerRegistrationOptions) {
  return function (target: any, propertyKey: string, descriptor: PropertyDescriptor) {
    if (!target._eventHandlers) {
      target._eventHandlers = [];
    }
    
    target._eventHandlers.push({
      eventType,
      methodName: propertyKey,
      priority: options?.priority ?? 0,
      filter: options?.filter,
      transform: options?.transform,
    });
  };
}

/**
 * Utility functions
 */
export function createHandler<T extends IEvent = IEvent>(
  handlerName: string,
  eventTypes: string[],
  handlerFunction: EventHandler<T>,
  options?: IHandlerRegistrationOptions
): IEventHandler<T> {
  const isAsync = handlerFunction.constructor.name === 'AsyncFunction' ||
    handlerFunction.toString().includes('async ');
  
  return new FunctionEventHandler(
    handlerName,
    eventTypes,
    handlerFunction,
    isAsync,
    options?.priority ?? 0
  );
}

export function isAsyncHandler(handler: EventHandler): boolean {
  return handler.constructor.name === 'AsyncFunction' ||
    handler.toString().includes('async ');
}

/**
 * Handler composition utilities
 */
export function composeHandlers<T extends IEvent = IEvent>(
  ...handlers: EventHandler<T>[]
): EventHandler<T> {
  return async (event: T): Promise<boolean> => {
    for (const handler of handlers) {
      const result = await Promise.resolve(handler(event));
      if (!result) {
        return false;
      }
    }
    return true;
  };
}

export function withFilter<T extends IEvent = IEvent>(
  handler: EventHandler<T>,
  filter: (event: T) => boolean
): EventHandler<T> {
  return async (event: T): Promise<boolean> => {
    if (!filter(event)) {
      return true; // Skip but don't fail
    }
    return await Promise.resolve(handler(event));
  };
}

export function withTransform<T extends IEvent = IEvent>(
  handler: EventHandler<T>,
  transform: (event: T) => T
): EventHandler<T> {
  return async (event: T): Promise<boolean> => {
    const transformedEvent = transform(event);
    return await Promise.resolve(handler(transformedEvent));
  };
}

export function withRetry<T extends IEvent = IEvent>(
  handler: EventHandler<T>,
  maxRetries: number = 3,
  delay: number = 1000
): EventHandler<T> {
  return async (event: T): Promise<boolean> => {
    let lastError: Error | null = null;
    
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      try {
        const result = await Promise.resolve(handler(event));
        if (result) {
          return true;
        }
      } catch (error) {
        lastError = error as Error;
        if (attempt < maxRetries) {
          await new Promise(resolve => setTimeout(resolve, delay * Math.pow(2, attempt)));
        }
      }
    }
    
    if (lastError) {
      throw lastError;
    }
    return false;
  };
}

/**
 * Performance monitoring for handlers
 */
export interface IHandlerPerformanceMonitor {
  onHandlerStart(handlerName: string, event: IEvent): void;
  onHandlerComplete(handlerName: string, event: IEvent, duration: number, success: boolean): void;
  onHandlerError(handlerName: string, event: IEvent, error: Error): void;
  getStatistics(handlerName?: string): IHandlerStatistics | Record<string, IHandlerStatistics>;
}

export class HandlerPerformanceMonitor implements IHandlerPerformanceMonitor {
  private readonly _statistics = new Map<string, IHandlerStatistics>();

  onHandlerStart(handlerName: string, event: IEvent): void {
    if (!this._statistics.has(handlerName)) {
      this._statistics.set(handlerName, {
        eventsProcessed: 0,
        eventsSucceeded: 0,
        eventsFailed: 0,
        averageProcessingTime: 0,
        totalProcessingTime: 0,
        errorRate: 0,
      });
    }
  }

  onHandlerComplete(handlerName: string, event: IEvent, duration: number, success: boolean): void {
    const stats = this._statistics.get(handlerName);
    if (!stats) return;

    stats.eventsProcessed++;
    stats.totalProcessingTime += duration;
    stats.averageProcessingTime = stats.totalProcessingTime / stats.eventsProcessed;
    stats.lastProcessedAt = Date.now();

    if (success) {
      stats.eventsSucceeded++;
    } else {
      stats.eventsFailed++;
    }

    stats.errorRate = stats.eventsFailed / stats.eventsProcessed;
  }

  onHandlerError(handlerName: string, event: IEvent, error: Error): void {
    const stats = this._statistics.get(handlerName);
    if (!stats) return;

    stats.eventsFailed++;
    stats.errorRate = stats.eventsFailed / stats.eventsProcessed;
  }

  getStatistics(handlerName?: string): IHandlerStatistics | Record<string, IHandlerStatistics> {
    if (handlerName) {
      return this._statistics.get(handlerName) || {
        eventsProcessed: 0,
        eventsSucceeded: 0,
        eventsFailed: 0,
        averageProcessingTime: 0,
        totalProcessingTime: 0,
        errorRate: 0,
      };
    }

    const result: Record<string, IHandlerStatistics> = {};
    for (const [name, stats] of this._statistics.entries()) {
      result[name] = { ...stats };
    }
    return result;
  }
}