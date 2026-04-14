/**
 * ReviewResults Component - Refactored and Optimized
 * Built from memoized sub-components for better performance
 */
import React, { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Alert } from 'react-bootstrap';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import { useOffline } from '../hooks/useOffline';
import { FaCode, FaLightbulb, FaCheck, FaCloud } from 'react-icons/fa';
import { reviewAPI } from '../services/api';
import { formatToIST } from '../utils/dateUtils';
import { LoadingOverlay } from './loading';
import { Scorecard, DetailedExplanations, PredictiveAnalytics } from './review';
import ReviewComments from './ReviewComments';

// ── Diff computation (no npm package) ────────────────────────────
const computeDiff = (original, improved) => {
  const origLines = (original || '').split('\n');
  const impLines  = (improved  || '').split('\n');
  const maxLen    = Math.max(origLines.length, impLines.length);
  const result    = [];
  for (let i = 0; i < maxLen; i++) {
    const o = origLines[i] ?? null;
    const n = impLines[i]  ?? null;
    if (o === n)   result.push({ type: 'same',    line: o,                lineNum: i + 1 });
    else if (o === null) result.push({ type: 'added',   line: n,          lineNum: i + 1 });
    else if (n === null) result.push({ type: 'removed', line: o,          lineNum: i + 1 });
    else           result.push({ type: 'changed', original: o, improved: n, lineNum: i + 1 });
  }
  return result;
};

// ── DiffView ─────────────────────────────────────────────────────
const DiffView = React.memo(({ original, improved }) => {
  const diff = useMemo(() => computeDiff(original, improved), [original, improved]);

  const lineStyle = (type) => {
    const base = {
      display: 'flex',
      fontFamily: 'monospace',
      fontSize: '0.82rem',
      lineHeight: '1.5',
      whiteSpace: 'pre-wrap',
      wordBreak: 'break-word',
    };
    if (type === 'added')   return { ...base, background: 'color-mix(in srgb, var(--success) 14%, transparent)' };
    if (type === 'removed') return { ...base, background: 'color-mix(in srgb, var(--danger) 14%, transparent)' };
    if (type === 'changed') return base;
    return { ...base, background: 'transparent' };
  };

  const numStyle = {
    minWidth: '36px',
    textAlign: 'right',
    paddingRight: '12px',
    color: '#6c757d',
    userSelect: 'none',
    flexShrink: 0,
  };

  return (
    <div
      className="review-code-panel tone-surface-dim"
      style={{ fontFamily: 'monospace', fontSize: '0.82rem', overflowX: 'auto' }}
    >
      {diff.map((entry, idx) => {
        if (entry.type === 'changed') {
          return (
            <React.Fragment key={idx}>
              <div style={{ ...lineStyle('removed') }}>
                <span style={numStyle}>{entry.lineNum}</span>
                <span style={{ color: 'var(--danger)' }}>- {entry.original}</span>
              </div>
              <div style={{ ...lineStyle('added') }}>
                <span style={numStyle}>{entry.lineNum}</span>
                <span style={{ color: 'var(--success)' }}>+ {entry.improved}</span>
              </div>
            </React.Fragment>
          );
        }
        return (
          <div key={idx} style={lineStyle(entry.type)}>
            <span style={numStyle}>{entry.lineNum}</span>
            <span style={{
              color: entry.type === 'added'   ? 'var(--success)'
                   : entry.type === 'removed' ? 'var(--danger)'
                   : 'var(--code-text, #d4d4d4)',
            }}>
              {entry.type === 'added'   ? '+ ' : entry.type === 'removed' ? '- ' : '  '}
              {entry.line}
            </span>
          </div>
        );
      })}
    </div>
  );
});

DiffView.displayName = 'DiffView';

