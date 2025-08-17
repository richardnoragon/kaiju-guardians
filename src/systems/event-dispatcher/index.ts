/**
 * Event Dispatcher System - Main Export
 * Hybrid Python/TypeScript event communication system
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

// Core exports
export { defaultSchemaMapper, SchemaMapper } from './bridge/SchemaMapper';
export { WebSocketBridge } from './bridge/WebSocketBridge';
export { createDefaultConfig, EventDispatcher } from './core/EventDispatcher';
export {
  defaultEventFilter, EventFilter, FilterPresets, PriorityQueue
} from './core/EventFilter';
export type {
  IEventFilterCriteria, IFilterConfig, IFilterResult, IPriorityQueue
} from './core/EventFilter';

// Performance exports
export {
  createProfiler, defaultEventMetrics, EventMetrics,
  MetricTracker,
  PerformanceProfiler, profile
} from './performance/EventMetrics';
export type {
  IBridgeMetrics, IEventProcessingMetrics, IMetricDataPoint, IMetricsSnapshot, IPerformanceStats, ISystemResourceMetrics
} from './performance/EventMetrics';

// Error handling exports
export {
  CircuitBreaker, CircuitBreakerState, defaultErrorHandler, ErrorCategory, ErrorSeverity, ErrorUtils, EventErrorHandler, RecoveryStrategy, RetryHandler
} from './error/ErrorHandler';
export type {
  ICircuitBreakerConfig, IErrorContext, IRecoveryResult,
  IRetryConfig, IStructuredError
} from './error/ErrorHandler';

// Integration exports
export {
  createPuzzleFactoryIntegration,
  defaultPuzzleFactoryConfig, PuzzleFactoryIntegration
} from './integration/PuzzleFactoryIntegration';
export type {
  IEventMapping, ILegacyPuzzleEvent, IPuzzleFactoryConfig,
  IPuzzleFactoryGameState
} from './integration/PuzzleFactoryIntegration';

// Type exports
export * from './types/bridge';
export * from './types/events';
export * from './types/handlers';

// Container exports
export {
  checkEventSystemHealth, createTestEventContainer, EventContainer, getBridge, getEventDispatcher, getEventSystem, getSchemaMapper, isEventSystemReady, setupEventSystem, setupPuzzleFactoryIntegration,
  setupStandaloneEventSystem, shutdownEventSystem
} from './container/EventContainer';
export type { IEventSystemConfig } from './container/EventContainer';

// Constants
export const EVENT_SYSTEM_VERSION = '1.0.0';
export const SUPPORTED_BRIDGE_PROTOCOLS = ['websocket'] as const;

/**
 * Quick setup function for easy initialization
 */
export async function createEventDispatcher(config?: {
  pythonBridgeUrl?: string;
  enableMetrics?: boolean;
  autoReconnect?: boolean;
}) {
  const { setupEventSystem } = await import('./container/EventContainer');
  return setupEventSystem({
    bridge: {
      enabled: true,
      pythonBridgeUrl: config?.pythonBridgeUrl,
      autoReconnect: config?.autoReconnect,
    },
    enableMetrics: config?.enableMetrics,
  });
}

/**
 * Default export for convenience
 */
export default {
  createEventDispatcher,
  setupEventSystem: async (config?: any) => {
    const { setupEventSystem } = await import('./container/EventContainer');
    return setupEventSystem(config);
  },
  setupPuzzleFactoryIntegration: async (config?: any) => {
    const { setupPuzzleFactoryIntegration } = await import('./container/EventContainer');
    return setupPuzzleFactoryIntegration(config);
  },
  version: EVENT_SYSTEM_VERSION,
};