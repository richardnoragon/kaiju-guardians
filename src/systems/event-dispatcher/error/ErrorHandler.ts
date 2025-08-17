/**
 * Error Handling and Recovery System
 * Comprehensive error handling for hybrid event system
 * 
 * Author: Kaiju Guardians Development Team
 * Version: 1.0.0
 * Date: 2025-08-16
 */

import { BridgeProtocol } from '../types/bridge';
import { IEvent, IUniversalEvent } from '../types/events';

/**
 * Error severity levels
 */
export enum ErrorSeverity {
  CRITICAL = 'CRITICAL',
  HIGH = 'HIGH',
  MEDIUM = 'MEDIUM',
  LOW = 'LOW',
  INFO = 'INFO'
}

/**
 * Error categories
 */
export enum ErrorCategory {
  BRIDGE_CONNECTION = 'BRIDGE_CONNECTION',
  BRIDGE_COMMUNICATION = 'BRIDGE_COMMUNICATION',
  EVENT_PROCESSING = 'EVENT_PROCESSING',
  SERIALIZATION = 'SERIALIZATION',
  HANDLER_EXECUTION = 'HANDLER_EXECUTION',
  CONFIGURATION = 'CONFIGURATION',
  SYSTEM = 'SYSTEM',
  NETWORK = 'NETWORK',
  TIMEOUT = 'TIMEOUT'
}

/**
 * Recovery strategy types
 */
export enum RecoveryStrategy {
  RETRY = 'RETRY',
  FALLBACK = 'FALLBACK',
  CIRCUIT_BREAKER = 'CIRCUIT_BREAKER',
  GRACEFUL_DEGRADATION = 'GRACEFUL_DEGRADATION',
  FAILOVER = 'FAILOVER',
  IGNORE = 'IGNORE'
}

/**
 * Error context information
 */
export interface IErrorContext {
  component: string;
  operation: string;
  metadata?: Record<string, any>;
  timestamp: number;
  correlationId?: string;
  bridgeProtocol?: BridgeProtocol;
  eventType?: string;
  retryAttempt?: number;
}

/**
 * Structured error information
 */
export interface IStructuredError {
  id: string;
  severity: ErrorSeverity;
  category: ErrorCategory;
  message: string;
  originalError?: Error;
  context: IErrorContext;
  recoveryStrategy: RecoveryStrategy;
  canRetry: boolean;
  retryAttempts: number;
  maxRetries: number;
  lastRetry?: number;
  resolved: boolean;
  resolvedAt?: number;
}

/**
 * Recovery action result
 */
export interface IRecoveryResult {
  success: boolean;
  strategy: RecoveryStrategy;
  message: string;
  nextAction?: RecoveryStrategy;
  retryAfter?: number;
  metadata?: Record<string, any>;
}

/**
 * Retry configuration
 */
export interface IRetryConfig {
  maxAttempts: number;
  baseDelay: number;
  maxDelay: number;
  backoffMultiplier: number;
  jitter: boolean;
  retryCondition?: (error: IStructuredError) => boolean;
}

/**
 * Circuit breaker configuration
 */
export interface ICircuitBreakerConfig {
  failureThreshold: number;
  resetTimeout: number;
  monitoringWindow: number;
  halfOpenMaxCalls: number;
}

/**
 * Circuit breaker states
 */
export enum CircuitBreakerState {
  CLOSED = 'CLOSED',
  OPEN = 'OPEN',
  HALF_OPEN = 'HALF_OPEN'
}

/**
 * Circuit breaker implementation
 */
export class CircuitBreaker {
  private state = CircuitBreakerState.CLOSED;
  private failures = 0;
  private lastFailureTime = 0;
  private successCount = 0;
  private config: ICircuitBreakerConfig;

  constructor(config: ICircuitBreakerConfig) {
    this.config = config;
  }

