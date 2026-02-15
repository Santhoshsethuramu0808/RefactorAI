/**
 * SkeletonLoader - Animated placeholder for loading states
 * Provides visual feedback while content is being fetched
 */
import React from 'react';
import './SkeletonLoader.css';

const SkeletonLoader = ({
  type = 'text',
  lines = 3,
  width = '100%',
  height = 'auto',
  variant = 'default',
  className = '',
  animation = true
}) => {
  const baseClass = `skeleton skeleton-${variant}${animation ? ' skeleton-animated' : ''}${className ? ` ${className}` : ''}`;

  const style = {};
  if (width !== '100%') style.width = width;
  if (height !== 'auto') style.height = height;

  if (type === 'text') {
    return (
      <div className={baseClass} style={style}>
        {Array.from({ length: lines }).map((_, index) => (
          <div
            key={index}
            className="skeleton-line"
            style={{
              width: index === lines - 1 ? '70%' : '100%',
              animationDelay: `${index * 0.1}s`
            }}
          />
        ))}
      </div>
    );
  }

  if (type === 'circle') {
    return (
      <div className={`${baseClass} skeleton-circle`} style={style} />
    );
  }

  if (type === 'rect') {
    return (
      <div className={`${baseClass} skeleton-rect`} style={style} />
    );
  }

  return null;
};

export default SkeletonLoader;
