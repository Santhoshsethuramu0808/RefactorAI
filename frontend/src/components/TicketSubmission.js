import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Form, Card, Alert, Row, Col } from 'react-bootstrap';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { ticketAPI } from '../services/api';
import { FaTicketAlt, FaPaperPlane, FaList } from 'react-icons/fa';

const TicketSubmission = () => {
  const [title, setTitle] = useState('');
  const [category, setCategory] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('medium');
  const [attachments, setAttachments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const categories = [
    { value: 'bug', label: 'Bug Report' },
    { value: 'feature_request', label: 'Feature Request' },
    { value: 'improvement', label: 'Improvement' },
    { value: 'security', label: 'Security Issue' },
    { value: 'performance', label: 'Performance Issue' },
    { value: 'usability', label: 'Usability Issue' },
    { value: 'other', label: 'Other' }
  ];

  const priorities = [
    { value: 'low', label: 'Low' },
    { value: 'medium', label: 'Medium' },
    { value: 'high', label: 'High' },
    { value: 'critical', label: 'Critical' }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!title.trim() || !category || !description.trim()) {
      setError('Title, category, and description are required');
      addNotification('Please fill in all required fields', 'danger');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const formData = new FormData();
      formData.append('title', title);
      formData.append('category', category);
      formData.append('description', description);
      formData.append('priority', priority);

      // Add attachments if any
      for (let i = 0; i < attachments.length; i++) {
        formData.append('attachments', attachments[i]);
      }

      await ticketAPI.submitTicket(formData);

      addNotification('Ticket submitted successfully!', 'success');
      // Reset form
      setTitle('');
      setCategory('');
      setDescription('');
      setPriority('medium');
      setAttachments([]);
      setError('');
      // Navigate to user's tickets page
      navigate('/my-tickets');
    } catch (err) {
      const errorMessage = err.response?.data?.error || 'An error occurred while submitting the ticket';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
      console.error('Ticket submission error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e) => {
    const files = Array.from(e.target.files);
    setAttachments(files);
  };

  return (
    <Layout>
      <div className="mb-4">
        <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center mb-3">
          <div>
            <h2 className="display-6 fw-bold mb-2">
              <FaTicketAlt className="me-2 text-primary" />
              Submit Ticket
            </h2>
            <p className="text-muted mb-0">Report issues or request improvements to help us enhance the platform</p>
          </div>
          <div className="d-flex align-items-center">
            <div className="bg-primary bg-opacity-10 rounded-circle p-2 me-2">
              <FaTicketAlt className="text-primary" />
            </div>
            <span className="text-muted">Support</span>
          </div>
        </div>
      </div>

      <Row className="g-4">
        <Col lg={8}>
          <Card className="border-0 shadow-sm">
            <Card.Body>
              {error && (
                <Alert variant="danger" className="rounded-3">
                  <div className="d-flex align-items-center">
                    <div className="bg-danger bg-opacity-10 rounded-circle p-2 me-2">
                      <span className="text-danger">!</span>
                    </div>
                    {error}
                  </div>
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-4">
                  <Form.Label className="fw-semibold">
                    Ticket Title <span className="text-danger">*</span>
                  </Form.Label>
                  <Form.Control
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="Enter a descriptive title for your ticket"
                    disabled={loading}
                    className="rounded-3"
                    required
                  />
                  <Form.Text className="text-muted">
                    Briefly describe the issue or request in the title
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Label className="fw-semibold">
                    Category <span className="text-danger">*</span>
                  </Form.Label>
                  <Form.Select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    disabled={loading}
                    className="rounded-3"
                    required
                  >
                    <option value="">Select a category</option>
                    {categories.map(cat => (
                      <option key={cat.value} value={cat.value}>
                        {cat.label}
                      </option>
                    ))}
                  </Form.Select>
                  <Form.Text className="text-muted">
                    Choose the most appropriate category for your ticket
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Label className="fw-semibold">
                    Priority <span className="text-danger">*</span>
                  </Form.Label>
                  <div className="d-flex flex-wrap gap-3">
                    {priorities.map(pri => (
                      <Form.Check
                        key={pri.value}
                        type="radio"
                        id={`priority-${pri.value}`}
                        name="priority"
                        value={pri.value}
                        checked={priority === pri.value}
                        onChange={(e) => setPriority(e.target.value)}
                        label={
                          <span className={`badge ${pri.value === 'critical' ? 'bg-danger' : pri.value === 'high' ? 'bg-warning text-dark' : pri.value === 'medium' ? 'bg-info' : 'bg-success'}`}>
                            {pri.label}
                          </span>
                        }
                        disabled={loading}
                        className="mb-2"
                      />
                    ))}
                  </div>
                  <Form.Text className="text-muted">
                    How urgent is this issue or request?
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Label className="fw-semibold">
                    Description <span className="text-danger">*</span>
                  </Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={6}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Provide detailed information about the issue or request..."
                    disabled={loading}
                    className="rounded-3"
                    required
                  />
                  <Form.Text className="text-muted">
                    Please provide as much detail as possible to help us understand and address your concern
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Label className="fw-semibold">Attachments (Optional)</Form.Label>
                  <Form.Control
                    type="file"
                    multiple
                    onChange={handleFileChange}
                    disabled={loading}
                    className="rounded-3"
                  />
                  <Form.Text className="text-muted">
                    Upload screenshots, logs, or any other relevant files (max 16MB per file)
                  </Form.Text>
                </Form.Group>

                <div className="d-grid gap-3">
                  <Button
                    variant="primary"
                    type="submit"
                    disabled={loading}
                    className="rounded-pill py-3 d-flex align-items-center justify-content-center"
                  >
                    <FaPaperPlane className="me-2" />
                    {loading ? (
                      <>
                        <span className="spinner-border spinner-border-sm me-2" role="status"></span>
                        Submitting...
                      </>
                    ) : (
                      'Submit Ticket'
                    )}
                  </Button>
                  <Button
                    variant="outline-secondary"
                    onClick={() => navigate('/my-tickets')}
                    disabled={loading}
                    className="rounded-pill py-3 d-flex align-items-center justify-content-center"
                  >
                    <FaList className="me-2" />
                    View My Tickets
                  </Button>
                </div>
              </Form>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={4}>
          <Card className="border-0 shadow-sm">
            <Card.Header className="border-bottom-0 bg-transparent pb-0">
              <div className="d-flex align-items-center">
                <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3">
                  <FaTicketAlt className="text-info" />
                </div>
                <h5 className="mb-0">Ticket Guidelines</h5>
              </div>
            </Card.Header>
            <Card.Body>
              <ul className="list-group list-group-flush mb-0">
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Provide clear, detailed descriptions</div>
                  </div>
                </li>
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Include steps to reproduce (for bugs)</div>
                  </div>
                </li>
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Set appropriate priority level</div>
                  </div>
                </li>
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Attach relevant screenshots or files</div>
                  </div>
                </li>
              </ul>
            </Card.Body>
          </Card>

          <Card className="border-0 shadow-sm mt-4">
            <Card.Header className="border-bottom-0 bg-transparent pb-0">
              <div className="d-flex align-items-center">
                <div className="bg-warning bg-opacity-10 rounded-circle p-2 me-3">
                  <FaTicketAlt className="text-warning" />
                </div>
                <h5 className="mb-0">Response Time</h5>
              </div>
            </Card.Header>
            <Card.Body>
              <div className="d-flex flex-column gap-3">
                <div>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="fw-semibold">Critical</span>
                    <span className="text-danger">Within 24 hours</span>
                  </div>
                  <div className="progress" style={{ height: '6px' }}>
                    <div className="progress-bar bg-danger" style={{ width: '100%' }}></div>
                  </div>
                </div>
                <div>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="fw-semibold">High</span>
                    <span className="text-warning">Within 3 days</span>
                  </div>
                  <div className="progress" style={{ height: '6px' }}>
                    <div className="progress-bar bg-warning" style={{ width: '75%' }}></div>
                  </div>
                </div>
                <div>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="fw-semibold">Medium</span>
                    <span className="text-info">Within 1 week</span>
                  </div>
                  <div className="progress" style={{ height: '6px' }}>
                    <div className="progress-bar bg-info" style={{ width: '50%' }}></div>
                  </div>
                </div>
                <div>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="fw-semibold">Low</span>
                    <span className="text-success">Within 2 weeks</span>
                  </div>
                  <div className="progress" style={{ height: '6px' }}>
                    <div className="progress-bar bg-success" style={{ width: '25%' }}></div>
                  </div>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default TicketSubmission;