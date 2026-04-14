import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import axios from 'axios';
import {
  FaBug,
  FaPlus,
  FaFilter,
  FaSearch,
  FaExclamationTriangle,
  FaCheckCircle,
  FaClock,
  FaTimesCircle,
  FaUser,
  FaCalendar,
  FaEdit,
  FaTrash,
  FaArrowLeft,
  FaSpinner
} from 'react-icons/fa';
import {
  Container,
  Row,
  Col,
  Card,
  Button,
  Form,
  Badge,
  Modal,
  Alert,
  Table,
  InputGroup
} from 'react-bootstrap';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const BugReports = () => {
  const [bugs, setBugs] = useState([]);
  const [filteredBugs, setFilteredBugs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);

  // Modal states
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showDetailModal, setShowDetailModal] = useState(false);
  const [selectedBug, setSelectedBug] = useState(null);

  // Create form state
  const [createForm, setCreateForm] = useState({
    title: '',
    description: '',
    severity: 'medium',
    related_review_id: ''
  });
  const [creating, setCreating] = useState(false);

  // Status update form
  const [updateForm, setUpdateForm] = useState({
    status: '',
    resolution_notes: ''
  });
  const [updating, setUpdating] = useState(false);

  // Available options
  const [severities] = useState([
    { value: 'low', label: 'Low', color: 'success' },
    { value: 'medium', label: 'Medium', color: 'warning' },
    { value: 'high', label: 'High', color: 'danger' },
    { value: 'critical', label: 'Critical', color: 'dark' }
  ]);
  const [statuses] = useState([
    { value: 'open', label: 'Open', icon: FaExclamationTriangle, color: 'danger' },
    { value: 'in_progress', label: 'In Progress', icon: FaClock, color: 'warning' },
    { value: 'resolved', label: 'Resolved', icon: FaCheckCircle, color: 'success' },
    { value: 'rejected', label: 'Rejected', icon: FaTimesCircle, color: 'secondary' }
  ]);

  const { user } = useAuth();
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const getAuthToken = () => localStorage.getItem('access_token') || localStorage.getItem('token');

  const fetchBugs = useCallback(async (pageNum = 1) => {
    setLoading(true);
    try {
      const token = getAuthToken();
      const params = new URLSearchParams({
        page: pageNum,
        per_page: 50
      });
      if (statusFilter !== 'all') params.append('status', statusFilter);
      if (severityFilter !== 'all') params.append('severity', severityFilter);

      const response = await axios.get(`${API_BASE_URL}/bugs?${params}`, {
        headers: { Authorization: `Bearer ${token}` }
      });

      setBugs(response.data.bug_reports || []);
      setFilteredBugs(response.data.bug_reports || []);
      setTotal(response.data.total || 0);
      setTotalPages(response.data.pages || 1);
      setPage(pageNum);
    } catch (error) {
      console.error('Error fetching bugs:', error);
      addNotification('Failed to load bug reports', 'danger');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, severityFilter, addNotification]);

  useEffect(() => {
    fetchBugs();
  }, [fetchBugs]);

  useEffect(() => {
    let filtered = bugs;
    if (searchTerm) {
      filtered = filtered.filter(bug =>
        bug.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        bug.description.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }
    setFilteredBugs(filtered);
  }, [searchTerm, bugs]);

  const getSeverityBadge = (severity) => {
    const sev = severities.find(s => s.value === severity);
    return (
      <Badge bg={sev?.color || 'secondary'}>
        {sev?.label || severity}
      </Badge>
    );
  };

  const getStatusBadge = (status) => {
    const st = statuses.find(s => s.value === status);
    const Icon = st?.icon || FaExclamationTriangle;
    return (
      <Badge bg={st?.color || 'secondary'} className="d-flex align-items-center gap-1">
        <Icon size={12} />
        {st?.label || status}
      </Badge>
    );
  };

  const handleCreateBug = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      const token = getAuthToken();
      const payload = {
        title: createForm.title.trim(),
        description: createForm.description.trim(),
        severity: createForm.severity
      };
      if (createForm.related_review_id.trim()) {
        payload.related_review_id = createForm.related_review_id.trim();
      }

      await axios.post(`${API_BASE_URL}/bugs`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      });

      addNotification('Bug report created successfully!', 'success');
      setShowCreateModal(false);
      setCreateForm({ title: '', description: '', severity: 'medium', related_review_id: '' });
      fetchBugs();
    } catch (error) {
      console.error('Error creating bug:', error);
      addNotification(error.response?.data?.error || 'Failed to create bug report', 'danger');
    } finally {
      setCreating(false);
    }
  };

  const handleUpdateStatus = async (e) => {
    e.preventDefault();
    setUpdating(true);
    try {
      const token = getAuthToken();
      const payload = {
        status: updateForm.status
      };
      if (updateForm.resolution_notes.trim()) {
        payload.resolution_notes = updateForm.resolution_notes.trim();
      }

      await axios.put(`${API_BASE_URL}/bugs/${selectedBug.id}/status`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      });

      addNotification('Bug status updated successfully!', 'success');
      setShowDetailModal(false);
      fetchBugs();
    } catch (error) {
      console.error('Error updating bug:', error);
      addNotification(error.response?.data?.error || 'Failed to update bug status', 'danger');
    } finally {
      setUpdating(false);
    }
  };

  const handleDeleteBug = async (bugId) => {
    if (!window.confirm('Are you sure you want to delete this bug report?')) return;

    try {
      const token = getAuthToken();
      await axios.delete(`${API_BASE_URL}/bugs/${bugId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });

      addNotification('Bug report deleted successfully!', 'success');
      setShowDetailModal(false);
      fetchBugs();
    } catch (error) {
      console.error('Error deleting bug:', error);
      addNotification(error.response?.data?.error || 'Failed to delete bug report', 'danger');
    }
  };

  const openDetailModal = (bug) => {
    setSelectedBug(bug);
    setUpdateForm({
      status: bug.status,
      resolution_notes: bug.resolution_notes || ''
    });
    setShowDetailModal(true);
  };

  const canUpdateStatus = () => {
    return user?.role === 'admin' || user?.role === 'developer';
  };

  const canDeleteBug = (bug) => {
    return user?.role === 'admin' || (bug.user_id === user?.id && bug.status === 'open');
  };

  return (
    <Layout>
      <div className="paas-background"></div>

      <Container fluid className="position-relative" style={{ zIndex: 1 }}>
        <Row className="mb-4">
          <Col>
            <div className="d-flex justify-content-between align-items-center">
              <div>
                <h2 className="fw-bold mb-1" style={{ color: 'var(--text-primary)' }}>
                  <FaBug className="me-2 text-danger" />
                  Bug Reports
                </h2>
                <p className="mb-0" style={{ color: 'var(--text-secondary)' }}>
                  {total} bug report{total !== 1 ? 's' : ''} found
                </p>
              </div>
              <Button
                variant="primary"
                className="paas-btn-primary d-flex align-items-center"
                onClick={() => setShowCreateModal(true)}
              >
                <FaPlus className="me-2" />
                Report Bug
              </Button>
            </div>
          </Col>
        </Row>

        {/* Filters */}
        <Card className="mb-4 border-0 shadow-sm" style={{ background: 'var(--card-bg)' }}>
          <Card.Body className="p-3">
            <Row className="g-3">
              <Col md={4}>
                <InputGroup>
                  <InputGroup.Text className="bg-light border-end-0">
                    <FaSearch className="text-muted" />
                  </InputGroup.Text>
                  <Form.Control
                    placeholder="Search bugs..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="border-start-0"
                  />
                </InputGroup>
              </Col>
              <Col md={3}>
                <Form.Select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                >
                  <option value="all">All Statuses</option>
                  {statuses.map(s => (
                    <option key={s.value} value={s.value}>{s.label}</option>
                  ))}
                </Form.Select>
              </Col>
              <Col md={3}>
                <Form.Select
                  value={severityFilter}
                  onChange={(e) => setSeverityFilter(e.target.value)}
                >
                  <option value="all">All Severities</option>
                  {severities.map(s => (
                    <option key={s.value} value={s.value}>{s.label}</option>
                  ))}
                </Form.Select>
              </Col>
              <Col md={2}>
                <Button
                  variant="outline-secondary"
                  className="w-100"
                  onClick={() => {
                    setSearchTerm('');
                    setStatusFilter('all');
                    setSeverityFilter('all');
                  }}
                >
                  <FaFilter className="me-2" />
                  Clear
                </Button>
              </Col>
            </Row>
          </Card.Body>
        </Card>

        {/* Bugs List */}
        {loading ? (
          <div className="text-center py-5">
            <FaSpinner className="fa-spin text-primary mb-3" style={{ fontSize: '2rem' }} />
            <p className="text-muted">Loading bug reports...</p>
          </div>
        ) : filteredBugs.length === 0 ? (
          <Card className="border-0 shadow-sm text-center py-5" style={{ background: 'var(--card-bg)' }}>
            <Card.Body>
              <FaBug className="text-muted mb-3" style={{ fontSize: '3rem' }} />
              <h5 className="text-muted">No bug reports found</h5>
              <p className="text-muted">
                {searchTerm || statusFilter !== 'all' || severityFilter !== 'all'
                  ? 'Try adjusting your filters'
                  : 'Be the first to report a bug'}
              </p>
            </Card.Body>
          </Card>
        ) : (
          <Row className="g-3">
            {filteredBugs.map((bug) => (
              <Col key={bug.id} md={12} lg={6} xl={4}>
                <Card
                  className="h-100 border-0 shadow-sm cursor-pointer hover-shadow"
                  style={{ background: 'var(--card-bg)', cursor: 'pointer' }}
                  onClick={() => openDetailModal(bug)}
                >
                  <Card.Body className="p-3">
                    <div className="d-flex justify-content-between align-items-start mb-2">
                      <div className="flex-grow-1">
                        <h6 className="fw-bold mb-1 text-truncate" style={{ maxWidth: '280px' }}>
                          {bug.title}
                        </h6>
                        <div className="d-flex gap-2 flex-wrap">
                          {getSeverityBadge(bug.severity)}
                          {getStatusBadge(bug.status)}
                        </div>
                      </div>
                    </div>
                    <p className="text-muted small mb-3" style={{
                      display: '-webkit-box',
                      WebkitLineClamp: 2,
                      WebkitBoxOrient: 'vertical',
                      overflow: 'hidden'
                    }}>
                      {bug.description}
                    </p>
                    <div className="d-flex justify-content-between align-items-center text-muted small">
                      <span>
                        <FaCalendar className="me-1" />
                        {new Date(bug.created_at).toLocaleDateString()}
                      </span>
                      {bug.assigned_to && (
                        <span>
                          <FaUser className="me-1" />
                          Assigned
                        </span>
                      )}
                    </div>
                  </Card.Body>
                </Card>
              </Col>
            ))}
          </Row>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="d-flex justify-content-center mt-4">
            <div className="d-flex gap-2">
              <Button
                variant="outline-primary"
                disabled={page === 1}
                onClick={() => fetchBugs(page - 1)}
              >
                Previous
              </Button>
              <span className="d-flex align-items-center px-3">
                Page {page} of {totalPages}
              </span>
              <Button
                variant="outline-primary"
                disabled={page === totalPages}
                onClick={() => fetchBugs(page + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </Container>

      {/* Create Bug Modal */}
      <Modal show={showCreateModal} onHide={() => setShowCreateModal(false)} centered size="lg">
        <Modal.Header closeButton className="border-0">
          <Modal.Title>
            <FaBug className="me-2 text-danger" />
            Report a Bug
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form onSubmit={handleCreateBug}>
            <Form.Group className="mb-3">
              <Form.Label className="fw-semibold">Title *</Form.Label>
              <Form.Control
                type="text"
                placeholder="Brief description of the bug"
                value={createForm.title}
                onChange={(e) => setCreateForm({ ...createForm, title: e.target.value })}
                required
                minLength={3}
                maxLength={200}
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label className="fw-semibold">Severity *</Form.Label>
              <Form.Select
                value={createForm.severity}
                onChange={(e) => setCreateForm({ ...createForm, severity: e.target.value })}
              >
                {severities.map(s => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </Form.Select>
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label className="fw-semibold">Description *</Form.Label>
              <Form.Control
                as="textarea"
                rows={5}
                placeholder="Detailed description of the bug, steps to reproduce, etc."
                value={createForm.description}
                onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })}
                required
                minLength={10}
                maxLength={5000}
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label className="fw-semibold">Related Review ID (Optional)</Form.Label>
              <Form.Control
                type="text"
                placeholder="If this bug is related to a specific code review"
                value={createForm.related_review_id}
                onChange={(e) => setCreateForm({ ...createForm, related_review_id: e.target.value })}
              />
            </Form.Group>
            <div className="d-flex justify-content-end gap-2 mt-4">
              <Button variant="secondary" onClick={() => setShowCreateModal(false)}>
                Cancel
              </Button>
              <Button type="submit" variant="primary" disabled={creating}>
                {creating ? <FaSpinner className="fa-spin me-2" /> : <FaBug className="me-2" />}
                {creating ? 'Submitting...' : 'Submit Bug Report'}
              </Button>
            </div>
          </Form>
        </Modal.Body>
      </Modal>

      {/* Bug Detail Modal */}
      <Modal show={showDetailModal} onHide={() => setShowDetailModal(false)} centered size="lg">
        <Modal.Header closeButton className="border-0">
          <Modal.Title>
            <FaBug className="me-2" />
            Bug Details
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {selectedBug && (
            <div>
              <div className="d-flex justify-content-between align-items-start mb-3">
                <h5 className="fw-bold mb-0">{selectedBug.title}</h5>
                <div className="d-flex gap-2">
                  {getSeverityBadge(selectedBug.severity)}
                  {getStatusBadge(selectedBug.status)}
                </div>
              </div>

              <div className="mb-3">
                <strong>Description:</strong>
                <p className="text-muted mt-1">{selectedBug.description}</p>
              </div>

              <Table size="sm" className="mb-3">
                <tbody>
                  <tr>
                    <td className="fw-semibold" style={{ width: '150px' }}>Status</td>
                    <td>{getStatusBadge(selectedBug.status)}</td>
                  </tr>
                  <tr>
                    <td className="fw-semibold">Severity</td>
                    <td>{getSeverityBadge(selectedBug.severity)}</td>
                  </tr>
                  <tr>
                    <td className="fw-semibold">Reported</td>
                    <td>{new Date(selectedBug.created_at).toLocaleString()}</td>
                  </tr>
                  {selectedBug.related_review_id && (
                    <tr>
                      <td className="fw-semibold">Related Review</td>
                      <td>
                        <a
                          href={`/review/${selectedBug.related_review_id}`}
                          className="text-primary text-decoration-none"
                          onClick={(e) => {
                            e.preventDefault();
                            navigate(`/review/${selectedBug.related_review_id}`);
                          }}
                        >
                          View Review
                        </a>
                      </td>
                    </tr>
                  )}
                  {selectedBug.resolution_notes && (
                    <tr>
                      <td className="fw-semibold">Resolution Notes</td>
                      <td>{selectedBug.resolution_notes}</td>
                    </tr>
                  )}
                </tbody>
              </Table>

              {/* Status Update Form */}
              {canUpdateStatus() && (
                <div className="border-top pt-3">
                  <h6 className="fw-semibold mb-2">Update Status (Admin/Developer)</h6>
                  <Form onSubmit={handleUpdateStatus}>
                    <Row className="g-2 mb-2">
                      <Col md={6}>
                        <Form.Select
                          value={updateForm.status}
                          onChange={(e) => setUpdateForm({ ...updateForm, status: e.target.value })}
                          required
                        >
                          {statuses.map(s => (
                            <option key={s.value} value={s.value}>{s.label}</option>
                          ))}
                        </Form.Select>
                      </Col>
                      <Col md={6}>
                        <Button
                          type="submit"
                          variant="primary"
                          className="w-100"
                          disabled={updating}
                        >
                          {updating ? <FaSpinner className="fa-spin me-2" /> : <FaCheckCircle className="me-2" />}
                          {updating ? 'Updating...' : 'Update Status'}
                        </Button>
                      </Col>
                    </Row>
                    <Form.Control
                      as="textarea"
                      rows={2}
                      placeholder="Resolution notes (optional)"
                      value={updateForm.resolution_notes}
                      onChange={(e) => setUpdateForm({ ...updateForm, resolution_notes: e.target.value })}
                    />
                  </Form>
                </div>
              )}
            </div>
          )}
        </Modal.Body>
        <Modal.Footer className="border-0">
          {canDeleteBug(selectedBug) && (
            <Button
              variant="danger"
              onClick={() => handleDeleteBug(selectedBug?.id)}
              className="me-auto"
            >
              <FaTrash className="me-2" />
              Delete
            </Button>
          )}
          <Button variant="secondary" onClick={() => setShowDetailModal(false)}>
            Close
          </Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default BugReports;
