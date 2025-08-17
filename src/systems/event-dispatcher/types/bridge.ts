/**
 * Bridge Type Definitions
 * Cross-language bridge interfaces and types
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { IEvent, IUniversalEvent } from './events';

/**
 * Bridge protocol types
 */
export enum BridgeProtocol {
  WEBSOCKET = 'websocket',
  REST_API = 'rest_api',
  TCP_SOCKET = 'tcp_socket'
}

/**
 * Bridge connection states
 */
export enum BridgeState {
  DISCONNECTED = 'disconnected',
  CONNECTING = 'connecting',
  CONNECTED = 'connected',
  RECONNECTING = 'reconnecting',
  ERROR = 'error'
}

/**
 * Bridge configuration interface
 */
export interface IBridgeConfig {
  protocol: BridgeProtocol;
  host: string;
  port: number;
  path: string;
  sslEnabled: boolean;
  maxConnections: number;
  connectionTimeout: number;
  reconnectInterval: number;
  maxReconnectAttempts: number;
  heartbeatInterval: number;
  messageQueueSize: number;
  compressionEnabled: boolean;
  binaryMode: boolean;
}

/**
 * Bridge statistics interface
 */
export interface IBridgeStatistics {
  state: BridgeState;
  connectedTargets: number;
  messagesSent: number;
  messagesReceived: number;
  eventsBridged: number;
  errors: number;
  connectionTime: number;
  lastError?: string;
  performanceMetrics: {
    averageLatency: number;
    throughputPerSecond: number;
    memoryUsage: number;
  };
}

/**
 * Bridge message types
 */
export type BridgeMessageType = 
  | 'event'
  | 'ping'
  | 'pong'
  | 'handshake'
  | 'handshake_ack'
  | 'subscribe'
  | 'unsubscribe'
  | 'error';

/**
 * Bridge message interface
 */
export interface IBridgeMessage {
  type: BridgeMessageType;
  target?: string;
  source?: string;
  timestamp: number;
  payload?: any;
  id?: string;
}

/**
 * Bridge event message
 */
export interface IBridgeEventMessage extends IBridgeMessage {
  type: 'event';
  event: IUniversalEvent;
}

/**
 * Bridge handshake message
 */
export interface IBridgeHandshakeMessage extends IBridgeMessage {
  type: 'handshake';
  payload: {
    targetId: string;
    clientVersion: string;
    supportedProtocols: string[];
    capabilities: string[];
  };
}

/**
 * Bridge error message
 */
export interface IBridgeErrorMessage extends IBridgeMessage {
  type: 'error';
  payload: {
    code: string;
    message: string;
    details?: any;
  };
}

/**
 * Event bridge interface
 */
export interface IEventBridge {
  readonly state: BridgeState;
  readonly config: IBridgeConfig;
  
  /**
   * Start the event bridge
   */
  start(config: IBridgeConfig): Promise<boolean>;
  
  /**
   * Stop the event bridge
   */
  stop(): Promise<boolean>;
  
  /**
   * Send an event to a specific target
   */
  sendEvent(event: IEvent, target: string): Promise<boolean>;
  
  /**
   * Broadcast an event to all connected targets
   */
  broadcastEvent(event: IEvent, excludeTargets?: string[]): Promise<number>;
  
  /**
   * Subscribe to events from the bridge
   */
  subscribeToEvents(
    eventTypes: string[],
    handler: (event: IEvent, source: string) => Promise<boolean>
  ): string;
  
  /**
   * Unsubscribe from events
   */
  unsubscribeFromEvents(subscriptionId: string): boolean;
  
  /**
   * Get connected targets
   */
  getConnectedTargets(): string[];
  
  /**
   * Get bridge statistics
   */
  getStatistics(): IBridgeStatistics;
  
  /**
   * Ping a specific target
   */
  pingTarget(target: string): Promise<boolean>;
  
  /**
   * Event listeners
   */
  on(event: 'connected', listener: () => void): void;
  on(event: 'disconnected', listener: () => void): void;
  on(event: 'error', listener: (error: Error) => void): void;
  on(event: 'message', listener: (message: IBridgeMessage) => void): void;
  
  off(event: string, listener: Function): void;
}

