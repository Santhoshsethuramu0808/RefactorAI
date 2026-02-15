/**
 * SkeletonList - Loading placeholder for list/table views
 * Used in Review History, Submissions, Admin Users
 */
import React from 'react';
import SkeletonLoader from './SkeletonLoader';
import './SkeletonList.css';

const SkeletonList = ({
  count = 5,
  showHeader = true,
  variant = 'list',
  className = ''
}) => {
  return (
    <div className={`skeleton-list${className ? ` ${className}` : ''}`}>
      {showHeader && (
        <div className="skeleton-list-header">
          <SkeletonLoader type="rect" height={32} width={120} />
          <SkeletonLoader type="rect" height={32} width={80} />
        </div>
      )}
      <div className="skeleton-list-items">
        {Array.from({ length: count }).map((_, index) => (
          <div key={index} className="skeleton-list-item">
            <SkeletonLoader type="text" lines={1} width="40%" />
            <SkeletonLoader type="text" lines={1} width="25%" />
            <SkeletonLoader type="rect" width={70} height={24} />
          </div>
        ))}
      </div>
    </div>
  );
};

export default SkeletonList;
