import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Row, Col, Card, Button, Badge, Alert, ListGroup, ProgressBar, Form } from 'react-bootstrap';
import Editor from '@monaco-editor/react';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { useOffline } from '../hooks/useOffline';
import { FaFileDownload, FaCode, FaLightbulb, FaCheck, FaExclamationTriangle, FaCloud } from 'react-icons/fa';

const ReviewResults = () => {
  const { id } = useParams();
  const [submission, setSubmission] = useState(null);
  const [review, setReview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showDiff, setShowDiff] = useState(false);
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [sortMethod, setSortMethod] = useState('severity');
  const { user } = useAuth(); // Removed unused user
  const navigate = useNavigate();
  const { addNotification } = useNotifications();
  const { isOnline, getReviewResult, getOfflineSubmissions } = useOffline();

  const fetchReview = async () => {
    if (isOnline) {
      // Online mode - fetch from server
      try {
        const res = await axios.get(`/api/reviews/submission/${id}`);
        setSubmission(res.data.submission);
        setReview(res.data.review);
      } catch (error) {
        setError('Failed to load review');
        addNotification('Failed to load review', 'danger');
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
  };

  useEffect(() => {
    fetchReview();
  }, [id, fetchReview]); // Added fetchReview as a dependency

  const downloadReport = () => {
    try {
      window.open(`/api/reviews/report/${id}`, '_blank');
      addNotification('Report download started', 'success');
    } catch (error) {
      addNotification('Failed to download report', 'danger');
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
      <div className="mb-4 d-flex justify-content-between align-items-center">
        <div>
          <h2><FaLightbulb className="me-2" />Review Results</h2>
          <p className="text-muted">AI-powered analysis of your code submission</p>
        </div>
        <div>
          <Badge bg={isOnline ? "success" : "warning"}>
            <FaCloud className={`me-1 ${!isOnline ? 'opacity-50' : ''}`} />
            {isOnline ? 'Online' : 'Offline'}
          </Badge>
        </div>
      </div>

      {submission && (
        <Row className="mb-4">
          <Col lg={8}>
            <Card>
              <Card.Header className="d-flex justify-content-between align-items-center">
                <div>
                  <h5>{submission.title}</h5>
                  <div className="text-muted">
                    <small>
                      Language: {submission.language.toUpperCase()} •
                      Review Type: {submission.reviewType} •
                      Submitted: {new Date(submission.createdAt).toLocaleString()}
                    </small>
                  </div>
                </div>
              </Card.Header>
              <Card.Body className="p-0 editor-container">
                <Editor
                  height="400px"
                  language={submission.language}
                  value={submission.code}
                  theme="vs-dark"
                  options={{
                    readOnly: true,
                    minimap: { enabled: true },
                    fontSize: 12,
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
                    lineNumbersMinChars: 3
                  }}
                />
              </Card.Body>
            </Card>
          </Col>

          <Col lg={4}>
            <Card className="mb-4">
              <Card.Header>
                <h5><FaCheck className="me-2" />Scorecard</h5>
              </Card.Header>
              <Card.Body>
                {review?.scorecard ? (
                  Object.entries(review.scorecard).map(([key, value]) => (
                    <div key={key} className="mb-3">
                      <div className="d-flex justify-content-between mb-1">
                        <span className="text-capitalize">{key.replace('_', ' ')}</span>
                        <span className="fw-bold">{value}/100</span>
                      </div>
                      <ProgressBar
                        now={value}
                        variant={value >= 80 ? 'success' : value >= 60 ? 'warning' : 'danger'}
                        style={{ height: '8px' }}
                      />
                    </div>
                  ))
                ) : (
                  <p className="text-muted">No scorecard available</p>
                )}
              </Card.Body>
            </Card>

            <Card>
              <Card.Header>
                <h5>Actions</h5>
              </Card.Header>
              <Card.Body>
                <Button
                  variant="primary"
                  className="w-100 mb-2"
                  onClick={downloadReport}
                >
                  <FaFileDownload className="me-2" />
                  Download PDF Report
                </Button>
                <Button
                  variant="outline-secondary"
                  className="w-100"
                  onClick={() => navigate('/editor')}
                >
                  <FaCode className="me-2" />
                  Submit Another Code
                </Button>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}

      {review && (
        <>
          <Row className="mb-4">
            <Col>
              <Card>
                <Card.Header className="d-flex justify-content-between align-items-center">
                  <h5><FaExclamationTriangle className="me-2" />AI Suggestions</h5>
                  <div className="d-flex gap-2">
                    <Form.Select
                      size="sm"
                      value={priorityFilter}
                      onChange={(e) => setPriorityFilter(e.target.value)}
                      style={{ width: 'auto' }}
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
                      style={{ width: 'auto' }}
                    >
                      <option value="severity">Sort by Severity</option>
                      <option value="type">Sort by Type</option>
                      <option value="line">Sort by Line</option>
                    </Form.Select>
                  </div>
                </Card.Header>
                <Card.Body>
                  {review.aiSuggestions.length === 0 ? (
                    <div className="text-center py-4">
                      <FaCheck className="text-success fs-1 mb-3" />
                      <p className="text-muted">No suggestions found. Great job!</p>
                    </div>
                  ) : (
                    <ListGroup variant="flush">
                      {review.aiSuggestions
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
                            return (a.lineNumber || 0) - (b.lineNumber || 0);
                          }
                          return 0;
                        })
                        .map((suggestion, index) => (
                          <ListGroup.Item key={index} className="py-3">
                            <div className="d-flex">
                              <div className="flex-shrink-0 me-3">
                                <Badge
                                  bg={getSeverityColor(suggestion.severity)}
                                  className={`d-block ${suggestion.severity === 'critical' ? 'position-relative' : ''}`}
                                >
                                  {suggestion.severity.toUpperCase()}
                                  {suggestion.severity === 'critical' && (
                                    <span className="position-absolute top-0 start-100 translate-middle p-1 bg-danger border border-light rounded-circle">
                                      <span className="visually-hidden">Critical</span>
                                    </span>
                                  )}
                                </Badge>
                              </div>
                              <div className="flex-grow-1">
                                <div className="d-flex justify-content-between">
                                  <div>
                                    <h6 className="mb-1">
                                      <Badge bg="secondary" className="me-2">{suggestion.type}</Badge>
                                      {suggestion.description}
                                    </h6>
                                    {suggestion.lineNumber && (
                                      <small className="text-muted">Line {suggestion.lineNumber}</small>
                                    )}
                                  </div>
                                </div>
                                {suggestion.suggestedFix && (
                                  <div className="mt-2">
                                    <h6 className="mb-1 text-primary">Suggested Fix:</h6>
                                    <pre className="bg-light p-2 rounded mb-0" style={{ fontSize: '0.9em' }}>{suggestion.suggestedFix}</pre>
                                  </div>
                                )}
                              </div>
                            </div>
                          </ListGroup.Item>
                        ))}
                    </ListGroup>
                  )}
                </Card.Body>
              </Card>
            </Col>
          </Row>

          {review.improvedCode && (
            <Row className="mb-4">
              <Col>
                <Card>
                  <Card.Header className="d-flex justify-content-between align-items-center">
                    <h5><FaLightbulb className="me-2" />Improved Code</h5>
                    <Button
                      variant="outline-secondary"
                      size="sm"
                      onClick={() => setShowDiff(!showDiff)}
                    >
                      {showDiff ? 'Hide Diff' : 'Show Code Comparison'}
                    </Button>
                  </Card.Header>
                  <Card.Body className="p-0 editor-container">
                    {showDiff ? (
                      <div style={{ height: '400px' }}>
                        <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                          <div style={{ flex: 1, display: 'flex' }}>
                            <div style={{ flex: 1, borderRight: '1px solid #dee2e6' }}>
                              <div className="bg-light p-2 small border-bottom">Original Code</div>
                              <div style={{ height: 'calc(100% - 30px)' }}>
                                <Editor
                                  height="100%"
                                  language={submission.language}
                                  value={submission.code}
                                  theme="vs-light"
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
                              <div className="bg-light p-2 small border-bottom">Improved Code</div>
                              <div style={{ height: 'calc(100% - 30px)' }}>
                                <Editor
                                  height="100%"
                                  language={submission.language}
                                  value={review.improvedCode}
                                  theme="vs-light"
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
                      <Editor
                        height="400px"
                        language={submission.language}
                        value={review.improvedCode}
                        theme="vs-dark"
                        options={{
                          readOnly: true,
                          minimap: { enabled: false },
                          fontSize: 14,
                          wordWrap: 'on',
                          automaticLayout: true,
                        }}
                      />
                    )}
                  </Card.Body>
                </Card>
              </Col>
            </Row>
          )}

          {review.testCases && review.testCases.length > 0 && (
            <Row>
              <Col>
                <Card>
                  <Card.Header>
                    <h5>Test Cases</h5>
                  </Card.Header>
                  <Card.Body>
                    <Row>
                      {review.testCases.map((testCase, index) => (
                        <Col md={6} key={index} className="mb-4">
                          <Card>
                            <Card.Header>
                              <Badge bg="info" className="me-2">{testCase.type}</Badge>
                              {testCase.description}
                            </Card.Header>
                            <Card.Body>
                              {testCase.input && (
                                <div className="mb-3">
                                  <strong>Input:</strong>
                                  <pre className="bg-light p-2 rounded mt-1 mb-0">{testCase.input}</pre>
                                </div>
                              )}
                              {testCase.expectedOutput && (
                                <div className="mb-3">
                                  <strong>Expected Output:</strong>
                                  <pre className="bg-light p-2 rounded mt-1 mb-0">{testCase.expectedOutput}</pre>
                                </div>
                              )}
                              {testCase.code && (
                                <div>
                                  <strong>Test Code:</strong>
                                  <pre className="bg-light p-2 rounded mt-1 mb-0">{testCase.code}</pre>
                                </div>
                              )}
                            </Card.Body>
                          </Card>
                        </Col>
                      ))}
                    </Row>
                  </Card.Body>
                </Card>
              </Col>
            </Row>
          )}
        </>
      )}
    </Layout>
  );
};

export default ReviewResults;