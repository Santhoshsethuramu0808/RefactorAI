/**
 * SkeletonCard - Loading placeholder for card components
 * Used in Dashboard, Review History, and Admin components
 */
import React from 'react';
import SkeletonLoader from './SkeletonLoader';
import './SkeletonCard.css';

const SkeletonCard = ({
  avatar = false,
  titleLines = 1,
  textLines = 3,
  action = false,
  className = ''
}) => {
  return (
    <div className={`skeleton-card${className ? ` ${className}` : ''}`}>
      {avatar && (
        <div className="skeleton-card-header">
          <SkeletonLoader type="circle" width={40} height={40} />
          <div className="skeleton-card-meta">
            <SkeletonLoader type="text" lines={1} width="60%" />
            <SkeletonLoader type="text" lines={1} width="40%" />
          </div>
        </div>
      )}
      <div className="skeleton-card-body">
        <SkeletonLoader type="text" lines={titleLines} width="80%" />
        <SkeletonLoader type="text" lines={textLines} />
      </div>
      {action && (
        <div className="skeleton-card-footer">
          <SkeletonLoader type="rect" width={80} height={32} />
        </div>
      )}
    </div>
  );
};

export default SkeletonCard;
