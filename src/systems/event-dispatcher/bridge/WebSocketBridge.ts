/**
 * WebSocket Bridge Implementation
 * Client-side WebSocket bridge for TypeScript to Python communication
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import {
    BridgeError,
    BridgeErrorCode,
    BridgeProtocol,
    BridgeState,
    IBridgeConfig,
    IBridgeEventMessage,
    IBridgeHandshakeMessage,
    IBridgeMessage,
    IBridgeStatistics,
    IEventBridge,
    ISchemaMapper
} from '../types/bridge';
import { IEvent } from '../types/events';

/**
 * WebSocket connection wrapper
 */
class WebSocketConnection {
  private _ws?: WebSocket;
  private _state: BridgeState = BridgeState.DISCONNECTED;
  private _reconnectAttempts = 0;
  private _reconnectTimer?: number;
  private _heartbeatTimer?: number;
  private _lastPingTime = 0;
  private _messageQueue: IBridgeMessage[] = [];

  constructor(
    private readonly config: IBridgeConfig,
    private readonly onMessage: (message: IBridgeMessage) => void,
    private readonly onStateChange: (state: BridgeState) => void,
    private readonly onError: (error: Error) => void
  ) {}

  async connect(): Promise<boolean> {
    if (this._state === BridgeState.CONNECTED || this._state === BridgeState.CONNECTING) {
      return true;
    }

    this._state = BridgeState.CONNECTING;
    this.onStateChange(this._state);

    try {
      const url = this._buildWebSocketUrl();
      this._ws = new WebSocket(url);

      return new Promise<boolean>((resolve, reject) => {
        const timeout = setTimeout(() => {
          reject(new BridgeError(
            BridgeErrorCode.TIMEOUT_ERROR,
            'Connection timeout'
          ));
        }, this.config.connectionTimeout * 1000);

        this._ws!.onopen = () => {
          clearTimeout(timeout);
          this._state = BridgeState.CONNECTED;
          this._reconnectAttempts = 0;
          this.onStateChange(this._state);
          this._startHeartbeat();
          this._sendQueuedMessages();
          resolve(true);
        };

        this._ws!.onmessage = (event) => {
          this._handleMessage(event.data);
        };

        this._ws!.onclose = () => {
          clearTimeout(timeout);
          this._handleDisconnection();
          resolve(false);
        };

        this._ws!.onerror = (error) => {
          clearTimeout(timeout);
          this._state = BridgeState.ERROR;
          this.onStateChange(this._state);
          this.onError(new BridgeError(
            BridgeErrorCode.CONNECTION_FAILED,
            'WebSocket connection failed',
            error
          ));
          reject(error);
        };
      });

    } catch (error) {
      this._state = BridgeState.ERROR;
      this.onStateChange(this._state);
      this.onError(error as Error);
      return false;
    }
  }

  async disconnect(): Promise<void> {
    if (this._reconnectTimer) {
      clearTimeout(this._reconnectTimer);
      this._reconnectTimer = undefined;
    }

    if (this._heartbeatTimer) {
      clearInterval(this._heartbeatTimer);
      this._heartbeatTimer = undefined;
    }

    if (this._ws && this._ws.readyState === WebSocket.OPEN) {
      this._ws.close();
    }

    this._state = BridgeState.DISCONNECTED;
    this.onStateChange(this._state);
  }

  async send(message: IBridgeMessage): Promise<boolean> {
    if (this._state !== BridgeState.CONNECTED || !this._ws || this._ws.readyState !== WebSocket.OPEN) {
      // Queue message for later
      if (this._messageQueue.length < this.config.messageQueueSize) {
        this._messageQueue.push(message);
        return true;
      }
      return false;
    }

    try {
      const messageJson = JSON.stringify(message);
      this._ws.send(messageJson);
      return true;
    } catch (error) {
      this.onError(new BridgeError(
        BridgeErrorCode.PROTOCOL_ERROR,
        'Failed to send message',
        error
      ));
      return false;
    }
  }

  get state(): BridgeState {
    return this._state;
  }

  private _buildWebSocketUrl(): string {
    const protocol = this.config.sslEnabled ? 'wss' : 'ws';
    return `${protocol}://${this.config.host}:${this.config.port}${this.config.path}`;
  }

  private _handleMessage(data: string): void {
    try {
      const message: IBridgeMessage = JSON.parse(data);
      
      if (message.type === 'ping') {
        // Respond to ping with pong
        this.send({
          type: 'pong',
          timestamp: Date.now(),
        });
      } else if (message.type === 'pong') {
        // Update ping time
        this._lastPingTime = Date.now();
      }

      this.onMessage(message);
    } catch (error) {
      this.onError(new BridgeError(
        BridgeErrorCode.SERIALIZATION_ERROR,
        'Failed to parse message',
        error
      ));
    }
  }

