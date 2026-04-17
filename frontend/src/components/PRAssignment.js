import React, { useState, useEffect, useCallback } from 'react';
import {
  Row, Col, Card, Button, Form, Badge, Table, Modal, Spinner, Alert
} from 'react-bootstrap';
import {
  FaCodeBranch, FaPlus, FaTrash, FaEdit, FaSearch, FaCheck
} from 'react-icons/fa';
import Layout from './Layout';
import { useNotifications } from './NotificationSystem';
import { prAssignmentAPI } from '../services/api';

const REVIEW_TYPES = [
  { value: 'quick', label: 'Quick Review' },
  { value: 'deep', label: 'Deep Review' },
  { value: 'security', label: 'Security Review' },
  { value: 'performance', label: 'Performance Review' },
  { value: 'bugfix', label: 'Bug Fix Review' },
];

const EMPTY_FORM = {
  name: '',
  path_pattern: '',
  review_type: 'quick',
  assignee_email: '',
  is_active: true,
};

const PRAssignment = () => {
  const { addNotification } = useNotifications();

  const [rules, setRules] = useState([]);
  const [loading, setLoading] = useState(true);

  const [showModal, setShowModal] = useState(false);
  const [editingRule, setEditingRule] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(null);

  // Preview
  const [previewPaths, setPreviewPaths] = useState('');
  const [previewResults, setPreviewResults] = useState(null);
  const [previewing, setPreviewing] = useState(false);

  const fetchRules = useCallback(async () => {
    setLoading(true);
    try {
      const res = await prAssignmentAPI.listRules();
      setRules(res.data.rules || []);
    } catch {
      addNotification('Failed to load rules', 'danger');
    } finally {
      setLoading(false);
    }
  }, [addNotification]);

  useEffect(() => { fetchRules(); }, [fetchRules]);

  const openCreate = () => {
    setEditingRule(null);
    setForm(EMPTY_FORM);
    setShowModal(true);
  };

  const openEdit = (r) => {
    setEditingRule(r);
    setForm({
      name: r.name,
      path_pattern: r.path_pattern,
      review_type: r.review_type,
      assignee_email: r.assignee_email || '',
      is_active: r.is_active,
    });
    setShowModal(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = { ...form, assignee_email: form.assignee_email.trim() || null };
      if (editingRule) {
        await prAssignmentAPI.updateRule(editingRule.id, payload);
        addNotification('Rule updated', 'success');
      } else {
        await prAssignmentAPI.createRule(payload);
        addNotification('Rule created', 'success');
      }
      setShowModal(false);
      fetchRules();
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to save rule', 'danger');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this assignment rule? This cannot be undone.')) return;
    setDeleting(id);
    try {
      await prAssignmentAPI.deleteRule(id);
      setRules(prev => prev.filter(r => r.id !== id));
      addNotification('Rule deleted', 'info');
    } catch (err) {
      if (err.response?.status === 404) {
        // Rule no longer exists in DB — re-sync state from server
        fetchRules();
      } else {
        addNotification('Failed to delete rule', 'danger');
      }
    } finally {
      setDeleting(null);
    }
  };

  const handlePreview = async () => {
    const paths = previewPaths.split('\n').map(p => p.trim()).filter(Boolean);
    if (!paths.length) return;
    setPreviewing(true);
    try {
      const res = await prAssignmentAPI.preview(paths);
      setPreviewResults(res.data.matches || []);
    } catch {
      addNotification('Failed to preview', 'danger');
    } finally {
      setPreviewing(false);
    }
  };

  return (
    <Layout>
      <div className="mb-4 d-flex justify-content-between align-items-center flex-wrap gap-3">
        <div>
          <h2 className="fw-bold mb-1 paas-text-gradient">
            <FaCodeBranch className="me-2" />PR Auto-Assignment Rules
          </h2>
          <p className="text-muted mb-0">Automatically assign review types based on file path patterns</p>
        </div>
        <Button className="paas-btn-primary d-flex align-items-center gap-2" onClick={openCreate}>
          <FaPlus />New Rule
        </Button>
      </div>

      <Row className="g-4">
        {/* Rules List */}
        <Col lg={8}>
          <Card className="paas-card border-0">
            <Card.Header className="border-0 d-flex justify-content-between align-items-center">
              <h5 className="mb-0">Assignment Rules</h5>
              <Badge bg="primary">{rules.filter(r => r.is_active).length} Active</Badge>
            </Card.Header>
            <Card.Body>
              {loading ? (
                <div className="text-center py-4"><Spinner animation="border" variant="primary" /></div>
              ) : rules.length === 0 ? (
                <div className="text-center py-4">
                  <FaCodeBranch size={36} className="text-muted mb-3" />
                  <p className="text-muted mb-3">No assignment rules yet. Create your first rule.</p>
                  <Button className="paas-btn-primary" onClick={openCreate}><FaPlus className="me-2" />Create Rule</Button>
                </div>
              ) : (
                <Table hover responsive style={{ color: 'var(--text-primary)' }} className="mb-0">
                  <thead>
                    <tr style={{ fontSize: '0.78rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                      <th>Name</th>
                      <th>Path Pattern</th>
                      <th>Review Type</th>
                      <th>Assignee</th>
                      <th>Status</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rules.map(r => (
                      <tr key={r.id} style={{ borderColor: 'var(--border-color, rgba(255,255,255,0.07))' }}>
                        <td style={{ fontWeight: 600 }}>{r.name}</td>
                        <td><code style={{ fontSize: '0.8rem', color: 'var(--primary)' }}>{r.path_pattern}</code></td>
                        <td><span className="text-capitalize">{r.review_type}</span></td>
                        <td style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{r.assignee_email || '—'}</td>
                        <td>
                          <Badge bg={r.is_active ? 'success' : 'secondary'}>
                            {r.is_active ? 'Active' : 'Inactive'}
                          </Badge>
                        </td>
                        <td>
                          <div className="d-flex gap-1">
                            <Button size="sm" variant="outline-secondary" onClick={() => openEdit(r)} title="Edit"><FaEdit size={12} /></Button>
                            <Button size="sm" variant="outline-danger" disabled={deleting === r.id} onClick={() => handleDelete(r.id)} title="Delete">
                              {deleting === r.id ? <Spinner animation="border" size="sm" /> : <FaTrash size={12} />}
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              )}
            </Card.Body>
          </Card>
        </Col>

        {/* Preview Panel */}
        <Col lg={4}>
          <Card className="paas-card border-0">
            <Card.Header className="border-0">
              <h5 className="mb-0"><FaSearch className="me-2" />Test Rules</h5>
            </Card.Header>
            <Card.Body>
              <p className="text-muted small mb-3">Enter file paths (one per line) to see which rules would apply.</p>
              <Form.Control
                as="textarea"
                rows={5}
                className="paas-input mb-3"
                style={{ fontFamily: 'monospace', fontSize: '0.82rem' }}
                placeholder={`src/auth/login.py\nsrc/payments/stripe.js\ntests/unit/test_api.py`}
                value={previewPaths}
                onChange={e => setPreviewPaths(e.target.value)}
              />
              <Button
                className="paas-btn-primary w-100"
                disabled={previewing || !previewPaths.trim()}
                onClick={handlePreview}
              >
                {previewing ? <Spinner animation="border" size="sm" /> : <><FaSearch className="me-2" />Test Paths</>}
              </Button>

              {previewResults !== null && (
                <div className="mt-3">
                  {previewResults.length === 0 ? (
                    <Alert variant="warning" className="py-2 mb-0">No rules matched these paths</Alert>
                  ) : (
                    <div className="d-flex flex-column gap-2">
                      {previewResults.map((m, i) => (
                        <div key={i} className="p-2 rounded" style={{ background: 'var(--surface-high, rgba(99,102,241,0.08))', fontSize: '0.82rem' }}>
                          <div className="d-flex align-items-center gap-1 mb-1">
                            <FaCheck style={{ color: 'var(--success)' }} size={11} />
                            <code style={{ color: 'var(--primary)', fontSize: '0.78rem' }}>{m.file_path}</code>
                          </div>
                          <div style={{ color: 'var(--text-muted)' }}>
                            Rule: <strong>{m.matched_rule_name}</strong> → {m.review_type}
                            {m.assignee_email && <> → {m.assignee_email}</>}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </Card.Body>
          </Card>

          <Card className="paas-card border-0 mt-4">
            <Card.Header className="border-0">
              <h5 className="mb-0">Pattern Examples</h5>
            </Card.Header>
            <Card.Body>
              <ul className="mb-0 small text-muted ps-3">
                <li><code>src/auth/**</code> — all files under auth/</li>
                <li><code>**/*.test.js</code> — all JS test files</li>
                <li><code>backend/routes/*.py</code> — route files</li>
                <li><code>**/migrations/**</code> — database migrations</li>
              </ul>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Create/Edit Modal */}
      <Modal
        show={showModal}
        onHide={() => !saving && setShowModal(false)}
        centered
        contentClassName="paas-card border-0 p-0 overflow-hidden"
      >
        <Modal.Header closeButton className="border-0 px-4 pt-4 pb-0">
          <Modal.Title className="fw-bold text-primary">
            {editingRule ? 'Edit Rule' : 'New Assignment Rule'}
          </Modal.Title>
        </Modal.Header>
        <Form onSubmit={handleSave}>
          <Modal.Body className="p-4">
            <Form.Group className="mb-3">
              <Form.Label className="paas-label">Rule Name</Form.Label>
              <Form.Control
                className="paas-input"
                value={form.name}
                onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                placeholder="e.g. Auth Module Security Review"
                required
                disabled={saving}
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label className="paas-label">File Path Pattern</Form.Label>
              <Form.Control
                className="paas-input"
                style={{ fontFamily: 'monospace' }}
                value={form.path_pattern}
                onChange={e => setForm(f => ({ ...f, path_pattern: e.target.value }))}
                placeholder="e.g. src/auth/**"
                required
                disabled={saving}
              />
              <Form.Text className="text-muted">Uses glob matching (*, **, ?)</Form.Text>
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label className="paas-label">Auto-Apply Review Type</Form.Label>
              <Form.Select
                className="paas-input"
                value={form.review_type}
                onChange={e => setForm(f => ({ ...f, review_type: e.target.value }))}
                disabled={saving}
              >
                {REVIEW_TYPES.map(rt => <option key={rt.value} value={rt.value}>{rt.label}</option>)}
              </Form.Select>
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label className="paas-label">Assignee Email (Optional)</Form.Label>
              <Form.Control
                type="email"
                className="paas-input"
                value={form.assignee_email}
                onChange={e => setForm(f => ({ ...f, assignee_email: e.target.value }))}
                placeholder="reviewer@example.com"
                disabled={saving}
              />
            </Form.Group>
            <Form.Check
              type="switch"
              id="rule-active"
              label="Rule is active"
              checked={form.is_active}
              onChange={e => setForm(f => ({ ...f, is_active: e.target.checked }))}
              disabled={saving}
            />
          </Modal.Body>
          <Modal.Footer className="border-0 px-4 pb-4 pt-0">
            <Button variant="ghost" onClick={() => setShowModal(false)} disabled={saving}>Cancel</Button>
            <Button type="submit" className="paas-btn-primary" disabled={saving}>
              {saving ? <Spinner animation="border" size="sm" /> : 'Save Rule'}
            </Button>
          </Modal.Footer>
        </Form>
      </Modal>
    </Layout>
  );
};

export default PRAssignment;
