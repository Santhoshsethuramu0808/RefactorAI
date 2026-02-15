/**
 * LoadingOverlay - Full-screen or section loading overlay
 * Blocks interaction and provides loading feedback
 */
import React from 'react';
import './LoadingOverlay.css';

const LoadingOverlay = ({
  isLoading = false,
  message = 'Loading...',
  variant = 'default',
  size = 'medium',
  blur = true,
  opaque = false
}) => {
  if (!isLoading) return null;

  return (
    <div
      className={`loading-overlay loading-overlay-${variant}${opaque ? ' loading-overlay-opaque' : ''}${blur ? ' loading-overlay-blur' : ''}`}
      aria-live="polite"
      aria-busy="true"
    >
      <div className="loading-overlay-content">
        <div className={`loading-spinner loading-spinner-${size}`}>
          <svg className="loading-spinner-svg" viewBox="0 0 50 50">
            <circle
              className="loading-spinner-track"
              cx="25"
              cy="25"
              r="20"
              fill="none"
              strokeWidth="4"
            />
            <circle
              className="loading-spinner-head"
              cx="25"
              cy="25"
              r="20"
              fill="none"
              strokeWidth="4"
            />
          </svg>
        </div>
        {message && <p className="loading-message">{message}</p>}
      </div>
    </div>
  );
};

export default LoadingOverlay;
