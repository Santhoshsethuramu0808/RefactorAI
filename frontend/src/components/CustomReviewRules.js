import React, { useState, useEffect, useCallback } from 'react';
import { Row, Col, Card, Button, Form, Badge, ListGroup, Alert, Spinner } from 'react-bootstrap';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import { FaPlus, FaTrash, FaLightbulb, FaFolder, FaUserFriends, FaCheck } from 'react-icons/fa';
import { rulesAPI } from '../services/api';

const CustomReviewRules = () => {
  const { addNotification } = useNotifications();

  const [rules, setRules] = useState([]);
  const [loadingRules, setLoadingRules] = useState(true);
  const [togglingId, setTogglingId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [newRule, setNewRule] = useState({
    name: '',
    description: '',
    severity: 'medium',
    category: 'style',
    enabled: true,
  });

  const categories = [
    { value: 'style', label: 'Style Guide' },
    { value: 'security', label: 'Security' },
    { value: 'performance', label: 'Performance' },
    { value: 'best-practices', label: 'Best Practices' },
    { value: 'architecture', label: 'Architecture' },
  ];

  const severities = [
    { value: 'low', label: 'Low', color: 'success' },
    { value: 'medium', label: 'Medium', color: 'warning' },
    { value: 'high', label: 'High', color: 'danger' },
    { value: 'critical', label: 'Critical', color: 'danger' },
  ];

  const getSeverityColor = (severity) => {
    const sev = severities.find((s) => s.value === severity);
    return sev ? sev.color : 'secondary';
  };

  /* ── Fetch ──────────────────────────────────────────────── */
  const fetchRules = useCallback(async () => {
    setLoadingRules(true);
    try {
      const res = await rulesAPI.getRules();
      setRules(res.data.rules || []);
    } catch (err) {
      addNotification('Failed to load rules', 'danger');
    } finally {
      setLoadingRules(false);
    }
  }, [addNotification]);

  useEffect(() => {
    fetchRules();
  }, [fetchRules]);

  /* ── Add ────────────────────────────────────────────────── */
  const addRule = async () => {
    if (!newRule.name.trim() || !newRule.description.trim()) {
      addNotification('Please fill in both name and description', 'danger');
      return;
    }
    setSubmitting(true);
    try {
      const res = await rulesAPI.createRule({
        name: newRule.name.trim(),
        description: newRule.description.trim(),
        category: newRule.category,
        severity: newRule.severity,
        enabled: newRule.enabled,
      });
      setRules((prev) => [...prev, res.data.rule]);
      setNewRule({ name: '', description: '', severity: 'medium', category: 'style', enabled: true });
      addNotification('Custom rule added successfully!', 'success');
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to add rule', 'danger');
    } finally {
      setSubmitting(false);
    }
  };

  /* ── Toggle ─────────────────────────────────────────────── */
  const toggleRule = async (id) => {
    const rule = rules.find((r) => r.id === id);
    if (!rule) return;
    setTogglingId(id);
    try {
      const res = await rulesAPI.updateRule(id, { enabled: !rule.enabled });
      setRules((prev) => prev.map((r) => (r.id === id ? { ...r, ...res.data.rule } : r)));
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to update rule', 'danger');
    } finally {
      setTogglingId(null);
    }
  };

  /* ── Delete ─────────────────────────────────────────────── */
  const deleteRule = async (id) => {
    setDeletingId(id);
    try {
      await rulesAPI.deleteRule(id);
      setRules((prev) => prev.filter((r) => r.id !== id));
      addNotification('Rule deleted successfully', 'info');
    } catch (err) {
      addNotification(err.response?.data?.error || 'Failed to delete rule', 'danger');
    } finally {
      setDeletingId(null);
    }
  };

  const handleInputChange = (field, value) => {
    setNewRule((prev) => ({ ...prev, [field]: value }));
  };

  return (
    <Layout>
      <div className="mb-4">
        <h2><FaLightbulb className="me-2" />Custom Review Rules</h2>
        <p className="text-muted">Define your own style guides and custom review rules</p>
      </div>

      <Row>
        {/* ── Left: Rules List ──────────────────────────────── */}
        <Col lg={8}>
          <Card className="mb-4 paas-card border-0">
            <Card.Header className="d-flex justify-content-between align-items-center border-0">
              <h5 className="mb-0"><FaFolder className="me-2" />Active Review Rules</h5>
              {loadingRules ? (
                <Spinner animation="border" size="sm" />
              ) : (
                <Badge bg="primary" className="paas-badge">{rules.filter((r) => r.enabled).length} Active</Badge>
              )}
            </Card.Header>
            <Card.Body>
              {loadingRules ? (
                <div className="text-center py-4">
                  <Spinner animation="border" variant="primary" />
                  <p className="text-muted mt-3 mb-0">Loading rules...</p>
                </div>
              ) : rules.length === 0 ? (
                <div className="text-center py-4">
                  <FaLightbulb className="text-muted fs-1 mb-3" />
                  <h5>No custom rules defined</h5>
                  <p className="text-muted">Add your first custom review rule to get started</p>
                </div>
              ) : (
                <ListGroup variant="flush">
                  {rules.map((rule) => (
                    <ListGroup.Item
                      key={rule.id}
                      className="d-flex justify-content-between align-items-start px-0"
                      style={{ borderColor: 'var(--border-color, rgba(0,0,0,0.08))' }}
                    >
                      <div className="flex-grow-1">
                        <div className="d-flex justify-content-between flex-wrap gap-2">
                          <div>
                            <h6 className="mb-1">
                              <Badge
                                bg={rule.enabled ? getSeverityColor(rule.severity) : 'secondary'}
                                className="me-2"
                              >
                                {rule.enabled
                                  ? rule.severity.charAt(0).toUpperCase() + rule.severity.slice(1)
                                  : 'DISABLED'}
                              </Badge>
                              {rule.name}
                            </h6>
                            <div className="d-flex gap-2">
                              <Badge bg="info" className="text-uppercase" style={{ fontSize: '0.68rem' }}>
                                {rule.category.replace('-', ' ')}
                              </Badge>
                            </div>
                          </div>
                          <div className="d-flex gap-2 flex-shrink-0">
                            <Button
                              variant={rule.enabled ? 'outline-danger' : 'outline-success'}
                              size="sm"
                              disabled={togglingId === rule.id}
                              onClick={() => toggleRule(rule.id)}
                            >
                              {togglingId === rule.id ? (
                                <Spinner animation="border" size="sm" />
                              ) : rule.enabled ? (
                                'Disable'
                              ) : (
                                'Enable'
                              )}
                            </Button>
                            <Button
                              variant="outline-danger"
                              size="sm"
                              disabled={deletingId === rule.id}
                              onClick={() => deleteRule(rule.id)}
                            >
                              {deletingId === rule.id ? (
                                <Spinner animation="border" size="sm" />
                              ) : (
                                <FaTrash />
                              )}
                            </Button>
                          </div>
                        </div>
                        <p className="mb-1 text-muted mt-1" style={{ fontSize: '0.9rem' }}>
                          {rule.description}
                        </p>
                      </div>
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              )}
            </Card.Body>
          </Card>
        </Col>

        {/* ── Right: Add Form + Team Settings ──────────────── */}
        <Col lg={4}>
          <Card className="mb-4 paas-card border-0">
            <Card.Header className="border-0">
              <h5 className="mb-0"><FaPlus className="me-2" />Add New Rule</h5>
            </Card.Header>
            <Card.Body>
              <Form>
                <Form.Group className="mb-3">
                  <Form.Label className="paas-label">Rule Name</Form.Label>
                  <Form.Control
                    type="text"
                    className="paas-input"
                    value={newRule.name}
                    onChange={(e) => handleInputChange('name', e.target.value)}
                    placeholder="Enter rule name"
                    disabled={submitting}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label className="paas-label">Description</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={3}
                    className="paas-input"
                    value={newRule.description}
                    onChange={(e) => handleInputChange('description', e.target.value)}
                    placeholder="Describe the rule in detail"
                    disabled={submitting}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label className="paas-label">Category</Form.Label>
                  <Form.Select
                    className="paas-input"
                    value={newRule.category}
                    onChange={(e) => handleInputChange('category', e.target.value)}
                    disabled={submitting}
                  >
                    {categories.map((cat) => (
                      <option key={cat.value} value={cat.value}>{cat.label}</option>
                    ))}
                  </Form.Select>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label className="paas-label">Severity</Form.Label>
                  <Form.Select
                    className="paas-input"
                    value={newRule.severity}
                    onChange={(e) => handleInputChange('severity', e.target.value)}
                    disabled={submitting}
                  >
                    {severities.map((sev) => (
                      <option key={sev.value} value={sev.value}>{sev.label}</option>
                    ))}
                  </Form.Select>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Check
                    type="switch"
                    id="rule-enabled"
                    label="Enable this rule"
                    checked={newRule.enabled}
                    onChange={(e) => handleInputChange('enabled', e.target.checked)}
                    disabled={submitting}
                  />
                </Form.Group>
              </Form>

              <div className="d-grid gap-2">
                <Button
                  className="paas-btn-primary"
                  onClick={addRule}
                  disabled={submitting || !newRule.name.trim() || !newRule.description.trim()}
                >
                  {submitting ? (
                    <><Spinner animation="border" size="sm" className="me-2" />Adding...</>
                  ) : (
                    <><FaPlus className="me-2" />Add Rule</>
                  )}
                </Button>
                <Button
                  variant="outline-secondary"
                  onClick={() => setNewRule({ name: '', description: '', severity: 'medium', category: 'style', enabled: true })}
                  disabled={submitting}
                >
                  Reset
                </Button>
              </div>
            </Card.Body>
          </Card>

          <Card className="paas-card border-0">
            <Card.Header className="border-0">
              <h5 className="mb-0"><FaUserFriends className="me-2" />Team Settings</h5>
            </Card.Header>
            <Card.Body>
              <ListGroup variant="flush">
                <ListGroup.Item className="d-flex justify-content-between align-items-center px-0">
                  <div>
                    <h6 className="mb-1">Share Rules</h6>
                    <small className="text-muted">Share custom rules with your team</small>
                  </div>
                  <Form.Check type="switch" defaultChecked />
                </ListGroup.Item>
                <ListGroup.Item className="d-flex justify-content-between align-items-center px-0">
                  <div>
                    <h6 className="mb-1">Auto-apply Rules</h6>
                    <small className="text-muted">Apply team rules automatically</small>
                  </div>
                  <Form.Check type="switch" defaultChecked />
                </ListGroup.Item>
                <ListGroup.Item className="d-flex justify-content-between align-items-center px-0">
                  <div>
                    <h6 className="mb-1">Required Reviews</h6>
                    <small className="text-muted">Require custom rule validation</small>
                  </div>
                  <Form.Check type="switch" />
                </ListGroup.Item>
              </ListGroup>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* ── Rule Suggestions ─────────────────────────────────── */}
      <Row>
        <Col>
          <Card className="paas-card border-0">
            <Card.Header className="border-0">
              <h5 className="mb-0"><FaCheck className="me-2" />Rule Suggestions</h5>
            </Card.Header>
            <Card.Body>
              <Alert variant="info">
                <h6>Common Rule Ideas</h6>
                <ul className="mb-0">
                  <li>Maximum function length should not exceed 50 lines</li>
                  <li>All functions should have proper docstrings</li>
                  <li>No commented-out code in production</li>
                  <li>Security: Do not log sensitive information</li>
                  <li>Performance: Cache expensive operations</li>
                </ul>
              </Alert>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default CustomReviewRules;
