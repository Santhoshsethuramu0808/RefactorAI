import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Container, Row, Col, Button, Modal, Form, Badge, Table } from 'react-bootstrap';
import {
  FaArrowLeft, FaEdit, FaTrash, FaFolder, FaCode, FaPlus, FaCalendarAlt, FaChevronLeft, FaChevronRight
} from 'react-icons/fa';
import Layout from './Layout';
import { LoadingOverlay } from './loading';
import { useNotifications } from './NotificationSystem';
import { projectAPI } from '../services/api';

const STATUS_VARIANTS = {
  completed: 'success',
  processing: 'warning',
  failed: 'danger',
  pending: 'secondary',
};

const StatusBadge = ({ status }) => {
  const variant = STATUS_VARIANTS[status] || 'secondary';
  return (
    <Badge bg={variant} className="text-capitalize">
      {status || 'unknown'}
    </Badge>
  );
};

const ProjectDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const [project, setProject] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [reviewsLoading, setReviewsLoading] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalReviews, setTotalReviews] = useState(0);

  // Edit modal state
  const [showEditModal, setShowEditModal] = useState(false);
  const [editForm, setEditForm] = useState({ name: '', description: '' });
  const [saving, setSaving] = useState(false);

  // Delete modal state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const fetchProject = useCallback(async () => {
    try {
      const res = await projectAPI.getProject(id);
      setProject(res.data);
      setEditForm({ name: res.data.name, description: res.data.description || '' });
    } catch (err) {
      addNotification('Failed to load project', 'danger');
    }
  }, [id, addNotification]);

  const fetchReviews = useCallback(async (page = 1) => {
    setReviewsLoading(true);
    try {
      const res = await projectAPI.getProjectReviews(id, page, 10);
      const data = res.data;
      setReviews(data.reviews || []);
      setTotalPages(data.pages || 1);
      setTotalReviews(data.total || 0);
      setCurrentPage(data.current_page || page);
    } catch (err) {
      addNotification('Failed to load reviews', 'danger');
    } finally {
      setReviewsLoading(false);
    }
  }, [id, addNotification]);

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      await Promise.all([fetchProject(), fetchReviews(1)]);
      setLoading(false);
    };
    init();
  }, [fetchProject, fetchReviews]);

  const handlePageChange = (page) => {
    if (page < 1 || page > totalPages) return;
    fetchReviews(page);
  };

  /* ── Edit ───────────────────────────────────────────────── */
  const handleEditSubmit = async (e) => {
    e.preventDefault();
    if (!editForm.name.trim()) return;
    setSaving(true);
    try {
      await projectAPI.updateProject(id, { name: editForm.name.trim(), description: editForm.description.trim() });
      addNotification('Project updated successfully', 'success');
      setShowEditModal(false);
      fetchProject();
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to update project', 'danger');
    } finally {
      setSaving(false);
    }
  };

  /* ── Delete ─────────────────────────────────────────────── */
  const handleDelete = async () => {
    setDeleting(true);
    try {
      await projectAPI.deleteProject(id);
      addNotification('Project deleted', 'success');
      navigate('/projects');
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to delete project', 'danger');
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <Layout>
        <LoadingOverlay isLoading={true} message="Loading project..." />
        <Container fluid className="py-4">
          {[1, 2, 3].map(i => (
            <div key={i} className="paas-skeleton mb-3" style={{ height: '60px', borderRadius: '8px' }} />
          ))}
        </Container>
      </Layout>
    );
  }

  if (!project) {
    return (
      <Layout>
        <Container fluid className="py-4">
          <div className="paas-card text-center py-5">
            <FaFolder size={48} className="text-muted mb-3" />
            <h4>Project not found</h4>
            <Button className="paas-btn-primary mt-3" onClick={() => navigate('/projects')}>
              <FaArrowLeft className="me-2" />Back to Projects
            </Button>
          </div>
        </Container>
      </Layout>
    );
  }

  return (
    <Layout>
      <LoadingOverlay isLoading={reviewsLoading} message="Loading reviews..." />
      <div className="paas-background" />

      <Container fluid className="position-relative paas-animate-fade-in" style={{ zIndex: 1, paddingBottom: '3rem' }}>

        {/* ── Back + Actions ─────────────────────────────────── */}
        <div className="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
          <Button
            variant="ghost"
            className="paas-btn d-flex align-items-center gap-2"
            style={{ color: 'var(--text-muted)', background: 'transparent', border: 'none' }}
            onClick={() => navigate('/projects')}
          >
            <FaArrowLeft />
            <span>Back to Projects</span>
          </Button>
          <div className="d-flex gap-2">
            <Button
              className="paas-btn d-flex align-items-center gap-2"
              style={{
                background: 'var(--surface-high, rgba(255,255,255,0.07))',
                border: '1px solid var(--border-color, rgba(255,255,255,0.12))',
                color: 'var(--text-primary)',
              }}
              onClick={() => setShowEditModal(true)}
            >
              <FaEdit />
              Edit
            </Button>
            <Button
              className="d-flex align-items-center gap-2"
              style={{
                background: 'rgba(239,68,68,0.12)',
                border: '1px solid rgba(239,68,68,0.3)',
                color: '#ef4444',
                borderRadius: 'var(--radius-md, 8px)',
              }}
              onClick={() => setShowDeleteModal(true)}
            >
              <FaTrash />
              Delete
            </Button>
          </div>
        </div>

        {/* ── Project Header ──────────────────────────────────── */}
        <div className="page-hero paas-animate-slide-in mb-4">
          <div className="d-flex align-items-start gap-4">
            <div className="paas-nav-icon bg-primary bg-opacity-10 text-primary" style={{ width: '56px', height: '56px', flexShrink: 0 }}>
              <FaFolder size={24} />
            </div>
            <div>
              <h1 className="fw-bold mb-1 paas-text-gradient">{project.name}</h1>
              {project.description && (
                <p className="text-muted mb-2" style={{ fontSize: '1.05rem', maxWidth: '700px' }}>
                  {project.description}
                </p>
              )}
              <div className="d-flex gap-4 flex-wrap" style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                <span className="d-flex align-items-center gap-1">
                  <FaCalendarAlt />
                  Created {new Date(project.created_at).toLocaleDateString()}
                </span>
                {project.updated_at && project.updated_at !== project.created_at && (
                  <span className="d-flex align-items-center gap-1">
                    <FaCalendarAlt />
                    Updated {new Date(project.updated_at).toLocaleDateString()}
                  </span>
                )}
                <span className="d-flex align-items-center gap-1">
                  <FaCode />
                  {totalReviews} review{totalReviews !== 1 ? 's' : ''}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* ── Reviews Section ─────────────────────────────────── */}
        <div className="paas-card paas-animate-slide-in" style={{ animationDelay: '80ms' }}>
          <div className="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
            <h4 className="fw-bold mb-0 d-flex align-items-center gap-2">
              <FaCode style={{ color: 'var(--primary)' }} />
              Reviews
              <Badge bg="primary" className="paas-badge ms-1">{totalReviews}</Badge>
            </h4>
            <Button
              className="paas-btn-primary d-flex align-items-center gap-2"
              onClick={() => navigate(`/editor?projectId=${id}`)}
            >
              <FaPlus />
              New Review
            </Button>
          </div>

          {reviews.length === 0 ? (
            <div className="text-center py-5">
              <div className="mx-auto mb-4 rounded-circle d-flex align-items-center justify-content-center bg-light"
                style={{ width: '80px', height: '80px' }}>
                <FaCode size={36} className="text-muted" />
              </div>
              <h5 className="mb-2">No reviews yet</h5>
              <p className="text-muted mb-4">Submit your first code review for this project.</p>
              <Button
                className="paas-btn-primary"
                onClick={() => navigate(`/editor?projectId=${id}`)}
              >
                <FaPlus className="me-2" />Submit Code for Review
              </Button>
            </div>
          ) : (
            <>
              {/* Desktop table */}
              <div className="d-none d-md-block">
                <Table hover responsive className="mb-0" style={{ color: 'var(--text-primary)' }}>
                  <thead>
                    <tr style={{ borderColor: 'var(--border-color, rgba(255,255,255,0.1))' }}>
                      <th style={{ color: 'var(--text-muted)', fontWeight: 600, fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Filename</th>
                      <th style={{ color: 'var(--text-muted)', fontWeight: 600, fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Language</th>
                      <th style={{ color: 'var(--text-muted)', fontWeight: 600, fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Type</th>
                      <th style={{ color: 'var(--text-muted)', fontWeight: 600, fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Status</th>
                      <th style={{ color: 'var(--text-muted)', fontWeight: 600, fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Score</th>
                      <th style={{ color: 'var(--text-muted)', fontWeight: 600, fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Date</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {reviews.map((review) => (
                      <tr
                        key={review.id}
                        style={{ borderColor: 'var(--border-color, rgba(255,255,255,0.07))', cursor: 'pointer' }}
                        onClick={() => navigate(`/review/${review.id}`)}
                      >
                        <td style={{ fontWeight: 600, maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {review.filename || 'Untitled'}
                        </td>
                        <td>
                          <span style={{
                            background: 'var(--primary-alpha, rgba(99,102,241,0.12))',
                            color: 'var(--primary)',
                            padding: '2px 8px',
                            borderRadius: '6px',
                            fontSize: '0.75rem',
                            fontWeight: 700,
                            textTransform: 'uppercase',
                          }}>
                            {review.language || 'N/A'}
                          </span>
                        </td>
                        <td style={{ textTransform: 'capitalize', color: 'var(--text-secondary)' }}>
                          {review.review_type || '—'}
                        </td>
                        <td>
                          <StatusBadge status={review.status} />
                        </td>
                        <td style={{ fontWeight: 700 }}>
                          {review.overall_score != null ? (
                            <span style={{
                              color: review.overall_score >= 80
                                ? 'var(--success)'
                                : review.overall_score >= 60
                                ? 'var(--warning)'
                                : 'var(--danger)'
                            }}>
                              {review.overall_score}%
                            </span>
                          ) : (
                            <span style={{ color: 'var(--text-muted)' }}>—</span>
                          )}
                        </td>
                        <td style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                          {new Date(review.created_at).toLocaleDateString()}
                        </td>
                        <td onClick={(e) => e.stopPropagation()}>
                          <Button
                            size="sm"
                            className="paas-btn-primary"
                            style={{ padding: '3px 12px', fontSize: '0.8rem' }}
                            onClick={() => navigate(`/review/${review.id}`)}
                          >
                            View
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              </div>

              {/* Mobile cards */}
              <div className="d-md-none d-flex flex-column gap-3">
                {reviews.map((review) => (
                  <div
                    key={review.id}
                    className="paas-card"
                    style={{ cursor: 'pointer', background: 'var(--surface-high, rgba(255,255,255,0.05))' }}
                    onClick={() => navigate(`/review/${review.id}`)}
                  >
                    <div className="d-flex justify-content-between align-items-start mb-2">
                      <span style={{ fontWeight: 700 }}>{review.filename || 'Untitled'}</span>
                      <StatusBadge status={review.status} />
                    </div>
                    <div className="d-flex gap-2 flex-wrap" style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      <span>{review.language?.toUpperCase() || 'N/A'}</span>
                      <span>•</span>
                      <span className="text-capitalize">{review.review_type || '—'}</span>
                      {review.overall_score != null && (
                        <>
                          <span>•</span>
                          <span style={{ fontWeight: 700, color: 'var(--primary)' }}>{review.overall_score}%</span>
                        </>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {/* ── Pagination ──────────────────────────────────── */}
              {totalPages > 1 && (
                <div className="d-flex justify-content-between align-items-center mt-4 flex-wrap gap-3">
                  <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                    Page {currentPage} of {totalPages} ({totalReviews} total)
                  </span>
                  <div className="d-flex gap-2">
                    <Button
                      size="sm"
                      disabled={currentPage <= 1}
                      style={{
                        background: 'var(--surface-high, rgba(255,255,255,0.07))',
                        border: '1px solid var(--border-color, rgba(255,255,255,0.12))',
                        color: 'var(--text-primary)',
                        borderRadius: '8px',
                      }}
                      onClick={() => handlePageChange(currentPage - 1)}
                    >
                      <FaChevronLeft size={12} className="me-1" />Prev
                    </Button>
                    <Button
                      size="sm"
                      disabled={currentPage >= totalPages}
                      style={{
                        background: 'var(--surface-high, rgba(255,255,255,0.07))',
                        border: '1px solid var(--border-color, rgba(255,255,255,0.12))',
                        color: 'var(--text-primary)',
                        borderRadius: '8px',
                      }}
                      onClick={() => handlePageChange(currentPage + 1)}
                    >
                      Next<FaChevronRight size={12} className="ms-1" />
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </Container>

      {/* ── Edit Modal ──────────────────────────────────────── */}
      <Modal
        show={showEditModal}
        onHide={() => !saving && setShowEditModal(false)}
        centered
        contentClassName="paas-card border-0 p-0 overflow-hidden"
      >
        <Modal.Header closeButton className="border-0 px-4 pt-4 pb-0">
          <Modal.Title className="fw-bold text-primary">
            <FaEdit className="me-2" />Edit Project
          </Modal.Title>
        </Modal.Header>
        <Form onSubmit={handleEditSubmit}>
          <Modal.Body className="p-4">
            <Form.Group className="mb-4">
              <Form.Label className="paas-label">Project Name</Form.Label>
              <Form.Control
                type="text"
                className="paas-input"
                placeholder="Project name"
                value={editForm.name}
                onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                required
                disabled={saving}
                autoFocus
              />
            </Form.Group>
            <Form.Group>
              <Form.Label className="paas-label">Description (Optional)</Form.Label>
              <Form.Control
                as="textarea"
                rows={3}
                className="paas-input"
                placeholder="What is this project about?"
                value={editForm.description}
                onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
                disabled={saving}
              />
            </Form.Group>
          </Modal.Body>
          <Modal.Footer className="border-0 px-4 pb-4 pt-0">
            <Button variant="ghost" onClick={() => setShowEditModal(false)} disabled={saving}>
              Cancel
            </Button>
            <Button type="submit" className="paas-btn-primary" disabled={saving}>
              {saving ? 'Saving...' : 'Save Changes'}
            </Button>
          </Modal.Footer>
        </Form>
      </Modal>

      {/* ── Delete Confirmation Modal ────────────────────────── */}
      <Modal
        show={showDeleteModal}
        onHide={() => !deleting && setShowDeleteModal(false)}
        centered
        contentClassName="paas-card border-0 p-0 overflow-hidden"
      >
        <Modal.Header closeButton className="border-0 px-4 pt-4 pb-0">
          <Modal.Title className="fw-bold" style={{ color: '#ef4444' }}>
            <FaTrash className="me-2" />Delete Project
          </Modal.Title>
        </Modal.Header>
        <Modal.Body className="p-4">
          <p style={{ color: 'var(--text-primary)' }}>
            Are you sure you want to delete <strong>{project?.name}</strong>? This action cannot be undone.
          </p>
          {totalReviews > 0 && (
            <p style={{ color: 'var(--warning)', fontSize: '0.9rem' }}>
              This project has <strong>{totalReviews} review{totalReviews !== 1 ? 's' : ''}</strong> that will also be affected.
            </p>
          )}
        </Modal.Body>
        <Modal.Footer className="border-0 px-4 pb-4 pt-0">
          <Button variant="ghost" onClick={() => setShowDeleteModal(false)} disabled={deleting}>
            Cancel
          </Button>
          <Button
            disabled={deleting}
            style={{
              background: 'rgba(239,68,68,0.15)',
              border: '1px solid rgba(239,68,68,0.4)',
              color: '#ef4444',
              borderRadius: 'var(--radius-md, 8px)',
            }}
            onClick={handleDelete}
          >
            {deleting ? 'Deleting...' : 'Delete Project'}
          </Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default ProjectDetail;
