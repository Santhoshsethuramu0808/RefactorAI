/**
 * StreamingService - SSE Wrapper for real-time analysis updates (Phase 3 Enhanced)
 * As per flow.md specification with cookie-based authentication
 */
class StreamingService {
  constructor() {
    this.eventSource = null;
    this.reconnectTimer = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.connectionParams = null;
    this.manuallyDisconnected = false;
  }

  /**
   * Connect to review streaming endpoint
   * @param {string} reviewId
   * @param {object} handlers { onProgress, onComplete, onError }
   */
  connect(reviewId, { onProgress, onComplete, onError }) {
    this.connectionParams = { reviewId, onProgress, onComplete, onError };
    this.manuallyDisconnected = false;
    this._openConnection();
  }

  _openConnection() {
    if (!this.connectionParams) return;
    const { reviewId, onProgress, onComplete, onError } = this.connectionParams;

    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }

    // EventSource cannot send Authorization headers.
    // We briefly set a non-httpOnly cookie so Flask-JWT-Extended can read it via
    // its cookie location, then clear it once the connection is open.
    const apiBase = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';
    const token = localStorage.getItem('access_token') || '';
    if (token) {
      document.cookie = `access_token_cookie=${encodeURIComponent(token)}; path=/; SameSite=Strict`;
    }
    const url = `${apiBase}/streaming/review/${reviewId}`;
    this.eventSource = new EventSource(url, { withCredentials: true });

    this.eventSource.onopen = () => {
      this.reconnectAttempts = 0;
    };

    const handlePayload = (event) => {
      try {
        const data = JSON.parse(event.data);

        if (data.status === 'completed' || data.status === 'failed') {
          onComplete(data);
          this.disconnect();
        } else if (data.status === 'processing' || typeof data.percent === 'number') {
          onProgress(data);
        }
      } catch (error) {
        console.error('Error parsing SSE message:', error);
      }
    };

    // Default messages (if backend emits without "event:")
    this.eventSource.onmessage = handlePayload;
    // Named events from backend
    this.eventSource.addEventListener('progress', handlePayload);
    this.eventSource.addEventListener('phase', handlePayload);
    this.eventSource.addEventListener('completed', handlePayload);
    this.eventSource.addEventListener('error', (event) => {
      if (onError) onError(event);
    });

    this.eventSource.onerror = (error) => {
      console.error('SSE Error:', error);
      if (onError) onError(error);

      if (this.manuallyDisconnected) {
        this.disconnect();
        return;
      }

      this._scheduleReconnect();
    };
  }

  _scheduleReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      this.disconnect();
      return;
    }

    this.reconnectAttempts += 1;
    const delay = Math.min(1000 * (2 ** (this.reconnectAttempts - 1)), 10000);

    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
    }

    this.reconnectTimer = setTimeout(() => {
      this._openConnection();
    }, delay);
  }

  disconnect() {
    this.manuallyDisconnected = true;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
    // Clear the temporary SSE auth cookie
    document.cookie = 'access_token_cookie=; path=/; expires=Thu, 01 Jan 1970 00:00:01 GMT; SameSite=Strict';
    this.connectionParams = null;
    this.reconnectAttempts = 0;
  }
}

export const streamingService = new StreamingService();
