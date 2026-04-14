/**
 * SSE (Server-Sent Events) Streaming Utility (flow.md v1.3.0)
 *
 * Handles real-time progress updates for AI code reviews using Server-Sent Events.
 *
 * Features:
 * - Progress events (0-100%)
 * - Phase tracking (structure analysis, bug detection, etc.)
 * - Error handling with auto-reconnect
 * - Rate limiting awareness (max 3 streams per user)
 * - Heartbeat detection
 * - Timeout handling
 *
 * @example
 * const stream = streamReviewProgress(reviewId, {
 *   onProgress: (data) => console.log('Progress:', data.percent),
 *   onPhase: (data) => console.log('Phase:', data.phase),
 *   onCompleted: (data) => console.log('Done!', data),
 *   onError: (data) => console.error('Error:', data.error)
 * });
 */

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

// Review phases as per flow.md
export const REVIEW_PHASES = [
  { id: 'initializing', label: 'Initializing AI review...', icon: '🔄' },
  { id: 'structure_analysis', label: 'Analyzing code structure...', icon: '🔍' },
  { id: 'bug_detection', label: 'Detecting potential bugs...', icon: '🐛' },
  { id: 'security_scan', label: 'Scanning for security issues...', icon: '🔒' },
  { id: 'performance_analysis', label: 'Analyzing performance...', icon: '⚡' },
  { id: 'generating_suggestions', label: 'Generating improvement suggestions...', icon: '💡' },
  { id: 'calculating_score', label: 'Calculating quality score...', icon: '📊' },
  { id: 'finalizing', label: 'Finalizing review...', icon: '✨' }
];

/**
 * Get phase info by phase ID
 */
export const getPhaseInfo = (phaseId) => {
  return REVIEW_PHASES.find(p => p.id === phaseId) || {
    id: 'unknown',
    label: 'Processing...',
    icon: '⏳'
  };
};

/**
 * Stream review progress using SSE
 *
 * @param {string} reviewId - The review ID to stream
 * @param {Object} callbacks - Event callbacks
 * @returns {Object} Stream controller with close() method
 */
export const streamReviewProgress = (reviewId, callbacks = {}) => {
  const {
    onProgress = null,
    onPhase = null,
    onCompleted = null,
    onError = null,
    onHeartbeat = null,
    onTimeout = null,
    onConnectionOpen = null,
    onConnectionClose = null,
    onConnectionError = null
  } = callbacks;

  // Get auth token
  const token = localStorage.getItem('access_token');
  if (!token) {
    if (onConnectionError) {
      onConnectionError(new Error('No authentication token found'));
    }
    return { close: () => {} };
  }

  // Build URL with auth token
  const url = `${API_BASE_URL}/streaming/review/${reviewId}?token=${token}`;

  // Create EventSource with retry configuration
  let eventSource = null;
  let reconnectTimer = null;
  let heartbeatTimer = null;
  let isClosed = false;
  let lastHeartbeat = Date.now();

  // Heartbeat timeout (15 seconds)
  const HEARTBEAT_TIMEOUT = 15000;
  // Connection timeout
  const CONNECTION_TIMEOUT = 300000; // 5 minutes as per flow.md

  const close = () => {
    isClosed = true;
    if (eventSource) {
      eventSource.close();
      eventSource = null;
    }
    if (reconnectTimer) {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer);
      heartbeatTimer = null;
    }
    if (onConnectionClose) {
      onConnectionClose();
    }
  };

  const handleHeartbeatTimeout = () => {
    if (isClosed) return;

    const timeSinceLastHeartbeat = Date.now() - lastHeartbeat;
    if (timeSinceLastHeartbeat > HEARTBEAT_TIMEOUT) {
      console.warn('[SSE] Heartbeat timeout, reconnecting...');
      close();
      reconnect();
    }
  };

  const handleConnectionTimeout = () => {
    if (isClosed) return;

    console.warn('[SSE] Connection timeout');
    if (onTimeout) {
      onTimeout();
    }
    close();
  };

  const connect = () => {
    try {
      eventSource = new EventSource(url);

      // Connection opened
      eventSource.onopen = () => {
        console.log('[SSE] Connection opened');
        lastHeartbeat = Date.now();

        // Start heartbeat monitoring
        heartbeatTimer = setInterval(handleHeartbeatTimeout, 5000);

        // Set connection timeout
        reconnectTimer = setTimeout(handleConnectionTimeout, CONNECTION_TIMEOUT);

        if (onConnectionOpen) {
          onConnectionOpen();
        }
      };

      // Error handling
      eventSource.onerror = (error) => {
        console.error('[SSE] Connection error:', error);

        if (onConnectionError) {
          onConnectionError(error);
        }

        // Don't reconnect immediately, wait a bit
        if (!isClosed) {
          reconnectTimer = setTimeout(() => {
            if (!isClosed) {
              reconnect();
            }
          }, 3000);
        }
      };

      // Progress event
      eventSource.addEventListener('progress', (e) => {
        try {
          const data = JSON.parse(e.data);
          lastHeartbeat = Date.now();

          console.log('[SSE] Progress:', data);

          if (onProgress) {
            onProgress(data);
          }
        } catch (err) {
          console.error('[SSE] Failed to parse progress event:', err);
        }
      });

      // Phase event
      eventSource.addEventListener('phase', (e) => {
        try {
          const data = JSON.parse(e.data);
          lastHeartbeat = Date.now();

          console.log('[SSE] Phase:', data.phase, data.message);

          if (onPhase) {
            onPhase(data);
          }
        } catch (err) {
          console.error('[SSE] Failed to parse phase event:', err);
        }
      });

      // Completed event
      eventSource.addEventListener('completed', (e) => {
        try {
          const data = JSON.parse(e.data);
          lastHeartbeat = Date.now();

          console.log('[SSE] Completed:', data);

          if (onCompleted) {
            onCompleted(data);
          }

          // Close connection after completion
          close();
        } catch (err) {
          console.error('[SSE] Failed to parse completed event:', err);
        }
      });

      // Error event
      eventSource.addEventListener('error', (e) => {
        try {
          const data = JSON.parse(e.data);
          lastHeartbeat = Date.now();

          console.error('[SSE] Server error:', data.error);

          if (onError) {
            onError(data);
          }

          // Close connection on error
          close();
        } catch (err) {
          console.error('[SSE] Failed to parse error event:', err);
        }
      });

      // Heartbeat event
      eventSource.addEventListener('heartbeat', (e) => {
        try {
          const data = JSON.parse(e.data);
          lastHeartbeat = Date.now();

          if (onHeartbeat) {
            onHeartbeat(data);
          }
        } catch (err) {
          // Heartbeat parsing failed, but still update timestamp
          lastHeartbeat = Date.now();
        }
      });

      // Timeout event
      eventSource.addEventListener('timeout', (e) => {
        try {
          const data = JSON.parse(e.data);
          lastHeartbeat = Date.now();

          console.warn('[SSE] Stream timeout:', data.message);

          if (onTimeout) {
            onTimeout(data);
          }

          // Auto-reconnect on timeout (flow.md spec)
          close();
          reconnect();
        } catch (err) {
          console.error('[SSE] Failed to parse timeout event:', err);
        }
      });

    } catch (error) {
      console.error('[SSE] Failed to create EventSource:', error);
      if (onConnectionError) {
        onConnectionError(error);
      }
    }
  };

  const reconnect = () => {
    if (isClosed) return;

    console.log('[SSE] Reconnecting...');
    close();

    // Small delay before reconnect
    reconnectTimer = setTimeout(() => {
      if (!isClosed) {
        connect();
      }
    }, 1000);
  };

  // Start connection
  connect();

  // Return controller
  return {
    close,
    isClosed: () => isClosed,
    reconnect
  };
};

