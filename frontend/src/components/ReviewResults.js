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
import { FaCode, FaLightbulb, FaCheck, FaCloud, FaSync, FaVial, FaCheckSquare, FaRegSquare } from 'react-icons/fa';
import { reviewAPI } from '../services/api';
import { formatToIST } from '../utils/dateUtils';
import { LoadingOverlay } from './loading';
import { Scorecard, DetailedExplanations, PredictiveAnalytics } from './review';
import ReviewComments from './ReviewComments';

// ── Word-level LCS diff ───────────────────────────────────────────
// Returns array of {text, type: 'same'|'removed'|'added'}
const wordDiff = (a, b) => {
  const wa = a.split(/(\s+)/);
  const wb = b.split(/(\s+)/);
  const m = wa.length, n = wb.length;
  // LCS table
  const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = 1; i <= m; i++)
    for (let j = 1; j <= n; j++)
      dp[i][j] = wa[i-1] === wb[j-1] ? dp[i-1][j-1] + 1 : Math.max(dp[i-1][j], dp[i][j-1]);
  // Backtrack
  const result = [];
  let i = m, j = n;
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && wa[i-1] === wb[j-1]) {
      result.unshift({ text: wa[i-1], type: 'same' });
      i--; j--;
    } else if (j > 0 && (i === 0 || dp[i][j-1] >= dp[i-1][j])) {
      result.unshift({ text: wb[j-1], type: 'added' });
      j--;
    } else {
      result.unshift({ text: wa[i-1], type: 'removed' });
      i--;
    }
  }
  return result;
};

// ── Line-level diff ───────────────────────────────────────────────
const computeLineDiff = (original, improved) => {
  const origLines = (original || '').split('\n');
  const impLines  = (improved  || '').split('\n');
  const m = origLines.length, n = impLines.length;
  const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = 1; i <= m; i++)
    for (let j = 1; j <= n; j++)
      dp[i][j] = origLines[i-1] === impLines[j-1]
        ? dp[i-1][j-1] + 1
        : Math.max(dp[i-1][j], dp[i][j-1]);

  const result = [];
  let i = m, j = n;
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && origLines[i-1] === impLines[j-1]) {
      result.unshift({ type: 'same', line: origLines[i-1], origNum: i, newNum: j });
      i--; j--;
    } else if (j > 0 && (i === 0 || dp[i][j-1] >= dp[i-1][j])) {
      result.unshift({ type: 'added', line: impLines[j-1], newNum: j });
      j--;
    } else {
      result.unshift({ type: 'removed', line: origLines[i-1], origNum: i });
      i--;
    }
  }

  // Pair adjacent removed+added as 'changed' for word-level highlighting
  const paired = [];
  for (let k = 0; k < result.length; k++) {
    if (result[k].type === 'removed' && result[k+1]?.type === 'added') {
      paired.push({ type: 'changed', original: result[k].line, improved: result[k+1].line, origNum: result[k].origNum, newNum: result[k+1].newNum });
      k++;
    } else {
      paired.push(result[k]);
    }
  }
  return paired;
};

// ── Inline word-diff renderer ─────────────────────────────────────
const InlineWords = ({ a, b, side }) => {
  const tokens = useMemo(() => wordDiff(a, b), [a, b]);
  return (
    <>
      {tokens.map((t, i) => {
        if (t.type === 'same') return <span key={i}>{t.text}</span>;
        if (side === 'removed' && t.type === 'removed')
          return <mark key={i} style={{ background: 'rgba(255,80,80,0.35)', color: '#ff6b6b', borderRadius: 2, padding: '0 1px' }}>{t.text}</mark>;
        if (side === 'added' && t.type === 'added')
          return <mark key={i} style={{ background: 'rgba(40,220,120,0.25)', color: '#4ade80', borderRadius: 2, padding: '0 1px' }}>{t.text}</mark>;
        return null;
      })}
    </>
  );
};

// ── DiffView ─────────────────────────────────────────────────────
const NUM_W = 42;

