import React, { useState, useEffect, useCallback } from 'react';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { adminAPI } from '../services/api';
import { Row, Col, Card, Table, Badge, Alert, Form } from 'react-bootstrap';
import { FaChartBar, FaUsers, FaCogs, FaLanguage, FaUser, FaFileAlt } from 'react-icons/fa';
import { formatDateOnlyToIST, formatToIST } from '../utils/dateUtils';

const Analytics = () => {
  const [analytics, setAnalytics] = useState({});
  const [userReports, setUserReports] = useState({});
  const [selectedUser, setSelectedUser] = useState('');
  const [error, setError] = useState('');
  const { addNotification } = useNotifications();

  const fetchAnalytics = useCallback(async () => {
    try {
      const res = await adminAPI.getAnalytics();
      setAnalytics(res.data);
    } catch (error) {
      const errorMessage = error.response?.data?.message || 'Failed to fetch analytics';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
    }
  }, [addNotification]);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  const fetchUserReport = async (userId) => {
    try {
      const res = await adminAPI.getUserReport(userId);
      setUserReports(prev => ({ ...prev, [userId]: res.data }));
    } catch (error) {
      const errorMessage = error.response?.data?.message || 'Failed to fetch user report';
      addNotification(errorMessage, 'danger');
    }
  };

  const handleUserSelect = (userId) => {
    setSelectedUser(userId);
    if (!userReports[userId]) {
      fetchUserReport(userId);
    }
  };

  return (
    <Layout>
      <div className="mb-4">
        <h2><FaChartBar className="me-2" />Detailed Analytics</h2>
        <p className="text-muted">Comprehensive system analytics and user reports</p>
      </div>

      {error && <Alert variant="danger">{error}</Alert>}

      <Row className="mb-4">
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-primary bg-opacity-10 p-3 rounded-circle">
                  <FaUsers className="text-primary fs-3" />
                </div>
              </div>
              <Card.Title>{analytics.totalUsers || 0}</Card.Title>
              <Card.Text className="text-muted">Total Users</Card.Text>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-success bg-opacity-10 p-3 rounded-circle">
                  <FaUsers className="text-success fs-3" />
                </div>
              </div>
              <Card.Title>{analytics.activeUsers || 0}</Card.Title>
              <Card.Text className="text-muted">Active Users</Card.Text>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-info bg-opacity-10 p-3 rounded-circle">
                  <FaCogs className="text-info fs-3" />
                </div>
              </div>
              <Card.Title>{analytics.totalReviews || 0}</Card.Title>
              <Card.Text className="text-muted">Total Reviews</Card.Text>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-warning bg-opacity-10 p-3 rounded-circle">
                  <FaFileAlt className="text-warning fs-3" />
                </div>
              </div>
              <Card.Title>{analytics.totalSubmissions || 0}</Card.Title>
              <Card.Text className="text-muted">Total Submissions</Card.Text>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row className="mb-4">
        <Col>
          <Card>
            <Card.Header>
              <h5><FaLanguage className="me-2" />Language Distribution</h5>
            </Card.Header>
            <Card.Body>
              {analytics.languageStats && analytics.languageStats.length > 0 ? (
                analytics.languageStats.map((lang) => (
                  <div key={lang._id} className="d-flex justify-content-between align-items-center mb-2">
                    <span className="text-capitalize">{lang._id}</span>
                    <div>
                      <Badge bg="primary" className="me-2">{lang.count}</Badge>
                      <span className="text-muted">
                        ({analytics.totalSubmissions
                          ? ((lang.count / analytics.totalSubmissions) * 100).toFixed(1) + '%'
                          : '0%'})
                      </span>
                    </div>
                  </div>
                ))
              ) : (
                <p>No language data available</p>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row>
        <Col>
          <Card>
            <Card.Header>
              <h5><FaUser className="me-2" />User Reports</h5>
            </Card.Header>
            <Card.Body>
              <Form.Group className="mb-3">
                <Form.Label>Select User</Form.Label>
                <Form.Select value={selectedUser} onChange={(e) => handleUserSelect(e.target.value)}>
                  <option value="">Choose a user...</option>
                  {analytics.users?.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.firstName} {user.lastName} ({user.email})
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>

              {selectedUser && userReports[selectedUser] && (
                <div>
                  <h6>User Details</h6>
                  <p><strong>Email:</strong> {userReports[selectedUser].user.email}</p>
                  <p><strong>Role:</strong> {userReports[selectedUser].user.role}</p>
                  <p><strong>Joined:</strong> {formatDateOnlyToIST(userReports[selectedUser].user.createdAt)}</p>

                  <h6 className="mt-3">Submissions ({userReports[selectedUser].submissions.length})</h6>
                  {userReports[selectedUser].submissions.length > 0 ? (
                    <Table striped bordered hover size="sm" className="mt-2">
                      <thead>
                        <tr>
                          <th>Title</th>
                          <th>Language</th>
                          <th>Review Type</th>
                          <th>Date</th>
                        </tr>
                      </thead>
                      <tbody>
                        {userReports[selectedUser].submissions.map((sub) => (
                          <tr key={sub.id}>
                            <td>{sub.title}</td>
                            <td>{sub.language}</td>
                            <td>{sub.reviewType}</td>
                            <td>{formatDateOnlyToIST(sub.createdAt)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </Table>
                  ) : (
                    <p>No submissions</p>
                  )}

                  <h6 className="mt-3">Activity Logs ({userReports[selectedUser].activityLogs.length})</h6>
                  {userReports[selectedUser].activityLogs.length > 0 ? (
                    <Table striped bordered hover size="sm" className="mt-2">
                      <thead>
                        <tr>
                          <th>Action</th>
                          <th>Details</th>
                          <th>IP Address</th>
                          <th>Time</th>
                        </tr>
                      </thead>
                      <tbody>
                        {userReports[selectedUser].activityLogs.map((log, index) => (
                          <tr key={index}>
                            <td>{log.action}</td>
                            <td>{JSON.stringify(log.details)}</td>
                            <td>{log.ipAddress}</td>
                            <td>{formatToIST(log.timestamp)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </Table>
                  ) : (
                    <p>No activity logs</p>
                  )}
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default Analytics;
