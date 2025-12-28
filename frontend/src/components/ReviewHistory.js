import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Row, Col, Card, Button, Badge, ProgressBar, Table } from 'react-bootstrap';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import { FaHistory, FaEye, FaFileCode, FaStar, FaArrowUp, FaArrowDown } from 'react-icons/fa';
import { reviewAPI } from '../services/api';
import { formatDateOnlyToIST } from '../utils/dateUtils';

const ReviewHistory = () => {
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [sortField, setSortField] = useState('createdAt');
  const [sortDirection, setSortDirection] = useState('desc');
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchSubmissions = React.useCallback(async () => {
    try {
      const res = await reviewAPI.getSubmissions();
      // Map the backend response to match component expectations
      const mappedSubmissions = res.data.submissions.map(sub => ({
        id: sub.id,
        title: sub.filename, // Map filename to title
        language: sub.language,
        reviewType: sub.review_type, // Map review_type to reviewType
        status: sub.status,
        createdAt: sub.created_at, // Map created_at to createdAt
        completedAt: sub.completed_at,
        version: 1 // Default version since backend doesn't provide this
      }));
      setSubmissions(mappedSubmissions);
    } catch (error) {
      console.error('Error fetching submissions:', error);
      addNotification('Failed to load submissions', 'danger');
    }
    setLoading(false);
  }, [addNotification]);

  useEffect(() => {
    fetchSubmissions();
  }, [fetchSubmissions]);

  const filteredSubmissions = submissions.filter(submission => {
    if (filter === 'all') return true;
    if (filter === 'reviewed') return submission.reviews && submission.reviews.length > 0;
    if (filter === 'unreviewed') return !(submission.reviews && submission.reviews.length > 0);
    return true;
  });

  const sortedSubmissions = [...filteredSubmissions].sort((a, b) => {
    let valueA = a[sortField];
    let valueB = b[sortField];

    // Handle date comparison
    if (sortField === 'createdAt' || sortField === 'updatedAt') {
      valueA = new Date(valueA);
      valueB = new Date(valueB);
    }

    if (valueA < valueB) {
      return sortDirection === 'asc' ? -1 : 1;
    }
    if (valueA > valueB) {
      return sortDirection === 'asc' ? 1 : -1;
    }
    return 0;
  });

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

  const getReviewTypeColor = (type) => {
    const colors = {
      quick: 'info',
      deep: 'primary',
      security: 'danger',
      performance: 'warning',
      bugfix: 'success'
    };
    return colors[type] || 'secondary';
  };


  const toggleSort = (field) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  const renderSortIcon = (field) => {
    if (sortField !== field) return null;
    return sortDirection === 'asc' ? <FaArrowUp className="ms-1" /> : <FaArrowDown className="ms-1" />;
  };

  if (loading) {
    return (
      <Layout>
        <div className="text-center mt-5">
          <div className="spinner-border" role="status">
            <span className="visually-hidden">Loading...</span>
          </div>
          <p className="mt-2">Loading review history...</p>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="mb-4">
        <h2><FaHistory className="me-2" />Review History</h2>
        <p className="text-muted">Track your code review history and improvements over time</p>
      </div>

      <Card className="mb-4">
        <Card.Body>
          <Row>
            <Col md={6} className="mb-3 mb-md-0">
              <h5>Filter Reviews</h5>
              <div className="d-flex gap-2 flex-wrap">
                <Button
                  variant={filter === 'all' ? 'primary' : 'outline-primary'}
                  size="sm"
                  onClick={() => setFilter('all')}
                >
                  All ({submissions.length})
                </Button>
                <Button
                  variant={filter === 'reviewed' ? 'primary' : 'outline-primary'}
                  size="sm"
                  onClick={() => setFilter('reviewed')}
                >
                  Reviewed ({submissions.filter(s => s.reviews && s.reviews.length > 0).length})
                </Button>
                <Button
                  variant={filter === 'unreviewed' ? 'primary' : 'outline-primary'}
                  size="sm"
                  onClick={() => setFilter('unreviewed')}
                >
                  Unreviewed ({submissions.filter(s => !(s.reviews && s.reviews.length > 0)).length})
                </Button>
              </div>
            </Col>
            <Col md={6}>
              <h5>Sort By</h5>
              <div className="d-flex gap-2">
                <Button
                  variant={sortField === 'createdAt' ? 'primary' : 'outline-secondary'}
                  size="sm"
                  onClick={() => toggleSort('createdAt')}
                >
                  Date {renderSortIcon('createdAt')}
                </Button>
                <Button
                  variant={sortField === 'title' ? 'primary' : 'outline-secondary'}
                  size="sm"
                  onClick={() => toggleSort('title')}
                >
                  Title {renderSortIcon('title')}
                </Button>
                <Button
                  variant={sortField === 'language' ? 'primary' : 'outline-secondary'}
                  size="sm"
                  onClick={() => toggleSort('language')}
                >
                  Language {renderSortIcon('language')}
                </Button>
              </div>
            </Col>
          </Row>
        </Card.Body>
      </Card>

      {sortedSubmissions.length === 0 ? (
        <Card>
          <Card.Body className="text-center py-5">
            <FaFileCode className="text-muted fs-1 mb-3" />
            <h5>No submissions found</h5>
            <p className="text-muted">You haven't submitted any code for review yet.</p>
            <Button
              variant="primary"
              onClick={() => navigate('/editor')}
            >
              Submit Code for Review
            </Button>
          </Card.Body>
        </Card>
      ) : (
        <Card>
          <Card.Header>
            <h5>Submission History ({sortedSubmissions.length})</h5>
          </Card.Header>
          <Table hover responsive className="mb-0">
            <thead>
              <tr>
                <th>Title</th>
                <th>Language</th>
                <th>Review Type</th>
                <th>Status</th>
                <th>Score</th>
                <th>Date</th>
                <th>Version</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {sortedSubmissions.map((submission) => {
                // Calculate average score from review if available
                let avgScore = null;
                if (submission.reviews && submission.reviews.length > 0) {
                  const latestReview = submission.reviews[0]; // Assuming reviews are sorted by date
                  const scorecard = latestReview.scorecard || {};
                  const scores = Object.values(scorecard);
                  if (scores.length > 0) {
                    avgScore = Math.round(scores.reduce((sum, score) => sum + score, 0) / scores.length);
                  }
                }

                return (
                  <tr key={submission.id}>
                    <td>
                      <div className="fw-bold">{submission.title}</div>
                      <small className="text-muted">ID: {submission.id}</small>
                    </td>
                    <td>
                      <Badge bg={getLanguageColor(submission.language)}>
                        {submission.language ? submission.language.toUpperCase() : 'N/A'}
                      </Badge>
                    </td>
                    <td>
                      <Badge bg={getReviewTypeColor(submission.reviewType)}>
                        {submission.reviewType}
                      </Badge>
                    </td>
                    <td>
                      {submission.reviews && submission.reviews.length > 0 ? (
                        <Badge bg="success">Reviewed</Badge>
                      ) : (
                        <Badge bg="warning">Pending</Badge>
                      )}
                    </td>
                    <td>
                      {avgScore !== null ? (
                        <div>
                          <div className="d-flex align-items-center">
                            <span className="me-2">{avgScore}%</span>
                            <FaStar className={avgScore >= 80 ? 'text-warning' : avgScore >= 60 ? 'text-info' : 'text-secondary'} />
                          </div>
                          <ProgressBar
                            now={avgScore}
                            variant={avgScore >= 80 ? 'success' : avgScore >= 60 ? 'warning' : 'danger'}
                            style={{ height: '4px' }}
                            className="mt-1"
                          />
                        </div>
                      ) : (
                        <span className="text-muted">-</span>
                      )}
                    </td>
                    <td>
                      <small>{formatDateOnlyToIST(submission.createdAt)}</small>
                    </td>
                    <td>
                      <Badge bg="info">v{submission.version || 1}</Badge>
                    </td>
                    <td>
                      <div className="d-flex gap-2">
                        <Button
                          variant="outline-primary"
                          size="sm"
                          onClick={() => navigate(`/review/${submission.id}`)}
                        >
                          <FaEye className="me-1" /> View
                        </Button>
                        <Button
                          variant="outline-secondary"
                          size="sm"
                          onClick={() => navigate(`/editor?submissionId=${submission.id}`)}
                        >
                          <FaFileCode className="me-1" /> Re-submit
                        </Button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
        </Card>
      )}

      {sortedSubmissions.length > 0 && (
        <Card className="mt-4">
          <Card.Header>
            <h5>Trending Insights</h5>
          </Card.Header>
          <Card.Body>
            <Row>
              <Col md={4}>
                <div className="text-center p-3 bg-light rounded">
                  <h3 className="text-primary">{submissions.length}</h3>
                  <p className="text-muted mb-0">Total Submissions</p>
                </div>
              </Col>
              <Col md={4}>
                <div className="text-center p-3 bg-light rounded">
                  <h3 className="text-success">
                    {submissions.filter(s => s.reviews && s.reviews.length > 0).length}
                  </h3>
                  <p className="text-muted mb-0">Reviewed</p>
                </div>
              </Col>
              <Col md={4}>
                <div className="text-center p-3 bg-light rounded">
                  <h3 className="text-info">
                    {submissions.reduce((sum, sub) => {
                      if (sub.reviews && sub.reviews.length > 0) {
                        const latestReview = sub.reviews[0];
                        const scorecard = latestReview.scorecard || {};
                        const scores = Object.values(scorecard);
                        if (scores.length > 0) {
                          return sum + (scores.reduce((s, sc) => s + sc, 0) / scores.length);
                        }
                      }
                      return sum;
                    }, 0) / Math.max(1, submissions.filter(s => s.reviews && s.reviews.length > 0).length)}
                  </h3>
                  <p className="text-muted mb-0">Avg. Score</p>
                </div>
              </Col>
            </Row>
          </Card.Body>
        </Card>
      )}
    </Layout>
  );
};

export default ReviewHistory;