const DiffView = React.memo(({ original, improved }) => {
  const diff = useMemo(() => computeLineDiff(original, improved), [original, improved]);

  const stats = useMemo(() => ({
    added:   diff.filter(d => d.type === 'added'   || d.type === 'changed').length,
    removed: diff.filter(d => d.type === 'removed' || d.type === 'changed').length,
    same:    diff.filter(d => d.type === 'same').length,
  }), [diff]);

  const numStyle = {
    minWidth: NUM_W,
    width: NUM_W,
    textAlign: 'right',
    paddingRight: 10,
    paddingLeft: 6,
    color: 'rgba(150,150,150,0.6)',
    userSelect: 'none',
    flexShrink: 0,
    fontSize: '0.76rem',
    borderRight: '1px solid rgba(255,255,255,0.06)',
    marginRight: 12,
  };

  const baseRow = {
    display: 'flex',
    fontFamily: "'JetBrains Mono', 'Fira Code', 'Cascadia Code', monospace",
    fontSize: '0.82rem',
    lineHeight: 1.6,
    whiteSpace: 'pre-wrap',
    wordBreak: 'break-word',
    minHeight: '1.6em',
    padding: '1px 0',
  };

  return (
    <div style={{ border: '1px solid var(--border)', borderRadius: 8, overflow: 'hidden' }}>
      {/* Stats bar */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: 16,
        padding: '6px 14px', background: 'var(--surface-dim)',
        borderBottom: '1px solid var(--border)', fontSize: '0.78rem',
      }}>
        <span style={{ color: '#4ade80', fontWeight: 600 }}>+{stats.added} added</span>
        <span style={{ color: '#f87171', fontWeight: 600 }}>−{stats.removed} removed</span>
        <span style={{ color: 'var(--text-muted)' }}>{stats.same} unchanged</span>
      </div>

      {/* Diff lines */}
      <div style={{ background: '#0d1117', maxHeight: 520, overflowY: 'auto', overflowX: 'auto' }}>
        {diff.map((entry, idx) => {
          if (entry.type === 'same') {
            return (
              <div key={idx} style={{ ...baseRow }}>
                <span style={{ ...numStyle, color: 'rgba(150,150,150,0.35)' }}>{entry.origNum}</span>
                <span style={{ color: '#8b949e' }}>{'  '}{entry.line}</span>
              </div>
            );
          }
          if (entry.type === 'removed') {
            return (
              <div key={idx} style={{ ...baseRow, background: 'rgba(255,60,60,0.1)', borderLeft: '3px solid #f87171' }}>
                <span style={{ ...numStyle, color: '#f87171' }}>{entry.origNum}</span>
                <span style={{ color: '#f87171' }}>{'− '}{entry.line}</span>
              </div>
            );
          }
          if (entry.type === 'added') {
            return (
              <div key={idx} style={{ ...baseRow, background: 'rgba(40,220,120,0.08)', borderLeft: '3px solid #4ade80' }}>
                <span style={{ ...numStyle, color: '#4ade80' }}>{entry.newNum}</span>
                <span style={{ color: '#4ade80' }}>{'+ '}{entry.line}</span>
              </div>
            );
          }
          // changed — show both lines with word-level highlighting
          return (
            <React.Fragment key={idx}>
              <div style={{ ...baseRow, background: 'rgba(255,60,60,0.1)', borderLeft: '3px solid #f87171' }}>
                <span style={{ ...numStyle, color: '#f87171' }}>{entry.origNum}</span>
                <span style={{ color: '#f87171' }}>
                  {'− '}
                  <InlineWords a={entry.original} b={entry.improved} side="removed" />
                </span>
              </div>
              <div style={{ ...baseRow, background: 'rgba(40,220,120,0.08)', borderLeft: '3px solid #4ade80' }}>
                <span style={{ ...numStyle, color: '#4ade80' }}>{entry.newNum}</span>
                <span style={{ color: '#4ade80' }}>
                  {'+ '}
                  <InlineWords a={entry.original} b={entry.improved} side="added" />
                </span>
              </div>
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
});

DiffView.displayName = 'DiffView';

// Memoized sub-components for better performance
// View config: each tab has its own accent colour and panel style
const VIEW_CONFIG = {
  original: {
    label: 'Original',
    accent: 'var(--primary-container)',
    badgeText: 'ORIGINAL',
    badgeBg: 'var(--primary-light)',
    badgeColor: 'var(--primary)',
    panelBg: 'var(--surface-code)',
    borderColor: 'color-mix(in srgb, var(--primary) 30%, transparent)',
    headerBg: 'var(--primary-light)',
    description: 'Your submitted code',
  },
  improved: {
    label: 'Improved',
    accent: 'var(--success)',
    badgeText: 'AI IMPROVED',
    badgeBg: 'var(--success-light)',
    badgeColor: 'var(--success)',
    panelBg: 'color-mix(in srgb, var(--surface-code) 92%, var(--success))',
    borderColor: 'color-mix(in srgb, var(--success) 30%, transparent)',
    headerBg: 'var(--success-light)',
    description: 'AI-refactored version',
  },
  diff: {
    label: 'Diff',
    accent: 'var(--warning)',
    badgeText: 'CHANGES',
    badgeBg: 'var(--warning-light)',
    badgeColor: 'var(--warning)',
    panelBg: 'var(--surface-code)',
    borderColor: 'color-mix(in srgb, var(--warning) 30%, transparent)',
    headerBg: 'var(--warning-light)',
    description: 'What the AI changed',
  },
};

const CodeDisplay = React.memo(({ code, language, filename, readOnly, improvedCode }) => {
  const codeValue = useMemo(() => code || '', [code]);
  const hasImproved = Boolean(improvedCode) && (improvedCode || '').trim() !== codeValue.trim();
  const [codeView, setCodeView] = useState('original');

  const cfg = VIEW_CONFIG[codeView];

  const tabBtn = (key) => {
    const c = VIEW_CONFIG[key];
    const active = codeView === key;
    return (
      <button
        key={key}
        onClick={() => setCodeView(key)}
        style={{
          padding: '5px 14px',
          borderRadius: 6,
          border: active ? `1px solid ${c.accent}` : '1px solid rgba(255,255,255,0.1)',
          background: active ? `${c.accent}22` : 'transparent',
          color: active ? c.accent : 'var(--text-muted)',
          fontSize: '0.78rem',
          fontWeight: 700,
          cursor: 'pointer',
          transition: 'all 0.15s',
          letterSpacing: '0.02em',
        }}
      >
        {c.label}
      </button>
    );
  };

  return (
    <div className="paas-card mb-4" style={{ padding: 0, overflow: 'hidden', border: `1px solid ${cfg.borderColor}`, transition: 'border-color 0.25s' }}>

      {/* Card header */}
      <div style={{ padding: '12px 16px', background: cfg.headerBg, borderBottom: `1px solid ${cfg.borderColor}`, transition: 'background 0.25s' }}>
        <div className="d-flex align-items-center flex-wrap gap-2">
          <div className="rounded-circle d-flex align-items-center justify-content-center"
            style={{ width: 30, height: 30, background: `${cfg.accent}22`, flexShrink: 0 }}>
            <FaCode style={{ color: cfg.accent, fontSize: '0.8rem' }} />
          </div>
          <h6 className="mb-0 fw-semibold" style={{ color: 'var(--text-primary)' }}>Code Review</h6>
          <span style={{
            padding: '2px 8px', borderRadius: 4, fontSize: '0.7rem', fontWeight: 700,
            background: cfg.badgeBg, color: cfg.badgeColor, letterSpacing: '0.05em',
          }}>
            {language?.toUpperCase() || 'CODE'}
          </span>

          {hasImproved && (
            <div className="d-flex gap-1 ms-auto">
              {tabBtn('original')}
              {tabBtn('improved')}
              {tabBtn('diff')}
            </div>
          )}
        </div>
      </div>

      {/* View label banner */}
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '6px 16px', background: `${cfg.accent}11`,
        borderBottom: `1px solid ${cfg.borderColor}`,
        transition: 'background 0.25s',
      }}>
        <div className="d-flex align-items-center gap-2">
          <span style={{
            padding: '2px 8px', borderRadius: 3, fontSize: '0.68rem', fontWeight: 800,
            background: cfg.badgeBg, color: cfg.badgeColor, letterSpacing: '0.08em',
          }}>
            {cfg.badgeText}
          </span>
          <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>{cfg.description}</span>
        </div>
        <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>{filename}</span>
      </div>

      {/* Code panel */}
      <div style={{ background: cfg.panelBg, maxHeight: 520, overflowY: 'auto', overflowX: 'auto', transition: 'background 0.25s' }}>
        {codeView === 'diff' && hasImproved ? (
          <DiffView original={codeValue} improved={improvedCode} />
        ) : (
          <pre style={{
            margin: 0, padding: '16px 20px',
            fontFamily: "'JetBrains Mono', 'Fira Code', 'Cascadia Code', monospace",
            fontSize: '0.82rem', lineHeight: 1.65,
            whiteSpace: 'pre-wrap', wordBreak: 'break-word',
            color: codeView === 'improved' ? 'var(--success)' : 'var(--code-text)',
          }}>
            <code>{codeView === 'improved' && hasImproved ? improvedCode : codeValue}</code>
          </pre>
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

  // Mark-as-fixed state — persisted in localStorage per submission
  const [fixedItems, setFixedItems] = useState(new Set());

  useEffect(() => {
    if (!submission?.id) return;
    try {
      const stored = JSON.parse(localStorage.getItem(`fixed_${submission.id}`) || '[]');
      setFixedItems(new Set(stored));
    } catch {
      setFixedItems(new Set());
    }
  }, [submission?.id]);

  const toggleFixed = useCallback((index) => {
    if (!submission?.id) return;
    setFixedItems(prev => {
      const next = new Set(prev);
      if (next.has(index)) next.delete(index);
      else next.add(index);
      localStorage.setItem(`fixed_${submission.id}`, JSON.stringify([...next]));
      return next;
    });
  }, [submission?.id]);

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

          {/* Test Suggestions */}
          {review?.test_suggestions?.length > 0 && (
            <div className="paas-card mb-4">
              <div className="pb-2 d-flex align-items-center gap-2">
                <FaVial style={{ color: 'var(--info)' }} />
                <h5 className="mb-0" style={{ color: 'var(--text-primary)' }}>Test Suggestions</h5>
                <span className="paas-badge paas-badge-info ms-1">{review.test_suggestions.length}</span>
              </div>
              <div className="d-flex flex-column gap-2 mt-2">
                {review.test_suggestions.map((ts, i) => (
                  <div key={i} style={{
                    background: 'var(--surface-dim)',
                    border: '1px solid var(--border)',
                    borderRadius: '8px',
                    padding: '10px 14px',
                  }}>
                    <p className="mb-1 fw-semibold" style={{ fontSize: '0.88rem', color: 'var(--text-primary)' }}>
                      {typeof ts === 'string' ? ts : ts.description}
                    </p>
                    {ts.example && (
                      <pre className="mb-0 mt-1 p-2 rounded small" style={{
                        background: 'var(--surface-code)', color: 'var(--code-text)',
                        overflowX: 'auto', whiteSpace: 'pre-wrap', fontSize: '0.78rem',
                      }}>
                        {ts.example}
                      </pre>
                    )}
                  </div>
                ))}
              </div>
            </div>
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
                        <div
                          className={`ai-suggestion-card severity-${suggestion.severity || 'info'}`}
                          style={fixedItems.has(index) ? { opacity: 0.55, filter: 'grayscale(0.4)' } : {}}
                        >
                          <div>
                            <div className="d-flex justify-content-between align-items-start mb-2">
                              <span className={`paas-badge paas-badge-${getSeverityColor(suggestion.severity)}`}>
                                {suggestion.severity ? suggestion.severity.toUpperCase() : 'N/A'}
                              </span>
                              <div className="d-flex align-items-center gap-2">
                                {suggestion.line_number && (
                                  <small className="text-muted">Line {suggestion.line_number}</small>
                                )}
                                <button
                                  onClick={() => toggleFixed(index)}
                                  title={fixedItems.has(index) ? 'Mark as not fixed' : 'Mark as fixed'}
                                  style={{
                                    background: 'none', border: 'none', cursor: 'pointer', padding: 0,
                                    color: fixedItems.has(index) ? 'var(--success)' : 'var(--text-muted)',
                                    fontSize: '1rem', lineHeight: 1,
                                  }}
                                >
                                  {fixedItems.has(index) ? <FaCheckSquare /> : <FaRegSquare />}
                                </button>
                              </div>
                            </div>
                            {fixedItems.has(index) && (
                              <div style={{ fontSize: '0.75rem', color: 'var(--success)', fontWeight: 600, marginBottom: '6px' }}>
                                <FaCheck className="me-1" />Marked as fixed
                              </div>
                            )}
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
              <div className="d-flex flex-wrap gap-3 mb-3">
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
                  onClick={() => navigate('/editor', {
                    state: {
                      code: submission.code,
                      language: submission.language,
                      title: submission.title,
                      reviewType: submission.reviewType,
                    }
                  })}
                  title="Open this code in the editor for a new review"
                >
                  <FaSync className="me-1" />Re-Review
                </Button>
                <Button
                  className="paas-btn paas-btn-secondary"
                  size="lg"
                  onClick={() => navigate('/editor')}
                >
                  Submit Another Code
                </Button>
              </div>
              {/* CI/CD Badge section */}
              {submission && (submission.id || submission._id) && (
                <div style={{ borderTop: '1px solid var(--border)', paddingTop: '12px', marginTop: '4px' }}>
                  <p className="text-muted mb-2" style={{ fontSize: '0.8rem' }}>
                    <strong>CI/CD Badge</strong> — embed in your README:
                  </p>
                  <code style={{ fontSize: '0.75rem', background: 'var(--surface-dim)', padding: '6px 10px', borderRadius: '6px', display: 'block', wordBreak: 'break-all' }}>
                    {`![Code Quality](${process.env.REACT_APP_API_URL || 'http://localhost:5000/api'}/badge/review/${submission.id || submission._id})`}
                  </code>
                </div>
              )}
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
