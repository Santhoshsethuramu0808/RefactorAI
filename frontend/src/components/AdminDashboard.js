import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import axios from 'axios';
import { Row, Col, Card, Button, ListGroup, Badge, Table } from 'react-bootstrap';
import { FaChartBar, FaUsers, FaCode, FaHistory, FaSync } from 'react-icons/fa';

const AdminDashboard = () => {
  const [analytics, setAnalytics] = useState({});
  const [recentActivity, setRecentActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth(); // Removed unused logout
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchAnalytics = async () => {
    try {
      const res = await axios.get('/api/admin/analytics');
      setAnalytics(res.data);
      setRecentActivity(res.data.recentActivity || []);
    } catch (error) {
      console.error('Error fetching analytics:', error);
      addNotification('Error fetching analytics', 'danger');
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  return (
    <Layout>
      <div className="mb-4">
        <h2>Admin Dashboard</h2>
        <p className="text-muted">Manage users, view analytics, and monitor system activity</p>
      </div>

      <Row className="mb-4">
        <Col md={3} sm={6}>
          <Card className="text-center h-100">
            <Card.Body>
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
          <Card className="text-center h-100">
            <Card.Body>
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
          <Card className="text-center h-100">
            <Card.Body>
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-info bg-opacity-10 p-3 rounded-circle">
                  <FaChartBar className="text-info fs-3" />
                </div>
              </div>
              <Card.Title>{analytics.totalReviews || 0}</Card.Title>
              <Card.Text className="text-muted">Total Reviews</Card.Text>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} sm={6}>
          <Card className="text-center h-100">
            <Card.Body>
              <div className="d-flex justify-content-center mb-2">
                <div className="bg-warning bg-opacity-10 p-3 rounded-circle">
                  <FaCode className="text-warning fs-3" />
                </div>
              </div>
              <Card.Title>{analytics.totalSubmissions || 0}</Card.Title>
              <Card.Text className="text-muted">Total Submissions</Card.Text>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row>
        <Col lg={6}>
          <Card className="mb-4">
            <Card.Header>
              <h5><FaChartBar className="me-2" />Language Usage</h5>
            </Card.Header>
            <Card.Body>
              {analytics.languageStats && analytics.languageStats.length > 0 ? (
                <ListGroup variant="flush">
                  {analytics.languageStats.map((lang) => (
                    <ListGroup.Item key={lang._id} className="d-flex justify-content-between">
                      <span className="text-capitalize">{lang._id}</span>
                      <Badge bg="primary">{lang.count}</Badge>
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              ) : (
                <p>No language data available</p>
              )}
            </Card.Body>
          </Card>
        </Col>

        <Col lg={6}>
          <Card className="mb-4">
            <Card.Header>
              <h5><FaHistory className="me-2" />Recent Activity</h5>
            </Card.Header>
            <Card.Body style={{ maxHeight: '400px', overflowY: 'auto' }}>
              {recentActivity.length > 0 ? (
                <Table striped bordered hover size="sm">
                  <thead>
                    <tr>
                      <th>User</th>
                      <th>Action</th>
                      <th>Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {recentActivity.map((activity, index) => (
                      <tr key={index}>
                        <td>{activity.user?.email || 'Unknown'}</td>
                        <td>{activity.action}</td>
                        <td>{new Date(activity.timestamp).toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              ) : (
                <p>No recent activity</p>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row>
        <Col>
          <Card>
            <Card.Header>
              <h5>Quick Actions</h5>
            </Card.Header>
            <Card.Body>
              <Row>
                <Col md={4}>
                  <Button variant="primary" className="w-100 mb-2" onClick={() => navigate('/admin/users')}>
                    Manage Users
                  </Button>
                </Col>
                <Col md={4}>
                  <Button variant="outline-primary" className="w-100 mb-2" onClick={() => navigate('/admin/analytics')}>
                    View Detailed Analytics
                  </Button>
                </Col>
                <Col md={4}>
                  <Button variant="outline-secondary" className="w-100 mb-2" onClick={fetchAnalytics}>
                    <FaSync className="me-2" />Refresh Data
                  </Button>
                </Col>
              </Row>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default AdminDashboard;