// Memoized sub-components for better performance
const CodeDisplay = React.memo(({ code, language, filename, readOnly, improvedCode }) => {
  const codeValue = useMemo(() => code || '', [code]);
  const hasImproved = Boolean(improvedCode);
  // 'original' | 'improved' | 'diff'
  const [codeView, setCodeView] = useState('original');

  const tabBtn = (key, label) => (
    <button
      key={key}
      onClick={() => setCodeView(key)}
      style={{
        padding: '4px 12px',
        borderRadius: '6px',
        border: codeView === key
          ? '1px solid var(--primary)'
          : '1px solid var(--border-color, rgba(255,255,255,0.12))',
        background: codeView === key ? 'var(--primary)' : 'transparent',
        color: codeView === key ? '#fff' : 'var(--text-muted)',
        fontSize: '0.78rem',
        fontWeight: 600,
        cursor: 'pointer',
        transition: 'all 0.15s',
      }}
    >
      {label}
    </button>
  );

  return (
    <div className="paas-card mb-4">
      <div className="pb-2">
        <div className="d-flex align-items-center flex-wrap gap-2">
          <div className="rounded-circle p-2 me-3 tone-surface-high">
            <FaCode style={{ color: 'var(--primary)' }} />
          </div>
          <h5 className="mb-0" style={{ color: 'var(--text-primary)' }}>Code Review</h5>
          <span className="paas-badge paas-badge-info ms-2">
            {language?.toUpperCase() || 'N/A'}
          </span>

          {/* View toggle buttons — only shown when improved code exists */}
          {hasImproved && (
            <div className="d-flex gap-1 ms-auto">
              {tabBtn('original', 'Original')}
              {tabBtn('improved', 'Improved')}
              {tabBtn('diff', 'Diff')}
            </div>
          )}
        </div>
      </div>
      <div>
        <div className="paas-card mb-3 tone-surface-high" style={{ padding: 'var(--space-3)' }}>
          <strong>File:</strong> {filename}
        </div>

        {codeView === 'diff' && hasImproved ? (
          <DiffView original={codeValue} improved={improvedCode} />
        ) : (
          <div className="review-code-panel tone-surface-dim">
            <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-word', color: 'var(--code-text, #d4d4d4)' }}>
              <code>{codeView === 'improved' && hasImproved ? improvedCode : codeValue}</code>
            </pre>
          </div>
        )}
      </div>
    </div>
  );
});

CodeDisplay.displayName = 'CodeDisplay';

const OnlineStatus = React.memo(({ isOnline }) => {
  const statusText = useMemo(() => isOnline ? 'Online' : 'Offline', [isOnline]);
  const statusClass = useMemo(() => isOnline ? 'text-success' : 'text-warning', [isOnline]);

  return (
    <div className="d-flex align-items-center gap-3 mt-2 mt-md-0">
      <div className="d-flex align-items-center paas-card" style={{ padding: 'var(--space-2) var(--space-3)' }}>
        <FaCloud className={statusClass} />
        <span className={`fw-semibold ${statusClass} ms-2`}>
          {statusText}
        </span>
      </div>
    </div>
  );
});

OnlineStatus.displayName = 'OnlineStatus';

// Main ReviewResults Component - Built from memoized sub-components
const ReviewResults = () => {
  const { id } = useParams();
  const [submission, setSubmission] = useState(null);
  const [review, setReview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const { isOnline } = useOffline();
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  // Memoize filtered and sorted suggestions
  const filteredSuggestions = useMemo(() => {
    if (!review?.aiSuggestions) return [];

    return review.aiSuggestions
      .map(suggestion => ({
        ...suggestion,
        severity: suggestion.severity || 'info',
        line_number: suggestion.line_number || null,
        type: suggestion.type || 'general'
      }))
      .sort((a, b) => {
        // Sort by severity first, then by line number
        const severityOrder = { critical: 4, high: 3, medium: 2, low: 1, info: 0 };
        const severityDiff = severityOrder[b.severity] - severityOrder[a.severity];
        if (severityDiff !== 0) return severityDiff;

        // Then by line number
        return (a.line_number || 0) - (b.line_number || 0);
      });
  }, [review?.aiSuggestions]);

  // Memoize severity color function
  const getSeverityColor = useCallback((severity) => {
    const colors = {
      critical: 'danger',
      high: 'warning',
      medium: 'info',
      low: 'info',
      info: 'info'
    };
    return colors[severity] || 'info';
  }, []);

  // Memoize handlers
  const handleDownloadReport = useCallback(() => {
    if (!submission || !review) {
      addNotification('No data to download', 'warning');
      return;
    }

    // Create a simple text report
    const reportContent = `
AI Code Review Report
===================
File: ${submission.filename}
Language: ${submission.language}
Date: ${formatToIST(submission.createdAt)}

SCORE CARD
-----------
${Object.entries(review.scorecard || {}).map(([key, value]) =>
      `${key.replace('_', ' ')}: ${value}/100`
    ).join('\n')}

PREDICTIVE ANALYTICS
----------------------
Bug Likelihood: ${review.predictive_analytics?.bugAnalysis?.bugLikelihood || 0}%
Maintainability: ${review.predictive_analytics?.maintainabilityAnalysis?.maintainabilityScore || 0}/100
Technical Debt: ${review.predictive_analytics?.technicalDebtAnalysis?.technicalDebtRatio || 0}%

AI SUGGESTIONS
---------------
${filteredSuggestions.map((s, i) =>
      `${i + 1}. [${s.severity.toUpperCase()}] ${s.type || 'General'} (Line ${s.line_number || 'N/A'})

   ${s.description}

   ${s.explanation ? `Explanation: ${s.explanation}` : ''}
   ${s.suggestedFix ? `Suggested Fix:\n${s.suggestedFix}` : ''}
`).join('\n\n')}
    `.trim();

    // Create and download file
    const blob = new Blob([reportContent], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `code-review-${submission.id}-${Date.now()}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 100);

    addNotification('Report downloaded successfully', 'success');
  }, [submission, review, filteredSuggestions, addNotification]);

  const pollTimerRef = useRef(null);

  const stopPolling = useCallback(() => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const fetchReview = useCallback(async () => {
    if (!isOnline) {
      setError('Cannot load review while offline');
      setLoading(false);
      return;
    }
    try {
      const res = await reviewAPI.getSubmission(id);
      const d = res.data;

      setSubmission({
        id: d.id,
        filename: d.filename,
        language: d.language,
        reviewType: d.review_type,
        code: d.code,
        createdAt: d.created_at,
        title: d.filename
      });

      if (d.status === 'completed' && d.review_result) {
        stopPolling();
        setReview(d.review_result);
        setLoading(false);
      } else if (d.status === 'failed') {
        stopPolling();
        setError(d.error_message || 'Review failed. Please try again.');
        setLoading(false);
      }
      // still processing — keep polling (interval handles next call)
    } catch (err) {
      stopPolling();
      setError('Failed to load review');
      addNotification('Failed to load review', 'danger');
      setLoading(false);
    }
  }, [id, isOnline, addNotification, stopPolling]);

  useEffect(() => {
    fetchReview(); // immediate first fetch
    // Poll every 2 seconds while processing
    pollTimerRef.current = setInterval(fetchReview, 2000);
    return () => stopPolling();
  }, [fetchReview, stopPolling]);

  if (loading) {
    return (
      <Layout>
        <LoadingOverlay isLoading={true} message="Analyzing your code..." />
        <div className="container py-5">
          <div className="row mb-4">
            <div className="col-12">
              <div className="card border-0 shadow-sm p-4">
                <div className="skeleton-line" style={{ width: '60%', marginBottom: '16px' }} />
                <div className="skeleton-line" style={{ width: '100%', marginBottom: '16px' }} />
                <div className="skeleton-line" style={{ width: '80%', marginBottom: '16px' }} />
              </div>
            </div>
          </div>
          <div className="row">
            <div className="col-md-6 mb-4">
              <div className="card border-0 shadow-sm p-4" style={{ minHeight: '200px' }} />
            </div>
            <div className="col-md-6 mb-4">
              <div className="card border-0 shadow-sm p-4" style={{ minHeight: '200px' }} />
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  if (error) {
    return (
      <Layout>
        <Alert variant="danger">{error}</Alert>
      </Layout>
    );
  }

  if (!submission) {
    return (
      <Layout>
        <Alert variant="info">Submission not found</Alert>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="page-hero mb-4">
        <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center mb-3">
          <div>
            <h2 className="display-6 fw-bold mb-2" style={{ color: 'var(--text-primary)' }}>
              <FaLightbulb className="me-2 text-primary" />
              Review Results
            </h2>
            <p className="text-muted mb-0">AI-powered analysis of your code submission</p>
          </div>
          <OnlineStatus isOnline={isOnline} />
        </div>
      </div>

      <div className="row g-4 mb-4">
        <div className="col-lg-8">
          {/* Code Display - Memoized */}
          <CodeDisplay
            code={submission.code}
            language={submission.language}
            filename={submission.filename}
            readOnly={true}
            improvedCode={review?.improvedCode || submission?.review_result?.improvedCode || null}
          />

          {/* Scorecard - Memoized Sub-component */}
          {review?.scorecard && (
            <Scorecard scorecard={review.scorecard} />
          )}

          {/* AI Suggestions */}
          {review?.aiSuggestions && (
            <div className="paas-card mb-4">
              <div className="pb-2">
                <h5 className="mb-0" style={{ color: 'var(--text-primary)' }}>AI Suggestions</h5>
                <span className="paas-badge paas-badge-warning ms-2">
                  {filteredSuggestions.length} Suggestions
                </span>
              </div>
              <div>
                {filteredSuggestions.length === 0 ? (
                  <div className="text-center py-5">
                    <div className="rounded-circle d-flex align-items-center justify-content-center mx-auto mb-4"
                      style={{ width: '80px', height: '80px' }}>
                      <FaCheck style={{ fontSize: '2rem', color: 'var(--success)' }} />
                    </div>
                    <h5 className="mb-2" style={{ color: 'var(--success)' }}>Great Job!</h5>
                    <p className="text-muted">No suggestions found. Your code looks great!</p>
                  </div>
                ) : (
                  <div className="row g-3">
                    {filteredSuggestions.map((suggestion, index) => (
                      <div key={index} className="col-md-6">
                        <div className={`ai-suggestion-card severity-${suggestion.severity || 'info'}`}>
                          <div>
                            <div className="d-flex justify-content-between align-items-start mb-2">
                              <span className={`paas-badge paas-badge-${getSeverityColor(suggestion.severity)}`}>
                                {suggestion.severity ? suggestion.severity.toUpperCase() : 'N/A'}
                              </span>
                              {suggestion.line_number && (
                                <small className="text-muted">Line {suggestion.line_number}</small>
                              )}
                            </div>
                            <h6 className="mb-2" style={{ color: 'var(--text-primary)' }}>{suggestion.type || 'General Issue'}</h6>
                            <p className="text-muted mb-2">{suggestion.description}</p>
                            {suggestion.explanation && (
                              <p className="small mb-0" style={{ color: 'var(--info)' }}>
                                <small><i>Explanation:</i> {suggestion.explanation}</small>
                              </p>
                            )}
                            {suggestion.suggestedFix && (
                              <div className="tone-surface-high rounded p-2 mt-2">
                                <small style={{ color: 'var(--primary)' }}>Suggested Fix:</small>
                                <pre className="mb-0 mt-1 p-2 rounded small tone-surface-dim"
                                  style={{ overflowX: 'auto', whiteSpace: 'pre-wrap' }}>
                                  {suggestion.suggestedFix}
                                </pre>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        <div className="col-lg-4">
          {/* Predictive Analytics - Memoized Sub-component */}
          {review?.predictive_analytics && (
            <PredictiveAnalytics predictive_analytics={review.predictive_analytics} />
          )}

          {/* Detailed Explanations - Memoized Sub-component */}
          {review?.detailed_explanations && (
            <DetailedExplanations detailed_explanations={review.detailed_explanations} />
          )}

          {/* Action Buttons */}
          <div className="paas-card">
            <div>
              <div className="d-flex flex-wrap gap-3">
                <Button
                  className="paas-btn paas-btn-primary"
                  size="lg"
                  onClick={handleDownloadReport}
                >
                  Download Report
                </Button>
                <Button
                  className="paas-btn paas-btn-secondary"
                  size="lg"
                  onClick={() => navigate('/editor')}
                >
                  Submit Another Code
                </Button>
              </div>
            </div>
          </div>
        </div>

        {/* Team Comments */}
        <div className="col-lg-12">
          <ReviewComments reviewId={submission?.id || submission?._id} />
        </div>
      </div>
    </Layout>
  );
};

export default React.memo(ReviewResults);
