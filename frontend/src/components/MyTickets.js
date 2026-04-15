import React, { useState, useEffect, useCallback, useMemo } from 'react';
import useDebounce from '../hooks/useDebounce';
import { useNavigate } from 'react-router-dom';
import { Button, Card, Alert, Row, Col, Badge, Table } from 'react-bootstrap';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { ticketAPI } from '../services/api';
import { FaTicketAlt, FaPlus, FaClock, FaCheckCircle, FaExclamationTriangle, FaSearch } from 'react-icons/fa';
import { formatDateOnlyToIST, formatToIST } from '../utils/dateUtils';

const MyTickets = () => {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchTickets = useCallback(async () => {
    try {
      const response = await ticketAPI.getUserTickets();
      setTickets(response.data.tickets || []);
    } catch (err) {
      const errorMessage = err.response?.data?.error || 'An error occurred while fetching tickets';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
      console.error('Tickets fetch error:', err);
    } finally {
      setLoading(false);
    }
  }, [addNotification]);

  useEffect(() => {
    fetchTickets();
  }, [fetchTickets]);

  const getStatusVariant = (status) => {
    switch (status) {
      case 'open':
        return 'warning';
      case 'in_progress':
        return 'info';
      case 'resolved':
        return 'success';
      case 'closed':
        return 'secondary';
      default:
        return 'secondary';
    }
  };

  const getCategoryLabel = (category) => {
    const labels = {
      'bug': 'Bug Report',
      'feature_request': 'Feature Request',
      'improvement': 'Improvement',
      'security': 'Security',
      'performance': 'Performance',
      'usability': 'Usability',
      'other': 'Other'
    };
    return labels[category] || category;
  };

  const getPriorityVariant = (priority) => {
    switch (priority) {
      case 'urgent':
        return 'danger';
      case 'high':
        return 'warning';
      case 'medium':
        return 'info';
      case 'low':
        return 'success';
      default:
        return 'secondary';
    }
  };

  const debouncedSearch = useDebounce(searchTerm, 300);

  const filteredTickets = useMemo(() => {
    const q = debouncedSearch.toLowerCase();
    if (!q) return tickets;
    const categoryLabels = { bug: 'Bug Report', feature_request: 'Feature Request', improvement: 'Improvement', security: 'Security', performance: 'Performance', usability: 'Usability', other: 'Other' };
    return tickets.filter(ticket =>
      ticket.title.toLowerCase().includes(q) ||
      ticket.description.toLowerCase().includes(q) ||
      (categoryLabels[ticket.category] || ticket.category).toLowerCase().includes(q)
    );
  }, [tickets, debouncedSearch]);

  if (loading) {
    return (
      <Layout>
        <div className="text-center mt-5">
          <div className="spinner-border" role="status">
            <span className="visually-hidden">Loading...</span>
          </div>
          <p className="mt-2">Loading your tickets...</p>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="mb-4">
        <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center mb-3">
          <div>
            <h2 className="display-6 fw-bold mb-2">
              <FaTicketAlt className="me-2 text-primary" />
              My Tickets
            </h2>
            <p className="text-muted mb-0">Track the status of your submitted tickets</p>
          </div>
          <div className="d-flex align-items-center gap-3 mt-2 mt-md-0">
            <Button
              variant="outline-secondary"
              onClick={fetchTickets}
              className="rounded-pill d-flex align-items-center"
              disabled={loading}
            >
              <span className={loading ? 'spinner-border spinner-border-sm me-2' : 'me-2'}>
                {loading ? '' : '🔄'}
              </span>
              Refresh
            </Button>
            <div className="position-relative">
              <FaSearch className="position-absolute top-50 start-0 translate-middle-y text-muted ms-3" />
              <input
                type="text"
                className="form-control ps-5 rounded-pill"
                placeholder="Search tickets..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
            <Button
              variant="primary"
              onClick={() => navigate('/submit-ticket')}
              className="rounded-pill d-flex align-items-center"
            >
              <FaPlus className="me-2" />
              New Ticket
            </Button>
          </div>
        </div>
      </div>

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

      {filteredTickets.length === 0 ? (
        <Card className="border-0 shadow-sm">
          <Card.Body className="text-center py-5">
            <div className="bg-light rounded-circle d-flex align-items-center justify-content-center mx-auto mb-4" style={{ width: '80px', height: '80px' }}>
              <FaTicketAlt className="text-muted" size={32} />
            </div>
            <h5 className="text-muted mb-2">No Tickets Found</h5>
            <p className="text-muted mb-4">
              {searchTerm ? 'No tickets match your search.' : 'You haven\'t submitted any tickets yet.'}
            </p>
            <Button
              variant="primary"
              onClick={() => navigate('/submit-ticket')}
              className="rounded-pill px-4 py-2"
            >
              <FaPlus className="me-2" />
              Submit New Ticket
            </Button>
          </Card.Body>
        </Card>
      ) : (
        <Row>
          <Col xs={12}>
            <Card className="border-0 shadow-sm">
              <Card.Body className="p-0">
                <div className="table-responsive">
                  <Table className="mb-0" hover>
                    <thead className="bg-light">
                      <tr>
                        <th className="border-0">Ticket #</th>
                        <th className="border-0">Title</th>
                        <th className="border-0">Category</th>
                        <th className="border-0">Priority</th>
                        <th className="border-0">Status</th>
                        <th className="border-0">Date</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredTickets.map(ticket => (
                        <tr key={ticket.id}>
                          <td>
                            <div className="d-flex align-items-center">
                              <div className="bg-primary bg-opacity-10 rounded-circle p-1 me-2">
                                <FaTicketAlt className="text-primary" size={12} />
                              </div>
                              <span className="fw-semibold">#{ticket.id.substring(0, 8)}</span>
                            </div>
                          </td>
                          <td>
                            <div className="fw-semibold">{ticket.title}</div>
                            <small className="text-muted d-block">
                              {ticket.description.substring(0, 60)}{ticket.description.length > 60 ? '...' : ''}
                            </small>
                          </td>
                          <td>
                            <Badge bg="secondary" className="rounded-pill">
                              {getCategoryLabel(ticket.category)}
                            </Badge>
                          </td>
                          <td>
                            <Badge bg={getPriorityVariant(ticket.priority)} className="rounded-pill">
                              {ticket.priority.charAt(0).toUpperCase() + ticket.priority.slice(1)}
                            </Badge>
                          </td>
                          <td>
                            <Badge bg={getStatusVariant(ticket.status)} className="rounded-pill">
                              {ticket.status.charAt(0).toUpperCase() + ticket.status.slice(1)}
                            </Badge>
                          </td>
                          <td>
                            <div className="d-flex flex-column">
                              <small className="text-muted">
                                {formatDateOnlyToIST(ticket.created_at)}
                              </small>
                              <small className="text-muted">
                                {formatToIST(ticket.created_at)}
                              </small>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                </div>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}

      {/* Quick Stats */}
      <Row className="mt-4">
        <Col md={3}>
          <Card className="border-0 shadow-sm h-100">
            <Card.Body className="text-center">
              <div className="bg-warning bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center mx-auto mb-3" style={{ width: '50px', height: '50px' }}>
                <FaClock className="text-warning" size={24} />
              </div>
              <h4 className="text-warning mb-1">
                {tickets.filter(t => t.status === 'open').length}
              </h4>
              <p className="text-muted mb-0">Open Tickets</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="border-0 shadow-sm h-100">
            <Card.Body className="text-center">
              <div className="bg-info bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center mx-auto mb-3" style={{ width: '50px', height: '50px' }}>
                <FaExclamationTriangle className="text-info" size={24} />
              </div>
              <h4 className="text-info mb-1">
                {tickets.filter(t => t.status === 'in_progress').length}
              </h4>
              <p className="text-muted mb-0">In Progress</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="border-0 shadow-sm h-100">
            <Card.Body className="text-center">
              <div className="bg-success bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center mx-auto mb-3" style={{ width: '50px', height: '50px' }}>
                <FaCheckCircle className="text-success" size={24} />
              </div>
              <h4 className="text-success mb-1">
                {tickets.filter(t => t.status === 'resolved' || t.status === 'closed').length}
              </h4>
              <p className="text-muted mb-0">Resolved</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="border-0 shadow-sm h-100">
            <Card.Body className="text-center">
              <div className="bg-primary bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center mx-auto mb-3" style={{ width: '50px', height: '50px' }}>
                <FaTicketAlt className="text-primary" size={24} />
              </div>
              <h4 className="text-primary mb-1">{tickets.length}</h4>
              <p className="text-muted mb-0">Total Tickets</p>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default MyTickets;