  /**
   * Execute operation with circuit breaker protection
   */
  async execute<T>(operation: () => Promise<T>): Promise<T> {
    if (this.state === CircuitBreakerState.OPEN) {
      if (Date.now() - this.lastFailureTime > this.config.resetTimeout) {
        this.state = CircuitBreakerState.HALF_OPEN;
        this.successCount = 0;
      } else {
        throw new Error('Circuit breaker is OPEN');
      }
    }

    try {
      const result = await operation();
      this.onSuccess();
      return result;
    } catch (error) {
      this.onFailure();
      throw error;
    }
  }

  /**
   * Handle successful operation
   */
  private onSuccess(): void {
    if (this.state === CircuitBreakerState.HALF_OPEN) {
      this.successCount++;
      if (this.successCount >= this.config.halfOpenMaxCalls) {
        this.state = CircuitBreakerState.CLOSED;
        this.failures = 0;
      }
    } else if (this.state === CircuitBreakerState.CLOSED) {
      this.failures = 0;
    }
  }

  /**
   * Handle failed operation
   */
  private onFailure(): void {
    this.failures++;
    this.lastFailureTime = Date.now();

    if (this.state === CircuitBreakerState.HALF_OPEN || 
        this.failures >= this.config.failureThreshold) {
      this.state = CircuitBreakerState.OPEN;
    }
  }

  /**
   * Get circuit breaker state
   */
  getState(): CircuitBreakerState {
    return this.state;
  }

  /**
   * Get failure count
   */
  getFailureCount(): number {
    return this.failures;
  }

  /**
   * Reset circuit breaker
   */
  reset(): void {
    this.state = CircuitBreakerState.CLOSED;
    this.failures = 0;
    this.successCount = 0;
    this.lastFailureTime = 0;
  }
}

/**
 * Retry mechanism with exponential backoff
 */
export class RetryHandler {
  private config: IRetryConfig;

  constructor(config: IRetryConfig) {
    this.config = config;
  }

  /**
   * Execute operation with retry logic
   */
  async executeWithRetry<T>(
    operation: () => Promise<T>,
    error: IStructuredError
  ): Promise<T> {
    let lastError: Error;

    for (let attempt = 1; attempt <= this.config.maxAttempts; attempt++) {
      try {
        const result = await operation();
        return result;
      } catch (err) {
        lastError = err as Error;
        
        if (attempt === this.config.maxAttempts) {
          break;
        }

        // Check if we should retry this error
        if (this.config.retryCondition && !this.config.retryCondition(error)) {
          break;
        }

        // Calculate delay with exponential backoff
        const delay = this.calculateDelay(attempt);
        await this.sleep(delay);
      }
    }

    throw lastError!;
  }

  /**
   * Calculate retry delay with exponential backoff
   */
  private calculateDelay(attempt: number): number {
    const exponentialDelay = this.config.baseDelay * 
      Math.pow(this.config.backoffMultiplier, attempt - 1);
    
    let delay = Math.min(exponentialDelay, this.config.maxDelay);
    
    // Add jitter if enabled
    if (this.config.jitter) {
      const jitterRange = delay * 0.1;
      delay += (Math.random() - 0.5) * 2 * jitterRange;
    }
    
    return Math.max(delay, 0);
  }

  /**
   * Sleep for specified milliseconds
   */
  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}

/**
 * Comprehensive error handler for the event system
 */
export class EventErrorHandler {
  private errors: Map<string, IStructuredError> = new Map();
  private retryHandler: RetryHandler;
  private circuitBreakers: Map<string, CircuitBreaker> = new Map();
  private isEnabled = true;
  private errorCount = 0;

  constructor() {
    this.retryHandler = new RetryHandler({
      maxAttempts: 3,
      baseDelay: 1000,
      maxDelay: 30000,
      backoffMultiplier: 2,
      jitter: true,
    });

    console.log('EventErrorHandler initialized');
  }

  /**
   * Enable/disable error handling
   */
  setEnabled(enabled: boolean): void {
    this.isEnabled = enabled;
    console.info(`Error handling ${enabled ? 'enabled' : 'disabled'}`);
  }

