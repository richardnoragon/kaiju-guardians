/**
 * Event System Performance Metrics
 * Comprehensive performance monitoring for hybrid event system
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { BridgeProtocol, BridgeState } from '../types/bridge';
import { IEvent, IUniversalEvent } from '../types/events';

/**
 * Performance metric data point
 */
export interface IMetricDataPoint {
  timestamp: number;
  value: number;
  metadata?: Record<string, any>;
}

/**
 * Performance statistics summary
 */
export interface IPerformanceStats {
  min: number;
  max: number;
  average: number;
  median: number;
  p95: number;
  p99: number;
  stdDev: number;
  count: number;
  sum: number;
}

/**
 * Event processing metrics
 */
export interface IEventProcessingMetrics {
  dispatchLatency: IPerformanceStats;
  handlerExecutionTime: IPerformanceStats;
  queueWaitTime: IPerformanceStats;
  bridgeLatency: IPerformanceStats;
  serialization: IPerformanceStats;
  deserialization: IPerformanceStats;
}

/**
 * System resource metrics
 */
export interface ISystemResourceMetrics {
  memoryUsage: {
    heapUsed: number;
    heapTotal: number;
    external: number;
    eventQueueSize: number;
    handlerCount: number;
  };
  cpuUsage: {
    eventLoopLag: number;
    gcTime: number;
  };
  throughput: {
    eventsPerSecond: number;
    bytesPerSecond: number;
    messagesPerSecond: number;
  };
}

/**
 * Bridge communication metrics
 */
export interface IBridgeMetrics {
  protocol: BridgeProtocol;
  state: BridgeState;
  connectionLatency: IPerformanceStats;
  messageLatency: IPerformanceStats;
  throughput: {
    sent: number;
    received: number;
    failed: number;
    reconnects: number;
  };
  compression: {
    enabled: boolean;
    ratio: number;
    sizeBefore: number;
    sizeAfter: number;
  };
}

/**
 * Complete metrics snapshot
 */
export interface IMetricsSnapshot {
  timestamp: number;
  uptime: number;
  eventProcessing: IEventProcessingMetrics;
  systemResources: ISystemResourceMetrics;
  bridge: IBridgeMetrics;
  counters: {
    eventsDispatched: number;
    eventsProcessed: number;
    eventsFailed: number;
    eventsFiltered: number;
    handlersRegistered: number;
    bridgeMessages: number;
  };
  errors: {
    handlerErrors: number;
    bridgeErrors: number;
    systemErrors: number;
    lastErrors: Array<{
      timestamp: number;
      type: string;
      message: string;
      stack?: string;
    }>;
  };
}

/**
 * Performance metric tracker
 */
export class MetricTracker {
  private dataPoints: IMetricDataPoint[] = [];
  private maxDataPoints: number;

  constructor(maxDataPoints = 1000) {
    this.maxDataPoints = maxDataPoints;
  }

  /**
   * Add a new data point
   */
  addDataPoint(value: number, metadata?: Record<string, any>): void {
    const dataPoint: IMetricDataPoint = {
      timestamp: Date.now(),
      value,
      metadata,
    };

    this.dataPoints.push(dataPoint);

    // Keep only the most recent data points
    if (this.dataPoints.length > this.maxDataPoints) {
      this.dataPoints.shift();
    }
  }

  /**
   * Get performance statistics
   */
  getStats(): IPerformanceStats {
    if (this.dataPoints.length === 0) {
      return {
        min: 0,
        max: 0,
        average: 0,
        median: 0,
        p95: 0,
        p99: 0,
        stdDev: 0,
        count: 0,
        sum: 0,
      };
    }

    const values = this.dataPoints.map(dp => dp.value).sort((a, b) => a - b);
    const count = values.length;
    const sum = values.reduce((a, b) => a + b, 0);
    const average = sum / count;

    // Calculate standard deviation
    const variance = values.reduce((acc, val) => acc + Math.pow(val - average, 2), 0) / count;
    const stdDev = Math.sqrt(variance);

    return {
      min: values[0],
      max: values[count - 1],
      average,
      median: this.percentile(values, 50),
      p95: this.percentile(values, 95),
      p99: this.percentile(values, 99),
      stdDev,
      count,
      sum,
    };
  }

  /**
   * Calculate percentile
   */
  private percentile(sortedValues: number[], p: number): number {
    if (sortedValues.length === 0) return 0;
    
    const index = (p / 100) * (sortedValues.length - 1);
    
    if (Number.isInteger(index)) {
      return sortedValues[index];
    }
    
    const lower = Math.floor(index);
    const upper = Math.ceil(index);
    const weight = index - lower;
    
    return sortedValues[lower] * (1 - weight) + sortedValues[upper] * weight;
  }

