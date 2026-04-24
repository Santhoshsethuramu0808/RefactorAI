import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Form } from 'react-bootstrap';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import {
  FaHistory, FaEye, FaFileCode, FaRedo, FaShare,
  FaArrowUp, FaArrowDown, FaCode, FaCalendarAlt,
  FaChevronRight, FaRocket, FaSearch, FaDownload
} from 'react-icons/fa';
import { reviewAPI } from '../services/api';
import api from '../services/api';
import { formatDateOnlyToIST } from '../utils/dateUtils';

/* ── helpers ─────────────────────────────────────────────────── */
const LANG_COLORS = {
  python: '#3b82f6', java: '#ef4444', cpp: '#f59e0b',
  javascript: '#10b981', js: '#10b981', php: '#8b5cf6',
  html: '#ec4899', css: '#06b6d4', sql: '#64748b',
};

const REVIEW_TYPE_COLORS = {
  quick: 'var(--info)', deep: 'var(--primary)',
  security: 'var(--danger)', performance: 'var(--warning)', bugfix: 'var(--success)',
};

const langColor  = (l) => LANG_COLORS[l]  || '#64748b';
const typeColor  = (t) => REVIEW_TYPE_COLORS[t] || 'var(--text-muted)';
const scoreColor = (s) => s >= 80 ? 'var(--success)' : s >= 60 ? 'var(--warning)' : 'var(--danger)';
const scoreClass = (s) => s >= 80 ? 'high' : s >= 60 ? 'mid' : 'low';

/* ── sub-components ──────────────────────────────────────────── */
const LangTag = ({ lang }) => (
  <span style={{
    display: 'inline-flex', alignItems: 'center',
    padding: '2px 8px', borderRadius: '6px',
    fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em',
    background: `${langColor(lang)}18`, color: langColor(lang),
    border: `1px solid ${langColor(lang)}30`,
  }}>
    {lang ? lang.toUpperCase() : 'N/A'}
  </span>
);

const TypeTag = ({ type }) => (
  <span style={{
    display: 'inline-flex', alignItems: 'center',
    padding: '2px 8px', borderRadius: '6px',
    fontSize: '0.68rem', fontWeight: 600, textTransform: 'capitalize',
    background: `${typeColor(type)}18`, color: typeColor(type),
    border: `1px solid ${typeColor(type)}30`,
  }}>
    {type || '—'}
  </span>
);

const StatusChip = ({ status }) => {
  const map = {
    completed: { label: 'Reviewed',    cls: 'completed' },
    failed:    { label: 'Failed',      cls: 'failed'    },
    draft:     { label: 'Draft',       cls: 'draft'     },
    pending:   { label: 'Pending',     cls: 'pending'   },
    processing:{ label: 'Processing',  cls: 'processing'},
  };
  const { label, cls } = map[status] || { label: status, cls: 'pending' };
  return <span className={`status-chip ${cls}`}>{label}</span>;
};

const ScoreRing = ({ score }) => (
  <div className={`score-ring ${scoreClass(score)}`} title={`Score: ${score}%`}>
    {score}%
  </div>
);

