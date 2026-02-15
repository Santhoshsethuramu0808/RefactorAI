/**
 * Modern Card component with recent design trends
 * Supports various styles, hover effects, and animations
 */

import React from 'react';
import PropTypes from 'prop-types';
import './Card.css';

const Card = ({
  children,
  variant = 'default',
  size = 'medium',
  hoverable = false,
  clickable = false,
  loading = false,
  padding = 'default',
  rounded = 'medium',
  shadow = 'default',
  className = '',
  onClick,
  header,
  footer,
  actions,
  ...props
}) => {
  const baseClasses = 'ui-card';
  const variantClasses = `card-${variant}`;
  const sizeClasses = `card-${size}`;
  const hoverClasses = hoverable ? 'card-hoverable' : '';
  const clickableClasses = clickable ? 'card-clickable' : '';
  const loadingClasses = loading ? 'card-loading' : '';
  const paddingClasses = `card-padding-${padding}`;
  const roundedClasses = `card-rounded-${rounded}`;
  const shadowClasses = `card-shadow-${shadow}`;

  const cardClasses = [
    baseClasses,
    variantClasses,
    sizeClasses,
    hoverClasses,
    clickableClasses,
    loadingClasses,
    paddingClasses,
    roundedClasses,
    shadowClasses,
    className
  ].filter(Boolean).join(' ');

  const handleClick = (e) => {
    if (!loading && onClick) {
      onClick(e);
    }
  };

  return (
    <div className={cardClasses} onClick={handleClick} {...props}>
      {/* Loading overlay */}
      {loading && (
        <div className="card-loading-overlay">
          <div className="card-loading-spinner">
            <svg className="animate-spin" width="24" height="24" viewBox="0 0 24 24">
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="2"
                fill="none"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              />
            </svg>
          </div>
        </div>
      )}

      {/* Card content */}
      <div className="card-content-wrapper">
        {/* Card header */}
        {header && (
          <div className="card-header">
            {header}
          </div>
        )}

        {/* Main content */}
        <div className="card-body">
          {children}
        </div>

        {/* Card actions */}
        {actions && (
          <div className="card-actions">
            {actions}
          </div>
        )}

        {/* Card footer */}
        {footer && (
          <div className="card-footer">
            {footer}
          </div>
        )}
      </div>

      {/* Hover effect overlay */}
      {hoverable && (
        <div className="card-hover-effect" />
      )}
    </div>
  );
};

const CardHeader = ({ children, className = '', ...props }) => (
  <div className={`card-header-content ${className}`} {...props}>
    {children}
  </div>
);

const CardBody = ({ children, className = '', ...props }) => (
  <div className={`card-body-content ${className}`} {...props}>
    {children}
  </div>
);

const CardFooter = ({ children, className = '', ...props }) => (
  <div className={`card-footer-content ${className}`} {...props}>
    {children}
  </div>
);

const CardActions = ({ children, className = '', ...props }) => (
  <div className={`card-actions-content ${className}`} {...props}>
    {children}
  </div>
);

Card.Header = CardHeader;
Card.Body = CardBody;
Card.Footer = CardFooter;
Card.Actions = CardActions;

Card.propTypes = {
  children: PropTypes.node.isRequired,
  variant: PropTypes.oneOf(['default', 'elevated', 'outlined', 'filled']),
  size: PropTypes.oneOf(['small', 'medium', 'large']),
  hoverable: PropTypes.bool,
  clickable: PropTypes.bool,
  loading: PropTypes.bool,
  padding: PropTypes.oneOf(['none', 'small', 'default', 'large']),
  rounded: PropTypes.oneOf(['none', 'small', 'medium', 'large', 'pill']),
  shadow: PropTypes.oneOf(['none', 'small', 'default', 'large', 'xl']),
  className: PropTypes.string,
  onClick: PropTypes.func,
  header: PropTypes.node,
  footer: PropTypes.node,
  actions: PropTypes.node,
};

Card.Header.propTypes = {
  children: PropTypes.node.isRequired,
  className: PropTypes.string,
};

Card.Body.propTypes = {
  children: PropTypes.node.isRequired,
  className: PropTypes.string,
};

Card.Footer.propTypes = {
  children: PropTypes.node.isRequired,
  className: PropTypes.string,
};

Card.Actions.propTypes = {
  children: PropTypes.node.isRequired,
  className: PropTypes.string,
};

export default Card;