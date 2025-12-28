import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { adminAPI } from '../services/api';
import { Row, Col, Card, Button, ListGroup, Badge, Table } from 'react-bootstrap';
import { FaChartBar, FaUsers, FaCode, FaHistory, FaSync, FaTerminal, FaWhatsapp } from 'react-icons/fa';
import { formatToIST } from '../utils/dateUtils';

const AdminDashboard = () => {
  const [analytics, setAnalytics] = useState({});
  const [recentActivity, setRecentActivity] = useState([]);
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchAnalytics = useCallback(async () => {
    try {
      const res = await adminAPI.getAnalytics();
      setAnalytics(res.data);
      setRecentActivity(res.data.recentActivity || []);
    } catch (error) {
      console.error('Error fetching analytics:', error);
      addNotification('Error fetching analytics', 'danger');
    }
  }, [addNotification]);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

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
              <Card.Title>{analytics.total_users || 0}</Card.Title>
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
              <Card.Title>{analytics.active_users || 0}</Card.Title>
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
              <Card.Title>{analytics.total_reviews || 0}</Card.Title>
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
              <Card.Title>{analytics.top_languages ? Object.keys(analytics.top_languages).length : 0}</Card.Title>
              <Card.Text className="text-muted">Languages Used</Card.Text>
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
              {analytics.top_languages && Object.keys(analytics.top_languages).length > 0 ? (
                <ListGroup variant="flush">
                  {Object.entries(analytics.top_languages).map(([lang, count]) => (
                    <ListGroup.Item key={lang} className="d-flex justify-content-between">
                      <span className="text-capitalize">{lang}</span>
                      <Badge bg="primary">{count}</Badge>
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
                        <td>{formatToIST(activity.timestamp)}</td>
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
                  <Button variant="outline-info" className="w-100 mb-2" onClick={() => navigate('/admin/logs')}>
                    <FaTerminal className="me-2" />System Logs
                  </Button>
                </Col>
                <Col md={4}>
                  <div className="dropdown">
                    <button
                      className="btn btn-outline-success w-100 mb-2 d-flex align-items-center justify-content-center dropdown-toggle"
                      type="button"
                      id="whatsappDropdown"
                      data-bs-toggle="dropdown"
                      aria-expanded="false"
                    >
                      <FaWhatsapp className="me-2" /> Report to Devs
                    </button>
                    <ul className="dropdown-menu" aria-labelledby="whatsappDropdown">
                      <li>
                        <a className="dropdown-item" href="https://wa.me/918489735823" target="_blank" rel="noopener noreferrer">
                          <FaWhatsapp className="me-2" /> +91 84897 35823
                        </a>
                      </li>
                      <li>
                        <a className="dropdown-item" href="https://wa.me/917810020211" target="_blank" rel="noopener noreferrer">
                          <FaWhatsapp className="me-2" /> +91 78100 20211
                        </a>
                      </li>
                      <li>
                        <a className="dropdown-item" href="https://wa.me/918667664878" target="_blank" rel="noopener noreferrer">
                          <FaWhatsapp className="me-2" /> +91 86676 64878
                        </a>
                      </li>
                      <li>
                        <a className="dropdown-item" href="https://wa.me/919042643515" target="_blank" rel="noopener noreferrer">
                          <FaWhatsapp className="me-2" /> +91 90426 43515
                        </a>
                      </li>
                    </ul>
                  </div>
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
