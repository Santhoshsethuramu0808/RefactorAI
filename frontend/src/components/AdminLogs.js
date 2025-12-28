import React, { useState, useEffect, useRef } from 'react';
import { Container, Row, Col, Card, Button, Badge, Form, Alert } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import Layout from './Layout';
import { FaTerminal, FaPlay, FaPause, FaTrash, FaFilter, FaSearch } from 'react-icons/fa';

const AdminLogs = () => {
  const [logs, setLogs] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState(null);
  const [filters, setFilters] = useState({
    eventType: '',
    search: ''
  });
  const [isStreaming, setIsStreaming] = useState(false);
  const eventSourceRef = useRef(null);
  const { user } = useAuth();

  // Check if user is admin with the specific email
  useEffect(() => {
    if (!user || user.role !== 'admin' || user.email !== 'admin@codereviewer.com') {
      setError('Access denied. Only admin@codereviewer.com can access system logs.');
      return;
    }
  }, [user]);

  // Connect to SSE stream
  const connectToStream = () => {
    if (!user || user.role !== 'admin') return;

    // Close any existing connection
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    // Get JWT token from localStorage
    const token = localStorage.getItem('access_token');
    if (!token) {
      setError('No authentication token found');
      return;
    }

    try {
      // Create SSE connection with auth header
      const eventSource = new EventSource('/api/admin/logs/stream', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      eventSource.onopen = () => {
        console.log('Connected to admin logs stream');
        setIsConnected(true);
        setError(null);
        setIsStreaming(true);
      };

      eventSource.onmessage = (event) => {
        try {
          const logData = JSON.parse(event.data);
          setLogs(prevLogs => {
            // Add to the beginning of the array (newest first)
            const newLog = { ...logData, id: Date.now() };
            return [newLog, ...prevLogs].slice(0, 100); // Keep only last 100 logs
          });
        } catch (parseError) {
          console.error('Error parsing log event:', parseError);
        }
      };

      eventSource.onerror = (err) => {
        console.error('SSE connection error:', err);
        setIsConnected(false);
        setError('Connection to logs stream failed');
        eventSource.close();
        setIsStreaming(false);
      };

      eventSourceRef.current = eventSource;
    } catch (sseError) {
      console.error('Error creating SSE connection:', sseError);
      setError('Failed to establish connection to logs stream');
    }
  };

  // Disconnect from SSE stream
  const disconnectFromStream = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
      setIsStreaming(false);
      setIsConnected(false);
    }
  };

  // Clear logs
  const clearLogs = () => {
    setLogs([]);
  };

  // Toggle streaming
  const toggleStreaming = () => {
    if (isStreaming) {
      disconnectFromStream();
    } else {
      connectToStream();
    }
  };

  // Filter logs based on current filters
  const filteredLogs = logs.filter(log => {
    // Filter by event type
    if (filters.eventType && log.event_type !== filters.eventType) {
      return false;
    }
    
    // Filter by search term
    if (filters.search) {
      const searchTerm = filters.search.toLowerCase();
      const logText = JSON.stringify(log).toLowerCase();
      if (!logText.includes(searchTerm)) {
        return false;
      }
    }
    
    return true;
  });

  // Get badge variant based on event type
  const getEventBadgeVariant = (eventType) => {
    switch (eventType) {
      case 'error':
        return 'danger';
      case 'security_login':
      case 'security_logout':
      case 'security_failed_login':
        return 'warning';
      case 'user_action':
      case 'review_submitted':
        return 'info';
      case 'info':
        return 'secondary';
      default:
        return 'primary';
    }
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);

  if (!user || user.role !== 'admin' || user.email !== 'admin@codereviewer.com') {
    return (
      <Layout>
        <Container className="py-4">
          <Row>
            <Col>
              <Alert variant="danger">
                <h4>Access Denied</h4>
                <p>Only admin@codereviewer.com can access system logs.</p>
              </Alert>
            </Col>
          </Row>
        </Container>
      </Layout>
    );
  }

  return (
    <Layout>
      <Container fluid className="py-4">
        <Row className="mb-4">
          <Col>
            <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center">
              <div>
                <h2 className="display-6 fw-bold mb-2">
                  <FaTerminal className="me-2 text-primary" />
                  System Logs
                </h2>
                <p className="text-muted mb-0">Real-time system event monitoring for administrators</p>
              </div>
              <div className="d-flex align-items-center gap-3 mt-2 mt-md-0">
                <div className="d-flex align-items-center">
                  <div className={`rounded-circle p-2 me-2 ${isConnected ? 'bg-success' : 'bg-warning'}`}>
                    <div className={`rounded-circle ${isConnected ? 'bg-success' : 'bg-warning'} ${isStreaming ? 'pulse' : ''}`} style={{ width: '10px', height: '10px' }}></div>
                  </div>
                  <span className={`fw-semibold ${isConnected ? 'text-success' : 'text-warning'}`}>
                    {isConnected ? 'Connected' : 'Disconnected'}
                  </span>
                </div>
              </div>
            </div>
          </Col>
        </Row>

        {error && (
          <Row className="mb-4">
            <Col>
              <Alert variant="danger">
                <strong>Error:</strong> {error}
              </Alert>
            </Col>
          </Row>
        )}

        <Row className="mb-4">
          <Col lg={8}>
            <Card className="border-0 shadow-sm">
              <Card.Header className="d-flex justify-content-between align-items-center">
                <div className="d-flex align-items-center">
                  <FaTerminal className="me-2 text-primary" />
                  <h5 className="mb-0">Live Logs</h5>
                </div>
                <div className="d-flex gap-2">
                  <Button
                    variant={isStreaming ? "outline-danger" : "outline-success"}
                    size="sm"
                    onClick={toggleStreaming}
                    disabled={!user || user.role !== 'admin'}
                  >
                    <FaPlay className={`me-1 ${isStreaming ? 'd-none' : ''}`} />
                    <FaPause className={`me-1 ${isStreaming ? '' : 'd-none'}`} />
                    {isStreaming ? 'Pause' : 'Start'} Stream
                  </Button>
                  <Button
                    variant="outline-danger"
                    size="sm"
                    onClick={clearLogs}
                    disabled={logs.length === 0}
                  >
                    <FaTrash className="me-1" />
                    Clear
                  </Button>
                </div>
              </Card.Header>
              <Card.Body className="p-0">
                <div 
                  className="p-3 bg-dark text-light font-monospace" 
                  style={{ 
                    height: '500px', 
                    overflowY: 'auto',
                    fontFamily: 'monospace',
                    fontSize: '0.9rem'
                  }}
                >
                  {filteredLogs.length === 0 ? (
                    <div className="text-center text-muted h-100 d-flex align-items-center justify-content-center">
                      {isStreaming ? 'Waiting for logs...' : 'Stream paused. Click "Start Stream" to begin.'}
                    </div>
                  ) : (
                    <div className="d-flex flex-column-reverse">
                      {filteredLogs.map((log) => (
                        <div key={log.id} className="py-2 border-bottom border-secondary">
                          <div className="d-flex justify-content-between align-items-start">
                            <div>
                              <Badge bg={getEventBadgeVariant(log.event_type)} className="me-2 text-uppercase">
                                {log.event_type}
                              </Badge>
                              <small className="text-muted">
                                {new Date(log.timestamp).toLocaleString('en-US', { 
                                  year: 'numeric', 
                                  month: 'short', 
                                  day: 'numeric',
                                  hour: '2-digit',
                                  minute: '2-digit',
                                  second: '2-digit'
                                })}
                              </small>
                            </div>
                            {log.user_id && (
                              <small className="text-info">User: {log.user_id.substring(0, 8)}...</small>
                            )}
                          </div>
                          <div className="mt-1">
                            <div className="fw-semibold">{log.message}</div>
                            {log.details && Object.keys(log.details).length > 0 && (
                              <details className="mt-2">
                                <summary className="text-muted small">Details</summary>
                                <pre className="bg-secondary bg-opacity-25 p-2 rounded small mb-0" style={{ fontSize: '0.8rem' }}>
                                  {JSON.stringify(log.details, null, 2)}
                                </pre>
                              </details>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </Card.Body>
            </Card>
          </Col>

          <Col lg={4}>
            <Card className="border-0 shadow-sm h-100">
              <Card.Header>
                <div className="d-flex align-items-center">
                  <FaFilter className="me-2 text-primary" />
                  <h5 className="mb-0">Filters</h5>
                </div>
              </Card.Header>
              <Card.Body>
                <Form>
                  <Form.Group className="mb-3">
                    <Form.Label>Event Type</Form.Label>
                    <Form.Select
                      value={filters.eventType}
                      onChange={(e) => setFilters(prev => ({ ...prev, eventType: e.target.value }))}
                      className="rounded-pill"
                    >
                      <option value="">All Event Types</option>
                      <option value="info">Info</option>
                      <option value="user_action">User Action</option>
                      <option value="review_submitted">Review Submitted</option>
                      <option value="error">Error</option>
                      <option value="security_login">Security Login</option>
                      <option value="security_logout">Security Logout</option>
                      <option value="security_failed_login">Security Failed Login</option>
                    </Form.Select>
                  </Form.Group>

                  <Form.Group className="mb-3">
                    <Form.Label>Search</Form.Label>
                    <div className="position-relative">
                      <FaSearch className="position-absolute top-50 start-0 translate-middle-y text-muted ms-3" />
                      <Form.Control
                        type="text"
                        placeholder="Search logs..."
                        value={filters.search}
                        onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value }))}
                        className="ps-5 rounded-pill"
                      />
                    </div>
                  </Form.Group>

                  <div className="mt-4">
                    <h6 className="mb-3">Log Information</h6>
                    <div className="d-flex justify-content-between mb-2">
                      <span className="text-muted">Total Events:</span>
                      <strong>{logs.length}</strong>
                    </div>
                    <div className="d-flex justify-content-between mb-2">
                      <span className="text-muted">Filtered Events:</span>
                      <strong>{filteredLogs.length}</strong>
                    </div>
                    <div className="d-flex justify-content-between mb-2">
                      <span className="text-muted">Connection:</span>
                      <span className={isConnected ? 'text-success' : 'text-warning'}>
                        {isConnected ? 'Active' : 'Inactive'}
                      </span>
                    </div>
                  </div>
                </Form>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      </Container>

      <style jsx>{`
        .pulse {
          animation: pulse 2s infinite;
        }
        @keyframes pulse {
          0% { opacity: 1; }
          50% { opacity: 0.5; }
          100% { opacity: 1; }
        }
      `}</style>
    </Layout>
  );
};

export default AdminLogs;