import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Alert, Form } from 'react-bootstrap';
import Editor from '@monaco-editor/react';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { useOffline } from '../hooks/useOffline';
import { FaFileDownload, FaCode, FaLightbulb, FaCheck, FaExclamationTriangle, FaCloud } from 'react-icons/fa';
import { reviewAPI } from '../services/api';
import { formatToIST } from '../utils/dateUtils';

const ReviewResults = () => {
  const { id } = useParams();
  const [submission, setSubmission] = useState(null);
  const [review, setReview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showDiff, setShowDiff] = useState(false);
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [sortMethod, setSortMethod] = useState('severity');
  // useAuth(); // Removed unused destructuring
  const navigate = useNavigate();
  const { addNotification } = useNotifications();
  const { isOnline, getReviewResult, getOfflineSubmissions } = useOffline();

  const fetchReview = useCallback(async () => {
    if (isOnline) {
      // Online mode - fetch from server
      try {
        const res = await reviewAPI.getSubmission(id);
        // The backend returns different field names than what the component expects
        // Map the response to match component expectations
        const mappedSubmission = {
          id: res.data.id,
          filename: res.data.filename,
          language: res.data.language,
          reviewType: res.data.review_type,
          code: res.data.code,
          createdAt: res.data.created_at,
          title: res.data.filename // Use filename as title since the component expects it
        };

        setSubmission(mappedSubmission);

        // Map the review result to match component expectations
        const reviewResult = res.data.review_result;
        if (reviewResult) {
          // Ensure the review result has the expected structure for the frontend
          // The backend now returns enhanced data, but make sure field names match frontend expectations
          setReview(reviewResult);
        } else {
          // If no review result yet, just set the basic review status
          setReview({
            status: res.data.status
          });
        }
      } catch (error) {
        setError('Failed to load review');
        addNotification('Failed to load review', 'danger');
        console.error('Error fetching review:', error);
      }
    } else {
      // Offline mode - try to get from local storage
      try {
        // Look for offline submission that matches the ID
        const offlineSubmissions = getOfflineSubmissions();
        const offlineSubmission = offlineSubmissions.find(sub => sub.id.includes(id.toString()));

        if (offlineSubmission) {
          setSubmission(offlineSubmission);
          const offlineReview = getReviewResult(id);
          if (offlineReview) {
            setReview(offlineReview);
          } else {
            setError('Review results not available offline');
            addNotification('Review results not available in offline mode', 'warning');
          }
        } else {
          setError('Submission not found offline');
          addNotification('Submission not found in offline mode', 'warning');
        }
      } catch (error) {
        setError('Failed to load review from offline storage');
        addNotification('Failed to load review from offline storage', 'danger');
      }
    }
    setLoading(false);
  }, [id, isOnline, getOfflineSubmissions, getReviewResult, addNotification]);

  useEffect(() => {
    fetchReview();
  }, [id, fetchReview]); // Added fetchReview as a dependency

  const downloadReport = async () => {
    try {
      const response = await reviewAPI.downloadReport(id);

      // Create a blob from the response data
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);

      // Create a temporary link and trigger download
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `review_report_${id}.pdf`);
      document.body.appendChild(link);
      link.click();

      // Clean up
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      addNotification('Report download started', 'success');
    } catch (error) {
      addNotification('Failed to download report', 'danger');
      console.error('Error downloading report:', error);
    }
  };

  const getSeverityColor = (severity) => {
    const colors = {
      low: 'success',
      medium: 'warning',
      high: 'danger',
      critical: 'danger'
    };
    return colors[severity] || 'secondary';
  };

  if (loading) return (
    <Layout>
      <div className="text-center mt-5">
        <div className="spinner-border" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
        <p className="mt-2">Loading review...</p>
      </div>
    </Layout>
  );

  if (error) return (
    <Layout>
      <Alert variant="danger">{error}</Alert>
    </Layout>
  );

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
          <div className="d-flex align-items-center gap-3 mt-2 mt-md-0">
            <div className="d-flex align-items-center bg-light rounded-pill px-3 py-2">
              <FaCloud className={`me-2 ${isOnline ? 'text-success' : 'text-warning'}`} />
              <span className={`fw-semibold ${isOnline ? 'text-success' : 'text-warning'}`}>
                {isOnline ? 'Online' : 'Offline'}
              </span>
            </div>
            <div className="vr d-none d-md-block"></div>
            <div className="d-flex align-items-center">
              <div className="bg-primary bg-opacity-10 rounded-circle p-2 me-2">
                <FaCode className="text-primary" />
              </div>
              <span className="text-muted">{submission?.language?.toUpperCase() || 'N/A'}</span>
            </div>
          </div>
        </div>
      </div>

      {submission && (
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="card border-0 shadow-sm h-100">
              <div className="card-header border-bottom-0 bg-transparent pb-0">
                <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center">
                  <div>
                    <h4 className="mb-1">{submission.title}</h4>
                    <div className="d-flex flex-wrap gap-3 text-muted small">
                      <span>
                        <strong>Language:</strong> {submission.language ? submission.language.toUpperCase() : 'N/A'}
                      </span>
                      <span>
                        <strong>Review Type:</strong> {submission.reviewType}
                      </span>
                      <span>
                        <strong>Submitted:</strong> {formatToIST(submission.createdAt)}
                      </span>
                    </div>
                  </div>
                  <div className="mt-2 mt-md-0">
                    <span className={`badge ${review?.scorecard?.code_quality >= 80 ? 'bg-success' : review?.scorecard?.code_quality >= 60 ? 'bg-warning' : 'bg-danger'}`}>
                      {review?.scorecard?.code_quality || 0}/100 Score
                    </span>
                  </div>
                </div>
              </div>
              <div className="card-body p-0" style={{ height: '500px' }}>
                <Editor
                  height="100%"
                  language={submission.language}
                  value={submission.code}
                  theme={document.documentElement.getAttribute('data-theme') === 'light' ? 'vs' : 'vs-dark'}
                  options={{
                    readOnly: true,
                    minimap: { enabled: true },
                    fontSize: 14,
                    wordWrap: 'on',
                    automaticLayout: true,
                    scrollBeyondLastLine: false,
                    smoothScrolling: true,
                    overviewRulerLanes: 0,
                    overviewRulerBorder: false,
                    hideCursorInOverviewRuler: true,
                    scrollbar: {
                      vertical: 'auto',
                      horizontal: 'auto'
                    },
                    lineNumbersMinChars: 3,
                    fontFamily: 'Fira Code, Consolas, monospace',
                    fontLigatures: true
                  }}
                />
              </div>
            </div>
          </div>

          <div className="col-lg-4">
            {/* Scorecard Card */}
            <div className="card border-0 shadow-sm mb-4 h-100">
              <div className="card-header border-bottom-0 bg-transparent pb-0">
                <div className="d-flex align-items-center">
                  <div className="bg-success bg-opacity-10 rounded-circle p-2 me-3">
                    <FaCheck className="text-success" />
                  </div>
                  <h5 className="mb-0">Scorecard</h5>
                </div>
              </div>
              <div className="card-body">
                {review?.scorecard ? (
                  <div className="d-flex flex-column gap-4">
                    {Object.entries(review.scorecard).map(([key, value]) => (
                      <div key={key} className="position-relative">
                        <div className="d-flex justify-content-between mb-2">
                          <span className="text-capitalize fw-semibold">{key.replace('_', ' ')}</span>
                          <span className="fw-bold">{value}/100</span>
                        </div>
                        <div className="progress" style={{ height: '8px' }}>
                          <div
                            className={`progress-bar ${
                              value >= 80 ? 'bg-success' :
                              value >= 60 ? 'bg-warning' : 'bg-danger'
                            }`}
                            role="progressbar"
                            style={{ width: `${value}%` }}
                            aria-valuenow={value}
                            aria-valuemin="0"
                            aria-valuemax="100"
                          ></div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-4">
                    <div className="bg-light rounded-circle d-flex align-items-center justify-content-center mx-auto mb-3" style={{ width: '60px', height: '60px' }}>
                      <FaCheck className="text-muted" size={24} />
                    </div>
                    <p className="text-muted mb-0">No scorecard available</p>
                  </div>
                )}
              </div>
            </div>

            {/* Detailed Explanations Card */}
            {review?.detailed_explanations && (
              <div className="card border-0 shadow-sm h-100">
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
                    {review.detailed_explanations.code_structure && (
                      <div>
                        <h6 className="fw-semibold mb-1">Code Structure</h6>
                        <p className="text-muted small mb-0">{review.detailed_explanations.code_structure.explanation}</p>
                      </div>
                    )}
                    {review.detailed_explanations.security_considerations && (
                      <div>
                        <h6 className="fw-semibold mb-1">Security</h6>
                        <p className="text-muted small mb-0">{review.detailed_explanations.security_considerations.explanation}</p>
                      </div>
                    )}
                    {review.detailed_explanations.performance_notes && (
                      <div>
                        <h6 className="fw-semibold mb-1">Performance</h6>
                        <p className="text-muted small mb-0">{review.detailed_explanations.performance_notes.explanation}</p>
                      </div>
                    )}
                    {review.detailed_explanations.best_practices && (
                      <div>
                        <h6 className="fw-semibold mb-1">Best Practices</h6>
                        <p className="text-muted small mb-0">{review.detailed_explanations.best_practices.explanation}</p>
                      </div>
                    )}
                    {review.detailed_explanations.readability_assessment && (
                      <div>
                        <h6 className="fw-semibold mb-1">Readability</h6>
                        <p className="text-muted small mb-0">{review.detailed_explanations.readability_assessment.explanation}</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {review && (
        <>
          {/* Predictive Analytics Card */}
          {review?.predictiveAnalytics && (
            <div className="row mb-4">
              <div className="col-12">
                <div className="card border-0 shadow-sm">
                  <div className="card-header border-bottom-0 bg-transparent pb-0">
                    <div className="d-flex align-items-center">
                      <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3">
                        <FaLightbulb className="text-info" />
                      </div>
                      <h5 className="mb-0">Predictive Analytics</h5>
                    </div>
                  </div>
                  <div className="card-body">
                    <div className="row g-4">
                      {/* Bug Likelihood */}
                      {review.predictiveAnalytics.bugAnalysis && (
                        <div className="col-md-4">
                          <div className="text-center p-3 bg-light rounded-3 h-100">
                            <div className="mb-3">
                              <div className={`display-5 ${review.predictiveAnalytics.bugAnalysis.riskLevel === 'High' ? 'text-danger' : review.predictiveAnalytics.bugAnalysis.riskLevel === 'Medium' ? 'text-warning' : 'text-success'}`}>
                                {(review.predictiveAnalytics.bugAnalysis.bugLikelihood * 100).toFixed(1)}%
                              </div>
                              <h6 className="mb-0">Bug Likelihood</h6>
                            </div>
                            <div className="progress mb-2" style={{ height: '6px' }}>
                              <div
                                className={`progress-bar ${
                                  review.predictiveAnalytics.bugAnalysis.riskLevel === 'High' ? 'bg-danger' :
                                  review.predictiveAnalytics.bugAnalysis.riskLevel === 'Medium' ? 'bg-warning' : 'bg-success'
                                }`}
                                role="progressbar"
                                style={{ width: `${review.predictiveAnalytics.bugAnalysis.bugLikelihood * 100}%` }}
                              ></div>
                            </div>
                            <span className={`badge ${review.predictiveAnalytics.bugAnalysis.riskLevel === 'High' ? 'bg-danger' : review.predictiveAnalytics.bugAnalysis.riskLevel === 'Medium' ? 'bg-warning' : 'bg-success'}`}>
                              {review.predictiveAnalytics.bugAnalysis.riskLevel}
                            </span>
                          </div>
                        </div>
                      )}

                      {/* Maintainability Score */}
                      {review.predictiveAnalytics.maintainabilityAnalysis && (
                        <div className="col-md-4">
                          <div className="text-center p-3 bg-light rounded-3 h-100">
                            <div className="mb-3">
                              <div className={`display-5 ${review.predictiveAnalytics.maintainabilityAnalysis.grade === 'A' ? 'text-success' : review.predictiveAnalytics.maintainabilityAnalysis.grade === 'B' ? 'text-primary' : review.predictiveAnalytics.maintainabilityAnalysis.grade === 'C' ? 'text-warning' : 'text-danger'}`}>
                                {(review.predictiveAnalytics.maintainabilityAnalysis.maintainabilityScore * 100).toFixed(1)}%
                              </div>
                              <h6 className="mb-0">Maintainability</h6>
                            </div>
                            <div className="progress mb-2" style={{ height: '6px' }}>
                              <div
                                className={`progress-bar ${
                                  review.predictiveAnalytics.maintainabilityAnalysis.grade === 'A' ? 'bg-success' :
                                  review.predictiveAnalytics.maintainabilityAnalysis.grade === 'B' ? 'bg-primary' :
                                  review.predictiveAnalytics.maintainabilityAnalysis.grade === 'C' ? 'bg-warning' : 'bg-danger'
                                }`}
                                role="progressbar"
                                style={{ width: `${review.predictiveAnalytics.maintainabilityAnalysis.maintainabilityScore * 100}%` }}
                              ></div>
                            </div>
                            <span className={`badge ${review.predictiveAnalytics.maintainabilityAnalysis.grade === 'A' ? 'bg-success' : review.predictiveAnalytics.maintainabilityAnalysis.grade === 'B' ? 'bg-primary' : review.predictiveAnalytics.maintainabilityAnalysis.grade === 'C' ? 'bg-warning' : 'bg-danger'}`}>
                              {review.predictiveAnalytics.maintainabilityAnalysis.grade}
                            </span>
                          </div>
                        </div>
                      )}

                      {/* Technical Debt */}
                      {review.predictiveAnalytics.technicalDebtAnalysis && (
                        <div className="col-md-4">
                          <div className="text-center p-3 bg-light rounded-3 h-100">
                            <div className="mb-3">
                              <div className={`display-5 ${review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'Critical' ? 'text-danger' : review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'High' ? 'text-warning' : review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'Medium' ? 'text-info' : 'text-success'}`}>
                                {(review.predictiveAnalytics.technicalDebtAnalysis.technicalDebtRatio * 100).toFixed(1)}%
                              </div>
                              <h6 className="mb-0">Technical Debt</h6>
                            </div>
                            <div className="progress mb-2" style={{ height: '6px' }}>
                              <div
                                className={`progress-bar ${
                                  review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'Critical' ? 'bg-danger' :
                                  review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'High' ? 'bg-warning' :
                                  review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'Medium' ? 'bg-info' : 'bg-success'
                                }`}
                                role="progressbar"
                                style={{ width: `${review.predictiveAnalytics.technicalDebtAnalysis.technicalDebtRatio * 100}%` }}
                              ></div>
                            </div>
                            <span className={`badge ${review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'Critical' ? 'bg-danger' : review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'High' ? 'bg-warning' : review.predictiveAnalytics.technicalDebtAnalysis.debtLevel === 'Medium' ? 'bg-info' : 'bg-success'}`}>
                              {review.predictiveAnalytics.technicalDebtAnalysis.debtLevel}
                            </span>
                          </div>
                        </div>
                      )}
                    </div>

                    {/* Code Metrics */}
                    {review.predictiveAnalytics.codeMetrics && (
                      <div className="row mt-4 pt-4 border-top">
                        <div className="col-12">
                          <h6 className="mb-3">Code Metrics</h6>
                          <div className="row g-3">
                            <div className="col-md-3 col-6">
                              <div className="text-center p-3 bg-light rounded-3">
                                <div className="display-6 text-primary">{review.predictiveAnalytics.codeMetrics.linesOfCode}</div>
                                <small className="text-muted">Lines of Code</small>
                              </div>
                            </div>
                            <div className="col-md-3 col-6">
                              <div className="text-center p-3 bg-light rounded-3">
                                <div className="display-6 text-success">{review.predictiveAnalytics.codeMetrics.numFunctions}</div>
                                <small className="text-muted">Functions</small>
                              </div>
                            </div>
                            <div className="col-md-3 col-6">
                              <div className="text-center p-3 bg-light rounded-3">
                                <div className="display-6 text-warning">{review.predictiveAnalytics.codeMetrics.cyclomaticComplexity}</div>
                                <small className="text-muted">Complexity</small>
                              </div>
                            </div>
                            <div className="col-md-3 col-6">
                              <div className="text-center p-3 bg-light rounded-3">
                                <div className="display-6 text-info">{(review.predictiveAnalytics.codeMetrics.commentRatio * 100).toFixed(1)}%</div>
                                <small className="text-muted">Comment Ratio</small>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* AI Suggestions Card */}
          <div className="row mb-4">
            <div className="col-12">
              <div className="card border-0 shadow-sm">
                <div className="card-header border-bottom-0 bg-transparent pb-0">
                  <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center">
                    <div className="d-flex align-items-center">
                      <div className="bg-warning bg-opacity-10 rounded-circle p-2 me-3">
                        <FaExclamationTriangle className="text-warning" />
                      </div>
                      <h5 className="mb-0">AI Suggestions</h5>
                    </div>
                    <div className="d-flex gap-2 mt-2 mt-md-0">
                      <Form.Select
                        size="sm"
                        value={priorityFilter}
                        onChange={(e) => setPriorityFilter(e.target.value)}
                        className="w-auto"
                      >
                        <option value="all">All Priorities</option>
                        <option value="critical">Critical</option>
                        <option value="high">High</option>
                        <option value="medium">Medium</option>
                        <option value="low">Low</option>
                      </Form.Select>
                      <Form.Select
                        size="sm"
                        value={sortMethod}
                        onChange={(e) => setSortMethod(e.target.value)}
                        className="w-auto"
                      >
                        <option value="severity">Sort by Severity</option>
                        <option value="type">Sort by Type</option>
                        <option value="line">Sort by Line</option>
                      </Form.Select>
                    </div>
                  </div>
                </div>
                <div className="card-body">
                  {!review?.aiSuggestions || review.aiSuggestions.length === 0 ? (
                    <div className="text-center py-5">
                      <div className="bg-success bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center mx-auto mb-4" style={{ width: '80px', height: '80px' }}>
                        <FaCheck className="text-success" size={32} />
                      </div>
                      <h5 className="text-success mb-2">Great Job!</h5>
                      <p className="text-muted mb-0">{!review ? 'Review pending...' : 'No suggestions found. Your code looks great!'}</p>
                    </div>
                  ) : (
                    <div className="row g-3">
                      {(review.aiSuggestions || [])
                        .filter(suggestion => {
                          if (priorityFilter === 'all') return true;
                          return suggestion.severity === priorityFilter;
                        })
                        .sort((a, b) => {
                          if (sortMethod === 'severity') {
                            const severityOrder = { critical: 4, high: 3, medium: 2, low: 1 };
                            return severityOrder[b.severity] - severityOrder[a.severity];
                          } else if (sortMethod === 'type') {
                            return a.type.localeCompare(b.type);
                          } else if (sortMethod === 'line') {
                            return (a.line_number || 0) - (b.line_number || 0);
                          }
                          return 0;
                        })
                        .map((suggestion, index) => (
                          <div key={index} className="col-md-6">
                            <div className={`card border-start border-${getSeverityColor(suggestion.severity)} h-100`}>
                              <div className="card-body">
                                <div className="d-flex justify-content-between align-items-start mb-2">
                                  <span className={`badge bg-${getSeverityColor(suggestion.severity)}-subtle text-${getSeverityColor(suggestion.severity)}`}>
                                    {suggestion.severity ? suggestion.severity.toUpperCase() : 'N/A'}
                                  </span>
                                  {suggestion.line_number && (
                                    <small className="text-muted">Line {suggestion.line_number}</small>
                                  )}
                                </div>
                                <h6 className="card-title mb-2">{suggestion.type}</h6>
                                <p className="card-text text-muted mb-2">{suggestion.description}</p>
                                {suggestion.explanation && (
                                  <p className="card-text text-info small mb-2">
                                    <small><i>Explanation:</i> {suggestion.explanation}</small>
                                  </p>
                                )}
                                {suggestion.suggestedFix && (
                                  <div className="bg-light rounded p-2">
                                    <small className="text-primary">Suggested Fix:</small>
                                    <pre className="mb-0 mt-1 p-2 bg-white rounded small" style={{ overflowX: 'auto' }}>{suggestion.suggestedFix}</pre>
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
            </div>
          </div>

          {/* Detailed Analysis Card */}
          {review?.detailed_explanations && (
            <div className="row mb-4">
              <div className="col-12">
                <div className="card border-0 shadow-sm">
                  <div className="card-header border-bottom-0 bg-transparent pb-0">
                    <div className="d-flex align-items-center">
                      <div className="bg-primary bg-opacity-10 rounded-circle p-2 me-3">
                        <FaExclamationTriangle className="text-primary" />
                      </div>
                      <h5 className="mb-0">Detailed Analysis</h5>
                    </div>
                  </div>
                  <div className="card-body">
                    <div className="row g-4">
                      {/* Security Issues */}
                      {review.detailed_explanations.security_considerations && (
                        <div className="col-md-4">
                          <div className="text-center p-3 bg-light rounded-3 h-100">
                            <div className="mb-3">
                              <div className={`display-5 ${review.detailed_explanations.security_considerations.issues_count > 0 ? 'text-danger' : 'text-success'}`}>
                                {review.detailed_explanations.security_considerations.issues_count}
                              </div>
                              <h6 className="mb-0">Security Issues</h6>
                            </div>
                            <div className="progress mb-2" style={{ height: '6px' }}>
                              <div
                                className={`progress-bar ${review.detailed_explanations.security_considerations.issues_count > 0 ? 'bg-danger' : 'bg-success'}`}
                                role="progressbar"
                                style={{ width: `${Math.min(review.detailed_explanations.security_considerations.issues_count * 10, 100)}%` }}
                              ></div>
                            </div>
                            <span className={`badge ${review.detailed_explanations.security_considerations.issues_count > 0 ? 'bg-danger' : 'bg-success'}`}>
                              {review.detailed_explanations.security_considerations.issues_count > 0 ? 'Needs Attention' : 'Secure'}
                            </span>
                          </div>
                        </div>
                      )}

                      {/* Performance Issues */}
                      {review.detailed_explanations.performance_notes && (
                        <div className="col-md-4">
                          <div className="text-center p-3 bg-light rounded-3 h-100">
                            <div className="mb-3">
                              <div className={`display-5 ${review.detailed_explanations.performance_notes.issues_count > 0 ? 'text-warning' : 'text-success'}`}>
                                {review.detailed_explanations.performance_notes.issues_count}
                              </div>
                              <h6 className="mb-0">Performance Issues</h6>
                            </div>
                            <div className="progress mb-2" style={{ height: '6px' }}>
                              <div
                                className={`progress-bar ${review.detailed_explanations.performance_notes.issues_count > 0 ? 'bg-warning' : 'bg-success'}`}
                                role="progressbar"
                                style={{ width: `${Math.min(review.detailed_explanations.performance_notes.issues_count * 10, 100)}%` }}
                              ></div>
                            </div>
                            <span className={`badge ${review.detailed_explanations.performance_notes.issues_count > 0 ? 'bg-warning' : 'bg-success'}`}>
                              {review.detailed_explanations.performance_notes.issues_count > 0 ? 'Needs Optimization' : 'Good'}
                            </span>
                          </div>
                        </div>
                      )}

                      {/* Readability Issues */}
                      {review.detailed_explanations.readability_assessment && (
                        <div className="col-md-4">
                          <div className="text-center p-3 bg-light rounded-3 h-100">
                            <div className="mb-3">
                              <div className={`display-5 ${review.detailed_explanations.readability_assessment.issues_count > 0 ? 'text-info' : 'text-success'}`}>
                                {review.detailed_explanations.readability_assessment.issues_count}
                              </div>
                              <h6 className="mb-0">Readability Issues</h6>
                            </div>
                            <div className="progress mb-2" style={{ height: '6px' }}>
                              <div
                                className={`progress-bar ${review.detailed_explanations.readability_assessment.issues_count > 0 ? 'bg-info' : 'bg-success'}`}
                                role="progressbar"
                                style={{ width: `${Math.min(review.detailed_explanations.readability_assessment.issues_count * 10, 100)}%` }}
                              ></div>
                            </div>
                            <span className={`badge ${review.detailed_explanations.readability_assessment.issues_count > 0 ? 'bg-info' : 'bg-success'}`}>
                              {review.detailed_explanations.readability_assessment.issues_count > 0 ? 'Needs Improvement' : 'Good'}
                            </span>
                          </div>
                        </div>
                      )}
                    </div>

                    {/* Detailed Issues List */}
                    <div className="row mt-4 pt-4 border-top">
                      <div className="col-12">
                        <h6 className="mb-3">Detailed Issues Found</h6>
                        <div className="row g-3">
                          {review.detailed_explanations.security_considerations?.issues?.length > 0 && (
                            <div className="col-md-4">
                              <h6 className="text-danger mb-2">Security Issues</h6>
                              <ul className="list-group list-group-flush">
                                {review.detailed_explanations.security_considerations.issues.map((issue, idx) => (
                                  <li key={idx} className="list-group-item py-2">
                                    <small>{issue}</small>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                          {review.detailed_explanations.performance_notes?.issues?.length > 0 && (
                            <div className="col-md-4">
                              <h6 className="text-warning mb-2">Performance Issues</h6>
                              <ul className="list-group list-group-flush">
                                {review.detailed_explanations.performance_notes.issues.map((issue, idx) => (
                                  <li key={idx} className="list-group-item py-2">
                                    <small>{issue}</small>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                          {review.detailed_explanations.readability_assessment?.issues?.length > 0 && (
                            <div className="col-md-4">
                              <h6 className="text-info mb-2">Readability Issues</h6>
                              <ul className="list-group list-group-flush">
                                {review.detailed_explanations.readability_assessment.issues.map((issue, idx) => (
                                  <li key={idx} className="list-group-item py-2">
                                    <small>{issue}</small>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Improved Code Card */}
          {review?.improvedCode && (
            <div className="row mb-4">
              <div className="col-12">
                <div className="card border-0 shadow-sm">
                  <div className="card-header border-bottom-0 bg-transparent pb-0">
                    <div className="d-flex justify-content-between align-items-center">
                      <div className="d-flex align-items-center">
                        <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3">
                          <FaLightbulb className="text-info" />
                        </div>
                        <h5 className="mb-0">Improved Code</h5>
                      </div>
                      <Button
                        variant="outline-primary"
                        size="sm"
                        onClick={() => setShowDiff(!showDiff)}
                      >
                        {showDiff ? 'Hide Comparison' : 'Show Comparison'}
                      </Button>
                    </div>
                  </div>
                  <div className="card-body p-0">
                    {showDiff ? (
                      <div style={{ height: '400px' }}>
                        <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                          <div style={{ flex: 1, display: 'flex' }}>
                            <div style={{ flex: 1, borderRight: '1px solid var(--border)' }}>
                              <div className="p-2 small border-bottom" style={{ backgroundColor: 'var(--surface-light)' }}>Original Code</div>
                              <div style={{ height: 'calc(100% - 30px)' }}>
                                <Editor
                                  height="100%"
                                  language={submission.language}
                                  value={submission.code}
                                  theme={document.documentElement.getAttribute('data-theme') === 'light' ? 'vs' : 'vs-dark'}
                                  options={{
                                    readOnly: true,
                                    minimap: { enabled: false },
                                    fontSize: 12,
                                    wordWrap: 'on',
                                    automaticLayout: true,
                                    lineNumbers: 'on',
                                    scrollBeyondLastLine: false,
                                    smoothScrolling: true,
                                    overviewRulerLanes: 0,
                                    overviewRulerBorder: false,
                                    scrollbar: {
                                      vertical: 'auto',
                                      horizontal: 'auto'
                                    }
                                  }}
                                />
                              </div>
                            </div>
                            <div style={{ flex: 1 }}>
                              <div className="p-2 small border-bottom" style={{ backgroundColor: 'var(--surface-light)' }}>Improved Code</div>
                              <div style={{ height: 'calc(100% - 30px)' }}>
                                <Editor
                                  height="100%"
                                  language={submission.language}
                                  value={review.improvedCode}
                                  theme={document.documentElement.getAttribute('data-theme') === 'light' ? 'vs' : 'vs-dark'}
                                  options={{
                                    readOnly: true,
                                    minimap: { enabled: false },
                                    fontSize: 12,
                                    wordWrap: 'on',
                                    automaticLayout: true,
                                    lineNumbers: 'on',
                                    scrollBeyondLastLine: false,
                                    smoothScrolling: true,
                                    overviewRulerLanes: 0,
                                    overviewRulerBorder: false,
                                    scrollbar: {
                                      vertical: 'auto',
                                      horizontal: 'auto'
                                    }
                                  }}
                                />
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div style={{ height: '400px' }}>
                        <Editor
                          height="100%"
                          language={submission.language}
                          value={review.improvedCode}
                          theme={document.documentElement.getAttribute('data-theme') === 'light' ? 'vs' : 'vs-dark'}
                          options={{
                            readOnly: true,
                            minimap: { enabled: false },
                            fontSize: 12,
                            wordWrap: 'on',
                            automaticLayout: true,
                            lineNumbers: 'on',
                            scrollBeyondLastLine: false,
                            smoothScrolling: true,
                            overviewRulerLanes: 0,
                            overviewRulerBorder: false,
                            scrollbar: {
                              vertical: 'auto',
                              horizontal: 'auto'
                            }
                          }}
                        />
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Action Buttons */}
          <div className="row mb-4">
            <div className="col-12">
              <div className="d-flex flex-wrap gap-3">
                <Button
                  variant="primary"
                  size="lg"
                  className="rounded-pill px-5 py-3"
                  onClick={downloadReport}
                >
                  <FaFileDownload className="me-2" />
                  Download PDF Report
                </Button>
                <Button
                  variant="outline-secondary"
                  size="lg"
                  className="rounded-pill px-5 py-3"
                  onClick={() => navigate('/editor')}
                >
                  <FaCode className="me-2" />
                  Submit Another Code
                </Button>
              </div>
            </div>
          </div>
        </>
      )}
    </Layout>
  );
};

export default ReviewResults;
