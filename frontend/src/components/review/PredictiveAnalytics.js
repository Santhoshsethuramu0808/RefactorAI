/**
 * PredictiveAnalytics Component
 * Shows AI predictions for code quality
 */
import React from 'react';
import { FaBug, FaChartLine, FaExclamationTriangle, FaCode } from 'react-icons/fa';

const riskColor = (level) => {
  const map = { Low: 'var(--success)', Medium: 'var(--warning)', High: 'var(--danger)', Critical: 'var(--danger)' };
  return map[level] || 'var(--text-secondary)';
};

const riskBadgeClass = (level) => {
  const map = { Low: 'paas-badge-success', Medium: 'paas-badge-warning', High: 'paas-badge-danger', Critical: 'paas-badge-danger' };
  return map[level] || 'paas-badge-info';
};

const ProgressBar = ({ value, level }) => {
  const color =
    level === 'High' || level === 'Critical' ? 'var(--danger)'
    : level === 'Medium' ? 'var(--warning)'
    : 'var(--success)';
  return (
    <div style={{ height: '6px', borderRadius: '3px', background: 'var(--surface-dim)', overflow: 'hidden', marginTop: '6px' }}>
      <div style={{ height: '100%', width: `${Math.min(value, 100)}%`, background: color, borderRadius: '3px', transition: 'width 0.4s ease' }} />
    </div>
  );
};

const MetricRow = ({ label, value }) => (
  <div className="d-flex justify-content-between align-items-center py-2"
    style={{ borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.06))' }}>
    <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>{label}</span>
    <span style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: '0.9rem' }}>{value}</span>
  </div>
);

const PredictiveAnalytics = ({ predictive_analytics = {} }) => {
  if (!predictive_analytics) return null;

  const bug = predictive_analytics.bugAnalysis || {};
  const maint = predictive_analytics.maintainabilityAnalysis || {};
  const debt = predictive_analytics.technicalDebtAnalysis || {};
  const metrics = predictive_analytics.codeMetrics || {};

  const bugPct = bug.bugLikelihood ?? 0;
  const maintPct = maint.maintainabilityScore ?? 0;
  const debtPct = debt.technicalDebtRatio ?? 0;

  return (
    <div className="mb-4">

      {/* Bug Analysis */}
      <div className="paas-card mb-3">
        <div className="d-flex align-items-center gap-2 mb-3">
          <div className="rounded-circle d-flex align-items-center justify-content-center tone-surface-high"
            style={{ width: 32, height: 32, flexShrink: 0 }}>
            <FaBug style={{ color: 'var(--danger)', fontSize: '0.85rem' }} />
          </div>
          <h6 className="mb-0 fw-semibold" style={{ color: 'var(--text-primary)' }}>Bug Analysis</h6>
        </div>
        <div className="d-flex justify-content-between align-items-center mb-1">
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Bug Likelihood</span>
          <span className={`paas-badge ${riskBadgeClass(bug.riskLevel)}`}>{bugPct}%</span>
        </div>
        <ProgressBar value={bugPct} level={bug.riskLevel} />
        <div className="d-flex justify-content-between align-items-center mt-3">
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Risk Level</span>
          <span className="fw-semibold" style={{ color: riskColor(bug.riskLevel), fontSize: '0.9rem' }}>
            {bug.riskLevel || 'Low'}
          </span>
        </div>
      </div>

      {/* Maintainability */}
      <div className="paas-card mb-3">
        <div className="d-flex align-items-center gap-2 mb-3">
          <div className="rounded-circle d-flex align-items-center justify-content-center tone-surface-high"
            style={{ width: 32, height: 32, flexShrink: 0 }}>
            <FaChartLine style={{ color: 'var(--primary)', fontSize: '0.85rem' }} />
          </div>
          <h6 className="mb-0 fw-semibold" style={{ color: 'var(--text-primary)' }}>Maintainability</h6>
        </div>
        <div className="d-flex justify-content-between align-items-center mb-1">
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Score</span>
          <span style={{ color: 'var(--text-primary)', fontWeight: 700 }}>{maintPct}/100</span>
        </div>
        <ProgressBar value={maintPct} level={maintPct >= 65 ? 'Low' : maintPct >= 40 ? 'Medium' : 'High'} />
        <div className="d-flex justify-content-between align-items-center mt-3">
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Grade</span>
          <span className="fw-bold" style={{
            color: maint.grade === 'A' ? 'var(--success)' : maint.grade === 'B' ? 'var(--info)'
              : maint.grade === 'C' ? 'var(--warning)' : 'var(--danger)',
            fontSize: '1.1rem'
          }}>
            {maint.grade || 'F'}
          </span>
        </div>
      </div>

      {/* Technical Debt */}
      <div className="paas-card mb-3">
        <div className="d-flex align-items-center gap-2 mb-3">
          <div className="rounded-circle d-flex align-items-center justify-content-center tone-surface-high"
            style={{ width: 32, height: 32, flexShrink: 0 }}>
            <FaExclamationTriangle style={{ color: 'var(--warning)', fontSize: '0.85rem' }} />
          </div>
          <h6 className="mb-0 fw-semibold" style={{ color: 'var(--text-primary)' }}>Technical Debt</h6>
        </div>
        <div className="d-flex justify-content-between align-items-center mb-1">
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Debt Ratio</span>
          <span className={`paas-badge ${riskBadgeClass(debt.debtLevel)}`}>{debtPct}%</span>
        </div>
        <ProgressBar value={debtPct} level={debt.debtLevel} />
        <div className="d-flex justify-content-between align-items-center mt-3">
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Debt Level</span>
          <span className="fw-semibold" style={{ color: riskColor(debt.debtLevel), fontSize: '0.9rem' }}>
            {debt.debtLevel || 'Low'}
          </span>
        </div>
      </div>

      {/* Code Metrics */}
      <div className="paas-card">
        <div className="d-flex align-items-center gap-2 mb-3">
          <div className="rounded-circle d-flex align-items-center justify-content-center tone-surface-high"
            style={{ width: 32, height: 32, flexShrink: 0 }}>
            <FaCode style={{ color: 'var(--accent)', fontSize: '0.85rem' }} />
          </div>
          <h6 className="mb-0 fw-semibold" style={{ color: 'var(--text-primary)' }}>Code Metrics</h6>
        </div>
        <MetricRow label="Lines of Code" value={metrics.linesOfCode ?? 0} />
        <MetricRow label="Functions" value={metrics.numFunctions ?? 0} />
        <MetricRow label="Cyclomatic Complexity" value={metrics.cyclomaticComplexity ?? 0} />
        <MetricRow label="Comment Ratio" value={`${metrics.commentRatio ?? 0}%`} />
      </div>
    </div>
  );
};

export default React.memo(PredictiveAnalytics);