  /**
   * Handle an error with appropriate recovery strategy
   */
  async handleError(
    error: Error,
    category: ErrorCategory,
    severity: ErrorSeverity,
    context: IErrorContext
  ): Promise<IRecoveryResult> {
    if (!this.isEnabled) {
      return {
        success: false,
        strategy: RecoveryStrategy.IGNORE,
        message: 'Error handling disabled',
      };
    }

    const structuredError = this.createStructuredError(
      error,
      category,
      severity,
      context
    );

    // Store error for tracking
    this.errors.set(structuredError.id, structuredError);
    this.errorCount++;

    // Determine recovery strategy
    const strategy = this.determineRecoveryStrategy(structuredError);
    structuredError.recoveryStrategy = strategy;

    // Execute recovery strategy
    const result = await this.executeRecoveryStrategy(structuredError);

    // Update error status
    if (result.success) {
      structuredError.resolved = true;
      structuredError.resolvedAt = Date.now();
    }

    return result;
  }

  /**
   * Handle bridge connection errors
   */
  async handleBridgeError(
    error: Error,
    protocol: BridgeProtocol,
    operation: string,
    metadata?: Record<string, any>
  ): Promise<IRecoveryResult> {
    const context: IErrorContext = {
      component: 'bridge',
      operation,
      bridgeProtocol: protocol,
      metadata,
      timestamp: Date.now(),
      correlationId: this.generateCorrelationId(),
    };

    const category = operation.includes('connect') ? 
      ErrorCategory.BRIDGE_CONNECTION : 
      ErrorCategory.BRIDGE_COMMUNICATION;

    const severity = this.determineSeverity(error, category);

    return this.handleError(error, category, severity, context);
  }

  /**
   * Handle event processing errors
   */
  async handleEventError(
    error: Error,
    event: IEvent | IUniversalEvent,
    handlerName?: string
  ): Promise<IRecoveryResult> {
    const context: IErrorContext = {
      component: handlerName ? 'handler' : 'event-processor',
      operation: 'process-event',
      eventType: event.type,
      metadata: {
        eventId: event.id,
        eventPriority: event.priority,
        handlerName,
      },
      timestamp: Date.now(),
      correlationId: this.generateCorrelationId(),
    };

    const category = handlerName ? 
      ErrorCategory.HANDLER_EXECUTION : 
      ErrorCategory.EVENT_PROCESSING;

    const severity = this.determineSeverity(error, category);

    return this.handleError(error, category, severity, context);
  }

  /**
   * Handle serialization/deserialization errors
   */
  async handleSerializationError(
    error: Error,
    operation: 'serialize' | 'deserialize',
    data?: any
  ): Promise<IRecoveryResult> {
    const context: IErrorContext = {
      component: 'serializer',
      operation,
      metadata: {
        dataType: typeof data,
        dataSize: JSON.stringify(data || {}).length,
      },
      timestamp: Date.now(),
      correlationId: this.generateCorrelationId(),
    };

    return this.handleError(
      error,
      ErrorCategory.SERIALIZATION,
      ErrorSeverity.HIGH,
      context
    );
  }

  /**
   * Create structured error object
   */
  private createStructuredError(
    error: Error,
    category: ErrorCategory,
    severity: ErrorSeverity,
    context: IErrorContext
  ): IStructuredError {
    const id = `err_${Date.now()}_${Math.random().toString(36).substr(2, 8)}`;
    
    return {
      id,
      severity,
      category,
      message: error.message,
      originalError: error,
      context,
      recoveryStrategy: RecoveryStrategy.RETRY, // Default, will be updated
      canRetry: this.canRetryError(error, category),
      retryAttempts: 0,
      maxRetries: this.getMaxRetries(category, severity),
      resolved: false,
    };
  }

