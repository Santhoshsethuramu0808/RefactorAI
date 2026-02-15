/**
 * Scorecard Component
 * Displays code quality metrics with progress bars
 */
import React from 'react';
import { FaCheck } from 'react-icons/fa';

const Scorecard = ({ scorecard = {}, className = '' }) => {
  if (!scorecard || Object.keys(scorecard).length === 0) {
    return (
      <div className={`text-center py-4 ${className}`}>
        <div className="bg-light rounded-circle d-flex align-items-center justify-content-center mx-auto mb-3"
          style={{ width: '60px', height: '60px' }}>
          <FaCheck className="text-muted" size={24} />
        </div>
        <p className="text-muted mb-0">No scorecard available</p>
      </div>
    );
  }

  const getColor = (value) => {
    if (value >= 80) return 'bg-success';
    if (value >= 60) return 'bg-warning';
    return 'bg-danger';
  };

  return (
      <div className="d-flex flex-column gap-4">
        {Object.entries(scorecard).map(([key, value]) => (
          <div key={key} className="position-relative">
            <div className="d-flex justify-content-between mb-2">
              <span className="text-capitalize fw-semibold">{key.replace('_', ' ')}</span>
              <span className="fw-bold">{value}/100</span>
            </div>
            <div className="progress" style={{ height: '8px' }}>
              <div
                className={`progress-bar ${getColor(value)}`}
                role="progressbar"
                style={{ width: `${value}%` }}
                aria-valuenow={value}
                aria-valuemin="0"
                aria-valuemax="100"
              />
            </div>
          </div>
        ))}
      </div>
  );
};

export default React.memo(Scorecard);
