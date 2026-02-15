import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { reviewAPI } from '../services/api';
import { Button } from 'react-bootstrap';
import {
  FaCode,
  FaRocket,
  FaChartLine,
  FaClock,
  FaLightbulb,
  FaStar,
  FaArrowRight,
  FaCheckCircle,
  FaSpinner
} from 'react-icons/fa';
import { formatDateOnlyToIST } from '../utils/dateUtils';
import { SkeletonCard, SkeletonList, LoadingOverlay } from './loading';

const Dashboard = () => {
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    totalReviews: 0,
    languagesUsed: 0,
    avgScore: 0,
    completedReviews: 0
  });
  const { user } = useAuth();
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchSubmissions = useCallback(async () => {
    setLoading(true);
    try {
      const res = await reviewAPI.getSubmissions();
      setSubmissions(res.data.submissions || []);

      // Calculate stats from submissions
      const submissionsData = res.data.submissions || [];
      setStats({
        totalReviews: submissionsData.length,
        languagesUsed: [...new Set(submissionsData.map(s => s.language))].length,
        avgScore: submissionsData.reduce((acc, s) => acc + (s.scorecard?.code_quality || 0), 0) / (submissionsData.length || 1) || 0,
        completedReviews: submissionsData.filter(s => s.status === 'completed').length
      });
    } catch (error) {
      console.error('Error fetching submissions:', error);
      addNotification('Failed to load submissions', 'danger');
    }
    setLoading(false);
  }, [addNotification]);

  useEffect(() => {
    fetchSubmissions();
  }, [fetchSubmissions]);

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
      <LoadingOverlay isLoading={loading} message="Loading your dashboard..." />

      {/* Main Content */}
      <>
        {/* Background */}
        <div className="paas-background"></div>

        {/* Welcome Header */}
        <div className="mb-5 paas-animate-fade-in">
          <div className="d-flex justify-content-between align-items-start">
            <div>
              <h1 className="fw-bold mb-2" style={{ fontSize: '2rem', color: 'var(--text-primary)' }}>
                Welcome back, {user?.firstName || user?.first_name || user?.name || user?.email?.split('@')[0]}
              </h1>
              <p className="mb-0" style={{ color: 'var(--text-secondary)', fontSize: '1rem' }}>
                AI-powered code analysis platform
              </p>
            </div>
            <Button
              className="paas-btn-primary"
              onClick={() => navigate('/editor')}
            >
              <FaRocket className="me-2" />
              New Review
            </Button>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="row g-4 mb-5">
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
                <div className="paas-stat-icon">
                  <FaCode />
                </div>
                <div className="paas-stat-value">{stats.totalReviews}</div>
                <div className="paas-stat-label">Total Reviews</div>
              </div>
            </div>
            <div className="col-md-3 col-sm-6">
              <div className="paas-stat-card paas-animate-fade-in" style={{ animationDelay: '50ms' }}>
                <div className="paas-stat-icon" style={{ background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)' }}>
                  <FaCheckCircle />
                </div>
                <div className="paas-stat-value">{stats.completedReviews}</div>
                <div className="paas-stat-label">Completed</div>
              </div>
            </div>
            <div className="col-md-3 col-sm-6">
              <div className="paas-stat-card paas-animate-fade-in" style={{ animationDelay: '100ms' }}>
                <div className="paas-stat-icon" style={{ background: 'linear-gradient(135deg, #8b5cf6 0%, #6d28d9 100%)' }}>
                  <FaChartLine />
                </div>
                <div className="paas-stat-value">{stats.languagesUsed}</div>
                <div className="paas-stat-label">Languages</div>
              </div>
            </div>
            <div className="col-md-3 col-sm-6">
              <div className="paas-stat-card paas-animate-fade-in" style={{ animationDelay: '150ms' }}>
                <div className="paas-stat-icon" style={{ background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' }}>
                  <FaStar />
                </div>
                <div className="paas-stat-value">{Math.round(stats.avgScore)}</div>
                <div className="paas-stat-label">Avg Score</div>
              </div>
            </div>
          </>
        )}
        </div>

        <div className="row g-4">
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
              <div className="d-flex flex-column gap-3">
                {submissions.map((submission, index) => (
                  <div
                    key={submission.id}
                    className="paas-card paas-animate-fade-in"
                    style={{
                      padding: 'var(--space-4)',
                      animationDelay: `${200 + index * 50}ms`,
                      cursor: 'pointer'
                    }}
                    onClick={() => navigate(`/review/${submission.id}`)}
                  >
                    <div className="d-flex justify-content-between align-items-start">
                      <div className="flex-grow-1">
                        <div className="d-flex align-items-center gap-2 mb-2">
                          <h5 className="fw-bold mb-0" style={{ color: 'var(--text-primary)' }}>
                            {submission.title || 'Untitled Review'}
                          </h5>
                          <span
                            className="paas-badge paas-badge-info"
                            style={{
                              background: `${getLanguageColor(submission.language)}20`,
                              color: getLanguageColor(submission.language)
                            }}
                          >
                            {submission.language ? submission.language.toUpperCase() : 'N/A'}
                          </span>
                          {submission.isDraft && (
                            <span className="paas-badge paas-badge-warning">Draft</span>
                          )}
                          {submission.status === 'completed' && (
                            <span className="paas-badge paas-badge-success">
                              <FaCheckCircle className="me-1" />
                              Completed
                            </span>
                          )}
                        </div>
                        <div className="d-flex align-items-center gap-3" style={{ fontSize: '0.875rem', color: 'var(--text-muted)' }}>
                          <span className="d-flex align-items-center gap-1">
                            <FaClock />
                            {formatDateOnlyToIST(submission.createdAt)}
                          </span>
                          {submission.reviewType && (
                            <span className="text-capitalize">{submission.reviewType} Review</span>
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
        </div>
        </div>
      </>
    </Layout>
  );
};

export default React.memo(Dashboard);
