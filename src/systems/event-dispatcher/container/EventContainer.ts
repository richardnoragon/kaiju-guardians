/**
 * Event System Container
 * Dependency injection container for the hybrid event system
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { defaultSchemaMapper } from '../bridge/SchemaMapper';
import { WebSocketBridge } from '../bridge/WebSocketBridge';
import { EventDispatcher, IEventDispatcherConfig, createDefaultConfig } from '../core/EventDispatcher';
import {
    BridgeProtocol,
    BridgeState,
    IBridgeConfig,
    IEventBridge,
    ISchemaMapper
} from '../types/bridge';

/**
 * Event system configuration
 */
export interface IEventSystemConfig {
  eventDispatcher?: Partial<IEventDispatcherConfig>;
  bridge?: {
    enabled?: boolean;
    protocol?: BridgeProtocol;
    pythonBridgeUrl?: string;
    autoReconnect?: boolean;
    heartbeatInterval?: number;
    connectionTimeout?: number;
    maxReconnectAttempts?: number;
  };
  enableMetrics?: boolean;
  enableLogging?: boolean;
}

/**
 * Event system container for dependency injection
 */
export class EventContainer {
  private _eventDispatcher?: EventDispatcher;
  private _bridge?: IEventBridge;
  private _schemaMapper?: ISchemaMapper;
  private _isInitialized = false;
  private _config?: IEventSystemConfig;

  constructor(config?: IEventSystemConfig) {
    this._config = this._mergeConfig(config);
    console.log('EventContainer initialized');
  }

  /**
   * Initialize the event system
   */
  async initialize(): Promise<boolean> {
    if (this._isInitialized) {
      console.warn('Event system already initialized');
      return true;
    }

    try {
      // Initialize schema mapper
      this._schemaMapper = this._createSchemaMapper();

      // Initialize event dispatcher
      this._eventDispatcher = this._createEventDispatcher();

      // Initialize bridge if enabled
      if (this._config?.bridge?.enabled) {
        this._bridge = await this._createBridge();
        if (this._bridge) {
          this._eventDispatcher.setBridge(this._bridge);
        }
      }

      // Start event dispatcher
      if (!this._eventDispatcher.start()) {
        throw new Error('Failed to start event dispatcher');
      }

      this._isInitialized = true;
      console.info('Event system initialized successfully');
      return true;

    } catch (error) {
      console.error('Failed to initialize event system:', error);
      return false;
    }
  }

  /**
   * Shutdown the event system
   */
  async shutdown(): Promise<boolean> {
    if (!this._isInitialized) {
      return true;
    }

    try {
      // Stop event dispatcher
      if (this._eventDispatcher) {
        this._eventDispatcher.stop();
      }

      // Stop bridge
      if (this._bridge) {
        await this._bridge.stop();
      }

      this._isInitialized = false;
      console.info('Event system shutdown successfully');
      return true;

    } catch (error) {
      console.error('Failed to shutdown event system:', error);
      return false;
    }
  }

  /**
   * Get event dispatcher instance
   */
  getEventDispatcher(): EventDispatcher {
    if (!this._eventDispatcher) {
      throw new Error('Event system not initialized. Call initialize() first.');
    }
    return this._eventDispatcher;
  }

  /**
   * Get bridge instance
   */
  getBridge(): IEventBridge | undefined {
    return this._bridge;
  }

  /**
   * Get schema mapper instance
   */
  getSchemaMapper(): ISchemaMapper {
    if (!this._schemaMapper) {
      throw new Error('Event system not initialized. Call initialize() first.');
    }
    return this._schemaMapper;
  }

  /**
   * Check if system is initialized
   */
  isInitialized(): boolean {
    return this._isInitialized;
  }

  /**
   * Get bridge connection state
   */
  getBridgeState(): BridgeState {
    return this._bridge?.state || BridgeState.DISCONNECTED;
  }

  /**
   * Get system statistics
   */
  getStatistics(): {
    eventDispatcher: any;
    bridge?: any;
    systemInfo: {
      initialized: boolean;
      bridgeEnabled: boolean;
      bridgeState: BridgeState;
    };
  } {
    return {
      eventDispatcher: this._eventDispatcher?.getStatistics(),
      bridge: this._bridge?.getStatistics(),
      systemInfo: {
        initialized: this._isInitialized,
        bridgeEnabled: this._config?.bridge?.enabled || false,
        bridgeState: this.getBridgeState(),
      },
    };
  }

  /**
   * Create schema mapper instance
   */
  private _createSchemaMapper(): ISchemaMapper {
    return defaultSchemaMapper;
  }

  /**
   * Create event dispatcher instance
   */
  private _createEventDispatcher(): EventDispatcher {
    const config = createDefaultConfig(this._config?.eventDispatcher);
    
    // Enable bridge if configured
    if (this._config?.bridge?.enabled) {
      config.bridgeEnabled = true;
      config.bridgeConfig = {
        pythonBridgeUrl: this._config.bridge.pythonBridgeUrl || 'ws://localhost:8765/events',
        autoReconnect: this._config.bridge.autoReconnect !== false,
        heartbeatInterval: this._config.bridge.heartbeatInterval || 30,
      };
    }

    return new EventDispatcher(config);
  }