  /**
   * Determine recovery strategy based on error characteristics
   */
  private determineRecoveryStrategy(error: IStructuredError): RecoveryStrategy {
    // Connection errors - try reconnection with circuit breaker
    if (error.category === ErrorCategory.BRIDGE_CONNECTION) {
      return RecoveryStrategy.CIRCUIT_BREAKER;
    }

    // Communication errors - retry with backoff
    if (error.category === ErrorCategory.BRIDGE_COMMUNICATION) {
      return RecoveryStrategy.RETRY;
    }

    // Handler errors - fallback or graceful degradation
    if (error.category === ErrorCategory.HANDLER_EXECUTION) {
      return error.severity === ErrorSeverity.CRITICAL ? 
        RecoveryStrategy.FALLBACK : 
        RecoveryStrategy.GRACEFUL_DEGRADATION;
    }

    // Serialization errors - fallback to simpler format
    if (error.category === ErrorCategory.SERIALIZATION) {
      return RecoveryStrategy.FALLBACK;
    }

    // Network/timeout errors - retry with circuit breaker
    if (error.category === ErrorCategory.NETWORK || 
        error.category === ErrorCategory.TIMEOUT) {
      return RecoveryStrategy.CIRCUIT_BREAKER;
    }

    // Default to retry
    return RecoveryStrategy.RETRY;
  }

  /**
   * Execute recovery strategy
   */
  private async executeRecoveryStrategy(
    error: IStructuredError
  ): Promise<IRecoveryResult> {
    const strategy = error.recoveryStrategy;

    switch (strategy) {
      case RecoveryStrategy.RETRY:
        return this.executeRetryStrategy(error);

      case RecoveryStrategy.CIRCUIT_BREAKER:
        return this.executeCircuitBreakerStrategy(error);

      case RecoveryStrategy.FALLBACK:
        return this.executeFallbackStrategy(error);

      case RecoveryStrategy.GRACEFUL_DEGRADATION:
        return this.executeGracefulDegradationStrategy(error);

      case RecoveryStrategy.FAILOVER:
        return this.executeFailoverStrategy(error);

      case RecoveryStrategy.IGNORE:
        return this.executeIgnoreStrategy(error);

      default:
        return {
          success: false,
          strategy,
          message: `Unknown recovery strategy: ${strategy}`,
        };
    }
  }

  /**
   * Execute retry strategy
   */
  private async executeRetryStrategy(error: IStructuredError): Promise<IRecoveryResult> {
    if (!error.canRetry || error.retryAttempts >= error.maxRetries) {
      return {
        success: false,
        strategy: RecoveryStrategy.RETRY,
        message: 'Max retry attempts reached',
        nextAction: RecoveryStrategy.FALLBACK,
      };
    }

    error.retryAttempts++;
    error.lastRetry = Date.now();

    // Calculate retry delay
    const delay = Math.min(
      1000 * Math.pow(2, error.retryAttempts - 1),
      30000
    );

    return {
      success: true,
      strategy: RecoveryStrategy.RETRY,
      message: `Retry scheduled (attempt ${error.retryAttempts}/${error.maxRetries})`,
      retryAfter: delay,
      metadata: {
        retryAttempt: error.retryAttempts,
        delay,
      },
    };
  }

  /**
   * Execute circuit breaker strategy
   */
  private async executeCircuitBreakerStrategy(
    error: IStructuredError
  ): Promise<IRecoveryResult> {
    const key = `${error.category}_${error.context.component}`;
    
    if (!this.circuitBreakers.has(key)) {
      this.circuitBreakers.set(key, new CircuitBreaker({
        failureThreshold: 5,
        resetTimeout: 60000,
        monitoringWindow: 300000,
        halfOpenMaxCalls: 3,
      }));
    }

    const circuitBreaker = this.circuitBreakers.get(key)!;
    const state = circuitBreaker.getState();

    if (state === CircuitBreakerState.OPEN) {
      return {
        success: false,
        strategy: RecoveryStrategy.CIRCUIT_BREAKER,
        message: 'Circuit breaker is OPEN, operation blocked',
        nextAction: RecoveryStrategy.FALLBACK,
        retryAfter: 60000,
      };
    }

    return {
      success: true,
      strategy: RecoveryStrategy.CIRCUIT_BREAKER,
      message: `Circuit breaker in ${state} state`,
      metadata: {
        circuitBreakerState: state,
        failureCount: circuitBreaker.getFailureCount(),
      },
    };
  }

