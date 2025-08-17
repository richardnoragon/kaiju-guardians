/**
 * Event Filter System
 * Advanced filtering and priority-based processing for events
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { EventPriority, IEvent, IUniversalEvent } from '../types/events';

/**
 * Filter criteria for events
 */
export interface IEventFilterCriteria {
  types?: string[];
  priorities?: EventPriority[];
  sources?: string[]; // Only applies to IUniversalEvent
  minPriority?: EventPriority;
  maxPriority?: EventPriority;
  includeData?: Record<string, any>; // Applies to both IEvent and IUniversalEvent
  excludeData?: Record<string, any>; // Applies to both IEvent and IUniversalEvent
  includeMetadata?: Record<string, any>; // Only applies to IUniversalEvent
  excludeMetadata?: Record<string, any>; // Only applies to IUniversalEvent
  timeRange?: {
    start?: Date;
    end?: Date;
  };
  customFilter?: (event: IEvent | IUniversalEvent) => boolean;
}

/**
 * Filter result with metadata
 */
export interface IFilterResult {
  event: IEvent | IUniversalEvent;
  matched: boolean;
  reason?: string;
  priority: number;
}

/**
 * Filter configuration
 */
export interface IFilterConfig {
  name: string;
  criteria: IEventFilterCriteria;
  enabled: boolean;
  priority: number;
  description?: string;
}

/**
 * Priority queue for events
 */
export interface IPriorityQueue<T> {
  enqueue(item: T, priority: number): void;
  dequeue(): T | undefined;
  peek(): T | undefined;
  size(): number;
  clear(): void;
  isEmpty(): boolean;
}

/**
 * Priority queue implementation
 */
export class PriorityQueue<T> implements IPriorityQueue<T> {
  private items: Array<{ item: T; priority: number }> = [];

  enqueue(item: T, priority: number): void {
    const queueItem = { item, priority };
    let added = false;

    for (let i = 0; i < this.items.length; i++) {
      if (queueItem.priority > this.items[i].priority) {
        this.items.splice(i, 0, queueItem);
        added = true;
        break;
      }
    }

    if (!added) {
      this.items.push(queueItem);
    }
  }

  dequeue(): T | undefined {
    const item = this.items.shift();
    return item?.item;
  }

  peek(): T | undefined {
    return this.items[0]?.item;
  }

  size(): number {
    return this.items.length;
  }

  clear(): void {
    this.items = [];
  }

  isEmpty(): boolean {
    return this.items.length === 0;
  }

  getAllItems(): Array<{ item: T; priority: number }> {
    return [...this.items];
  }
}

/**
 * Event filter implementation
 */
export class EventFilter {
  private filters: Map<string, IFilterConfig> = new Map();
  private isEnabled = true;

  constructor() {
    console.log('EventFilter initialized');
  }

  /**
   * Add a filter
   */
  addFilter(config: IFilterConfig): boolean {
    if (this.filters.has(config.name)) {
      console.warn(`Filter '${config.name}' already exists`);
      return false;
    }

    this.filters.set(config.name, { ...config });
    console.info(`Added filter: ${config.name}`);
    return true;
  }

  /**
   * Remove a filter
   */
  removeFilter(name: string): boolean {
    const removed = this.filters.delete(name);
    if (removed) {
      console.info(`Removed filter: ${name}`);
    }
    return removed;
  }

  /**
   * Update a filter
   */
  updateFilter(name: string, updates: Partial<IFilterConfig>): boolean {
    const filter = this.filters.get(name);
    if (!filter) {
      return false;
    }

    this.filters.set(name, { ...filter, ...updates });
    console.info(`Updated filter: ${name}`);
    return true;
  }

  /**
   * Enable/disable a filter
   */
  setFilterEnabled(name: string, enabled: boolean): boolean {
    return this.updateFilter(name, { enabled });
  }

  /**
   * Get all filters
   */
  getFilters(): IFilterConfig[] {
    return Array.from(this.filters.values());
  }

  /**
   * Get filter by name
   */
  getFilter(name: string): IFilterConfig | undefined {
    return this.filters.get(name);
  }

  /**
   * Filter a single event
   */
  filterEvent(event: IEvent | IUniversalEvent): IFilterResult {
    if (!this.isEnabled) {
      return {
        event,
        matched: true,
        reason: 'Filtering disabled',
        priority: this.getEventPriorityValue(event.priority),
      };
    }

    // Apply all enabled filters
    for (const filter of this.filters.values()) {
      if (!filter.enabled) {
        continue;
      }

      const result = this.applyFilter(event, filter.criteria);
      if (!result.matched) {
        return {
          event,
          matched: false,
          reason: result.reason || `Filtered by: ${filter.name}`,
          priority: this.getEventPriorityValue(event.priority),
        };
      }
    }

    return {
      event,
      matched: true,
      reason: 'Passed all filters',
      priority: this.getEventPriorityValue(event.priority),
    };
  }

