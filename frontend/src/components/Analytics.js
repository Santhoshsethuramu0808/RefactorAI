import React, { useState, useMemo, useEffect, useCallback } from 'react';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { adminAPI } from '../services/api';
import { useCache } from '../utils/useCache';
import { useAuth } from '../contexts/AuthContext';
import { Row, Col, Card, Table, Badge, Alert, Form } from 'react-bootstrap';
import { FaChartBar, FaUsers, FaCogs, FaLanguage, FaUser, FaFileAlt } from 'react-icons/fa';
import { formatDateOnlyToIST, formatToIST } from '../utils/dateUtils';

const Analytics = () => {
  const [userReports, setUserReports] = useState({});
  const [selectedUser, setSelectedUser] = useState('');
  const [usersList, setUsersList] = useState([]);
  const { addNotification } = useNotifications();
  const { user } = useAuth();

  const isAdmin = user?.role === 'admin';

  // Only fetch when the user is actually admin — prevents 403 loops for other roles
  const { data: analyticsRes, error: cacheError } = useCache(
    'admin-analytics',
    () => adminAPI.getAnalytics(),
    { ttl: 60000, enabled: isAdmin }
  );

  const rawAnalytics = useMemo(() => analyticsRes?.data || {}, [analyticsRes]);

  // Map backend nested structure to flat keys used by this component
  const analytics = useMemo(() => {
    const byLanguage = rawAnalytics.reviews?.by_language || {};
    return {
      totalUsers: rawAnalytics.users?.total || 0,
      activeUsers: rawAnalytics.system?.active_users_last_24h || 0,
      totalReviews: rawAnalytics.reviews?.total || 0,
      totalSubmissions: rawAnalytics.reviews?.total || 0,
      languageStats: Object.entries(byLanguage)
        .map(([lang, count]) => ({ _id: lang, count }))
        .sort((a, b) => b.count - a.count),
    };
  }, [rawAnalytics]);
  const error = useMemo(() => (cacheError ? (cacheError.response?.data?.error || cacheError.response?.data?.message || 'Failed to fetch analytics') : ''), [cacheError]);

  // Fetch users for the dropdown separately (analytics endpoint returns aggregated data, not a user list)
  const fetchUsers = useCallback(async () => {
    try {
      const res = await adminAPI.getUsers(1, 100);
      setUsersList(res.data?.users || []);
    } catch (err) {
      console.error('Failed to load users list:', err);
    }
  }, []);

  useEffect(() => { fetchUsers(); }, [fetchUsers]);

  const fetchUserReport = async (userId) => {
    try {
      const res = await adminAPI.getUserReport(userId);
      setUserReports(prev => ({ ...prev, [userId]: res.data }));
    } catch (error) {
      const errorMessage = error.response?.data?.error || error.response?.data?.message || 'Failed to fetch user report';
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
                <div className="p-3 rounded-circle" style={{ background: 'var(--primary-light)', color: 'var(--primary)' }}>
                  <FaUsers style={{ fontSize: '1.5rem' }} />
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
                <div className="p-3 rounded-circle" style={{ background: 'var(--success-light)', color: 'var(--success)' }}>
                  <FaUsers style={{ fontSize: '1.5rem' }} />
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
                <div className="p-3 rounded-circle" style={{ background: 'var(--info-light)', color: 'var(--info)' }}>
                  <FaCogs style={{ fontSize: '1.5rem' }} />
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
                <div className="p-3 rounded-circle" style={{ background: 'var(--warning-light)', color: 'var(--warning)' }}>
                  <FaFileAlt style={{ fontSize: '1.5rem' }} />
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
                  {usersList.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.first_name} {user.last_name} ({user.email})
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>

              {selectedUser && userReports[selectedUser] && (
                <div>
                  <h6>User Details</h6>
                  <p><strong>Email:</strong> {userReports[selectedUser].user?.email}</p>
                  <p><strong>Role:</strong> {userReports[selectedUser].user?.role}</p>
                  <p><strong>Joined:</strong> {formatDateOnlyToIST(userReports[selectedUser].user?.createdAt)}</p>

                  {(() => {
                    const submissions = userReports[selectedUser].submissions || [];
                    const activityLogs = userReports[selectedUser].activityLogs || [];
                    return (
                      <>
                        <h6 className="mt-3">Submissions ({submissions.length})</h6>
                        {submissions.length > 0 ? (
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
                              {submissions.map((sub) => (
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

                        <h6 className="mt-3">Activity Logs ({activityLogs.length})</h6>
                        {activityLogs.length > 0 ? (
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
                              {activityLogs.map((log, index) => (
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
                      </>
                    );
                  })()}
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