/**
 * Bridge connection interface
 */
export interface IBridgeConnection {
  readonly id: string;
  readonly targetId: string;
  readonly connectedAt: number;
  readonly isActive: boolean;
  readonly messageCount: number;
  
  send(message: IBridgeMessage): Promise<boolean>;
  close(): Promise<void>;
  ping(): Promise<boolean>;
}

/**
 * Schema mapper interface for TypeScript
 */
export interface ISchemaMapper {
  /**
   * Convert TypeScript event to universal schema
   */
  typescriptToUniversal(event: IEvent): IUniversalEvent;
  
  /**
   * Convert universal schema to TypeScript event
   */
  universalToTypescript(schema: IUniversalEvent): IEvent;
  
  /**
   * Validate universal schema
   */
  validateUniversalSchema(schema: IUniversalEvent): boolean;
  
  /**
   * Get supported event types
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
  getEventTypeMapping(eventType: string): {
    typescriptInterface?: string;
    pythonClass?: string;
  } | null;
}

/**
 * Bridge event filter interface
 */
export interface IBridgeEventFilter {
  /**
   * Determine if an event should be bridged
   */
  shouldBridgeEvent(event: IEvent, target: string): boolean;
  
  /**
   * Transform event for specific target
   */
  transformEventForTarget(event: IEvent, target: string): IEvent;
}

/**
 * Connection configuration for different protocols
 */
export interface IWebSocketConfig extends IBridgeConfig {
  protocol: BridgeProtocol.WEBSOCKET;
  subprotocols?: string[];
  headers?: Record<string, string>;
}

export interface IRestConfig extends IBridgeConfig {
  protocol: BridgeProtocol.REST_API;
  apiKey?: string;
  headers?: Record<string, string>;
  endpoints: {
    events: string;
    subscribe: string;
    unsubscribe: string;
    ping: string;
  };
}

/**
 * Bridge factory interface
 */
export interface IBridgeFactory {
  createWebSocketBridge(config: IWebSocketConfig): IEventBridge;
  createRestBridge(config: IRestConfig): IEventBridge;
}

/**
 * Bridge performance metrics
 */
export interface IBridgePerformanceMetrics {
  latencyStats: {
    min: number;
    max: number;
    average: number;
    p95: number;
    p99: number;
  };
  throughputStats: {
    eventsPerSecond: number;
    bytesPerSecond: number;
    messagesPerSecond: number;
  };
  errorStats: {
    totalErrors: number;
    errorRate: number;
    recentErrors: Array<{
      timestamp: number;
      type: string;
      message: string;
    }>;
  };
  connectionStats: {
    connectionsEstablished: number;
    connectionsLost: number;
    currentConnections: number;
    averageConnectionDuration: number;
  };
}

/**
 * Bridge events for event emitter pattern
 */
export interface IBridgeEvents {
  connected: () => void;
  disconnected: () => void;
  reconnecting: (attempt: number) => void;
  error: (error: Error) => void;
  message: (message: IBridgeMessage) => void;
  eventReceived: (event: IEvent, source: string) => void;
  targetConnected: (targetId: string) => void;
  targetDisconnected: (targetId: string) => void;
}

/**
 * Utility types
 */
export type BridgeEventHandler<T = any> = (data: T) => void | Promise<void>;

export type BridgeSubscription = {
  id: string;
  eventTypes: string[];
  handler: (event: IEvent, source: string) => Promise<boolean>;
  created: number;
};

/**
 * Bridge error types
 */
export enum BridgeErrorCode {
  CONNECTION_FAILED = 'CONNECTION_FAILED',
  AUTHENTICATION_FAILED = 'AUTHENTICATION_FAILED',
  PROTOCOL_ERROR = 'PROTOCOL_ERROR',
  SERIALIZATION_ERROR = 'SERIALIZATION_ERROR',
  TIMEOUT_ERROR = 'TIMEOUT_ERROR',
  UNKNOWN_ERROR = 'UNKNOWN_ERROR'
}

export class BridgeError extends Error {
  constructor(
    public readonly code: BridgeErrorCode,
    message: string,
    public readonly details?: any
  ) {
    super(message);
    this.name = 'BridgeError';
  }
}