/* ── main component ──────────────────────────────────────────── */
const ReviewHistory = () => {
  const [submissions, setSubmissions] = useState([]);
  const [backendStats, setBackendStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [sortField, setSortField] = useState('createdAt');
  const [sortDir, setSortDir]     = useState('desc');
  const [retrying, setRetrying]   = useState({});
  const [sharing, setSharing]     = useState({});
  const [searchQuery, setSearchQuery] = useState('');
  const [exporting, setExporting] = useState(false);
  const [groupByFile, setGroupByFile] = useState(false);
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  /* fetch ─────────────────────────────────────────────────────── */
  const fetchSubmissions = React.useCallback(async () => {
    try {
      // Fetch up to 500 for the list; backend stats cover ALL reviews regardless
      const res = await reviewAPI.getSubmissions(1, 500);
      setBackendStats(res.data.stats || null);
      setSubmissions(
        res.data.submissions.map(sub => ({
          id:           sub.id,
          title:        sub.filename,
          language:     sub.language,
          reviewType:   sub.review_type,
          status:       sub.status,
          createdAt:    sub.created_at,
          completedAt:  sub.completed_at,
          // scorecard and overall_score are now included by the backend
          scorecard:    sub.scorecard || {},
          overallScore: sub.overall_score || 0,
          errorMessage: sub.error_message || null,
          version:      1,
        }))
      );
    } catch {
      addNotification('Failed to load submissions', 'danger');
    }
    setLoading(false);
  }, [addNotification]);

  useEffect(() => { fetchSubmissions(); }, [fetchSubmissions]);

  /* actions ───────────────────────────────────────────────────── */
  const handleRetry = async (id) => {
    setRetrying(p => ({ ...p, [id]: true }));
    try {
      await reviewAPI.retryReview(id);
      addNotification('Review retry started!', 'success');
      setTimeout(fetchSubmissions, 1500);
    } catch (e) {
      addNotification(e.response?.data?.error || e.response?.data?.message || 'Retry failed', 'danger');
    }
    setRetrying(p => ({ ...p, [id]: false }));
  };

  const handleShare = async (id) => {
    setSharing(p => ({ ...p, [id]: true }));
    try {
      const res = await reviewAPI.shareReview(id);
      await navigator.clipboard.writeText(res.data.share_url);
      addNotification('Share link copied to clipboard!', 'success');
    } catch (e) {
      addNotification(e.response?.data?.error || 'Failed to generate share link', 'danger');
    }
    setSharing(p => ({ ...p, [id]: false }));
  };

  /* export CSV ────────────────────────────────────────────────── */
  const handleExport = async () => {
    setExporting(true);
    try {
      const response = await api.get('/reviews/export', { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'reviews_export.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      addNotification('Failed to export reviews', 'danger');
    } finally {
      setExporting(false);
    }
  };

  /* filter + sort ─────────────────────────────────────────────── */
  const filtered = submissions.filter(s => {
    // Status filter
    if (filter === 'reviewed')   { if (s.status !== 'completed') return false; }
    else if (filter === 'unreviewed') { if (s.status === 'completed' || s.status === 'failed') return false; }
    else if (filter === 'failed') { if (s.status !== 'failed') return false; }

    // Text search filter
    if (searchQuery.trim()) {
      const q = searchQuery.trim().toLowerCase();
      const titleMatch = (s.title || '').toLowerCase().includes(q);
      const langMatch = (s.language || '').toLowerCase().includes(q);
      if (!titleMatch && !langMatch) return false;
    }

    return true;
  });

  const sorted = [...filtered].sort((a, b) => {
    let va = a[sortField], vb = b[sortField];
    if (sortField === 'createdAt') { va = new Date(va); vb = new Date(vb); }
    if (va < vb) return sortDir === 'asc' ? -1 :  1;
    if (va > vb) return sortDir === 'asc' ?  1 : -1;
    return 0;
  });

  const toggleSort = (field) => {
    if (sortField === field) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortField(field); setSortDir('asc'); }
  };

  const SortIcon = ({ field }) => {
    if (sortField !== field) return null;
    return sortDir === 'asc' ? <FaArrowUp size={10} /> : <FaArrowDown size={10} />;
  };

  /* derived stats — prefer backend aggregation (covers ALL reviews, not just current page) */
  const total    = backendStats?.totalReviews    ?? submissions.length;
  const reviewed = backendStats?.completedReviews ?? submissions.filter(s => s.status === 'completed').length;
  const failed   = backendStats?.failedReviews    ?? submissions.filter(s => s.status === 'failed').length;

  const avgScore = (() => {
    if (backendStats?.avgScore != null) return Math.round(backendStats.avgScore);
    const scored = submissions.filter(s => s.scorecard && Object.keys(s.scorecard).length > 0);
    if (!scored.length) return 0;
    const sum = scored.reduce((acc, s) => {
      const vals = Object.values(s.scorecard).filter(v => typeof v === 'number');
      return acc + (vals.length ? vals.reduce((a, v) => a + v, 0) / vals.length : 0);
    }, 0);
    return Math.round(sum / scored.length);
  })();

  /* loading skeleton ───────────────────────────────────────────── */
  if (loading) {
    return (
      <Layout>
        <div className="paas-page-header">
          <div>
            <h1 className="paas-page-title paas-text-gradient">
              <FaHistory className="me-2" style={{ color: 'var(--primary)' }} />
              Review History
            </h1>
            <p className="paas-page-subtitle">Track your code review history and improvements over time</p>
          </div>
        </div>
        <div className="d-flex flex-column gap-3">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="paas-skeleton" style={{ height: '96px', borderRadius: 'var(--radius-md)' }} />
          ))}
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      {/* ── Page Header ─────────────────────────────────────── */}
      <div className="paas-page-header paas-animate-fade-in">
        <div>
          <h1 className="paas-page-title">
            <FaHistory className="me-2" style={{ color: 'var(--primary)' }} />
            Review History
          </h1>
          <p className="paas-page-subtitle">Track your code review history and improvements over time</p>
        </div>
        <Button className="paas-btn paas-btn-primary" onClick={() => navigate('/editor')}>
          <FaRocket className="me-2" />
          New Review
        </Button>
      </div>

      {/* ── Insights ────────────────────────────────────────── */}
      <div className="d-flex gap-3 flex-wrap mb-5 paas-animate-slide-in">
        <div className="paas-insight-stat">
          <div className="stat-num">{total}</div>
          <div className="stat-label">Total</div>
        </div>
        <div className="paas-insight-stat">
          <div className="stat-num" style={{ color: 'var(--success)' }}>{reviewed}</div>
          <div className="stat-label">Reviewed</div>
        </div>
        <div className="paas-insight-stat">
          <div className="stat-num" style={{ color: 'var(--danger)' }}>{failed}</div>
          <div className="stat-label">Failed</div>
        </div>
        <div className="paas-insight-stat">
          <div className="stat-num" style={{ color: scoreColor(avgScore) }}>{avgScore || '—'}</div>
          <div className="stat-label">Avg Score</div>
        </div>
      </div>

      {/* ── Toolbar ─────────────────────────────────────────── */}
      <div className="paas-toolbar mb-4 paas-animate-slide-in justify-content-between flex-wrap gap-3">
        {/* Filters + Search row */}
        <div className="d-flex gap-2 flex-wrap align-items-center">
          {[
            { key: 'all',        label: `All (${total})` },
            { key: 'reviewed',   label: `Reviewed (${reviewed})` },
            { key: 'unreviewed', label: `Pending (${submissions.filter(s => s.status !== 'completed' && s.status !== 'failed').length})` },
            { key: 'failed',     label: `Failed (${failed})` },
          ].map(f => (
            <button
              key={f.key}
              className={`paas-filter-btn ${filter === f.key ? 'active' : ''}`}
              onClick={() => setFilter(f.key)}
            >
              {f.label}
            </button>
          ))}

          {/* Text search */}
          <div className="position-relative" style={{ minWidth: '180px' }}>
            <FaSearch
              size={12}
              style={{
                position: 'absolute',
                left: '10px',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-muted)',
                pointerEvents: 'none',
                zIndex: 2,
              }}
            />
            <Form.Control
              type="text"
              size="sm"
              placeholder="Search filename / lang..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                paddingLeft: '28px',
                background: 'var(--surface-high, rgba(255,255,255,0.07))',
                border: '1px solid var(--border-color, rgba(255,255,255,0.12))',
                color: 'var(--text-primary)',
                borderRadius: '8px',
                fontSize: '0.8rem',
              }}
            />
          </div>
        </div>

        {/* Sort + Export */}
        <div className="d-flex gap-2 flex-wrap align-items-center">
          <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem', alignSelf: 'center' }}>Sort:</span>
          {[
            { field: 'createdAt', label: 'Date' },
            { field: 'title',     label: 'Title' },
            { field: 'language',  label: 'Lang' },
          ].map(s => (
            <button
              key={s.field}
              className={`paas-sort-btn ${sortField === s.field ? 'active' : ''}`}
              onClick={() => toggleSort(s.field)}
            >
              {s.label} <SortIcon field={s.field} />
            </button>
          ))}

          {/* Export CSV */}
          <Button
            size="sm"
            className="paas-btn d-flex align-items-center gap-1"
            style={{
              background: 'var(--surface-high, rgba(255,255,255,0.07))',
              border: '1px solid var(--border-color, rgba(255,255,255,0.12))',
              color: 'var(--text-primary)',
              borderRadius: '8px',
              fontSize: '0.8rem',
              padding: '4px 10px',
            }}
            disabled={exporting || total === 0}
            onClick={handleExport}
            title="Export all reviews as CSV"
          >
            <FaDownload size={11} />
            {exporting ? 'Exporting...' : 'Export CSV'}
          </Button>

          {/* Group by file toggle */}
          <button
            className={`paas-filter-btn ${groupByFile ? 'active' : ''}`}
            onClick={() => setGroupByFile(g => !g)}
            title="Group reviews by filename"
          >
            <FaFileCode size={11} className="me-1" />By File
          </button>
        </div>
      </div>

      {/* ── By-File Grouped View ────────────────────────────── */}
      {groupByFile && sorted.length > 0 && (() => {
        // Group completed, scored submissions by filename
        const groups = {};
        sorted.forEach(s => {
          const key = s.title || 'Untitled';
          if (!groups[key]) groups[key] = [];
          groups[key].push(s);
        });

        return (
          <div className="d-flex flex-column gap-4 mb-4">
            {Object.entries(groups).map(([filename, items]) => {
              const scored = items.filter(s => s.scorecard && Object.keys(s.scorecard).length > 0);
              const scores = scored.map(s => {
                const vals = Object.values(s.scorecard).filter(v => typeof v === 'number');
                return vals.length ? Math.round(vals.reduce((a, v) => a + v, 0) / vals.length) : null;
              }).filter(v => v !== null);

              const latestScore = scores[0] ?? null;
              const trendDelta = scores.length >= 2 ? scores[0] - scores[scores.length - 1] : null;

              return (
                <div key={filename} style={{ border: '1px solid var(--border)', borderRadius: '12px', overflow: 'hidden' }}>
                  <div style={{ padding: '10px 16px', background: 'var(--surface-dim)', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
                    <FaFileCode style={{ color: langColor(items[0]?.language) }} />
                    <span style={{ fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.92rem' }}>{filename}</span>
                    <LangTag lang={items[0]?.language} />
                    <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>{items.length} review{items.length !== 1 ? 's' : ''}</span>
                    {latestScore !== null && (
                      <span style={{ marginLeft: 'auto', fontWeight: 700, color: scoreColor(latestScore), fontSize: '0.9rem' }}>
                        Latest: {latestScore}%
                        {trendDelta !== null && (
                          <span style={{ fontSize: '0.78rem', marginLeft: '6px', color: trendDelta >= 0 ? 'var(--success)' : 'var(--danger)' }}>
                            {trendDelta >= 0 ? '↑' : '↓'}{Math.abs(trendDelta)} pts
                          </span>
                        )}
                      </span>
                    )}
                  </div>

                  {/* Score sparkline */}
                  {scores.length >= 2 && (
                    <div style={{ padding: '8px 16px', background: 'var(--surface)', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      {[...scores].reverse().map((sc, i) => (
                        <div
                          key={i}
                          title={`${sc}%`}
                          style={{
                            width: '8px',
                            height: `${Math.max(8, (sc / 100) * 32)}px`,
                            borderRadius: '2px',
                            background: scoreColor(sc),
                            opacity: 0.7 + (i / scores.length) * 0.3,
                          }}
                        />
                      ))}
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.72rem', marginLeft: '4px' }}>score trend</span>
                    </div>
                  )}

                  {/* Individual reviews */}
                  <div className="d-flex flex-column">
                    {items.map((sub, idx) => {
                      const sc = sub.scorecard && Object.keys(sub.scorecard).length
                        ? Math.round(Object.values(sub.scorecard).filter(v => typeof v === 'number').reduce((a, v, _, arr) => a + v / arr.length, 0))
                        : null;
                      return (
                        <div
                          key={sub.id}
                          onClick={() => navigate(`/review/${sub.id}`)}
                          style={{
                            padding: '10px 16px',
                            borderBottom: idx < items.length - 1 ? '1px solid var(--border)' : 'none',
                            display: 'flex', alignItems: 'center', gap: '12px',
                            cursor: 'pointer', transition: 'background 0.15s',
                          }}
                          onMouseEnter={e => e.currentTarget.style.background = 'var(--surface-dim)'}
                          onMouseLeave={e => e.currentTarget.style.background = ''}
                        >
                          <TypeTag type={sub.reviewType} />
                          <StatusChip status={sub.status} />
                          <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>
                            <FaCalendarAlt size={10} className="me-1" />
                            {formatDateOnlyToIST(sub.createdAt)}
                          </span>
                          {sc !== null && (
                            <span style={{ marginLeft: 'auto', fontWeight: 700, color: scoreColor(sc), fontSize: '0.85rem' }}>
                              {sc}%
                            </span>
                          )}
                          <FaChevronRight size={11} style={{ color: 'var(--text-muted)', opacity: 0.4 }} />
                        </div>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </div>
        );
      })()}

      {/* ── List ────────────────────────────────────────────── */}
      {!groupByFile && (sorted.length === 0 ? (
        <div className="paas-card paas-animate-fade-in">
          <div className="paas-empty-state">
            <div className="paas-empty-icon"><FaFileCode /></div>
            <h4 style={{ color: 'var(--text-primary)', margin: 0 }}>No submissions found</h4>
            <p style={{ color: 'var(--text-muted)', margin: 0, maxWidth: '340px' }}>
              {filter === 'all'
                ? "You haven't submitted any code for review yet."
                : `No submissions match the "${filter}" filter.`}
            </p>
            <Button className="paas-btn paas-btn-primary" onClick={() => navigate('/editor')}>
              <FaRocket className="me-2" /> Submit Code for Review
            </Button>
          </div>
        </div>
      ) : (
        <div className="d-flex flex-column gap-3">
          {sorted.map((sub, idx) => {
            /* avg score from scorecard */
            let avgSc = null;
            if (sub.scorecard && Object.keys(sub.scorecard).length > 0) {
              const vals = Object.values(sub.scorecard).filter(v => typeof v === 'number');
              if (vals.length) avgSc = Math.round(vals.reduce((a, v) => a + v, 0) / vals.length);
            }

            return (
              <div
                key={sub.id}
                className="review-list-item paas-animate-fade-in"
                style={{ animationDelay: `${idx * 35}ms` }}
                onClick={() => navigate(`/review/${sub.id}`)}
              >
                {/* Icon */}
                <div
                  className="review-list-item-icon"
                  style={{
                    background: `${langColor(sub.language)}18`,
                    color: langColor(sub.language),
                  }}
                >
                  <FaCode />
                </div>

                {/* Main info */}
                <div className="flex-grow-1 min-w-0">
                  <div className="d-flex align-items-center flex-wrap gap-2 mb-1">
                    <span style={{
                      fontWeight: 700,
                      color: 'var(--text-primary)',
                      fontSize: '0.95rem',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      maxWidth: '280px',
                    }}>
                      {sub.title || 'Untitled'}
                    </span>
                    <LangTag lang={sub.language} />
                    <TypeTag type={sub.reviewType} />
                    <StatusChip status={sub.status} />
                  </div>

                  <div className="d-flex align-items-center gap-3 flex-wrap" style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    <span className="d-flex align-items-center gap-1">
                      <FaCalendarAlt size={10} />
                      {formatDateOnlyToIST(sub.createdAt)}
                    </span>
                    <span style={{ color: 'var(--text-muted)', opacity: 0.4 }}>v{sub.version || 1}</span>
                    <span style={{ color: 'var(--text-muted)', opacity: 0.4, fontSize: '0.72rem' }}>
                      {sub.id?.slice(-8)}
                    </span>
                  </div>

                  {/* Error message for failed reviews */}
                  {sub.status === 'failed' && sub.errorMessage && (
                    <div className="mt-1" style={{ fontSize: '0.75rem', color: 'var(--danger)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <span style={{ opacity: 0.7 }}>!</span>
                      <span>{sub.errorMessage}</span>
                    </div>
                  )}

                  {/* Score bar */}
                  {avgSc !== null && (
                    <div className="mt-2" style={{ maxWidth: '240px' }}>
                      <div className="d-flex justify-content-between mb-1" style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                        <span>Score</span>
                        <span style={{ color: scoreColor(avgSc), fontWeight: 700 }}>{avgSc}%</span>
                      </div>
                      <div className="paas-progress">
                        <div
                          className="paas-progress-bar"
                          style={{
                            width: `${avgSc}%`,
                            background: avgSc >= 80
                              ? 'linear-gradient(90deg, var(--success), #34d399)'
                              : avgSc >= 60
                              ? 'linear-gradient(90deg, var(--warning), #fbbf24)'
                              : 'linear-gradient(90deg, var(--danger), #f87171)',
                          }}
                        />
                      </div>
                    </div>
                  )}
                </div>

                {/* Score ring + actions */}
                <div className="d-flex align-items-center gap-2 flex-shrink-0 ms-2" onClick={e => e.stopPropagation()}>
                  {avgSc !== null && <ScoreRing score={avgSc} />}

                  <Button
                    variant="link"
                    size="sm"
                    className="paas-btn-ghost"
                    style={{ width: '32px', height: '32px', padding: 0 }}
                    title="View"
                    onClick={(e) => { e.stopPropagation(); navigate(`/review/${sub.id}`); }}
                  >
                    <FaEye size={14} />
                  </Button>

                  {sub.status === 'failed' && (
                    <Button
                      variant="link"
                      size="sm"
                      className="paas-btn-ghost"
                      style={{ width: '32px', height: '32px', padding: 0, color: 'var(--warning)' }}
                      title="Retry"
                      disabled={retrying[sub.id]}
                      onClick={(e) => { e.stopPropagation(); handleRetry(sub.id); }}
                    >
                      <FaRedo size={13} className={retrying[sub.id] ? 'fa-spin' : ''} />
                    </Button>
                  )}

                  {sub.status === 'completed' && (
                    <Button
                      variant="link"
                      size="sm"
                      className="paas-btn-ghost"
                      style={{ width: '32px', height: '32px', padding: 0, color: 'var(--success)' }}
                      title="Share"
                      disabled={sharing[sub.id]}
                      onClick={(e) => { e.stopPropagation(); handleShare(sub.id); }}
                    >
                      <FaShare size={13} />
                    </Button>
                  )}

                  <Button
                    variant="link"
                    size="sm"
                    className="paas-btn-ghost"
                    style={{ width: '32px', height: '32px', padding: 0, color: 'var(--text-muted)' }}
                    title="Re-submit"
                    onClick={(e) => { e.stopPropagation(); navigate(`/editor?submissionId=${sub.id}`); }}
                  >
                    <FaFileCode size={13} />
                  </Button>

                  <FaChevronRight size={12} style={{ color: 'var(--text-muted)', opacity: 0.5 }} />
                </div>
              </div>
            );
          })}
        </div>
      ))}

      {/* ── Bottom count ────────────────────────────────────── */}
      {sorted.length > 0 && (
        <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', textAlign: 'center', marginTop: 'var(--space-6)' }}>
          Showing {sorted.length} of {total} submissions
        </p>
      )}
    </Layout>
  );
};

export default ReviewHistory;
