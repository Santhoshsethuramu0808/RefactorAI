import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { reviewAPI } from '../services/api';
import { Row, Col, Card, Button, ListGroup, Badge, ProgressBar } from 'react-bootstrap';
import { FaCode, FaChartBar, FaClock, FaLightbulb, FaStar } from 'react-icons/fa';
import { formatDateOnlyToIST } from '../utils/dateUtils';

const Dashboard = () => {
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchSubmissions = React.useCallback(async () => {
    setLoading(true);
    try {
      const res = await reviewAPI.getSubmissions();
      setSubmissions(res.data.submissions);
    } catch (error) {
      console.error('Error fetching submissions:', error);
      addNotification('Failed to load submissions', 'danger');
    }
    setLoading(false);
  }, [addNotification]);

  useEffect(() => {
    fetchSubmissions();
  }, [fetchSubmissions]); // Include fetchSubmissions to ensure proper reinitialization if it changes

  const getLanguageColor = (lang) => {
    const colors = {
      python: 'primary',
      java: 'danger',
      cpp: 'warning',
      javascript: 'success',
      php: 'info',
      html: 'secondary',
      css: 'secondary',
      sql: 'dark'
    };
    return colors[lang] || 'secondary';
  };

  // Calculate statistics
  const totalReviews = user?.usageStats?.totalReviews || 0;
  const languagesUsed = user?.usageStats?.languagesUsed?.length || 0;
  const avgScore = user?.usageStats?.avgScore || 0;
  const recentSubmissions = submissions.slice(0, 5);


  return (
    <Layout>
      <div className="mb-4">
        <h2 className="fw-bold mb-1">Welcome back, {user?.firstName || user?.first_name || user?.name || user?.email.split('@')[0]}</h2>
        <p className="text-secondary mb-0">Manage your code reviews and submissions</p>
      </div>

      {/* Stats Cards */}
      <Row className="mb-4 g-3">
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="d-flex align-items-center">
              <div className="bg-primary bg-opacity-10 rounded-circle p-3 me-3">
                <FaCode className="text-primary" />
              </div>
              <div>
                <h4 className="mb-0">{totalReviews}</h4>
                <small className="text-secondary">Total Reviews</small>
              </div>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="d-flex align-items-center">
              <div className="bg-info bg-opacity-10 rounded-circle p-3 me-3">
                <FaChartBar className="text-info" />
              </div>
              <div>
                <h4 className="mb-0">{languagesUsed}</h4>
                <small className="text-secondary">Languages Used</small>
              </div>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="d-flex align-items-center">
              <div className="bg-warning bg-opacity-10 rounded-circle p-3 me-3">
                <FaStar className="text-warning" />
              </div>
              <div>
                <h4 className="mb-0">{avgScore}</h4>
                <small className="text-secondary">Avg. Score</small>
              </div>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="d-flex align-items-center">
              <div className="bg-success bg-opacity-10 rounded-circle p-3 me-3">
                <FaClock className="text-success" />
              </div>
              <div>
                <h4 className="mb-0">{submissions.length}</h4>
                <small className="text-secondary">Submissions</small>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row className="g-4">
        {/* Quick Actions */}
        <Col lg={4}>
          <Card className="mb-4">
            <Card.Header>
              <h5 className="mb-0 d-flex align-items-center">
                <FaLightbulb className="me-2 text-primary" />
                Quick Actions
              </h5>
            </Card.Header>
            <Card.Body>
              <div className="d-grid gap-2">
                <Button
                  variant="primary"
                  onClick={() => navigate('/editor')}
                >
                  <FaCode className="me-2" />
                  Submit Code for Review
                </Button>
                <Button
                  variant="outline-primary"
                  onClick={() => navigate('/chat')}
                >
                  AI Chat Assistant
                </Button>
                <Button
                  variant="outline-secondary"
                  onClick={fetchSubmissions}
                >
                  Refresh Submissions
                </Button>
              </div>
            </Card.Body>
          </Card>

          {/* Recent Activity */}
          <Card>
            <Card.Header>
              <h5 className="mb-0 d-flex align-items-center">
                <FaClock className="me-2 text-primary" />
                Recent Activity
              </h5>
            </Card.Header>
            <Card.Body>
              {loading ? (
                <p className="text-secondary mb-0">Loading recent activity...</p>
              ) : recentSubmissions.length === 0 ? (
                <p className="text-secondary mb-0">No recent activity</p>
              ) : (
                <div className="list-group list-group-flush">
                  {recentSubmissions.map((submission, index) => (
                    <div
                      key={submission.id}
                      className="list-group-item border-0 px-0 py-2"
                    >
                      <div className="d-flex justify-content-between align-items-center">
                        <div>
                          <div className="fw-bold">{submission.title}</div>
                          <small className="text-muted">
                            {formatDateOnlyToIST(submission.createdAt)}
                          </small>
                        </div>
                        <Badge bg="success" className="text-uppercase">
                          {submission.language ? submission.language.toUpperCase() : 'N/A'}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>

        {/* Submissions List */}
        <Col lg={8}>
          <Card>
            <Card.Header>
              <h5 className="mb-0">Your Submissions</h5>
            </Card.Header>
            <Card.Body>
              {loading ? (
                <p>Loading submissions...</p>
              ) : submissions.length === 0 ? (
                <div className="text-center py-4">
                  <FaCode className="text-muted fs-1 mb-3" />
                  <p className="text-muted">No submissions yet</p>
                  <Button variant="primary" onClick={() => navigate('/editor')}>
                    Create your first submission
                  </Button>
                </div>
              ) : (
                <ListGroup variant="flush">
                  {submissions.map((submission) => (
                    <ListGroup.Item
                      key={submission.id}
                      className="d-flex justify-content-between align-items-center"
                    >
                      <div>
                        <div className="fw-bold">{submission.title}</div>
                        <small className="text-muted d-block">
                          {formatDateOnlyToIST(submission.createdAt)} •
                          <Badge bg={getLanguageColor(submission.language)} className="ms-2">
                            {submission.language ? submission.language.toUpperCase() : 'N/A'}
                          </Badge>
                        </small>
                        {submission.scorecard && (
                          <div className="mt-2">
                            <small className="text-muted">Code Quality: </small>
                            <ProgressBar
                              now={submission.scorecard.code_quality || 0}
                              label={`${submission.scorecard.code_quality || 0}%`}
                              variant={submission.scorecard.code_quality >= 80 ? 'success' : submission.scorecard.code_quality >= 60 ? 'warning' : 'danger'}
                              style={{ height: '10px' }}
                            />
                          </div>
                        )}
                      </div>
                      <div>
                        <Button
                          variant="outline-primary"
                          size="sm"
                          className="me-2"
                          onClick={() => navigate(`/review/${submission.id}`)}
                        >
                          View Review
                        </Button>
                        {submission.isDraft && <Badge bg="warning">Draft</Badge>}
                      </div>
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default Dashboard;