  private _handleDisconnection(): void {
    this._state = BridgeState.DISCONNECTED;
    this.onStateChange(this._state);

    if (this._heartbeatTimer) {
      clearInterval(this._heartbeatTimer);
      this._heartbeatTimer = undefined;
    }

    // Attempt reconnection if configured
    if (this._reconnectAttempts < this.config.maxReconnectAttempts) {
      this._reconnectAttempts++;
      this._state = BridgeState.RECONNECTING;
      this.onStateChange(this._state);

      const delay = this.config.reconnectInterval * Math.pow(2, this._reconnectAttempts - 1) * 1000;
      this._reconnectTimer = window.setTimeout(() => {
        this.connect().catch(error => {
          console.error('Reconnection failed:', error);
        });
      }, delay);
    }
  }

  private _startHeartbeat(): void {
    if (this._heartbeatTimer) {
      clearInterval(this._heartbeatTimer);
    }

    this._heartbeatTimer = window.setInterval(() => {
      if (this._state === BridgeState.CONNECTED && this._ws && this._ws.readyState === WebSocket.OPEN) {
        this.send({
          type: 'ping',
          timestamp: Date.now(),
        });
      }
    }, this.config.heartbeatInterval * 1000);
  }

  private _sendQueuedMessages(): void {
    const messages = [...this._messageQueue];
    this._messageQueue = [];

    for (const message of messages) {
      this.send(message);
    }
  }
}

/**
 * WebSocket Bridge for TypeScript to Python communication
 */
export class WebSocketBridge implements IEventBridge {
  private _connection?: WebSocketConnection;
  private _config?: IBridgeConfig;
  private _state: BridgeState = BridgeState.DISCONNECTED;
  private _eventListeners = new Map<string, Function[]>();
  private _eventSubscriptions = new Map<string, Array<{
    eventTypes: string[];
    handler: (event: IEvent, source: string) => Promise<boolean>;
  }>>();
  private _subscriptionCounter = 0;
  private _targetId = '';

  // Statistics
  private _statistics: IBridgeStatistics = {
    state: BridgeState.DISCONNECTED,
    connectedTargets: 0,
    messagesSent: 0,
    messagesReceived: 0,
    eventsBridged: 0,
    errors: 0,
    connectionTime: 0,
    performanceMetrics: {
      averageLatency: 0,
      throughputPerSecond: 0,
      memoryUsage: 0,
    },
  };

  constructor(private readonly schemaMapper: ISchemaMapper) {
    console.log('WebSocketBridge initialized');
  }

  get state(): BridgeState {
    return this._state;
  }

  get config(): IBridgeConfig {
    return this._config!;
  }

  async start(config: IBridgeConfig): Promise<boolean> {
    if (config.protocol !== BridgeProtocol.WEBSOCKET) {
      throw new BridgeError(
        BridgeErrorCode.PROTOCOL_ERROR,
        `Unsupported protocol: ${config.protocol}`
      );
    }

    this._config = config;
    this._targetId = `ts_client_${Date.now()}_${Math.random().toString(36).substr(2, 8)}`;

    this._connection = new WebSocketConnection(
      config,
      this._handleMessage.bind(this),
      this._handleStateChange.bind(this),
      this._handleError.bind(this)
    );

    const success = await this._connection.connect();
    
    if (success) {
      // Send handshake
      await this._sendHandshake();
      this._statistics.connectionTime = Date.now();
    }

    return success;
  }

  async stop(): Promise<boolean> {
    if (this._connection) {
      await this._connection.disconnect();
      this._connection = undefined;
    }

    this._state = BridgeState.DISCONNECTED;
    this._emit('disconnected');
    return true;
  }

  async sendEvent(event: IEvent, target: string): Promise<boolean> {
    if (!this._connection || this._state !== BridgeState.CONNECTED) {
      return false;
    }

    try {
      // Convert to universal schema
      const universalEvent = this.schemaMapper.typescriptToUniversal(event);

      const message: IBridgeEventMessage = {
        type: 'event',
        target,
        timestamp: Date.now(),
        event: universalEvent,
      };

      const success = await this._connection.send(message);
      if (success) {
        this._statistics.messagesSent++;
        this._statistics.eventsBridged++;
      }

      return success;
    } catch (error) {
      this._handleError(new BridgeError(
        BridgeErrorCode.SERIALIZATION_ERROR,
        'Failed to send event',
        error
      ));
      return false;
    }
  }

  async broadcastEvent(event: IEvent, excludeTargets?: string[]): Promise<number> {
    // For client-side bridge, broadcast is just sending to Python
    const success = await this.sendEvent(event, 'python');
    return success ? 1 : 0;
  }

