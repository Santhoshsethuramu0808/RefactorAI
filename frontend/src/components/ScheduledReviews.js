import React, { useState, useEffect, useCallback } from 'react';
import {
  Row, Col, Card, Button, Form, Badge, Modal, Spinner
} from 'react-bootstrap';
import {
  FaClock, FaPlus, FaTrash, FaEdit, FaPlay, FaToggleOn, FaToggleOff,
  FaCalendarAlt, FaHistory
} from 'react-icons/fa';
import Layout from './Layout';
import { useNotifications } from './NotificationSystem';
import { schedulesAPI, clearApiCache } from '../services/api';
import { useNavigate } from 'react-router-dom';

const FREQUENCIES = [
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
  { value: 'monthly', label: 'Monthly' },
];

const LANGUAGES = [
  'python', 'javascript', 'java', 'cpp', 'php', 'html', 'css', 'sql'
];

const REVIEW_TYPES = [
  { value: 'quick', label: 'Quick Review' },
  { value: 'deep', label: 'Deep Review' },
  { value: 'security', label: 'Security Review' },
  { value: 'performance', label: 'Performance Review' },
  { value: 'bugfix', label: 'Bug Fix Review' },
];

const EMPTY_FORM = {
  name: '',
  code: '',
  language: 'python',
  review_type: 'quick',
  frequency: 'daily',
  is_active: true,
};

const FrequencyBadge = ({ freq }) => {
  const colors = { daily: 'primary', weekly: 'info', monthly: 'secondary' };
  return (
    <Badge bg={colors[freq] || 'secondary'} className="text-capitalize">
      {freq}
    </Badge>
  );
};

