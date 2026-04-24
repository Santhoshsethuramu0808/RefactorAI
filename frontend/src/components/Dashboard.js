import React, { useCallback, useMemo, useEffect, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import Onboarding from './Onboarding';
import { useAuth } from '../contexts/AuthContext';
import Layout from './Layout';
import { reviewAPI } from '../services/api';
import { useCache } from '../utils/useCache';
import { Button } from 'react-bootstrap';
import {
  FaCode,
  FaRocket,
  FaChartLine,
  FaClock,
  FaLightbulb,
  FaStar,
  FaCog,
  FaArrowRight,
  FaCheckCircle,
  FaSpinner,
  FaBug
} from 'react-icons/fa';
import { formatDateOnlyToIST } from '../utils/dateUtils';
import { SkeletonCard, SkeletonList, LoadingOverlay } from './loading';

// ── Quality Trend Sparkline (inline SVG, no extra dependency) ────
const QualityTrend = React.memo(({ submissions }) => {
  const points = useMemo(() => {
    return [...submissions]
      .filter(s => s.status === 'completed' && (s.overall_score > 0 || s.scorecard?.overall_score > 0))
      .sort((a, b) => new Date(a.created_at) - new Date(b.created_at))
      .slice(-10)
      .map(s => s.overall_score || s.scorecard?.overall_score || 0);
  }, [submissions]);

  if (points.length < 2) return null;

  const W = 300, H = 60, PAD = 8;
  const min = Math.min(...points);
  const max = Math.max(...points);
  const range = max - min || 1;
  const toY = (v) => PAD + (H - 2 * PAD) * (1 - (v - min) / range);
  const toX = (i) => PAD + (i / (points.length - 1)) * (W - 2 * PAD);
  const pathD = points.map((v, i) => `${i === 0 ? 'M' : 'L'}${toX(i).toFixed(1)},${toY(v).toFixed(1)}`).join(' ');
  const fillD = `${pathD} L${toX(points.length - 1).toFixed(1)},${H} L${toX(0).toFixed(1)},${H} Z`;
  const last = points[points.length - 1];
  const first = points[0];
  const trend = last - first;
  const trendColor = trend >= 0 ? 'var(--success)' : 'var(--danger)';

  return (
    <div className="paas-card mb-4" style={{ padding: '16px 20px' }}>
      <div className="d-flex justify-content-between align-items-center">
        <div>
          <span className="fw-semibold" style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>Quality Trend</span>
          <span className="text-muted ms-2" style={{ fontSize: '0.78rem' }}>Last {points.length} reviews</span>
        </div>
        <span style={{ fontWeight: 700, color: trendColor, fontSize: '0.85rem' }}>
          {trend >= 0 ? '↑' : '↓'} {Math.abs(trend)} pts
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ marginTop: '8px', overflow: 'visible' }}>
        <defs>
          <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" style={{ stopColor: 'var(--primary)', stopOpacity: 0.25 }} />
            <stop offset="100%" style={{ stopColor: 'var(--primary)', stopOpacity: 0.02 }} />
          </linearGradient>
        </defs>
        <path d={fillD} fill="url(#trendGrad)" />
        <path d={pathD} fill="none" style={{ stroke: 'var(--primary)' }} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        {points.map((v, i) => (
          <circle key={i} cx={toX(i)} cy={toY(v)} r="3" style={{ fill: 'var(--primary)' }} />
        ))}
        <text x={toX(points.length - 1)} y={toY(last) - 6} textAnchor="middle" fontSize="10" style={{ fill: 'var(--primary)' }} fontWeight="700">{last}</text>
      </svg>
    </div>
  );
});

// Light regex-based sanitization for performance
const sanitizeText = (text) => {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
};

const Dashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [showOnboarding, setShowOnboarding] = useState(false);

  // Show onboarding wizard for new users who haven't completed it
  useEffect(() => {
    if (!user) return;
    const isNew = !user.onboarding_completed;
    const fromRegister = new URLSearchParams(location.search).get('onboard') === '1';
    if (isNew || fromRegister) {
      // Small delay so dashboard renders first
      const t = setTimeout(() => setShowOnboarding(true), 600);
      return () => clearTimeout(t);
    }
  }, [user, location.search]);

  // Role-based access controls
  const isAdmin = user?.role === 'admin';
  const isDeveloper = user?.role === 'developer' || isAdmin;

  // Use cache hook for submissions with stale-while-revalidate
  const { data: response, loading, refetch, error } = useCache(
    'dashboard-submissions',
    () => reviewAPI.getSubmissions(1, 5), // Only fetch 5 for dashboard
    { ttl: 60000 } // 60 second cache
  );

  // Handle cache errors gracefully - use useEffect to avoid calling refetch during render
  const submissions = useMemo(
    () => (error ? [] : (response?.data?.submissions || [])),
    [error, response]
  );

  useEffect(() => {
    if (error && !loading) {
      console.error('Failed to load submissions:', error);
      // Attempt to refetch after a brief delay
      const timer = setTimeout(() => refetch(), 5000);
      return () => clearTimeout(timer);
    }
  }, [error, loading, refetch]);

  // Derive stats from backend-computed $facet aggregation (covers ALL user reviews, not just the 5 fetched)
  const stats = useMemo(() => {
    const backendStats = response?.data?.stats || {};
    return {
      totalReviews: backendStats.totalReviews ?? (response?.data?.total || 0),
      completedReviews: backendStats.completedReviews ?? submissions.filter(s => s.status === 'completed').length,
      languagesUsed: Array.isArray(backendStats.languages) ? backendStats.languages.filter(Boolean).length : [...new Set(submissions.map(s => s.language))].length,
      avgScore: Math.round(backendStats.avgScore || 0)
    };
  }, [response, submissions]);

  const fetchSubmissions = useCallback(() => {
    refetch();
  }, [refetch]);

  
  const [insights, setInsights] = useState(null);

  useEffect(() => {
    reviewAPI.getInsights()
      .then(res => setInsights(res.data.insights || null))
      .catch(() => {/* silently skip */});
  }, []);

  const getLanguageColor = (lang) => {
    const colors = {
      python: '#3b82f6',
      java: '#ef4444',
      cpp: '#f59e0b',
      javascript: '#10b981',
      js: '#10b981',
      php: '#8b5cf6',
      html: '#ec4899',
      css: '#06b6d4',
      sql: '#64748b'
    };
    return colors[lang] || '#64748b';
  };

  const getScoreColor = (score) => {
    if (score >= 80) return '#10b981';
    if (score >= 60) return '#f59e0b';
    return '#ef4444';
  };

  const recentSubmissions = submissions.slice(0, 5);

  return (
    <Layout>
      {showOnboarding && <Onboarding onComplete={() => setShowOnboarding(false)} />}
      <LoadingOverlay isLoading={loading} message="Loading your dashboard..." />

      {/* Welcome Header */}
      <div className="page-hero paas-animate-fade-in d-flex justify-content-between align-items-end">
        <div>
          <h1 className="fw-bold mb-1" style={{ color: 'var(--text-primary)' }}>
            Welcome back, {sanitizeText(user?.firstName || user?.first_name || user?.name || user?.email?.split('@')[0] || 'User')}
          </h1>
          <p className="mb-0 text-muted" style={{ fontSize: '0.875rem' }}>
            Here's what's happening with your code reviews today.
          </p>
        </div>
        <Button
          className="paas-btn paas-btn-primary"
          onClick={() => navigate('/editor')}
        >
          <FaRocket className="me-2" />
          New Review
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="row g-3 mb-4">
        {loading ? (
          <>
            <div className="col-md-3 col-sm-6">
              <SkeletonCard className="paas-stat-skeleton" />
            </div>
            <div className="col-md-3 col-sm-6">
              <SkeletonCard className="paas-stat-skeleton" />
            </div>
            <div className="col-md-3 col-sm-6">
              <SkeletonCard className="paas-stat-skeleton" />
            </div>
            <div className="col-md-3 col-sm-6">
              <SkeletonCard className="paas-stat-skeleton" />
            </div>
          </>
        ) : (
          <>
            <div className="col-md-3 col-sm-6">
              <div className="paas-stat-card paas-animate-fade-in" style={{ animationDelay: '0ms' }}>
                <div className="paas-stat-icon" style={{ background: 'var(--primary-light)', color: 'var(--primary)' }}>
                  <FaCode />
                </div>
                <div className="paas-stat-value">{stats.totalReviews}</div>
                <div className="paas-stat-label">Total Reviews</div>
              </div>
            </div>
            <div className="col-md-3 col-sm-6">
              <div className="paas-stat-card paas-animate-fade-in" style={{ animationDelay: '50ms' }}>
                <div className="paas-stat-icon" style={{ background: 'var(--success-light)', color: 'var(--success)' }}>
                  <FaCheckCircle />
                </div>
                <div className="paas-stat-value">{stats.completedReviews}</div>
                <div className="paas-stat-label">Completed</div>
              </div>
            </div>
            <div className="col-md-3 col-sm-6">
              <div className="paas-stat-card paas-animate-fade-in" style={{ animationDelay: '100ms' }}>
                <div className="paas-stat-icon" style={{ background: 'rgba(139, 92, 246, 0.1)', color: 'var(--accent)' }}>
                  <FaChartLine aria-label="Reviews completed" />
                </div>
                <div className="paas-stat-value">{stats.languagesUsed}</div>
                <div className="paas-stat-label">Languages</div>
              </div>
            </div>
            <div className="col-md-3 col-sm-6">
              <div className="paas-stat-card paas-animate-fade-in" style={{ animationDelay: '150ms' }}>
                <div className="paas-stat-icon" style={{ background: 'var(--warning-light)', color: 'var(--warning)' }}>
                  <FaStar />
                </div>
                <div className="paas-stat-value">{Math.round(stats.avgScore)}</div>
                <div className="paas-stat-label">Avg Score</div>
              </div>
            </div>
          </>
        )}
      </div>

      {/* Quality Trend Sparkline */}
      {submissions.length >= 3 && <QualityTrend submissions={submissions} />}

      <div className="row g-3">
        {/* Main Content - Submissions */}
        <div className="col-lg-8">
          <div className="paas-card paas-animate-slide-in" style={{ animationDelay: '200ms' }}>
            <div className="d-flex justify-content-between align-items-center mb-4">
              <div>
                <h3 className="fw-bold mb-1" style={{ color: 'var(--text-primary)' }}>
                  Recent Submissions
                </h3>
                <p className="mb-0" style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
                  Your latest code review submissions
                </p>
              </div>
              <Button
                variant="outline-secondary"
                size="sm"
                onClick={fetchSubmissions}
                disabled={loading}
                className="paas-btn-secondary"
              >
                {loading ? (
                  <>
                    <FaSpinner className="fa-spin me-2" />
                    Refreshing...
                  </>
                ) : (
                  <>
                    <FaClock className="me-2" />
                    Refresh
                  </>
                )}
              </Button>
            </div>

            {loading ? (
              <div className="py-4">
                <SkeletonList count={5} />
              </div>
            ) : submissions.length === 0 ? (
              <div className="text-center py-5">
                <div
                  className="rounded-circle d-flex align-items-center justify-content-center mx-auto mb-4"
                  style={{
                    width: '80px',
                    height: '80px',
                    background: 'var(--surface-light)',
                    color: 'var(--text-muted)'
                  }}
                >
                  <FaCode style={{ fontSize: '2rem' }} />
                </div>
                <h4 className="mb-3" style={{ color: 'var(--text-primary)' }}>No submissions yet</h4>
                <p className="mb-4" style={{ color: 'var(--text-secondary)' }}>Start by submitting your code for AI review</p>
                <Button
                  className="paas-btn-primary"
                  onClick={() => navigate('/editor')}
                >
                  <FaRocket className="me-2" />
                  Submit Your First Code
                </Button>
              </div>
            ) : (
              <div className="d-flex flex-column" style={{ gap: '1px' }}>
                {submissions.map((submission, index) => (
                  <div
                    key={submission.id}
                    className="paas-animate-fade-in"
                    style={{
                      padding: '0.75rem 0.5rem',
                      animationDelay: `${200 + index * 50}ms`,
                      cursor: 'pointer',
                      borderBottom: index < submissions.length - 1 ? '1px solid color-mix(in srgb, var(--outline-variant) 12%, transparent)' : 'none',
                      borderRadius: 'var(--radius-sm)',
                      transition: 'background var(--transition-fast)'
                    }}
                    onMouseEnter={e => e.currentTarget.style.background = 'color-mix(in srgb, var(--surface-container-highest) 40%, transparent)'}
                    onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                    onClick={() => navigate(`/review/${submission.id}`)}
                  >
                    <div className="d-flex justify-content-between align-items-start">
                      <div className="flex-grow-1">
                        <div className="d-flex align-items-center gap-2 mb-2">
                          <h5 className="fw-bold mb-0" style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-heading)' }}>
                            {sanitizeText(submission.title) || 'Untitled Review'}
                          </h5>
                          <span
                            className="paas-badge"
                            style={{
                              background: `${getLanguageColor(submission.language)}15`,
                              color: getLanguageColor(submission.language),
                              border: `1px solid ${getLanguageColor(submission.language)}30`
                            }}
                          >
                            {submission.language ? submission.language.toUpperCase() : 'N/A'}
                          </span>
                          {submission.isDraft && (
                            <span className="paas-badge bg-warning bg-opacity-10 text-warning border border-warning border-opacity-25">Draft</span>
                          )}
                          {submission.status === 'completed' && (
                            <span className="paas-badge bg-success bg-opacity-10 text-success border border-success border-opacity-25 d-flex align-items-center gap-1">
                              <FaCheckCircle size={10} />
                              Completed
                            </span>
                          )}
                        </div>
                        <div className="d-flex align-items-center gap-3" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', fontWeight: 500 }}>
                          <span className="d-flex align-items-center gap-1">
                            <FaClock size={12} />
                            {formatDateOnlyToIST(submission.createdAt)}
                          </span>
                          {submission.reviewType && (
                            <span className="d-flex align-items-center gap-1 text-capitalize">
                              <FaCode size={12} />
                              {submission.reviewType}
                            </span>
                          )}
                        </div>
                        {submission.scorecard && (
                          <div className="mt-3">
                            <div className="d-flex justify-content-between align-items-center mb-1" style={{ fontSize: '0.75rem' }}>
                              <span style={{ color: 'var(--text-secondary)' }}>Code Quality</span>
                              <span style={{ color: getScoreColor(submission.scorecard.code_quality), fontWeight: '600' }}>
                                {submission.scorecard.code_quality || 0}%
                              </span>
                            </div>
                            <div className="paas-progress">
                              <div
                                className="paas-progress-bar"
                                style={{
                                  width: `${submission.scorecard.code_quality || 0}%`,
                                  background: getScoreColor(submission.scorecard.code_quality)
                                }}
                              />
                            </div>
                          </div>
                        )}
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="paas-btn-ghost"
                      >
                        <FaArrowRight />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Sidebar */}
        <div className="col-lg-4">
          {/* Quick Actions */}
          {loading ? (
            <div className="mb-4">
              <SkeletonCard titleLines={1} textLines={3} />
            </div>
          ) : (
            <div className="paas-card mb-4 paas-animate-slide-in" style={{ animationDelay: '300ms' }}>
              <h5 className="fw-bold mb-3 d-flex align-items-center" style={{ color: 'var(--text-primary)' }}>
                <FaLightbulb className="me-2" style={{ color: 'var(--primary)' }} />
                Quick Actions
              </h5>
              <div className="d-grid gap-2">
                <Button
                  className="paas-btn-primary"
                  onClick={() => navigate('/editor')}
                >
                  <FaRocket className="me-2" />
                  New Code Review
                </Button>
                <Button
                  className="paas-btn-secondary"
                  onClick={() => navigate('/chat')}
                >
                  <FaStar className="me-2" />
                  AI Assistant
                </Button>
                <Button
                  className="paas-btn-secondary"
                  onClick={() => navigate('/review-history')}
                >
                  <FaChartLine className="me-2" />
                  View History
                </Button>
                {/* Developer Actions */}
                {isDeveloper && (
                  <Button
                    className="paas-btn-secondary"
                    onClick={() => navigate('/bugs')}
                    style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
                  >
                    <FaBug className="me-2" />
                    Bug Reports
                  </Button>
                )}
                {/* Admin-only: Analytics */}
                {isAdmin && (
                  <Button
                    className="paas-btn-secondary"
                    onClick={() => navigate('/admin/analytics')}
                    style={{ borderColor: 'var(--primary)', color: 'var(--primary)' }}
                  >
                    <FaChartLine className="me-2" />
                    Analytics
                  </Button>
                )}
                {/* Admin Only Actions */}
                {isAdmin && (
                  <Button
                    className="paas-btn-secondary"
                    onClick={() => navigate('/admin')}
                    style={{ borderColor: 'var(--danger)', color: 'var(--danger)' }}
                  >
                    <FaCog className="me-2" />
                    Admin Panel
                  </Button>
                )}
              </div>
            </div>
          )}

          {/* Recent Activity */}
          {loading ? (
            <div>
              <SkeletonCard titleLines={1} textLines={2} avatar />
              <SkeletonCard titleLines={1} textLines={2} avatar />
            </div>
          ) : (
            <div className="paas-card paas-animate-slide-in" style={{ animationDelay: '350ms' }}>
              <h5 className="fw-bold mb-3 d-flex align-items-center" style={{ color: 'var(--text-primary)' }}>
                <FaClock className="me-2" style={{ color: 'var(--primary)' }} />
                Recent Activity
              </h5>
              {recentSubmissions.length === 0 ? (
                <p className="mb-0 text-center py-3" style={{ color: 'var(--text-muted)' }}>No recent activity</p>
              ) : (
                <div className="d-flex flex-column gap-3">
                  {recentSubmissions.map((submission) => (
                    <div
                      key={submission.id}
                      className="d-flex gap-3"
                      style={{
                        padding: 'var(--space-3)',
                        background: 'var(--surface-light)',
                        borderRadius: 'var(--radius-md)',
                        cursor: 'pointer',
                        transition: 'all var(--transition-base)'
                      }}
                      onClick={() => navigate(`/review/${submission.id}`)}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.background = 'var(--surface-lighter)';
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.background = 'var(--surface-light)';
                      }}
                    >
                      <div
                        className="rounded-circle d-flex align-items-center justify-content-center flex-shrink-0"
                        style={{
                          width: '40px',
                          height: '40px',
                          background: `${getLanguageColor(submission.language)}20`,
                          color: getLanguageColor(submission.language)
                        }}
                      >
                        <FaCode />
                      </div>
                      <div className="flex-grow-1 min-width-0">
                        <div className="fw-bold text-truncate" style={{ color: 'var(--text-primary)' }}>
                          {submission.title || 'Untitled'}
                        </div>
                        <small className="text-muted d-block">
                          {formatDateOnlyToIST(submission.createdAt)}
                        </small>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Personal Insights */}
          {insights && (
            <div className="paas-card paas-animate-slide-in mt-4" style={{ animationDelay: '400ms' }}>
              <h5 className="fw-bold mb-3 d-flex align-items-center" style={{ color: 'var(--text-primary)' }}>
                <FaLightbulb className="me-2" style={{ color: 'var(--warning)' }} />
                Personal Insights
              </h5>
              <div className="d-flex flex-column gap-3">

                {/* Score trend */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Score trend (last 5 reviews)</span>
                  <span style={{
                    fontWeight: 700, fontSize: '0.88rem',
                    color: insights.trend_delta >= 0 ? 'var(--success)' : 'var(--danger)',
                  }}>
                    {insights.trend_delta >= 0 ? '↑' : '↓'} {Math.abs(insights.trend_delta)} pts
                    {insights.recent_avg_score > 0 && (
                      <span style={{ fontWeight: 400, color: 'var(--text-muted)', marginLeft: '6px', fontSize: '0.78rem' }}>
                        (avg {insights.recent_avg_score}%)
                      </span>
                    )}
                  </span>
                </div>

                {/* Top language */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Most reviewed language</span>
                  <span style={{ fontWeight: 600, fontSize: '0.85rem', color: 'var(--primary)', textTransform: 'capitalize' }}>
                    {insights.top_language}
                    <span style={{ fontWeight: 400, color: 'var(--text-muted)', marginLeft: '4px', fontSize: '0.78rem' }}>
                      ({insights.top_language_count}×)
                    </span>
                  </span>
                </div>

                {/* Top review type */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Favourite review type</span>
                  <span style={{ fontWeight: 600, fontSize: '0.85rem', color: 'var(--accent)', textTransform: 'capitalize' }}>
                    {insights.top_review_type}
                  </span>
                </div>

                {/* Common issue */}
                {insights.top_suggestion_type && (
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Most flagged issue type</span>
                    <span style={{ fontWeight: 600, fontSize: '0.85rem', color: 'var(--warning)', textTransform: 'capitalize' }}>
                      {insights.top_suggestion_type}
                    </span>
                  </div>
                )}

                {/* Avg suggestions */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Avg suggestions/review</span>
                  <span style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>
                    {insights.avg_suggestions_per_review}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
};

export default React.memo(Dashboard);
