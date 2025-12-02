import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Button, Form, Badge, ListGroup, Alert } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import { FaPlus, FaTrash, FaSave, FaLightbulb, FaFolder, FaUserFriends, FaCheck } from 'react-icons/fa';

const CustomReviewRules = () => {
  const { user } = useAuth();
  const { addNotification } = useNotifications();
  const [rules, setRules] = useState([
    {
      id: 1,
      name: 'Naming Convention',
      description: 'All variables and functions should follow camelCase naming convention',
      severity: 'medium',
      enabled: true,
      category: 'style'
    },
    {
      id: 2,
      name: 'Security Check',
      description: 'Validate all user inputs to prevent injection attacks',
      severity: 'high',
      enabled: true,
      category: 'security'
    },
    {
      id: 3,
      name: 'Performance',
      description: 'Avoid nested loops with large datasets',
      severity: 'medium',
      enabled: false,
      category: 'performance'
    }
  ]);
  
  const [newRule, setNewRule] = useState({
    name: '',
    description: '',
    severity: 'medium',
    category: 'style',
    enabled: true
  });
  const [isAdding, setIsAdding] = useState(false);

  const categories = [
    { value: 'style', label: 'Style Guide' },
    { value: 'security', label: 'Security' },
    { value: 'performance', label: 'Performance' },
    { value: 'best-practices', label: 'Best Practices' },
    { value: 'architecture', label: 'Architecture' }
  ];

  const severities = [
    { value: 'low', label: 'Low', color: 'success' },
    { value: 'medium', label: 'Medium', color: 'warning' },
    { value: 'high', label: 'High', color: 'danger' },
    { value: 'critical', label: 'Critical', color: 'danger' }
  ];

  const getSeverityColor = (severity) => {
    const sev = severities.find(s => s.value === severity);
    return sev ? sev.color : 'secondary';
  };

  const addRule = () => {
    if (!newRule.name.trim() || !newRule.description.trim()) {
      addNotification('Please fill in both name and description', 'danger');
      return;
    }

    const ruleToAdd = {
      ...newRule,
      id: Date.now() // Use timestamp as ID for demo purposes
    };

    setRules([...rules, ruleToAdd]);
    setNewRule({
      name: '',
      description: '',
      severity: 'medium',
      category: 'style',
      enabled: true
    });
    setIsAdding(false);
    addNotification('Custom rule added successfully!', 'success');
  };

  const deleteRule = (id) => {
    setRules(rules.filter(rule => rule.id !== id));
    addNotification('Rule deleted successfully', 'info');
  };

  const toggleRule = (id) => {
    setRules(rules.map(rule => 
      rule.id === id ? { ...rule, enabled: !rule.enabled } : rule
    ));
  };

  const handleInputChange = (field, value) => {
    setNewRule({
      ...newRule,
      [field]: value
    });
  };

  return (
    <Layout>
      <div className="mb-4">
        <h2><FaLightbulb className="me-2" />Custom Review Rules</h2>
        <p className="text-muted">Define your own style guides and custom review rules</p>
      </div>

      <Row>
        <Col lg={8}>
          <Card className="mb-4">
            <Card.Header className="d-flex justify-content-between align-items-center">
              <h5><FaFolder className="me-2" />Active Review Rules</h5>
              <Badge bg="primary">{rules.filter(r => r.enabled).length} Active</Badge>
            </Card.Header>
            <Card.Body>
              {rules.length === 0 ? (
                <div className="text-center py-4">
                  <FaLightbulb className="text-muted fs-1 mb-3" />
                  <h5>No custom rules defined</h5>
                  <p className="text-muted">Add your first custom review rule to get started</p>
                  <Button 
                    variant="primary" 
                    onClick={() => setIsAdding(true)}
                  >
                    <FaPlus className="me-2" /> Add Rule
                  </Button>
                </div>
              ) : (
                <ListGroup>
                  {rules.map((rule) => (
                    <ListGroup.Item key={rule.id} className="d-flex justify-content-between align-items-start">
                      <div className="flex-grow-1">
                        <div className="d-flex justify-content-between">
                          <div>
                            <h6 className="mb-1">
                              <Badge 
                                bg={rule.enabled ? getSeverityColor(rule.severity) : 'secondary'}
                                className="me-2"
                              >
                                {rule.enabled ? (rule.severity.charAt(0).toUpperCase() + rule.severity.slice(1)) : 'DISABLED'}
                              </Badge>
                              {rule.name}
                            </h6>
                            <div className="d-flex gap-2">
                              <Badge bg="info" className="text-uppercase">{rule.category.replace('-', ' ')}</Badge>
                            </div>
                          </div>
                          <div>
                            <Button
                              variant={rule.enabled ? 'outline-danger' : 'outline-success'}
                              size="sm"
                              className="me-2"
                              onClick={() => toggleRule(rule.id)}
                            >
                              {rule.enabled ? 'Disable' : 'Enable'}
                            </Button>
                            <Button
                              variant="outline-danger"
                              size="sm"
                              onClick={() => deleteRule(rule.id)}
                            >
                              <FaTrash />
                            </Button>
                          </div>
                        </div>
                        <p className="mb-1 text-muted">{rule.description}</p>
                      </div>
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              )}
            </Card.Body>
          </Card>
        </Col>

        <Col lg={4}>
          <Card className="mb-4">
            <Card.Header>
              <h5><FaPlus className="me-2" />Add New Rule</h5>
            </Card.Header>
            <Card.Body>
              <Form>
                <Form.Group className="mb-3">
                  <Form.Label>Rule Name</Form.Label>
                  <Form.Control
                    type="text"
                    value={newRule.name}
                    onChange={(e) => handleInputChange('name', e.target.value)}
                    placeholder="Enter rule name"
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Description</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={3}
                    value={newRule.description}
                    onChange={(e) => handleInputChange('description', e.target.value)}
                    placeholder="Describe the rule in detail"
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Category</Form.Label>
                  <Form.Select
                    value={newRule.category}
                    onChange={(e) => handleInputChange('category', e.target.value)}
                  >
                    {categories.map(cat => (
                      <option key={cat.value} value={cat.value}>{cat.label}</option>
                    ))}
                  </Form.Select>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Severity</Form.Label>
                  <Form.Select
                    value={newRule.severity}
                    onChange={(e) => handleInputChange('severity', e.target.value)}
                  >
                    {severities.map(sev => (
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
                  />
                </Form.Group>
              </Form>

              <div className="d-grid gap-2">
                <Button 
                  variant="primary" 
                  onClick={addRule}
                  disabled={!newRule.name.trim() || !newRule.description.trim()}
                >
                  <FaPlus className="me-2" /> Add Rule
                </Button>
                <Button 
                  variant="outline-secondary" 
                  onClick={() => {
                    setIsAdding(false);
                    setNewRule({
                      name: '',
                      description: '',
                      severity: 'medium',
                      category: 'style',
                      enabled: true
                    });
                  }}
                >
                  Cancel
                </Button>
              </div>
            </Card.Body>
          </Card>

          <Card>
            <Card.Header>
              <h5><FaUserFriends className="me-2" />Team Settings</h5>
            </Card.Header>
            <Card.Body>
              <ListGroup variant="flush">
                <ListGroup.Item className="d-flex justify-content-between align-items-center">
                  <div>
                    <h6 className="mb-1">Share Rules</h6>
                    <small className="text-muted">Share custom rules with your team</small>
                  </div>
                  <Form.Check type="switch" defaultChecked />
                </ListGroup.Item>
                <ListGroup.Item className="d-flex justify-content-between align-items-center">
                  <div>
                    <h6 className="mb-1">Auto-apply Rules</h6>
                    <small className="text-muted">Apply team rules automatically</small>
                  </div>
                  <Form.Check type="switch" defaultChecked />
                </ListGroup.Item>
                <ListGroup.Item className="d-flex justify-content-between align-items-center">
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

      <Row>
        <Col>
          <Card>
            <Card.Header>
              <h5><FaCheck className="me-2" />Rule Suggestions</h5>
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