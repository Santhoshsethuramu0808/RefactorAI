import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { adminAPI } from '../services/api';
import { Row, Col, Card, Button, ListGroup, Badge, Table, Modal, Form } from 'react-bootstrap';
import { FaChartBar, FaUsers, FaCode, FaHistory, FaSync, FaTerminal, FaWhatsapp } from 'react-icons/fa';
import { formatToIST } from '../utils/dateUtils';

const AdminDashboard = () => {
  const [analytics, setAnalytics] = useState({});
  const [recentActivity, setRecentActivity] = useState([]);
  const [showReportModal, setShowReportModal] = useState(false);
  const [reportData, setReportData] = useState({
    type: 'General Report',
    title: '',
    description: '',
    priority: 'normal',
    category: 'general'
  });
  const [isSending, setIsSending] = useState(false);
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchAnalytics = useCallback(async () => {
    try {
      const res = await adminAPI.getAnalytics();
      setAnalytics(res.data);
      setRecentActivity(res.data.recent_activity || []);
    } catch (error) {
      console.error('Error fetching analytics:', error);
      addNotification('Error fetching analytics', 'danger');
    }
  }, [addNotification]);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  const handleSendReportToDevs = () => {
    setShowReportModal(true);
  };

  const handleReportChange = (field, value) => {
    setReportData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleSubmitReport = async () => {
    // Format the report message
    const reportMessage = `🚨 *NEW REPORT ALERT*\n\n*Type:* ${reportData.type}\n*Title:* ${reportData.title}\n*Category:* ${reportData.category}\n*Priority:* ${reportData.priority}\n\n*Description:*\n${reportData.description}\n\n_Reported via Admin Panel_`;

    // URL encode the message
    const encodedMessage = encodeURIComponent(reportMessage);

    // Open WhatsApp click-to-chat for each developer number
    const developerNumbers = ['918489735823', '917810020211', '918667664878', '919042643515'];

    developerNumbers.forEach(number => {
      const whatsappUrl = `https://wa.me/${number}?text=${encodedMessage}`;
      window.open(whatsappUrl, '_blank'); // Opens in new tab/window
    });

    // Show success notification
    addNotification('WhatsApp messages opened for developers!', 'success');
    setShowReportModal(false);
    setReportData({
      type: 'General Report',
      title: '',
      description: '',
      priority: 'normal',
      category: 'general'
    });
  };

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
              <Card.Title>{analytics.users?.total || 0}</Card.Title>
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
              <Card.Title>{analytics.system?.active_users_last_24h || 0}</Card.Title>
              <Card.Text className="text-muted">Active Users (24h)</Card.Text>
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
              <Card.Title>{analytics.reviews?.total || 0}</Card.Title>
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
              <Card.Title>{analytics.reviews?.by_language ? Object.keys(analytics.reviews.by_language).length : 0}</Card.Title>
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
              {analytics.reviews?.by_language && Object.keys(analytics.reviews.by_language).length > 0 ? (
                <ListGroup variant="flush">
                  {Object.entries(analytics.reviews.by_language).map(([lang, count]) => (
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
                  <Button
                    variant="outline-success"
                    className="w-100 mb-2 d-flex align-items-center justify-content-center"
                    onClick={handleSendReportToDevs}
                  >
                    <FaWhatsapp className="me-2" /> Report to Devs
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
      {/* Report to Developers Modal */}
      <Modal show={showReportModal} onHide={() => setShowReportModal(false)} size="lg">
        <Modal.Header closeButton>
          <Modal.Title>Report to Developers</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form>
            <Form.Group className="mb-3">
              <Form.Label>Report Type</Form.Label>
              <Form.Select
                value={reportData.type}
                onChange={(e) => handleReportChange('type', e.target.value)}
              >
                <option value="General Report">General Report</option>
                <option value="Bug Report">Bug Report</option>
                <option value="Feature Request">Feature Request</option>
                <option value="System Issue">System Issue</option>
                <option value="Security Concern">Security Concern</option>
                <option value="Performance Issue">Performance Issue</option>
              </Form.Select>
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Title</Form.Label>
              <Form.Control
                type="text"
                placeholder="Enter report title"
                value={reportData.title}
                onChange={(e) => handleReportChange('title', e.target.value)}
              />
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Description</Form.Label>
              <Form.Control
                as="textarea"
                rows={4}
                placeholder="Enter detailed description of the issue or request"
                value={reportData.description}
                onChange={(e) => handleReportChange('description', e.target.value)}
              />
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Category</Form.Label>
              <Form.Select
                value={reportData.category}
                onChange={(e) => handleReportChange('category', e.target.value)}
              >
                <option value="general">General</option>
                <option value="bug">Bug</option>
                <option value="feature">Feature</option>
                <option value="security">Security</option>
                <option value="performance">Performance</option>
                <option value="usability">Usability</option>
                <option value="other">Other</option>
              </Form.Select>
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Priority</Form.Label>
              <Form.Select
                value={reportData.priority}
                onChange={(e) => handleReportChange('priority', e.target.value)}
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </Form.Select>
            </Form.Group>
          </Form>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowReportModal(false)}>
            Cancel
          </Button>
          <Button
            variant="success"
            onClick={handleSubmitReport}
            disabled={isSending || !reportData.title.trim() || !reportData.description.trim()}
          >
            {isSending ? (
              <>
                <span className="spinner-border spinner-border-sm me-2"></span>
                Sending...
              </>
            ) : (
              <>
                <FaWhatsapp className="me-2" />
                Send via WhatsApp
              </>
            )}
          </Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default AdminDashboard;