/**
 * Hook for streaming review progress (for React components)
 *
 * @param {string} reviewId - The review ID to stream
 * @returns {Object} Stream state and controller
 */
export const useReviewStream = (reviewId) => {
  const [state, setState] = React.useState({
    progress: 0,
    phase: null,
    phaseInfo: null,
    status: 'connecting',
    error: null,
    reviewResult: null
  });

  const streamRef = React.useRef(null);

  React.useEffect(() => {
    if (!reviewId) return;

    streamRef.current = streamReviewProgress(reviewId, {
      onConnectionOpen: () => {
        setState(prev => ({ ...prev, status: 'connected', error: null }));
      },
      onConnectionClose: () => {
        setState(prev => ({ ...prev, status: 'disconnected' }));
      },
      onConnectionError: (error) => {
        setState(prev => ({ ...prev, status: 'error', error: error.message }));
      },
      onProgress: (data) => {
        setState(prev => ({ ...prev, progress: data.percent }));
      },
      onPhase: (data) => {
        const phaseInfo = getPhaseInfo(data.phase);
        setState(prev => ({ ...prev, phase: data.phase, phaseInfo }));
      },
      onCompleted: (data) => {
        setState(prev => ({ ...prev, status: 'completed', progress: 100, reviewResult: data }));
      },
      onError: (data) => {
        setState(prev => ({ ...prev, status: 'failed', error: data.error }));
      },
      onTimeout: () => {
        setState(prev => ({ ...prev, status: 'timeout', error: 'Stream timeout - please reconnect' }));
      }
    });

    return () => {
      if (streamRef.current) {
        streamRef.current.close();
      }
    };
  }, [reviewId]);

  return {
    ...state,
    close: () => streamRef.current?.close(),
    reconnect: () => streamRef.current?.reconnect(),
    isStreaming: state.status === 'connected' || state.status === 'connecting'
  };
};

/**
 * Quick status check (non-streaming)
 * Useful for polling when SSE is not available
 *
 * @param {string} reviewId - The review ID
 * @returns {Promise<Object>} Review status
 */
export const getReviewStatus = async (reviewId) => {
  const token = localStorage.getItem('access_token');
  if (!token) {
    throw new Error('No authentication token found');
  }

  const response = await fetch(`${API_BASE_URL}/streaming/status/${reviewId}`, {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  return response.json();
};

/**
 * Calculate progress percentage from phase index
 *
 * @param {string} phaseId - Current phase ID
 * @returns {number} Progress percentage (0-100)
 */
export const calculateProgressFromPhase = (phaseId) => {
  const phaseIndex = REVIEW_PHASES.findIndex(p => p.id === phaseId);
  if (phaseIndex === -1) return 0;
  return Math.round((phaseIndex / REVIEW_PHASES.length) * 100);
};

export default streamReviewProgress;
