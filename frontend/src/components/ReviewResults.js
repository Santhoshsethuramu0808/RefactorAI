/**
 * ReviewResults Component - Refactored and Optimized
 * Built from memoized sub-components for better performance
 */
import React, { useState, useEffect, useCallback, useMemo } from 'react';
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

// Memoized sub-components for better performance
const CodeDisplay = React.memo(({ code, language, filename, readOnly }) => {
  const codeValue = useMemo(() => code || '', [code]);

  return (
    <div className="card border-0 shadow-sm mb-4">
      <div className="card-header border-bottom-0 bg-transparent pb-0">
        <div className="d-flex align-items-center">
          <div className="bg-primary bg-opacity-10 rounded-circle p-2 me-3">
            <FaCode className="text-primary" />
          </div>
          <h5 className="mb-0">Code Review</h5>
          <span className={`badge bg-info text-white ms-2`}>
            {language?.toUpperCase() || 'N/A'}
          </span>
        </div>
      </div>
      <div className="card-body">
        <div className="alert alert-info mb-3">
          <strong>File:</strong> {filename}
        </div>
        <div
          style={{
            backgroundColor: '#1e1e1e',
            padding: '16px',
            borderRadius: '8px',
            maxHeight: '500px',
            overflow: 'auto'
          }}
        >
          <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
            <code>{codeValue}</code>
          </pre>
        </div>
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
      <div className="d-flex align-items-center bg-light rounded-pill px-3 py-2">
        <FaCloud className={statusClass} />
        <span className={`fw-semibold ${statusClass}`}>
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
      low: 'secondary',
      info: 'secondary'
    };
    return colors[severity] || 'secondary';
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
    URL.revokeObjectURL(url);

    addNotification('Report downloaded successfully', 'success');
  }, [submission, review, filteredSuggestions, addNotification]);

  const fetchReview = useCallback(async () => {
    if (isOnline) {
      try {
        const res = await reviewAPI.getSubmission(id);

        const mappedSubmission = {
          id: res.data.id,
          filename: res.data.filename,
          language: res.data.language,
          reviewType: res.data.review_type,
          code: res.data.code,
          createdAt: res.data.created_at,
          title: res.data.filename
        };

        setSubmission(mappedSubmission);

        if (res.data.review_result) {
          setReview(res.data.review_result);
        } else {
          setReview({
            status: res.data.status
          });
        }
      } catch (error) {
        setError('Failed to load review');
        addNotification('Failed to load review', 'danger');
        console.error('Error fetching review:', error);
      } finally {
        setLoading(false);
      }
    } else {
      setError('Cannot load review while offline');
      setLoading(false);
    }
  }, [id, isOnline, addNotification]);

  useEffect(() => {
    fetchReview();
  }, [fetchReview]);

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
      <div className="mb-4">
        <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center mb-3">
          <div>
            <h2 className="display-6 fw-bold mb-2">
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
          />

          {/* Scorecard - Memoized Sub-component */}
          {review?.scorecard && (
            <Scorecard scorecard={review.scorecard} />
          )}

          {/* AI Suggestions */}
          {review?.aiSuggestions && (
            <div className="card border-0 shadow-sm mb-4">
              <div className="card-header border-bottom-0 bg-transparent pb-0">
                <h5 className="mb-0">AI Suggestions</h5>
                <span className="badge bg-warning text-white ms-2">
                  {filteredSuggestions.length} Suggestions
                </span>
              </div>
              <div className="card-body">
                {filteredSuggestions.length === 0 ? (
                  <div className="text-center py-5">
                    <div className="bg-success bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center mx-auto mb-4"
                         style={{ width: '80px', height: '80px' }}>
                      <FaCheck className="text-success" style={{ fontSize: '2rem' }} />
                    </div>
                    <h5 className="text-success mb-2">Great Job!</h5>
                    <p className="text-muted">No suggestions found. Your code looks great!</p>
                  </div>
                ) : (
                  <div className="row g-3">
                    {filteredSuggestions.map((suggestion, index) => (
                      <div key={index} className="col-md-6">
                        <div className={`card border-start border-${getSeverityColor(suggestion.severity)} h-100`}>
                          <div className="card-body">
                            <div className="d-flex justify-content-between align-items-start mb-2">
                              <span className={`badge bg-${getSeverityColor(suggestion.severity)} subtitle text-white`}>
                                {suggestion.severity ? suggestion.severity.toUpperCase() : 'N/A'}
                              </span>
                              {suggestion.line_number && (
                                <small className="text-muted">Line {suggestion.line_number}</small>
                              )}
                            </div>
                            <h6 className="card-title mb-2">{suggestion.type || 'General Issue'}</h6>
                            <p className="card-text text-muted mb-2">{suggestion.description}</p>
                            {suggestion.explanation && (
                              <p className="card-text text-info small mb-0">
                                <small><i>Explanation:</i> {suggestion.explanation}</small>
                              </p>
                            )}
                            {suggestion.suggestedFix && (
                              <div className="bg-light rounded p-2 mt-2">
                                <small className="text-primary">Suggested Fix:</small>
                                <pre className="mb-0 mt-1 p-2 bg-white rounded small"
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
          <div className="card border-0 shadow-sm">
            <div className="card-body">
              <div className="d-flex flex-wrap gap-3">
                <Button
                  variant="primary"
                  size="lg"
                  className="rounded-pill px-5 py-3"
                  onClick={handleDownloadReport}
                >
                  Download Report
                </Button>
                <Button
                  variant="outline-secondary"
                  size="lg"
                  className="rounded-pill px-5 py-3"
                  onClick={() => navigate('/editor')}
                >
                  Submit Another Code
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default React.memo(ReviewResults);