  /**
   * Get recent data points
   */
  getRecentDataPoints(count?: number): IMetricDataPoint[] {
    const numPoints = count || this.dataPoints.length;
    return this.dataPoints.slice(-numPoints);
  }

  /**
   * Clear all data points
   */
  clear(): void {
    this.dataPoints = [];
  }

  /**
   * Get data points within time range
   */
  getDataPointsInRange(startTime: number, endTime: number): IMetricDataPoint[] {
    return this.dataPoints.filter(
      dp => dp.timestamp >= startTime && dp.timestamp <= endTime
    );
  }
}

/**
 * Event system performance metrics collector
 */
export class EventMetrics {
  private startTime = Date.now();
  private isEnabled = true;

  // Metric trackers
  private dispatchLatency = new MetricTracker();
  private handlerExecutionTime = new MetricTracker();
  private queueWaitTime = new MetricTracker();
  private bridgeLatency = new MetricTracker();
  private serializationTime = new MetricTracker();
  private deserializationTime = new MetricTracker();
  private connectionLatency = new MetricTracker();
  private messageLatency = new MetricTracker();

  // Counters
  private counters = {
    eventsDispatched: 0,
    eventsProcessed: 0,
    eventsFailed: 0,
    eventsFiltered: 0,
    handlersRegistered: 0,
    bridgeMessages: 0,
    handlerErrors: 0,
    bridgeErrors: 0,
    systemErrors: 0,
  };

  // Error tracking
  private recentErrors: Array<{
    timestamp: number;
    type: string;
    message: string;
    stack?: string;
  }> = [];

  // Bridge metrics
  private bridgeMetrics: Partial<IBridgeMetrics> = {};

  constructor() {
    console.log('EventMetrics initialized');
  }

  /**
   * Enable/disable metrics collection
   */
  setEnabled(enabled: boolean): void {
    this.isEnabled = enabled;
    console.info(`Event metrics ${enabled ? 'enabled' : 'disabled'}`);
  }

  /**
   * Check if metrics are enabled
   */
  getEnabled(): boolean {
    return this.isEnabled;
  }

  /**
   * Record event dispatch latency
   */
  recordDispatchLatency(latencyMs: number, event?: IEvent | IUniversalEvent): void {
    if (!this.isEnabled) return;
    
    this.dispatchLatency.addDataPoint(latencyMs, {
      eventType: event?.type,
      priority: event?.priority,
    });
    this.counters.eventsDispatched++;
  }

  /**
   * Record handler execution time
   */
  recordHandlerExecutionTime(timeMs: number, handlerName: string, eventType: string): void {
    if (!this.isEnabled) return;
    
    this.handlerExecutionTime.addDataPoint(timeMs, {
      handlerName,
      eventType,
    });
  }

  /**
   * Record queue wait time
   */
  recordQueueWaitTime(timeMs: number, eventType?: string): void {
    if (!this.isEnabled) return;
    
    this.queueWaitTime.addDataPoint(timeMs, {
      eventType,
    });
  }

  /**
   * Record bridge communication latency
   */
  recordBridgeLatency(latencyMs: number, direction: 'send' | 'receive', protocol?: BridgeProtocol): void {
    if (!this.isEnabled) return;
    
    this.bridgeLatency.addDataPoint(latencyMs, {
      direction,
      protocol,
    });
    this.counters.bridgeMessages++;
  }

  /**
   * Record serialization time
   */
  recordSerializationTime(timeMs: number, dataSize: number): void {
    if (!this.isEnabled) return;
    
    this.serializationTime.addDataPoint(timeMs, {
      dataSize,
    });
  }

  /**
   * Record deserialization time
   */
  recordDeserializationTime(timeMs: number, dataSize: number): void {
    if (!this.isEnabled) return;
    
    this.deserializationTime.addDataPoint(timeMs, {
      dataSize,
    });
  }

  /**
   * Record connection latency
   */
  recordConnectionLatency(latencyMs: number, protocol?: BridgeProtocol): void {
    if (!this.isEnabled) return;
    
    this.connectionLatency.addDataPoint(latencyMs, {
      protocol,
    });
  }

  /**
   * Record message latency
   */
  recordMessageLatency(latencyMs: number, messageType?: string): void {
    if (!this.isEnabled) return;
    
    this.messageLatency.addDataPoint(latencyMs, {
      messageType,
    });
  }

  /**
   * Increment counter
   */
  incrementCounter(counterName: keyof typeof this.counters): void {
    if (!this.isEnabled) return;
    
    this.counters[counterName]++;
  }