  /**
   * Create bridge instance
   */
  private async _createBridge(): Promise<IEventBridge | undefined> {
    const bridgeConfig = this._config?.bridge;
    if (!bridgeConfig?.enabled || !this._schemaMapper) {
      return undefined;
    }

    if (bridgeConfig.protocol === BridgeProtocol.WEBSOCKET) {
      const bridge = new WebSocketBridge(this._schemaMapper);
      
      // Parse URL
      const url = bridgeConfig.pythonBridgeUrl || 'ws://localhost:8765/events';
      const urlParts = new URL(url);
      
      const config: IBridgeConfig = {
        protocol: BridgeProtocol.WEBSOCKET,
        host: urlParts.hostname,
        port: parseInt(urlParts.port) || 8765,
        path: urlParts.pathname || '/events',
        sslEnabled: urlParts.protocol === 'wss:',
        maxConnections: 100,
        connectionTimeout: bridgeConfig.connectionTimeout || 30,
        reconnectInterval: 5,
        maxReconnectAttempts: bridgeConfig.maxReconnectAttempts || 5,
        heartbeatInterval: bridgeConfig.heartbeatInterval || 30,
        messageQueueSize: 1000,
        compressionEnabled: true,
        binaryMode: false,
      };

      // Start bridge
      const success = await bridge.start(config);
      if (success) {
        console.info('Bridge started successfully');
        return bridge;
      } else {
        console.warn('Failed to start bridge');
        return undefined;
      }
    }

    console.warn(`Unsupported bridge protocol: ${bridgeConfig.protocol}`);
    return undefined;
  }

  /**
   * Merge configuration with defaults
   */
  private _mergeConfig(config?: IEventSystemConfig): IEventSystemConfig {
    const defaultConfig: IEventSystemConfig = {
      eventDispatcher: {},
      bridge: {
        enabled: false,
        protocol: BridgeProtocol.WEBSOCKET,
        pythonBridgeUrl: 'ws://localhost:8765/events',
        autoReconnect: true,
        heartbeatInterval: 30,
        connectionTimeout: 30,
        maxReconnectAttempts: 5,
      },
      enableMetrics: true,
      enableLogging: true,
    };

    return {
      ...defaultConfig,
      ...config,
      bridge: {
        ...defaultConfig.bridge,
        ...config?.bridge,
      },
    };
  }
}

/**
 * Global event system instance
 */
let globalEventSystem: EventContainer | undefined;

/**
 * Setup event system with configuration
 */
export async function setupEventSystem(config?: IEventSystemConfig): Promise<EventContainer> {
  if (globalEventSystem && globalEventSystem.isInitialized()) {
    console.warn('Event system already setup. Returning existing instance.');
    return globalEventSystem;
  }

  globalEventSystem = new EventContainer(config);
  const success = await globalEventSystem.initialize();
  
  if (!success) {
    throw new Error('Failed to setup event system');
  }

  return globalEventSystem;
}

/**
 * Get the global event system instance
 */
export function getEventSystem(): EventContainer {
  if (!globalEventSystem) {
    throw new Error('Event system not setup. Call setupEventSystem() first.');
  }
  return globalEventSystem;
}

/**
 * Get the global event dispatcher instance
 */
export function getEventDispatcher(): EventDispatcher {
  return getEventSystem().getEventDispatcher();
}

/**
 * Get the global bridge instance
 */
export function getBridge(): IEventBridge | undefined {
  return getEventSystem().getBridge();
}

/**
 * Get the global schema mapper instance
 */
export function getSchemaMapper(): ISchemaMapper {
  return getEventSystem().getSchemaMapper();
}

/**
 * Shutdown the global event system
 */
export async function shutdownEventSystem(): Promise<boolean> {
  if (!globalEventSystem) {
    return true;
  }

  const success = await globalEventSystem.shutdown();
  globalEventSystem = undefined;
  return success;
}

/**
 * Check if event system is ready
 */
export function isEventSystemReady(): boolean {
  return globalEventSystem?.isInitialized() || false;
}

/**
 * Convenience functions for common operations
 */

/**
 * Quick setup for Puzzle Factory integration
 */
export async function setupPuzzleFactoryIntegration(config?: {
  pythonBridgeUrl?: string;
  enableAutoReconnect?: boolean;
}): Promise<EventContainer> {
  return setupEventSystem({
    bridge: {
      enabled: true,
      protocol: BridgeProtocol.WEBSOCKET,
      pythonBridgeUrl: config?.pythonBridgeUrl || 'ws://localhost:8765/events',
      autoReconnect: config?.enableAutoReconnect !== false,
    },
    enableMetrics: true,
    enableLogging: true,
  });
}

/**
 * Quick setup for standalone TypeScript usage
 */
export async function setupStandaloneEventSystem(config?: Partial<IEventDispatcherConfig>): Promise<EventContainer> {
  return setupEventSystem({
    eventDispatcher: config,
    bridge: {
      enabled: false,
      protocol: BridgeProtocol.WEBSOCKET,
    },
    enableMetrics: true,
    enableLogging: true,
  });
}

/**
 * Create event container for testing
 */
export function createTestEventContainer(config?: IEventSystemConfig): EventContainer {
  return new EventContainer({
    bridge: {
      enabled: false,
      protocol: BridgeProtocol.WEBSOCKET,
    },
    enableMetrics: false,
    enableLogging: false,
    ...config,
  });
}

/**
 * Health check for event system
 */
export function checkEventSystemHealth(): {
  healthy: boolean;
  issues: string[];
  statistics: any;
} {
  const issues: string[] = [];
  
  if (!globalEventSystem) {
    issues.push('Event system not initialized');
    return { healthy: false, issues, statistics: null };
  }

  if (!globalEventSystem.isInitialized()) {
    issues.push('Event system not ready');
  }

  const bridgeState = globalEventSystem.getBridgeState();
  if (bridgeState === BridgeState.ERROR) {
    issues.push('Bridge in error state');
  } else if (bridgeState === BridgeState.DISCONNECTED) {
    issues.push('Bridge disconnected');
  }

  const statistics = globalEventSystem.getStatistics();
  
  return {
    healthy: issues.length === 0,
    issues,
    statistics,
  };
}


