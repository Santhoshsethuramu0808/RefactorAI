/**
 * Modern Input component with recent design trends
 * Supports various input types, validation, and states
 */

import React from 'react';
import PropTypes from 'prop-types';
import './Input.css';

const Input = ({
  label,
  type = 'text',
  value,
  onChange,
  placeholder,
  disabled = false,
  error,
  required = false,
  readOnly = false,
  size = 'medium',
  variant = 'default',
  leftIcon,
  rightIcon,
  helpText,
  maxLength,
  minLength,
  pattern,
  autoComplete,
  autoFocus,
  name,
  id,
  className = '',
  ...props
}) => {
  const [isFocused, setIsFocused] = React.useState(false);
  const [showPassword, setShowPassword] = React.useState(false);

  const inputId = id || `input-${name || Math.random().toString(36).substr(2, 9)}`;
  const hasValue = value && value !== '';
  const hasError = error && error !== '';

  const handleFocus = (e) => {
    setIsFocused(true);
    if (onFocus) onFocus(e);
  };

  const handleBlur = (e) => {
    setIsFocused(false);
    if (onBlur) onBlur(e);
  };

  const handleChange = (e) => {
    const newValue = e.target.value;
    if (onChange) {
      onChange(newValue, e);
    }
  };

  const togglePasswordVisibility = () => {
    setShowPassword(!showPassword);
  };

  const baseClasses = 'ui-input-wrapper';
  const sizeClasses = `input-${size}`;
  const variantClasses = `input-${variant}`;
  const stateClasses = hasError ? 'input-error' :
                      disabled ? 'input-disabled' :
                      hasValue ? 'input-filled' : '';
  const focusClasses = isFocused ? 'input-focused' : '';

  const wrapperClasses = [
    baseClasses,
    sizeClasses,
    variantClasses,
    stateClasses,
    focusClasses,
    className
  ].filter(Boolean).join(' ');

  const inputType = type === 'password' && showPassword ? 'text' : type;

  const inputProps = {
    type: inputType,
    value,
    onChange: handleChange,
    placeholder,
    disabled,
    readOnly,
    maxLength,
    minLength,
    pattern,
    autoComplete,
    autoFocus,
    name,
    id: inputId,
    required,
    ...props
  };

  return (
    <div className={wrapperClasses}>
      {/* Label */}
      {label && (
        <label
          htmlFor={inputId}
          className="input-label"
        >
          {label}
          {required && <span className="input-required">*</span>}
        </label>
      )}

      {/* Input wrapper */}
      <div className="input-container">
        {/* Left icon */}
        {leftIcon && (
          <div className="input-left-icon">
            {leftIcon}
          </div>
        )}

        {/* Input field */}
        <input
          {...inputProps}
          className="input-field"
          onFocus={handleFocus}
          onBlur={handleBlur}
        />

        {/* Right icon */}
        {rightIcon && (
          <div className="input-right-icon">
            {rightIcon}
          </div>
        )}

        {/* Password toggle */}
        {type === 'password' && (
          <button
            type="button"
            className="input-password-toggle"
            onClick={togglePasswordVisibility}
            tabIndex={-1}
          >
            {showPassword ? (
              <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
                <path d="M13.354 3.646a.5.5 0 0 0-.708 0l-8 8a.5.5 0 0 0 .708.708l8-8a.5.5 0 0 0 0-.708z"/>
                <path d="M3.646 3.646a.5.5 0 0 0 0 .708l8 8a.5.5 0 0 0 .708-.708l-8-8a.5.5 0 0 0-.708 0z"/>
              </svg>
            ) : (
              <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
                <path d="M8 2a6 6 0 0 0-6 6c0 1.847.89 3.493 2.287 4.542.143.111.237.269.237.431v.462a1 1 0 0 0 1 1h4a1 1 0 0 0 1-1v-.462c0-.162.094-.32.237-.431A5.99 5.99 0 0 0 14 8a6 6 0 0 0-6-6zM7 6a1 1 0 1 1 2 0 1 1 0 0 1-2 0z"/>
              </svg>
            )}
          </button>
        )}

        {/* Character counter */}
        {maxLength && (
          <div className="input-counter">
            {value?.length || 0}/{maxLength}
          </div>
        )}
      </div>

      {/* Help text */}
      {helpText && !hasError && (
        <div className="input-help">
          {helpText}
        </div>
      )}

      {/* Error message */}
      {hasError && (
        <div className="input-error-message">
          {error}
        </div>
      )}
    </div>
  );
};

const InputGroup = ({ children, className = '', ...props }) => (
  <div className={`input-group ${className}`} {...props}>
    {children}
  </div>
);

const InputAddon = ({ children, position = 'left', className = '', ...props }) => (
  <div className={`input-addon input-addon-${position} ${className}`} {...props}>
    {children}
  </div>
);

Input.Group = InputGroup;
Input.Addon = InputAddon;

Input.propTypes = {
  label: PropTypes.string,
  type: PropTypes.oneOf(['text', 'password', 'email', 'number', 'tel', 'url', 'search', 'date', 'datetime-local', 'time', 'month', 'week']),
  value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
  onChange: PropTypes.func,
  placeholder: PropTypes.string,
  disabled: PropTypes.bool,
  error: PropTypes.string,
  required: PropTypes.bool,
  readOnly: PropTypes.bool,
  size: PropTypes.oneOf(['small', 'medium', 'large']),
  variant: PropTypes.oneOf(['default', 'filled', 'outlined', 'underlined']),
  leftIcon: PropTypes.node,
  rightIcon: PropTypes.node,
  helpText: PropTypes.string,
  maxLength: PropTypes.number,
  minLength: PropTypes.number,
  pattern: PropTypes.string,
  autoComplete: PropTypes.string,
  autoFocus: PropTypes.bool,
  name: PropTypes.string,
  id: PropTypes.string,
  className: PropTypes.string,
  onFocus: PropTypes.func,
  onBlur: PropTypes.func,
};

Input.Group.propTypes = {
  children: PropTypes.node.isRequired,
  className: PropTypes.string,
};

Input.Addon.propTypes = {
  children: PropTypes.node.isRequired,
  position: PropTypes.oneOf(['left', 'right']),
  className: PropTypes.string,
};

export default Input;