  /**
   * Filter multiple events
   */
  filterEvents(events: (IEvent | IUniversalEvent)[]): IFilterResult[] {
    return events.map(event => this.filterEvent(event));
  }

  /**
   * Get filtered events that passed all filters
   */
  getFilteredEvents(events: (IEvent | IUniversalEvent)[]): (IEvent | IUniversalEvent)[] {
    return this.filterEvents(events)
      .filter(result => result.matched)
      .map(result => result.event);
  }

  /**
   * Sort events by priority
   */
  sortEventsByPriority(events: (IEvent | IUniversalEvent)[], descending = true): (IEvent | IUniversalEvent)[] {
    return [...events].sort((a, b) => {
      const priorityA = this.getEventPriorityValue(a.priority);
      const priorityB = this.getEventPriorityValue(b.priority);
      return descending ? priorityB - priorityA : priorityA - priorityB;
    });
  }

  /**
   * Create priority queue from events
   */
  createPriorityQueue(events: (IEvent | IUniversalEvent)[]): PriorityQueue<IEvent | IUniversalEvent> {
    const queue = new PriorityQueue<IEvent | IUniversalEvent>();
    
    for (const event of events) {
      const priority = this.getEventPriorityValue(event.priority);
      queue.enqueue(event, priority);
    }

    return queue;
  }

  /**
   * Enable/disable entire filter system
   */
  setEnabled(enabled: boolean): void {
    this.isEnabled = enabled;
    console.info(`EventFilter ${enabled ? 'enabled' : 'disabled'}`);
  }

  /**
   * Check if filter system is enabled
   */
  getEnabled(): boolean {
    return this.isEnabled;
  }

  /**
   * Clear all filters
   */
  clearFilters(): void {
    this.filters.clear();
    console.info('All filters cleared');
  }

  /**
   * Get filter statistics
   */
  getStatistics(): {
    totalFilters: number;
    enabledFilters: number;
    disabledFilters: number;
    filterNames: string[];
    systemEnabled: boolean;
  } {
    const enabledFilters = Array.from(this.filters.values()).filter(f => f.enabled);
    
    return {
      totalFilters: this.filters.size,
      enabledFilters: enabledFilters.length,
      disabledFilters: this.filters.size - enabledFilters.length,
      filterNames: Array.from(this.filters.keys()),
      systemEnabled: this.isEnabled,
    };
  }

