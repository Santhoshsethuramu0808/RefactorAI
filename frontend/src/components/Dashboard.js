import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import axios from 'axios';
import { Row, Col, Card, Button, ListGroup, Badge, ProgressBar } from 'react-bootstrap';
import { FaCode, FaChartBar, FaClock, FaLightbulb, FaStar } from 'react-icons/fa';

const Dashboard = () => {
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchSubmissions = async () => {
    try {
      const res = await axios.get('/api/reviews/submissions');
      setSubmissions(res.data.submissions);
    } catch (error) {
      console.error('Error fetching submissions:', error);
      addNotification('Failed to load submissions', 'danger');
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchSubmissions();
  }, []);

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
        <h2>Welcome back, {user?.firstName || user?.email}!</h2>
        <p className="text-muted">Manage your code reviews and submissions</p>
      </div>

      {/* Stats Cards */}
      <Row className="mb-4">
        <Col md={3} sm={6}>
          <Card className="text-center h-100">
            <Card.Body>
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-primary bg-opacity-10 p-3 rounded-circle">
                  <FaCode className="text-primary fs-3" />
                </div>
              </div>
              <Card.Title>{totalReviews}</Card.Title>
              <Card.Text className="text-muted">Total Reviews</Card.Text>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="text-center h-100">
            <Card.Body>
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-success bg-opacity-10 p-3 rounded-circle">
                  <FaChartBar className="text-success fs-3" />
                </div>
              </div>
              <Card.Title>{languagesUsed}</Card.Title>
              <Card.Text className="text-muted">Languages Used</Card.Text>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="text-center h-100">
            <Card.Body>
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-warning bg-opacity-10 p-3 rounded-circle">
                  <FaStar className="text-warning fs-3" />
                </div>
              </div>
              <Card.Title>{avgScore}</Card.Title>
              <Card.Text className="text-muted">Avg. Score</Card.Text>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="text-center h-100">
            <Card.Body>
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-info bg-opacity-10 p-3 rounded-circle">
                  <FaClock className="text-info fs-3" />
                </div>
              </div>
              <Card.Title>{submissions.length}</Card.Title>
              <Card.Text className="text-muted">Submissions</Card.Text>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row>
        {/* Quick Actions */}
        <Col lg={4}>
          <Card className="mb-4">
            <Card.Header>
              <h5><FaLightbulb className="me-2" />Quick Actions</h5>
            </Card.Header>
            <Card.Body>
              <Button
                variant="primary"
                className="w-100 mb-2"
                onClick={() => navigate('/editor')}
              >
                Submit Code for Review
              </Button>
              <Button
                variant="outline-primary"
                className="w-100 mb-2"
                onClick={() => navigate('/chat')}
              >
                AI Chat Assistant
              </Button>
              <Button
                variant="outline-secondary"
                className="w-100"
                onClick={fetchSubmissions}
              >
                Refresh Submissions
              </Button>
            </Card.Body>
          </Card>

          {/* Recent Activity */}
          <Card>
            <Card.Header>
              <h5><FaClock className="me-2" />Recent Activity</h5>
            </Card.Header>
            <Card.Body>
              {loading ? (
                <p>Loading recent activity...</p>
              ) : recentSubmissions.length === 0 ? (
                <p>No recent activity</p>
              ) : (
                <ListGroup variant="flush">
                  {recentSubmissions.map((submission) => (
                    <ListGroup.Item key={submission._id} className="py-2">
                      <div className="d-flex justify-content-between">
                        <div>
                          <div className="fw-bold">{submission.title}</div>
                          <small className="text-muted">
                            {new Date(submission.createdAt).toLocaleDateString()}
                          </small>
                        </div>
                        <Badge bg={getLanguageColor(submission.language)}>
                          {submission.language.toUpperCase()}
                        </Badge>
                      </div>
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              )}
            </Card.Body>
          </Card>
        </Col>

        {/* Submissions List */}
        <Col lg={8}>
          <Card>
            <Card.Header>
              <h5>Your Submissions</h5>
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
                      key={submission._id}
                      className="d-flex justify-content-between align-items-center"
                    >
                      <div>
                        <div className="fw-bold">{submission.title}</div>
                        <small className="text-muted d-block">
                          {new Date(submission.createdAt).toLocaleDateString()} •
                          <Badge bg={getLanguageColor(submission.language)} className="ms-2">
                            {submission.language.toUpperCase()}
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
                          onClick={() => navigate(`/review/${submission._id}`)}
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