  /**
   * Record error
   */
  recordError(type: 'handler' | 'bridge' | 'system', message: string, stack?: string): void {
    if (!this.isEnabled) return;
    
    const error = {
      timestamp: Date.now(),
      type,
      message,
      stack,
    };

    this.recentErrors.push(error);
    
    // Keep only recent errors (last 100)
    if (this.recentErrors.length > 100) {
      this.recentErrors.shift();
    }

    // Update counter
    switch (type) {
      case 'handler':
        this.counters.handlerErrors++;
        break;
      case 'bridge':
        this.counters.bridgeErrors++;
        break;
      case 'system':
        this.counters.systemErrors++;
        break;
    }
  }

  /**
   * Update bridge metrics
   */
  updateBridgeMetrics(metrics: Partial<IBridgeMetrics>): void {
    if (!this.isEnabled) return;
    
    this.bridgeMetrics = { ...this.bridgeMetrics, ...metrics };
  }

  /**
   * Get current system resource metrics
   */
  getSystemResourceMetrics(): ISystemResourceMetrics {
    const memInfo = this.getMemoryInfo();
    const cpuInfo = this.getCPUInfo();
    
    return {
      memoryUsage: {
        heapUsed: memInfo.heapUsed,
        heapTotal: memInfo.heapTotal,
        external: memInfo.external,
        eventQueueSize: 0, // Will be set by EventDispatcher
        handlerCount: 0, // Will be set by EventDispatcher
      },
      cpuUsage: {
        eventLoopLag: cpuInfo.eventLoopLag,
        gcTime: cpuInfo.gcTime,
      },
      throughput: this.calculateThroughput(),
    };
  }

  /**
   * Get complete metrics snapshot
   */
  getSnapshot(): IMetricsSnapshot {
    const now = Date.now();
    
    return {
      timestamp: now,
      uptime: now - this.startTime,
      eventProcessing: {
        dispatchLatency: this.dispatchLatency.getStats(),
        handlerExecutionTime: this.handlerExecutionTime.getStats(),
        queueWaitTime: this.queueWaitTime.getStats(),
        bridgeLatency: this.bridgeLatency.getStats(),
        serialization: this.serializationTime.getStats(),
        deserialization: this.deserializationTime.getStats(),
      },
      systemResources: this.getSystemResourceMetrics(),
      bridge: {
        protocol: BridgeProtocol.WEBSOCKET,
        state: BridgeState.CONNECTED,
        connectionLatency: this.connectionLatency.getStats(),
        messageLatency: this.messageLatency.getStats(),
        throughput: {
          sent: 0,
          received: 0,
          failed: 0,
          reconnects: 0,
        },
        compression: {
          enabled: false,
          ratio: 1.0,
          sizeBefore: 0,
          sizeAfter: 0,
        },
        ...this.bridgeMetrics,
      } as IBridgeMetrics,
      counters: { ...this.counters },
      errors: {
        handlerErrors: this.counters.handlerErrors,
        bridgeErrors: this.counters.bridgeErrors,
        systemErrors: this.counters.systemErrors,
        lastErrors: [...this.recentErrors],
      },
    };
  }

  /**
   * Reset all metrics
   */
  reset(): void {
    this.startTime = Date.now();
    
    // Clear trackers
    this.dispatchLatency.clear();
    this.handlerExecutionTime.clear();
    this.queueWaitTime.clear();
    this.bridgeLatency.clear();
    this.serializationTime.clear();
    this.deserializationTime.clear();
    this.connectionLatency.clear();
    this.messageLatency.clear();
    
    // Reset counters
    Object.keys(this.counters).forEach(key => {
      (this.counters as any)[key] = 0;
    });
    
    // Clear errors
    this.recentErrors = [];
    this.bridgeMetrics = {};
    
    console.info('Event metrics reset');
  }

  /**
   * Get memory information
   */
  private getMemoryInfo(): { heapUsed: number; heapTotal: number; external: number } {
    // Node.js environment
    if (typeof globalThis !== 'undefined' &&
        (globalThis as any).process &&
        (globalThis as any).process.memoryUsage) {
      const memUsage = (globalThis as any).process.memoryUsage();
      return {
        heapUsed: memUsage.heapUsed,
        heapTotal: memUsage.heapTotal,
        external: memUsage.external,
      };
    }
    
    // Browser fallback
    if ('memory' in performance) {
      const mem = (performance as any).memory;
      return {
        heapUsed: mem.usedJSHeapSize || 0,
        heapTotal: mem.totalJSHeapSize || 0,
        external: 0,
      };
    }
    
    return { heapUsed: 0, heapTotal: 0, external: 0 };
  }

  /**
   * Get CPU information
   */
  private getCPUInfo(): { eventLoopLag: number; gcTime: number } {
    // This would require additional libraries in a real implementation
    // For now, return placeholder values
    return {
      eventLoopLag: 0,
      gcTime: 0,
    };
  }

