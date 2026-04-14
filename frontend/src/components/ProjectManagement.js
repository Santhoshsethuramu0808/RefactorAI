import React, { useState, useEffect, useCallback } from 'react';
import { Container, Row, Col, Button, Modal, Form, Badge } from 'react-bootstrap';
import {
  FaFolder, FaPlus, FaCalendarAlt, FaChevronRight, FaProjectDiagram,
  FaEdit, FaTrash, FaSearch, FaCode
} from 'react-icons/fa';
import { useNavigate } from 'react-router-dom';
import Layout from './Layout';
import api, { clearApiCache, projectAPI } from '../services/api';
import { LoadingOverlay } from './loading';
import { useNotifications } from './NotificationSystem';

const ProjectManagement = () => {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  // Create modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newProject, setNewProject] = useState({ name: '', description: '' });
  const [creating, setCreating] = useState(false);

  // Edit modal
  const [showEditModal, setShowEditModal] = useState(false);
  const [editingProject, setEditingProject] = useState(null);
  const [editForm, setEditForm] = useState({ name: '', description: '' });
  const [saving, setSaving] = useState(false);

  // Delete modal
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deletingProject, setDeletingProject] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const navigate = useNavigate();
  const { addNotification } = useNotifications();

  const fetchProjects = useCallback(async (clearCache = false) => {
    if (clearCache) clearApiCache('/projects');
    setLoading(true);
    try {
      const response = await api.get('/projects/');
      setProjects(response.data.projects || []);
    } catch (error) {
      console.error('Error fetching projects:', error);
      addNotification('Failed to load projects', 'danger');
    } finally {
      setLoading(false);
    }
  }, [addNotification]);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  /* ── Create ─────────────────────────────────────────────── */
  const handleCreateProject = async (e) => {
    e.preventDefault();
    if (!newProject.name.trim()) return;

    setCreating(true);
    try {
      await api.post('/projects/', newProject);
      addNotification('Project created successfully', 'success');
      setShowCreateModal(false);
      setNewProject({ name: '', description: '' });
      fetchProjects(true);
    } catch (error) {
      console.error('Error creating project:', error);
      addNotification('Failed to create project', 'danger');
    } finally {
      setCreating(false);
    }
  };

  /* ── Edit ───────────────────────────────────────────────── */
  const openEditModal = (e, project) => {
    e.stopPropagation();
    setEditingProject(project);
    setEditForm({ name: project.name, description: project.description || '' });
    setShowEditModal(true);
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    if (!editForm.name.trim() || !editingProject) return;
    setSaving(true);
    try {
      await projectAPI.updateProject(editingProject.id, {
        name: editForm.name.trim(),
        description: editForm.description.trim(),
      });
      addNotification('Project updated successfully', 'success');
      setShowEditModal(false);
      setEditingProject(null);
      fetchProjects(true);
    } catch (error) {
      addNotification(error.response?.data?.error || 'Failed to update project', 'danger');
    } finally {
      setSaving(false);
    }
  };

  /* ── Delete ─────────────────────────────────────────────── */
  const openDeleteModal = (e, project) => {
    e.stopPropagation();
    setDeletingProject(project);
    setShowDeleteModal(true);
  };

  const handleDelete = async () => {
    if (!deletingProject) return;
    setDeleting(true);
    try {
      await projectAPI.deleteProject(deletingProject.id);
      addNotification('Project deleted', 'success');
      setShowDeleteModal(false);
      setDeletingProject(null);
      fetchProjects(true);
    } catch (error) {
      addNotification(error.response?.data?.error || 'Failed to delete project', 'danger');
    } finally {
      setDeleting(false);
    }
  };

  /* ── Filtered list ──────────────────────────────────────── */
  const filteredProjects = projects.filter((p) => {
    if (!searchQuery.trim()) return true;
    return p.name.toLowerCase().includes(searchQuery.trim().toLowerCase());
  });

  return (
    <Layout>
      <LoadingOverlay isLoading={loading} message="Loading projects..." />
      <div className="paas-background"></div>

      <Container fluid className="position-relative" style={{ zIndex: 1, paddingBottom: '3rem' }}>
        {/* ── Page Header ──────────────────────────────────── */}
        <div className="page-hero paas-animate-fade-in d-flex justify-content-between align-items-end mb-4">
          <div>
            <h1 className="fw-bold mb-1 paas-text-gradient">
              <FaFolder className="me-2" />
              Projects
            </h1>
            <p className="mb-0 text-muted" style={{ fontSize: '1.1rem' }}>
              Organize your code reviews into projects and workspaces.
            </p>
          </div>
          <Button
            className="paas-btn-primary d-flex align-items-center"
            onClick={() => setShowCreateModal(true)}
          >
            <FaPlus className="me-2" />
            New Project
          </Button>
        </div>

        {/* ── Search Bar ───────────────────────────────────── */}
        {projects.length > 0 && (
          <div className="mb-4 paas-animate-slide-in" style={{ maxWidth: '400px' }}>
            <div className="position-relative">
              <FaSearch
                style={{
                  position: 'absolute',
                  left: '12px',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  color: 'var(--text-muted)',
                  pointerEvents: 'none',
                  zIndex: 2,
                }}
              />
              <Form.Control
                type="text"
                className="paas-input"
                placeholder="Search projects..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{ paddingLeft: '36px' }}
              />
            </div>
          </div>
        )}

        {/* ── Project Grid ─────────────────────────────────── */}
        <Row className="g-4">
          {filteredProjects.length === 0 && !loading ? (
            <Col xs={12}>
              <div className="paas-card text-center py-5 paas-animate-slide-in">
                <div className="mx-auto mb-4 bg-light rounded-circle d-flex align-items-center justify-content-center" style={{ width: '80px', height: '80px' }}>
                  <FaProjectDiagram size={40} className="text-muted" />
                </div>
                {searchQuery.trim() ? (
                  <>
                    <h3>No projects match "{searchQuery}"</h3>
                    <p className="text-muted mb-4">Try a different search term.</p>
                    <Button variant="outline-secondary" onClick={() => setSearchQuery('')}>
                      Clear Search
                    </Button>
                  </>
                ) : (
                  <>
                    <h3>No projects yet</h3>
                    <p className="text-muted mb-4">Create your first project to start organizing your code reviews.</p>
                    <Button className="paas-btn-primary" onClick={() => setShowCreateModal(true)}>
                      Create Your First Project
                    </Button>
                  </>
                )}
              </div>
            </Col>
          ) : (
            filteredProjects.map((project, index) => (
              <Col key={project.id} lg={4} md={6}>
                <div
                  className="paas-card h-100 paas-animate-slide-in"
                  style={{ animationDelay: `${index * 50}ms`, cursor: 'pointer', position: 'relative' }}
                  onClick={() => navigate(`/projects/${project.id}`)}
                >
                  {/* Top row: folder icon + action buttons */}
                  <div className="d-flex justify-content-between align-items-start mb-3">
                    <div className="paas-nav-icon bg-primary bg-opacity-10 text-primary">
                      <FaFolder />
                    </div>
                    <div className="d-flex align-items-center gap-2" onClick={(e) => e.stopPropagation()}>
                      {/* Review count badge */}
                      {project.review_count != null && (
                        <Badge
                          bg="secondary"
                          className="d-flex align-items-center gap-1"
                          style={{ fontSize: '0.72rem', padding: '4px 8px' }}
                          title={`${project.review_count} review${project.review_count !== 1 ? 's' : ''}`}
                        >
                          <FaCode size={10} />
                          {project.review_count}
                        </Badge>
                      )}
                      {/* Edit button */}
                      <button
                        title="Edit project"
                        onClick={(e) => openEditModal(e, project)}
                        style={{
                          background: 'transparent',
                          border: 'none',
                          cursor: 'pointer',
                          color: 'var(--text-muted)',
                          padding: '4px',
                          borderRadius: '6px',
                          display: 'flex',
                          alignItems: 'center',
                          transition: 'color 0.15s',
                        }}
                        onMouseEnter={(e) => (e.currentTarget.style.color = 'var(--primary)')}
                        onMouseLeave={(e) => (e.currentTarget.style.color = 'var(--text-muted)')}
                      >
                        <FaEdit size={14} />
                      </button>
                      {/* Delete button */}
                      <button
                        title="Delete project"
                        onClick={(e) => openDeleteModal(e, project)}
                        style={{
                          background: 'transparent',
                          border: 'none',
                          cursor: 'pointer',
                          color: 'var(--text-muted)',
                          padding: '4px',
                          borderRadius: '6px',
                          display: 'flex',
                          alignItems: 'center',
                          transition: 'color 0.15s',
                        }}
                        onMouseEnter={(e) => (e.currentTarget.style.color = '#ef4444')}
                        onMouseLeave={(e) => (e.currentTarget.style.color = 'var(--text-muted)')}
                      >
                        <FaTrash size={13} />
                      </button>
                    </div>
                  </div>

                  <h4 className="fw-bold mb-2">{project.name}</h4>
                  <p className="text-muted small mb-4 line-clamp-2">
                    {project.description || 'No description provided.'}
                  </p>
                  <div className="d-flex justify-content-between align-items-center mt-auto pt-3 border-top">
                    <div className="d-flex align-items-center text-muted small">
                      <FaCalendarAlt className="me-2" />
                      {new Date(project.created_at).toLocaleDateString()}
                    </div>
                    <FaChevronRight className="text-primary opacity-50" />
                  </div>
                </div>
              </Col>
            ))
          )}
        </Row>
      </Container>

      {/* ── Create Project Modal ─────────────────────────────── */}
      <Modal
        show={showCreateModal}
        onHide={() => !creating && setShowCreateModal(false)}
        centered
        contentClassName="paas-card border-0 p-0 overflow-hidden"
      >
        <Modal.Header closeButton className="border-0 px-4 pt-4 pb-0">
          <Modal.Title className="fw-bold text-primary">Create New Project</Modal.Title>
        </Modal.Header>
        <Form onSubmit={handleCreateProject}>
          <Modal.Body className="p-4">
            <Form.Group className="mb-4">
              <Form.Label className="paas-label">Project Name</Form.Label>
              <Form.Control
                type="text"
                className="paas-input"
                placeholder="e.g. Mobile App Backend"
                value={newProject.name}
                onChange={(e) => setNewProject({ ...newProject, name: e.target.value })}
                required
                disabled={creating}
                autoFocus
              />
            </Form.Group>
            <Form.Group className="mb-0">
              <Form.Label className="paas-label">Description (Optional)</Form.Label>
              <Form.Control
                as="textarea"
                rows={3}
                className="paas-input"
                placeholder="What is this project about?"
                value={newProject.description}
                onChange={(e) => setNewProject({ ...newProject, description: e.target.value })}
                disabled={creating}
              />
            </Form.Group>
          </Modal.Body>
          <Modal.Footer className="border-0 px-4 pb-4 pt-0">
            <Button variant="ghost" onClick={() => setShowCreateModal(false)} disabled={creating}>
              Cancel
            </Button>
            <Button type="submit" className="paas-btn-primary" disabled={creating}>
              {creating ? 'Creating...' : 'Create Project'}
            </Button>
          </Modal.Footer>
        </Form>
      </Modal>

      {/* ── Edit Project Modal ───────────────────────────────── */}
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
            Are you sure you want to delete <strong>{deletingProject?.name}</strong>? This action cannot be undone.
          </p>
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

export default ProjectManagement;
