import React, { useState, useEffect, useCallback } from 'react';
import { Card, Button, Table, Modal, Form, Alert } from 'react-bootstrap';
import Layout from './Layout';
import api from '../services/api';
import { FaKey, FaPlus, FaTrash, FaCopy, FaCheck } from 'react-icons/fa';

const ApiKeys = () => {
  const [keys, setKeys] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [newKeyName, setNewKeyName] = useState('');
  const [creating, setCreating] = useState(false);
  const [newKey, setNewKey] = useState(null);   // full key shown once after creation
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState('');

  const fetchKeys = useCallback(async () => {
    try {
      const res = await api.get('/api-keys');
      setKeys(res.data.api_keys || []);
    } catch (e) {
      setError('Failed to load API keys');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchKeys(); }, [fetchKeys]);

  const handleCreate = async () => {
    if (!newKeyName.trim()) return;
    setCreating(true);
    setError('');
    try {
      const res = await api.post('/api-keys', { name: newKeyName.trim() });
      setNewKey(res.data.key);
      setKeys(prev => [...prev, {
        id: res.data.id,
        name: res.data.name,
        key_prefix: res.data.key_prefix,
        created_at: res.data.created_at,
        last_used_at: null,
      }]);
      setNewKeyName('');
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to create API key');
    } finally {
      setCreating(false);
    }
  };

  const handleRevoke = async (keyId) => {
    if (!window.confirm('Revoke this API key? Any integrations using it will stop working.')) return;
    try {
      await api.delete(`/api-keys/${keyId}`);
      setKeys(prev => prev.filter(k => k.id !== keyId));
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to revoke key');
    }
  };

  const handleCopy = () => {
    if (newKey) {
      navigator.clipboard.writeText(newKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleCloseModal = () => {
    setShowModal(false);
    setNewKey(null);
    setNewKeyName('');
    setError('');
  };

  return (
    <Layout>
      <div className="mb-4 d-flex justify-content-between align-items-center">
        <div>
          <h2><FaKey className="me-2 text-primary" />API Keys</h2>
          <p className="text-muted mb-0">Programmatic access for CI/CD pipelines and integrations. Use <code>X-API-Key: &lt;key&gt;</code> header.</p>
        </div>
        <Button variant="primary" onClick={() => { setShowModal(true); setNewKey(null); }}>
          <FaPlus className="me-2" />New Key
        </Button>
      </div>

      {error && <Alert variant="danger" dismissible onClose={() => setError('')}>{error}</Alert>}

      <Card>
        <Card.Header>
          <h6 className="mb-0">Your API Keys</h6>
        </Card.Header>
        <Card.Body className="p-0">
          {loading ? (
            <div className="text-center p-4 text-muted">Loading…</div>
          ) : keys.length === 0 ? (
            <div className="text-center p-5">
              <FaKey className="text-muted mb-3" style={{ fontSize: '2.5rem' }} />
              <h5>No API keys yet</h5>
              <p className="text-muted">Create your first API key to access ReFactorAI programmatically.</p>
              <Button variant="primary" size="sm" onClick={() => setShowModal(true)}>
                <FaPlus className="me-1" />Create API Key
              </Button>
            </div>
          ) : (
            <Table responsive hover className="mb-0">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Key</th>
                  <th>Last Used</th>
                  <th>Created</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {keys.map((k) => (
                  <tr key={k.id}>
                    <td className="fw-semibold">{k.name}</td>
                    <td><code className="text-muted">{k.key_prefix}</code></td>
                    <td className="text-muted small">{k.last_used_at ? new Date(k.last_used_at).toLocaleDateString() : 'Never'}</td>
                    <td className="text-muted small">{new Date(k.created_at).toLocaleDateString()}</td>
                    <td>
                      <Button variant="outline-danger" size="sm" onClick={() => handleRevoke(k.id)}>
                        <FaTrash />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>

      {/* Usage example */}
      <Card className="mt-4">
        <Card.Header><h6 className="mb-0">Usage Example</h6></Card.Header>
        <Card.Body>
          <p className="text-muted small mb-2">Submit code for review via API:</p>
          <pre className="bg-dark text-light p-3 rounded" style={{ fontSize: '0.8rem', overflow: 'auto' }}>{`curl -X POST ${process.env.REACT_APP_API_URL || 'http://localhost:5000/api'}/reviews/submit \\
  -H "X-API-Key: rai_your_key_here" \\
  -H "Content-Type: application/json" \\
  -d '{"title":"My Review","code":"def hello(): print(hello)","language":"python","review_type":"quick"}'`}</pre>
          <p className="text-muted small mt-2 mb-0">The response includes a <code>review_id</code> you can poll at <code>GET /reviews/submission/:id</code>.</p>
        </Card.Body>
      </Card>

      {/* Create key modal */}
      <Modal show={showModal} onHide={handleCloseModal} centered>
        <Modal.Header closeButton>
          <Modal.Title>Create API Key</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {newKey ? (
            <>
              <Alert variant="warning">
                <strong>Copy this key now.</strong> It will not be shown again.
              </Alert>
              <div className="d-flex align-items-center gap-2">
                <code className="flex-grow-1 p-2 bg-light rounded d-block" style={{ wordBreak: 'break-all', fontSize: '0.8rem' }}>
                  {newKey}
                </code>
                <Button variant={copied ? 'success' : 'outline-secondary'} size="sm" onClick={handleCopy}>
                  {copied ? <FaCheck /> : <FaCopy />}
                </Button>
              </div>
            </>
          ) : (
            <>
              <Form.Group>
                <Form.Label>Key Name</Form.Label>
                <Form.Control
                  type="text"
                  placeholder="e.g. GitHub Actions CI"
                  value={newKeyName}
                  onChange={(e) => setNewKeyName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
                  maxLength={64}
                />
                <Form.Text className="text-muted">A descriptive name so you know what this key is used for.</Form.Text>
              </Form.Group>
              {error && <Alert variant="danger" className="mt-3">{error}</Alert>}
            </>
          )}
        </Modal.Body>
        <Modal.Footer>
          {newKey ? (
            <Button variant="primary" onClick={handleCloseModal}>Done</Button>
          ) : (
            <>
              <Button variant="secondary" onClick={handleCloseModal}>Cancel</Button>
              <Button variant="primary" onClick={handleCreate} disabled={creating || !newKeyName.trim()}>
                {creating ? 'Creating…' : 'Create Key'}
              </Button>
            </>
          )}
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default ApiKeys;