  /**
   * Apply a single filter criteria to an event
   */
  private applyFilter(event: IEvent | IUniversalEvent, criteria: IEventFilterCriteria): { matched: boolean; reason?: string } {
    // Check event types
    if (criteria.types && criteria.types.length > 0) {
      if (!criteria.types.includes(event.type)) {
        return { matched: false, reason: `Event type '${event.type}' not in allowed types` };
      }
    }

    // Check priorities
    if (criteria.priorities && criteria.priorities.length > 0) {
      if (!criteria.priorities.includes(event.priority)) {
        return { matched: false, reason: `Event priority '${event.priority}' not in allowed priorities` };
      }
    }

    // Check sources (only for IUniversalEvent)
    if (criteria.sources && criteria.sources.length > 0) {
      const universalEvent = event as IUniversalEvent;
      if (!universalEvent.source || !criteria.sources.includes(universalEvent.source)) {
        return { matched: false, reason: `Event source '${universalEvent.source || 'undefined'}' not in allowed sources` };
      }
    }

    // Check minimum priority
    if (criteria.minPriority !== undefined) {
      const eventPriorityValue = this.getEventPriorityValue(event.priority);
      const minPriorityValue = this.getEventPriorityValue(criteria.minPriority);
      if (eventPriorityValue < minPriorityValue) {
        return { matched: false, reason: `Event priority below minimum: ${criteria.minPriority}` };
      }
    }

    // Check maximum priority
    if (criteria.maxPriority !== undefined) {
      const eventPriorityValue = this.getEventPriorityValue(event.priority);
      const maxPriorityValue = this.getEventPriorityValue(criteria.maxPriority);
      if (eventPriorityValue > maxPriorityValue) {
        return { matched: false, reason: `Event priority above maximum: ${criteria.maxPriority}` };
      }
    }

    // Check include data (applies to both IEvent and IUniversalEvent)
    if (criteria.includeData) {
      for (const [key, value] of Object.entries(criteria.includeData)) {
        if (!event.data || event.data[key] !== value) {
          return { matched: false, reason: `Required data ${key}=${value} not found` };
        }
      }
    }

    // Check exclude data (applies to both IEvent and IUniversalEvent)
    if (criteria.excludeData) {
      for (const [key, value] of Object.entries(criteria.excludeData)) {
        if (event.data && event.data[key] === value) {
          return { matched: false, reason: `Excluded data ${key}=${value} found` };
        }
      }
    }

    // Check include metadata (only for IUniversalEvent)
    if (criteria.includeMetadata) {
      const universalEvent = event as IUniversalEvent;
      if (!universalEvent.metadata) {
        return { matched: false, reason: `Event does not have metadata (not IUniversalEvent)` };
      }
      for (const [key, value] of Object.entries(criteria.includeMetadata)) {
        if (universalEvent.metadata[key] !== value) {
          return { matched: false, reason: `Required metadata ${key}=${value} not found` };
        }
      }
    }

    // Check exclude metadata (only for IUniversalEvent)
    if (criteria.excludeMetadata) {
      const universalEvent = event as IUniversalEvent;
      if (universalEvent.metadata) {
        for (const [key, value] of Object.entries(criteria.excludeMetadata)) {
          if (universalEvent.metadata[key] === value) {
            return { matched: false, reason: `Excluded metadata ${key}=${value} found` };
          }
        }
      }
    }

    // Check time range
    if (criteria.timeRange) {
      const eventTime = new Date(event.timestamp);
      
      if (criteria.timeRange.start && eventTime < criteria.timeRange.start) {
        return { matched: false, reason: `Event timestamp before range start` };
      }
      
      if (criteria.timeRange.end && eventTime > criteria.timeRange.end) {
        return { matched: false, reason: `Event timestamp after range end` };
      }
    }

    // Apply custom filter
    if (criteria.customFilter) {
      try {
        if (!criteria.customFilter(event)) {
          return { matched: false, reason: 'Custom filter rejected event' };
        }
      } catch (error) {
        console.error('Custom filter error:', error);
        return { matched: false, reason: 'Custom filter error' };
      }
    }

    return { matched: true };
  }

  /**
   * Convert priority enum to numeric value
   */
  getEventPriorityValue(priority: EventPriority): number {
    switch (priority) {
      case EventPriority.CRITICAL:
        return 4;
      case EventPriority.HIGH:
        return 3;
      case EventPriority.NORMAL:
        return 2;
      case EventPriority.LOW:
        return 1;
      default:
        return 2; // Default to NORMAL
    }
  }
}

/**
 * Create pre-configured filters for common use cases
 */
export class FilterPresets {
  /**
   * Filter for critical events only
   */
  static createCriticalOnlyFilter(): IFilterConfig {
    return {
      name: 'critical-only',
      criteria: {
        priorities: [EventPriority.CRITICAL],
      },
      enabled: true,
      priority: 100,
      description: 'Only allow critical priority events',
    };
  }

  /**
   * Filter for high priority and above
   */
  static createHighPriorityFilter(): IFilterConfig {
    return {
      name: 'high-priority',
      criteria: {
        minPriority: EventPriority.HIGH,
      },
      enabled: true,
      priority: 90,
      description: 'Allow high and critical priority events',
    };
  }

  /**
   * Filter for specific event types
   */
  static createTypeFilter(types: string[], name = 'type-filter'): IFilterConfig {
    return {
      name,
      criteria: {
        types,
      },
      enabled: true,
      priority: 80,
      description: `Allow only events of types: ${types.join(', ')}`,
    };
  }

  /**
   * Filter for specific sources
   */
  static createSourceFilter(sources: string[], name = 'source-filter'): IFilterConfig {
    return {
      name,
      criteria: {
        sources,
      },
      enabled: true,
      priority: 70,
      description: `Allow only events from sources: ${sources.join(', ')}`,
    };
  }

  /**
   * Filter for time range
   */
  static createTimeRangeFilter(start?: Date, end?: Date, name = 'time-range'): IFilterConfig {
    return {
      name,
      criteria: {
        timeRange: { start, end },
      },
      enabled: true,
      priority: 60,
      description: `Filter events by time range: ${start?.toISOString()} to ${end?.toISOString()}`,
    };
  }

  /**
   * Get all preset filters
   */
  static getAllPresets(): IFilterConfig[] {
    return [
      FilterPresets.createCriticalOnlyFilter(),
      FilterPresets.createHighPriorityFilter(),
      FilterPresets.createTypeFilter(['game-event', 'system-event']),
      FilterPresets.createSourceFilter(['python-backend', 'typescript-frontend']),
    ];
  }
}

/**
 * Default event filter instance
 */
export const defaultEventFilter = new EventFilter();