  /**
   * Calculate throughput metrics
   */
  private calculateThroughput(): { eventsPerSecond: number; bytesPerSecond: number; messagesPerSecond: number } {
    const uptimeSeconds = (Date.now() - this.startTime) / 1000;
    
    if (uptimeSeconds === 0) {
      return { eventsPerSecond: 0, bytesPerSecond: 0, messagesPerSecond: 0 };
    }
    
    return {
      eventsPerSecond: this.counters.eventsDispatched / uptimeSeconds,
      bytesPerSecond: 0, // Would need to track data sizes
      messagesPerSecond: this.counters.bridgeMessages / uptimeSeconds,
    };
  }

  /**
   * Export metrics to JSON
   */
  exportMetrics(): string {
    return JSON.stringify(this.getSnapshot(), null, 2);
  }

  /**
   * Get performance report
   */
  getPerformanceReport(): string {
    const snapshot = this.getSnapshot();
    const uptime = Math.round(snapshot.uptime / 1000);
    
    let report = `Event System Performance Report\n`;
    report += `================================\n`;
    report += `Uptime: ${uptime}s\n`;
    report += `Events Dispatched: ${snapshot.counters.eventsDispatched}\n`;
    report += `Events Processed: ${snapshot.counters.eventsProcessed}\n`;
    report += `Events Failed: ${snapshot.counters.eventsFailed}\n`;
    report += `Events Filtered: ${snapshot.counters.eventsFiltered}\n`;
    report += `\nPerformance:\n`;
    report += `  Dispatch Latency: ${snapshot.eventProcessing.dispatchLatency.average.toFixed(2)}ms avg\n`;
    report += `  Handler Execution: ${snapshot.eventProcessing.handlerExecutionTime.average.toFixed(2)}ms avg\n`;
    report += `  Bridge Latency: ${snapshot.eventProcessing.bridgeLatency.average.toFixed(2)}ms avg\n`;
    report += `\nThroughput:\n`;
    report += `  Events/sec: ${snapshot.systemResources.throughput.eventsPerSecond.toFixed(2)}\n`;
    report += `  Messages/sec: ${snapshot.systemResources.throughput.messagesPerSecond.toFixed(2)}\n`;
    report += `\nErrors:\n`;
    report += `  Handler Errors: ${snapshot.errors.handlerErrors}\n`;
    report += `  Bridge Errors: ${snapshot.errors.bridgeErrors}\n`;
    report += `  System Errors: ${snapshot.errors.systemErrors}\n`;
    
    return report;
  }
}

/**
 * Performance profiler for timing operations
 */
export class PerformanceProfiler {
  private startTime: number;
  private label: string;
  private metrics?: EventMetrics;

  constructor(label: string, metrics?: EventMetrics) {
    this.label = label;
    this.metrics = metrics;
    this.startTime = performance.now();
  }

  /**
   * End profiling and record result
   */
  end(): number {
    const duration = performance.now() - this.startTime;
    
    if (this.metrics) {
      // Record based on label type
      if (this.label.includes('dispatch')) {
        this.metrics.recordDispatchLatency(duration);
      } else if (this.label.includes('handler')) {
        this.metrics.recordHandlerExecutionTime(duration, this.label, 'unknown');
      } else if (this.label.includes('bridge')) {
        this.metrics.recordBridgeLatency(duration, 'send');
      } else if (this.label.includes('serialize')) {
        this.metrics.recordSerializationTime(duration, 0);
      } else if (this.label.includes('deserialize')) {
        this.metrics.recordDeserializationTime(duration, 0);
      }
    }
    
    console.debug(`[PERF] ${this.label}: ${duration.toFixed(2)}ms`);
    return duration;
  }

  /**
   * Get elapsed time without ending
   */
  getElapsed(): number {
    return performance.now() - this.startTime;
  }
}

/**
 * Create a performance profiler
 */
export function createProfiler(label: string, metrics?: EventMetrics): PerformanceProfiler {
  return new PerformanceProfiler(label, metrics);
}

/**
 * Decorator for profiling methods
 */
export function profile(label?: string) {
  return function (target: any, propertyName: string, descriptor: PropertyDescriptor) {
    const method = descriptor.value;
    const profilerLabel = label || `${target.constructor.name}.${propertyName}`;

    descriptor.value = function (...args: any[]) {
      const profiler = createProfiler(profilerLabel);
      
      try {
        const result = method.apply(this, args);
        
        if (result && typeof result.then === 'function') {
          // Handle async methods
          return result.finally(() => profiler.end());
        } else {
          // Handle sync methods
          profiler.end();
          return result;
        }
      } catch (error) {
        profiler.end();
        throw error;
      }
    };

    return descriptor;
  };
}

/**
 * Default metrics instance
 */
export const defaultEventMetrics = new EventMetrics();