  /**
   * Execute fallback strategy
   */
  private async executeFallbackStrategy(error: IStructuredError): Promise<IRecoveryResult> {
    // Implement fallback logic based on error category
    let fallbackMessage = 'Fallback executed';

    if (error.category === ErrorCategory.BRIDGE_COMMUNICATION) {
      fallbackMessage = 'Using local event processing (bridge unavailable)';
    } else if (error.category === ErrorCategory.SERIALIZATION) {
      fallbackMessage = 'Using simplified serialization format';
    } else if (error.category === ErrorCategory.HANDLER_EXECUTION) {
      fallbackMessage = 'Skipping failed handler, continuing with others';
    }

    return {
      success: true,
      strategy: RecoveryStrategy.FALLBACK,
      message: fallbackMessage,
      metadata: {
        originalOperation: error.context.operation,
      },
    };
  }

  /**
   * Execute graceful degradation strategy
   */
  private async executeGracefulDegradationStrategy(
    error: IStructuredError
  ): Promise<IRecoveryResult> {
    return {
      success: true,
      strategy: RecoveryStrategy.GRACEFUL_DEGRADATION,
      message: 'Graceful degradation: reduced functionality mode',
      metadata: {
        degradedFeatures: this.getDegradedFeatures(error),
      },
    };
  }

  /**
   * Execute failover strategy
   */
  private async executeFailoverStrategy(error: IStructuredError): Promise<IRecoveryResult> {
    return {
      success: true,
      strategy: RecoveryStrategy.FAILOVER,
      message: 'Failover to backup system/protocol',
      metadata: {
        originalComponent: error.context.component,
      },
    };
  }

  /**
   * Execute ignore strategy
   */
  private async executeIgnoreStrategy(error: IStructuredError): Promise<IRecoveryResult> {
    return {
      success: true,
      strategy: RecoveryStrategy.IGNORE,
      message: 'Error ignored (non-critical)',
    };
  }

  /**
   * Determine error severity
   */
  private determineSeverity(error: Error, category: ErrorCategory): ErrorSeverity {
    // Connection failures are critical
    if (category === ErrorCategory.BRIDGE_CONNECTION) {
      return ErrorSeverity.CRITICAL;
    }

    // Communication failures are high priority
    if (category === ErrorCategory.BRIDGE_COMMUNICATION) {
      return ErrorSeverity.HIGH;
    }

    // Handler failures depend on the error type
    if (category === ErrorCategory.HANDLER_EXECUTION) {
      if (error.message.includes('timeout') || error.message.includes('critical')) {
        return ErrorSeverity.HIGH;
      }
      return ErrorSeverity.MEDIUM;
    }

    // Default to medium severity
    return ErrorSeverity.MEDIUM;
  }

  /**
   * Check if error can be retried
   */
  private canRetryError(error: Error, category: ErrorCategory): boolean {
    // Configuration errors shouldn't be retried
    if (category === ErrorCategory.CONFIGURATION) {
      return false;
    }

    // Some specific error types shouldn't be retried
    const nonRetryablePatterns = [
      /invalid.*format/i,
      /malformed/i,
      /unauthorized/i,
      /forbidden/i,
      /not.*found/i,
    ];

    return !nonRetryablePatterns.some(pattern => pattern.test(error.message));
  }

  /**
   * Get maximum retry attempts based on category and severity
   */
  private getMaxRetries(category: ErrorCategory, severity: ErrorSeverity): number {
    if (severity === ErrorSeverity.CRITICAL) {
      return 5;
    }

    if (category === ErrorCategory.BRIDGE_CONNECTION) {
      return 3;
    }

    if (category === ErrorCategory.NETWORK || category === ErrorCategory.TIMEOUT) {
      return 4;
    }

    return 2;
  }

  /**
   * Get features that should be degraded for an error
   */
  private getDegradedFeatures(error: IStructuredError): string[] {
    const features: string[] = [];

    if (error.category === ErrorCategory.BRIDGE_COMMUNICATION) {
      features.push('cross-language-events', 'python-integration');
    }

    if (error.category === ErrorCategory.HANDLER_EXECUTION) {
      features.push(`handler-${error.context.metadata?.handlerName}`);
    }

    return features;
  }

  /**
   * Generate correlation ID for error tracking
   */
  private generateCorrelationId(): string {
    return `corr_${Date.now()}_${Math.random().toString(36).substr(2, 8)}`;
  }