const ScheduledReviews = () => {
  const { addNotification } = useNotifications();
  const navigate = useNavigate();

  const [schedules, setSchedules] = useState([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(null); // id of schedule being run

  const [showModal, setShowModal] = useState(false);
  const [editingSchedule, setEditingSchedule] = useState(null); // null = create, obj = edit
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(null);

  const fetchSchedules = useCallback(async () => {
    setLoading(true);
    try {
      const res = await schedulesAPI.list();
      setSchedules(res.data.schedules || []);
    } catch {
      addNotification('Failed to load schedules', 'danger');
    } finally {
      setLoading(false);
    }
  }, [addNotification]);

  useEffect(() => { fetchSchedules(); }, [fetchSchedules]);

  const openCreate = () => {
    setEditingSchedule(null);
    setForm(EMPTY_FORM);
    setShowModal(true);
  };

  const openEdit = (s) => {
    setEditingSchedule(s);
    setForm({
      name: s.name,
      code: s.code,
      language: s.language,
      review_type: s.review_type,
      frequency: s.frequency,
      is_active: s.is_active,
    });
    setShowModal(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editingSchedule) {
        await schedulesAPI.update(editingSchedule.id, form);
        addNotification('Schedule updated', 'success');
      } else {
        await schedulesAPI.create(form);
        addNotification('Schedule created', 'success');
      }
      setShowModal(false);
      clearApiCache('/schedules/');
      fetchSchedules();
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to save schedule', 'danger');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this scheduled review? This cannot be undone.')) return;
    setDeleting(id);
    try {
      await schedulesAPI.delete(id);
      clearApiCache('/schedules/');
      setSchedules(prev => prev.filter(s => s.id !== id));
      addNotification('Schedule deleted', 'info');
    } catch {
      addNotification('Failed to delete schedule', 'danger');
    } finally {
      setDeleting(null);
    }
  };

  const handleRunNow = async (id) => {
    setRunning(id);
    try {
      const res = await schedulesAPI.runNow(id);
      if (res.data.skipped) {
        addNotification('Code unchanged — skipping duplicate review. Edit the code to trigger a new review.', 'info');
        setRunning(null);
      } else {
        addNotification('Review started!', 'success');
        navigate(`/review/${res.data.review_id}`);
      }
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to run schedule', 'danger');
      setRunning(null);
    }
  };

  const handleToggle = async (s) => {
    try {
      await schedulesAPI.update(s.id, { is_active: !s.is_active });
      setSchedules(prev => prev.map(x => x.id === s.id ? { ...x, is_active: !s.is_active } : x));
    } catch {
      addNotification('Failed to toggle schedule', 'danger');
    }
  };

  return (
    <Layout>
      <div className="mb-4 d-flex justify-content-between align-items-center flex-wrap gap-3">
        <div>
          <h2 className="fw-bold mb-1 paas-text-gradient">
            <FaClock className="me-2" />Scheduled Reviews
          </h2>
          <p className="text-muted mb-0">Automate recurring code reviews on a schedule</p>
        </div>
        <Button className="paas-btn-primary d-flex align-items-center gap-2" onClick={openCreate}>
          <FaPlus />New Schedule
        </Button>
      </div>

      {loading ? (
        <div className="text-center py-5">
          <Spinner animation="border" variant="primary" />
          <p className="text-muted mt-3">Loading schedules...</p>
        </div>
      ) : schedules.length === 0 ? (
        <div className="paas-card text-center py-5">
          <FaClock size={48} className="text-muted mb-3" />
          <h4>No scheduled reviews yet</h4>
          <p className="text-muted mb-4">Create your first schedule to automate recurring code reviews.</p>
          <Button className="paas-btn-primary" onClick={openCreate}>
            <FaPlus className="me-2" />Create Schedule
          </Button>
        </div>
      ) : (
        <Row className="g-4">
          {schedules.map((s) => (
            <Col key={s.id} lg={4} md={6}>
              <Card className="paas-card h-100 border-0">
                <Card.Body>
                  <div className="d-flex justify-content-between align-items-start mb-3">
                    <div>
                      <h5 className="fw-bold mb-1">{s.name}</h5>
                      <div className="d-flex gap-2 flex-wrap">
                        <FrequencyBadge freq={s.frequency} />
                        <Badge bg="light" text="dark" className="text-uppercase" style={{ fontSize: '0.7rem' }}>
                          {s.language}
                        </Badge>
                        <Badge bg="outline-secondary" className="text-capitalize" style={{ fontSize: '0.7rem', background: 'transparent', border: '1px solid var(--border-color)', color: 'var(--text-muted)' }}>
                          {s.review_type.replace('_', ' ')}
                        </Badge>
                      </div>
                    </div>
                    <button
                      onClick={() => handleToggle(s)}
                      title={s.is_active ? 'Pause schedule' : 'Resume schedule'}
                      style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: s.is_active ? 'var(--success)' : 'var(--text-muted)', fontSize: '1.4rem' }}
                    >
                      {s.is_active ? <FaToggleOn /> : <FaToggleOff />}
                    </button>
                  </div>

                  <div className="mb-3" style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                    <pre style={{ margin: 0, maxHeight: '60px', overflow: 'hidden', fontFamily: 'monospace', whiteSpace: 'pre-wrap', wordBreak: 'break-all', opacity: 0.7, fontSize: '0.78rem' }}>
                      {s.code?.substring(0, 100)}{s.code?.length > 100 ? '...' : ''}
                    </pre>
                  </div>

                  <div className="d-flex gap-3 mb-3" style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    {s.last_run_at && (
                      <span className="d-flex align-items-center gap-1">
                        <FaHistory size={11} />
                        Last: {new Date(s.last_run_at).toLocaleDateString()}
                      </span>
                    )}
                    <span className="d-flex align-items-center gap-1">
                      <FaCalendarAlt size={11} />
                      Next: {new Date(s.next_run_at).toLocaleDateString()}
                    </span>
                    <span>Runs: {s.run_count || 0}</span>
                  </div>

                  <div className="d-flex gap-2 mt-auto">
                    <Button
                      size="sm"
                      className="paas-btn-primary flex-grow-1 d-flex align-items-center justify-content-center gap-1"
                      disabled={running === s.id}
                      onClick={() => handleRunNow(s.id)}
                    >
                      {running === s.id ? <Spinner animation="border" size="sm" /> : <FaPlay size={11} />}
                      Run Now
                    </Button>
                    <Button
                      size="sm"
                      variant="outline-secondary"
                      onClick={() => openEdit(s)}
                      title="Edit"
                    >
                      <FaEdit size={13} />
                    </Button>
                    <Button
                      size="sm"
                      variant="outline-danger"
                      disabled={deleting === s.id}
                      onClick={() => handleDelete(s.id)}
                      title="Delete"
                    >
                      {deleting === s.id ? <Spinner animation="border" size="sm" /> : <FaTrash size={13} />}
                    </Button>
                  </div>
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      )}

      {/* Create / Edit Modal */}
      <Modal
        show={showModal}
        onHide={() => !saving && setShowModal(false)}
        centered
        size="lg"
        contentClassName="paas-card border-0 p-0 overflow-hidden"
      >
        <Modal.Header closeButton className="border-0 px-4 pt-4 pb-0">
          <Modal.Title className="fw-bold text-primary">
            {editingSchedule ? <><FaEdit className="me-2" />Edit Schedule</> : <><FaPlus className="me-2" />New Schedule</>}
          </Modal.Title>
        </Modal.Header>
        <Form onSubmit={handleSave}>
          <Modal.Body className="p-4">
            <Row className="g-3">
              <Col md={6}>
                <Form.Group>
                  <Form.Label className="paas-label">Schedule Name</Form.Label>
                  <Form.Control
                    className="paas-input"
                    value={form.name}
                    onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                    placeholder="e.g. Daily Auth Check"
                    required
                    disabled={saving}
                  />
                </Form.Group>
              </Col>
              <Col md={3}>
                <Form.Group>
                  <Form.Label className="paas-label">Language</Form.Label>
                  <Form.Select className="paas-input" value={form.language} onChange={e => setForm(f => ({ ...f, language: e.target.value }))} disabled={saving}>
                    {LANGUAGES.map(l => <option key={l} value={l}>{l.charAt(0).toUpperCase() + l.slice(1)}</option>)}
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col md={3}>
                <Form.Group>
                  <Form.Label className="paas-label">Frequency</Form.Label>
                  <Form.Select className="paas-input" value={form.frequency} onChange={e => setForm(f => ({ ...f, frequency: e.target.value }))} disabled={saving}>
                    {FREQUENCIES.map(fr => <option key={fr.value} value={fr.value}>{fr.label}</option>)}
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col xs={12}>
                <Form.Group>
                  <Form.Label className="paas-label">Review Type</Form.Label>
                  <Form.Select className="paas-input" value={form.review_type} onChange={e => setForm(f => ({ ...f, review_type: e.target.value }))} disabled={saving}>
                    {REVIEW_TYPES.map(rt => <option key={rt.value} value={rt.value}>{rt.label}</option>)}
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col xs={12}>
                <Form.Group>
                  <Form.Label className="paas-label">Code to Review</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={8}
                    className="paas-input"
                    style={{ fontFamily: 'monospace', fontSize: '0.85rem' }}
                    value={form.code}
                    onChange={e => setForm(f => ({ ...f, code: e.target.value }))}
                    placeholder="Paste the code snippet to review on each run..."
                    required
                    disabled={saving}
                  />
                  <Form.Text className="text-muted">{form.code.length}/10000 characters</Form.Text>
                </Form.Group>
              </Col>
              <Col xs={12}>
                <Form.Check
                  type="switch"
                  id="schedule-active"
                  label="Schedule is active"
                  checked={form.is_active}
                  onChange={e => setForm(f => ({ ...f, is_active: e.target.checked }))}
                  disabled={saving}
                />
              </Col>
            </Row>
          </Modal.Body>
          <Modal.Footer className="border-0 px-4 pb-4 pt-0">
            <Button variant="ghost" onClick={() => setShowModal(false)} disabled={saving}>Cancel</Button>
            <Button type="submit" className="paas-btn-primary" disabled={saving}>
              {saving ? <><Spinner animation="border" size="sm" className="me-2" />Saving...</> : 'Save Schedule'}
            </Button>
          </Modal.Footer>
        </Form>
      </Modal>
    </Layout>
  );
};

export default ScheduledReviews;
