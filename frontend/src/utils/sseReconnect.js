/**
 * SSE Reconnection Utility with Exponential Backoff (Phase 3)
 * Provides robust reconnection strategy for SSE connections.

 Features:
 * - Exponential backoff with jitter
 * - Maximum delay cap (30 seconds)
 * - Reconnection attempt limit (5 attempts)
 * - Permanent failure callback
 * - Authentication error detection
 */

export class SSEReconnectManager {
  constructor(options = {}) {
    this.maxAttempts = options.maxAttempts || 5;
    this.baseDelay = options.baseDelay || 1000; // 1 second
    this.maxDelay = options.maxDelay || 30000; // 30 seconds
    this.jitterFactor = options.jitterFactor || 0.1; // 10% jitter

    this.attempts = 0;
    this.currentEventSource = null;
    this.connectionParams = null;
    this.isManuallyDisconnected = false;
    this.reconnectTimer = null;
  }

  /**
   * Connect with exponential backoff strategy
   *
   * @param {string} url - SSE endpoint URL
   * @param {object} handlers - Event handlers
   * @param {object} options - Connection options
   * @returns {EventSource} - The created EventSource
   */
  connect(url, handlers = {}, options = {}) {
    this.connectionParams = { url, handlers, options };
    this.isManuallyDisconnected = false;
    this.attempts = 0;

    return this._connectWithRetry();
  }

  _connectWithRetry() {
    // Check max attempts
    if (this.attempts >= this.maxAttempts) {
      if (this.connectionParams?.handlers?.onPermanentFailure) {
        this.connectionParams.handlers.onPermanentFailure();
      }
      return null;
    }

    const { url, handlers, options } = this.connectionParams;

    // Close existing connection
    if (this.currentEventSource) {
      this.currentEventSource.close();
    }

    // Create new EventSource
    try {
      this.currentEventSource = new EventSource(url, {
        withCredentials: true
      });

      // Set up event handlers
      this._setupEventHandlers(handlers);

    } catch (error) {
      console.error('Failed to create EventSource:', error);
      this._scheduleReconnect(error);
      return null;
    }

    return this.currentEventSource;
  }

  _setupEventHandlers(handlers) {
    const eventSource = this.currentEventSource;
    if (!eventSource) return;

    // Connection opened - reset attempts
    eventSource.onopen = () => {
      this.attempts = 0;
      console.log('SSE connection established');
      if (handlers.onOpen) {
        handlers.onOpen();
      }
    };

    // Handle progress events
    const handlePayload = (event) => {
      try {
        const data = JSON.parse(event.data);

        if (data.status === 'completed' || data.status === 'failed') {
          if (handlers.onComplete) {
            handlers.onComplete(data);
          }
          this.disconnect();
        } else if (data.status === 'processing' || typeof data.percent === 'number') {
          if (handlers.onProgress) {
            handlers.onProgress(data);
          }
        }
      } catch (error) {
        console.error('Error parsing SSE message:', error);
      }
    };

    // Default message handler
    eventSource.onmessage = handlePayload;

    // Named event handlers
    if (handlers.onProgress) {
      eventSource.addEventListener('progress', handlePayload);
    }
    if (handlers.onPhase) {
      eventSource.addEventListener('phase', handlePayload);
    }
    if (handlers.onComplete) {
      eventSource.addEventListener('completed', handlePayload);
    }

    // Error handler with backoff
    eventSource.onerror = (error) => {
      console.error('SSE error:', error);

      // Check for authentication errors (401/403 responses)
      if (this._isAuthError(error)) {
        if (handlers.onAuthError) {
          handlers.onAuthError(error);
        }
        this.disconnect();
        return;
      }

      if (handlers.onError) {
        handlers.onError(error);
      }

      // Schedule reconnection if not manually disconnected
      if (!this.isManuallyDisconnected) {
        this._scheduleReconnect(error);
      }
    };
  }

  _isAuthError(error) {
    // Detect 401/403 authentication errors
    // EventSource doesn't provide status codes directly,
    // but we can infer from error type
    return error &&
           (error.type === 'error' ||
            error.message?.includes('401') ||
            error.message?.includes('403') ||
            error.message?.includes('Authentication') ||
            error.message?.includes('Unauthorized'));
  }

  _scheduleReconnect(lastError = null) {
    // Clear existing timer
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    this.attempts++;

    // Calculate delay with exponential backoff
    const baseDelay = this.baseDelay * Math.pow(2, this.attempts - 1);
    const cappedDelay = Math.min(baseDelay, this.maxDelay);

    // Add jitter to avoid thundering herd
    const jitter = cappedDelay * this.jitterFactor * (Math.random() * 2 - 1);
    const finalDelay = Math.max(cappedDelay + jitter, 0);

    console.log(`SSE reconnect attempt ${this.attempts}/${this.maxAttempts} in ${Math.round(finalDelay)}ms`);

    // Schedule reconnection
    this.reconnectTimer = setTimeout(() => {
      this._connectWithRetry();
    }, finalDelay);

    return finalDelay;
  }

  disconnect() {
    this.isManuallyDisconnected = true;

    // Clear reconnect timer
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    // Close EventSource
    if (this.currentEventSource) {
      this.currentEventSource.close();
      this.currentEventSource = null;
    }

    this.connectionParams = null;
    this.attempts = 0;
  }

  /**
   * Get current reconnection attempt count
   */
  getAttempts() {
    return this.attempts;
  }

  /**
   * Get current EventSource instance
   */
  getEventSource() {
    return this.currentEventSource;
  }
}

/**
 * Convenience function to create SSE connection with backoff
 *
 * @param {string} url - SSE endpoint URL
 * @param {object} handlers - Event handlers
 * @param {object} options - Reconnection options
 * @returns {SSEReconnectManager} - Reconnection manager instance
 */
export function connectWithBackoff(url, handlers = {}, options = {}) {
  const manager = new SSEReconnectManager(options);
  manager.connect(url, handlers, options);
  return manager;
}

export default SSEReconnectManager;