  /**
   * Get all errors
   */
  getErrors(): IStructuredError[] {
    return Array.from(this.errors.values());
  }

  /**
   * Get errors by category
   */
  getErrorsByCategory(category: ErrorCategory): IStructuredError[] {
    return this.getErrors().filter(error => error.category === category);
  }

  /**
   * Get unresolved errors
   */
  getUnresolvedErrors(): IStructuredError[] {
    return this.getErrors().filter(error => !error.resolved);
  }

  /**
   * Get error statistics
   */
  getStatistics(): {
    totalErrors: number;
    resolvedErrors: number;
    unresolvedErrors: number;
    errorsByCategory: Record<ErrorCategory, number>;
    errorsBySeverity: Record<ErrorSeverity, number>;
    circuitBreakerStates: Record<string, CircuitBreakerState>;
  } {
    const errors = this.getErrors();
    const resolved = errors.filter(e => e.resolved);
    const unresolved = errors.filter(e => !e.resolved);

    const errorsByCategory = {} as Record<ErrorCategory, number>;
    const errorsBySeverity = {} as Record<ErrorSeverity, number>;

    // Initialize counters
    Object.values(ErrorCategory).forEach(cat => errorsByCategory[cat] = 0);
    Object.values(ErrorSeverity).forEach(sev => errorsBySeverity[sev] = 0);

    // Count errors
    errors.forEach(error => {
      errorsByCategory[error.category]++;
      errorsBySeverity[error.severity]++;
    });

    // Get circuit breaker states
    const circuitBreakerStates = {} as Record<string, CircuitBreakerState>;
    this.circuitBreakers.forEach((breaker, key) => {
      circuitBreakerStates[key] = breaker.getState();
    });

    return {
      totalErrors: errors.length,
      resolvedErrors: resolved.length,
      unresolvedErrors: unresolved.length,
      errorsByCategory,
      errorsBySeverity,
      circuitBreakerStates,
    };
  }

  /**
   * Clear resolved errors older than specified time
   */
  clearOldErrors(olderThanMs = 3600000): number { // Default 1 hour
    const cutoffTime = Date.now() - olderThanMs;
    let removedCount = 0;

    this.errors.forEach((error, id) => {
      if (error.resolved && 
          error.resolvedAt && 
          error.resolvedAt < cutoffTime) {
        this.errors.delete(id);
        removedCount++;
      }
    });

    return removedCount;
  }

  /**
   * Reset all circuit breakers
   */
  resetCircuitBreakers(): void {
    this.circuitBreakers.forEach(breaker => breaker.reset());
    console.info('All circuit breakers reset');
  }
}

/**
 * Default error handler instance
 */
export const defaultErrorHandler = new EventErrorHandler();

/**
 * Error handler utility functions
 */
export class ErrorUtils {
  /**
   * Create error from exception
   */
  static createError(message: string, category: ErrorCategory, originalError?: Error): Error {
    const error = new Error(message);
    (error as any).category = category;
    if (originalError) {
      (error as any).originalError = originalError;
      error.stack = originalError.stack;
    }
    return error;
  }

  /**
   * Check if error is retryable
   */
  static isRetryableError(error: Error): boolean {
    const retryablePatterns = [
      /timeout/i,
      /connection.*reset/i,
      /network.*error/i,
      /temporary.*failure/i,
      /service.*unavailable/i,
    ];

    return retryablePatterns.some(pattern => pattern.test(error.message));
  }

  /**
   * Extract error context from stack trace
   */
  static extractContextFromStack(error: Error): { file?: string; line?: number; function?: string } {
    if (!error.stack) return {};

    const stackLines = error.stack.split('\n');
    const relevantLine = stackLines.find(line => 
      line.includes('.ts:') || line.includes('.js:')
    );

    if (!relevantLine) return {};

    const match = relevantLine.match(/at\s+(.+?)\s+\((.+?):(\d+):\d+\)/);
    if (match) {
      return {
        function: match[1],
        file: match[2],
        line: parseInt(match[3]),
      };
    }

    return {};
  }
}