  subscribeToEvents(
    eventTypes: string[],
    handler: (event: IEvent, source: string) => Promise<boolean>
  ): string {
    const subscriptionId = `ws_sub_${this._subscriptionCounter++}_${Date.now()}`;
    
    if (!this._eventSubscriptions.has(subscriptionId)) {
      this._eventSubscriptions.set(subscriptionId, []);
    }

    this._eventSubscriptions.get(subscriptionId)!.push({
      eventTypes,
      handler,
    });

    console.debug(`Subscribed to events ${eventTypes.join(', ')} with ID: ${subscriptionId}`);
    return subscriptionId;
  }

  unsubscribeFromEvents(subscriptionId: string): boolean {
    const success = this._eventSubscriptions.delete(subscriptionId);
    if (success) {
      console.debug(`Unsubscribed from events with ID: ${subscriptionId}`);
    }
    return success;
  }

  getConnectedTargets(): string[] {
    return this._state === BridgeState.CONNECTED ? ['python'] : [];
  }

  getStatistics(): IBridgeStatistics {
    return { ...this._statistics };
  }

  async pingTarget(target: string): Promise<boolean> {
    if (!this._connection || this._state !== BridgeState.CONNECTED) {
      return false;
    }

    return this._connection.send({
      type: 'ping',
      target,
      timestamp: Date.now(),
    });
  }

  // Event emitter methods
  on(event: string, listener: Function): void {
    if (!this._eventListeners.has(event)) {
      this._eventListeners.set(event, []);
    }
    this._eventListeners.get(event)!.push(listener);
  }

  off(event: string, listener: Function): void {
    const listeners = this._eventListeners.get(event);
    if (listeners) {
      const index = listeners.indexOf(listener);
      if (index !== -1) {
        listeners.splice(index, 1);
      }
    }
  }

  private async _sendHandshake(): Promise<void> {
    if (!this._connection) return;

    const handshakeMessage: IBridgeHandshakeMessage = {
      type: 'handshake',
      timestamp: Date.now(),
      payload: {
        targetId: this._targetId,
        clientVersion: '1.0.0',
        supportedProtocols: ['websocket'],
        capabilities: ['events', 'bridge_communication'],
      },
    };

    await this._connection.send(handshakeMessage);
  }

  private _handleMessage(message: IBridgeMessage): void {
    this._statistics.messagesReceived++;

    try {
      if (message.type === 'event') {
        this._handleEventMessage(message as IBridgeEventMessage);
      } else if (message.type === 'handshake_ack') {
        console.debug('Handshake acknowledged by Python bridge');
      }

      this._emit('message', message);
    } catch (error) {
      this._handleError(new BridgeError(
        BridgeErrorCode.PROTOCOL_ERROR,
        'Failed to handle message',
        error
      ));
    }
  }

  private async _handleEventMessage(message: IBridgeEventMessage): Promise<void> {
    try {
      // Convert universal event to TypeScript event
      const event = this.schemaMapper.universalToTypescript(message.event);
      
      // Dispatch to subscribers
      for (const [, subscriptions] of this._eventSubscriptions.entries()) {
        for (const subscription of subscriptions) {
          const { eventTypes, handler } = subscription;
          
          if (eventTypes.includes('*') || eventTypes.includes(event.type)) {
            try {
              await handler(event, message.source || 'python');
            } catch (error) {
              console.error('Event handler failed:', error);
            }
          }
        }
      }

      this._emit('eventReceived', event, message.source || 'python');
    } catch (error) {
      this._handleError(new BridgeError(
        BridgeErrorCode.SERIALIZATION_ERROR,
        'Failed to handle event message',
        error
      ));
    }
  }

  private _handleStateChange(newState: BridgeState): void {
    const oldState = this._state;
    this._state = newState;
    this._statistics.state = newState;

    if (newState === BridgeState.CONNECTED && oldState !== BridgeState.CONNECTED) {
      this._emit('connected');
    } else if (newState === BridgeState.DISCONNECTED && oldState !== BridgeState.DISCONNECTED) {
      this._emit('disconnected');
    }
  }

  private _handleError(error: Error): void {
    this._statistics.errors++;
    this._statistics.lastError = error.message;
    this._emit('error', error);
    console.error('WebSocket bridge error:', error);
  }

  private _emit(event: string, ...args: any[]): void {
    const listeners = this._eventListeners.get(event);
    if (listeners) {
      for (const listener of listeners) {
        try {
          listener(...args);
        } catch (error) {
          console.error(`Event listener error for '${event}':`, error);
        }
      }
    }
  }
}