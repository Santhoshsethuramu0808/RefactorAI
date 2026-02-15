/**
 * PredictiveAnalytics Component
 * Shows AI predictions for code quality
 */
import React from 'react';
import { FaBug, FaChartLine, FaExclamationTriangle } from 'react-icons/fa';

const PredictiveAnalytics = ({ predictive_analytics = {}, className = '' }) => {
  if (!predictive_analytics) {
    return null;
  }

  const getSeverityColor = (level) => {
    const colors = {
      Low: 'success',
      Medium: 'warning',
      High: 'danger',
    };
    return colors[level] || 'secondary';
  };

  return (
      <div className="row mb-4">
        {/* Bug Likelihood */}
        <div className="col-12">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-body">
              <h6 className="fw-semibold mb-3 d-flex align-items-center">
                <FaBug className="me-2 text-primary" />
                Bug Analysis
              </h6>
              <div className="mb-3">
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="text-muted">Bug Likelihood</span>
                    <span className={`fw-bold text-${getSeverityColor(predictive_analytics.bugAnalysis?.riskLevel)}`}>
                      {predictive_analytics.bugAnalysis?.bugLikelihood || 0}%
                    </span>
                  </div>
                  <div className="progress" style={{ height: '8px' }}>
                    <div
                      className={`progress-bar bg-${getSeverityColor(predictive_analytics.bugAnalysis?.riskLevel)}`}
                      role="progressbar"
                      style={{ width: `${predictive_analytics.bugAnalysis?.bugLikelihood || 0}%` }}
                    />
                  </div>
              </div>
              <div className="mb-3">
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="text-muted">Risk Level</span>
                    <span className={`fw-semibold text-${getSeverityColor(predictive_analytics.bugAnalysis?.riskLevel)}`}>
                      {predictive_analytics.bugAnalysis?.riskLevel || 'Low'}
                    </span>
                  </div>
              </div>
            </div>
          </div>
        </div>

        {/* Maintainability Score */}
        <div className="col-12">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-body">
              <h6 className="fw-semibold mb-3 d-flex align-items-center">
                <FaChartLine className="me-2 text-primary" />
                Maintainability Analysis
              </h6>
              <div className="mb-3">
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="text-muted">Maintainability Score</span>
                    <span className="fw-bold">
                      {predictive_analytics.maintainabilityAnalysis?.maintainabilityScore || 0}/100
                    </span>
                  </div>
                  <div className="progress" style={{ height: '8px' }}>
                    <div
                      className="progress-bar bg-info"
                      role="progressbar"
                      style={{ width: `${predictive_analytics.maintainabilityAnalysis?.maintainabilityScore || 0}%` }}
                    />
                  </div>
              </div>
              <div className="mb-3">
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="text-muted">Grade</span>
                    <span className="fw-semibold">
                      {predictive_analytics.maintainabilityAnalysis?.grade || 'F'}
                    </span>
                  </div>
              </div>
            </div>
          </div>
        </div>

        {/* Technical Debt */}
        <div className="col-12">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-body">
              <h6 className="fw-semibold mb-3 d-flex align-items-center">
                <FaExclamationTriangle className="me-2 text-primary" />
                Technical Debt Analysis
              </h6>
              <div className="mb-3">
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="text-muted">Technical Debt Ratio</span>
                    <span className="fw-bold">
                      {predictive_analytics.technicalDebtAnalysis?.technicalDebtRatio || 0}%
                    </span>
                  </div>
                  <div className="progress" style={{ height: '8px' }}>
                    <div
                      className={`progress-bar bg-${getSeverityColor(predictive_analytics.technicalDebtAnalysis?.debtLevel)}`}
                      role="progressbar"
                      style={{ width: `${predictive_analytics.technicalDebtAnalysis?.technicalDebtRatio || 0}%` }}
                    />
                  </div>
              </div>
              <div className="mb-3">
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="text-muted">Debt Level</span>
                    <span className={`fw-semibold text-${getSeverityColor(predictive_analytics.technicalDebtAnalysis?.debtLevel)}`}>
                      {predictive_analytics.technicalDebtAnalysis?.debtLevel || 'Low'}
                    </span>
                  </div>
              </div>
            </div>
          </div>
        </div>

        {/* Code Metrics */}
        <div className="col-12">
          <div className="card border-0 shadow-sm">
            <div className="card-header border-bottom-0 bg-transparent pb-0">
                  <h6 className="fw-semibold mb-0">Code Metrics</h6>
            </div>
            <div className="card-body">
                  <div className="mb-3">
                    <div className="d-flex justify-content-between">
                      <span className="text-muted">Lines of Code</span>
                      <span className="fw-bold">
                        {predictive_analytics.codeMetrics?.linesOfCode || 0}
                      </span>
                    </div>
                  </div>
                  <div className="mb-3">
                    <div className="d-flex justify-content-between">
                      <span className="text-muted">Functions</span>
                      <span className="fw-bold">
                        {predictive_analytics.codeMetrics?.numFunctions || 0}
                      </span>
                    </div>
                  </div>
                  <div className="mb-3">
                    <div className="d-flex justify-content-between">
                      <span className="text-muted">Cyclomatic Complexity</span>
                      <span className="fw-bold">
                        {predictive_analytics.codeMetrics?.cyclomaticComplexity || 0}
                      </span>
                    </div>
                  </div>
                  <div>
                    <div className="d-flex justify-content-between">
                      <span className="text-muted">Comment Ratio</span>
                      <span className="fw-bold">
                        {predictive_analytics.codeMetrics?.commentRatio || 0}%
                      </span>
                    </div>
                  </div>
            </div>
          </div>
        </div>
      </div>
  );
};

export default React.memo(PredictiveAnalytics);
