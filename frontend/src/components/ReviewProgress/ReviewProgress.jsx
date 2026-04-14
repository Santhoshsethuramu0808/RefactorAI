/**
 * ReviewProgress Component (flow.md v1.3.0)
 *
 * Displays real-time progress for AI code reviews using SSE streaming.
 *
 * Features:
 * - Progress bar with percentage
 * - Current phase display with icon and message
 * - Auto-refresh when review completes
 * - Error handling with retry option
 * - Timeout handling with auto-reconnect
 *
 * @example
 * <ReviewProgress
 *   reviewId="123456789"
 *   onComplete={(result) => console.log('Done!', result)}
 *   onError={(error) => console.error('Error:', error)}
 * />
 */

import React, { useState, useEffect, useCallback } from 'react';
import { streamReviewProgress, getReviewStatus, getPhaseInfo, calculateProgressFromPhase } from '../../utils/sse';
import './ReviewProgress.css';

const ReviewProgress = ({
  reviewId,
  onComplete = null,
  onError = null,
  onTimeout = null,
  autoRefresh = true,
  refreshDelay = 2000
}) => {
  const [state, setState] = useState({
    progress: 0,
    phase: null,
    phaseInfo: null,
    status: 'connecting', // connecting, connected, processing, completed, failed, timeout, error
    message: '',
    error: null
  });

  const [retryCount, setRetryCount] = useState(0);
  const streamRef = React.useRef(null);
  const pollTimerRef = React.useRef(null);

  const handleComplete = useCallback((result) => {
    setState(prev => ({
      ...prev,
      status: 'completed',
      progress: 100,
      message: 'Review completed successfully!'
    }));

    if (onComplete) {
      onComplete(result);
    }

    // Auto-refresh parent component after delay
    if (autoRefresh) {
      pollTimerRef.current = setTimeout(() => {
        window.location.reload();
      }, refreshDelay);
    }
  }, [onComplete, autoRefresh, refreshDelay]);

  const handleError = useCallback((errorData) => {
    setState(prev => ({
      ...prev,
      status: 'failed',
      error: errorData.error || 'An error occurred during review',
      message: errorData.error || 'Review failed'
    }));

    if (onError) {
      onError(errorData);
    }
  }, [onError]);

  const handleTimeout = useCallback(() => {
    setState(prev => ({
      ...prev,
      status: 'timeout',
      error: 'Stream timeout - please retry',
      message: 'Connection timed out'
    }));

    if (onTimeout) {
      onTimeout();
    }
  }, [onTimeout]);

  const handleRetry = useCallback(() => {
    setRetryCount(prev => prev + 1);
    setState(prev => ({
      ...prev,
      status: 'connecting',
      error: null,
      message: 'Reconnecting...'
    }));

    // Close existing stream
    if (streamRef.current) {
      streamRef.current.close();
    }

    // Start new stream
    startStream();
  }, []);

  const handleProgress = useCallback((data) => {
    setState(prev => ({
      ...prev,
      progress: data.percent || prev.progress,
      status: 'processing',
      message: data.message || ''
    }));
  }, []);

  const handlePhase = useCallback((data) => {
    const phaseInfo = getPhaseInfo(data.phase);
    setState(prev => ({
      ...prev,
      phase: data.phase,
      phaseInfo,
      status: 'processing',
      message: data.message || phaseInfo.label
    }));
  }, []);

  const startStream = useCallback(() => {
    if (!reviewId) return;

    streamRef.current = streamReviewProgress(reviewId, {
      onConnectionOpen: () => {
        setState(prev => ({
          ...prev,
          status: 'connected',
          message: 'Connected to review stream'
        }));
      },
      onConnectionClose: () => {
        setState(prev => ({
          ...prev,
          status: 'disconnected'
        }));
      },
      onConnectionError: (error) => {
        setState(prev => ({
          ...prev,
          status: 'error',
          error: 'Failed to connect to review stream',
          message: 'Connection failed'
        }));
      },
      onProgress: handleProgress,
      onPhase: handlePhase,
      onCompleted: handleComplete,
      onError: handleError,
      onTimeout: handleTimeout
    });
  }, [reviewId, handleProgress, handlePhase, handleComplete, handleError, handleTimeout]);

  // Cleanup on unmount
  useEffect(() => {
    startStream();

    return () => {
      if (streamRef.current) {
        streamRef.current.close();
      }
      if (pollTimerRef.current) {
        clearTimeout(pollTimerRef.current);
      }
    };
  }, [reviewId, startStream]);

  // Render based on status
  const renderContent = () => {
    switch (state.status) {
      case 'connecting':
      case 'connected':
        return (
          <div className="review-progress connecting">
            <div className="progress-spinner"></div>
            <p>{state.message || 'Connecting to review stream...'}</p>
          </div>
        );

      case 'processing':
        return (
          <div className="review-progress processing">
            {/* Progress Bar */}
            <div className="progress-container">
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${state.progress}%` }}
                  role="progressbar"
                  aria-valuenow={state.progress}
                  aria-valuemin="0"
                  aria-valuemax="100"
                >
                  <span className="progress-text">{state.progress}%</span>
                </div>
              </div>
            </div>

            {/* Phase Info */}
            {state.phaseInfo && (
              <div className="phase-info">
                <span className="phase-icon">{state.phaseInfo.icon}</span>
                <span className="phase-label">{state.phaseInfo.label}</span>
              </div>
            )}

            {/* Message */}
            {state.message && (
              <p className="progress-message">{state.message}</p>
            )}
          </div>
        );

      case 'completed':
        return (
          <div className="review-progress completed">
            <div className="completion-icon">✓</div>
            <h3>Review Completed!</h3>
            <p>{state.message}</p>
            {autoRefresh && (
              <p className="refresh-hint">
                Refreshing in {refreshDelay / 1000} seconds...
              </p>
            )}
          </div>
        );

      case 'failed':
        return (
          <div className="review-progress failed">
            <div className="error-icon">✕</div>
            <h3>Review Failed</h3>
            <p className="error-message">{state.error}</p>
            <button
              className="retry-button"
              onClick={handleRetry}
            >
              Try Again
            </button>
          </div>
        );

      case 'timeout':
        return (
          <div className="review-progress timeout">
            <div className="timeout-icon">⏱</div>
            <h3>Connection Timeout</h3>
            <p>The review is taking longer than expected. It may still be processing in the background.</p>
            <div className="timeout-actions">
              <button
                className="retry-button"
                onClick={handleRetry}
              >
                Reconnect
              </button>
              <button
                className="check-button"
                onClick={() => window.location.reload()}
              >
                Refresh Page
              </button>
            </div>
          </div>
        );

      case 'error':
        return (
          <div className="review-progress error">
            <div className="error-icon">⚠</div>
            <h3>Connection Error</h3>
            <p>{state.error}</p>
            <button
              className="retry-button"
              onClick={handleRetry}
            >
              Retry ({retryCount})
            </button>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className={`review-progress-wrapper status-${state.status}`}>
      {renderContent()}
    </div>
  );
};

export default ReviewProgress;
