/**
 * LoadingButton - Button with integrated loading state
 * Prevents double-submission and provides feedback
 */
import React from 'react';
import './LoadingButton.css';

const LoadingButton = ({
  children,
  isLoading = false,
  disabled = false,
  variant = 'primary',
  size = 'medium',
  fullWidth = false,
  leftIcon: LeftIcon,
  rightIcon: RightIcon,
  onClick,
  className = '',
  ...props
}) => {
  const baseClass = `loading-button loading-button-${variant} loading-button-${size}${fullWidth ? ' loading-button-full' : ''}${isLoading ? ' loading-button-loading' : ''}${className ? ` ${className}` : ''}`;

  return (
    <button
      className={baseClass}
      disabled={disabled || isLoading}
      onClick={onClick}
      {...props}
    >
      {LeftIcon && !isLoading && <LeftIcon className="loading-button-icon" />}
      {isLoading && (
        <span className="loading-button-spinner" aria-hidden="true">
          <svg className="loading-button-spinner-svg" viewBox="0 0 50 50">
            <circle
              className="loading-button-spinner-circle"
              cx="25"
              cy="25"
              r="20"
              fill="none"
              strokeWidth="4"
            />
          </svg>
        </span>
      )}
      <span className="loading-button-content">
        {isLoading ? 'Loading...' : children}
      </span>
      {RightIcon && !isLoading && <RightIcon className="loading-button-icon" />}
    </button>
  );
};

export default LoadingButton;
