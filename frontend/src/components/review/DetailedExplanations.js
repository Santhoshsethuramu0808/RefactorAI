/**
 * DetailedExplanations Component
 * Shows detailed code analysis explanations
 */
import React from 'react';
import { FaLightbulb } from 'react-icons/fa';

const DetailedExplanations = ({ detailed_explanations = {}, className = '' }) => {
  if (!detailed_explanations || Object.keys(detailed_explanations).length === 0) {
    return null;
  }

  const sections = [
    { key: 'code_structure', title: 'Code Structure', icon: 'code' },
    { key: 'security_considerations', title: 'Security', icon: 'shield' },
    { key: 'performance_notes', title: 'Performance', icon: 'tachometer' },
    { key: 'best_practices', title: 'Best Practices', icon: 'star' },
    { key: 'readability_assessment', title: 'Readability', icon: 'book' },
  ];

  return (
      <div className={`card border-0 shadow-sm h-100 ${className}`}>
        <div className="card-header border-bottom-0 bg-transparent pb-0">
          <div className="d-flex align-items-center">
            <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3">
              <FaLightbulb className="text-info" />
            </div>
            <h5 className="mb-0">Detailed Explanations</h5>
          </div>
        </div>
        <div className="card-body">
          <div className="d-flex flex-column gap-3">
            {sections.map(({ key, title, icon }) => {
              const section = detailed_explanations[key];
              if (!section) return null;

              return (
                <div key={key}>
                  <h6 className="fw-semibold mb-1">{title}</h6>
                  <p className="text-muted small mb-0">{section.explanation || 'No analysis available'}</p>
                </div>
              );
            })}
          </div>
        </div>
      </div>
  );
};

export default React.memo(DetailedExplanations);
