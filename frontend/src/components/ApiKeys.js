import React, { useState, useEffect, useCallback } from 'react';
import { Card, Button, Table, Modal, Form, Alert, Badge, ProgressBar } from 'react-bootstrap';
import Layout from './Layout';
import api from '../services/api';
import {
  FaKey, FaPlus, FaTrash, FaCopy, FaCheck,
  FaChartBar, FaClock, FaExclamationTriangle,
} from 'react-icons/fa';

const EXPIRY_OPTIONS = [
  { label: 'No expiry',  value: '' },
  { label: '30 days',   value: 30 },
  { label: '90 days',   value: 90 },
  { label: '6 months',  value: 180 },
  { label: '1 year',    value: 365 },
];

// ── Small bar chart for daily usage ─────────────────────────────────────────
const UsageSparkline = ({ daily }) => {
  if (!daily || daily.length === 0) return <span className="text-muted small">No data</span>;
  const max = Math.max(...daily.map(d => d.count), 1);
  return (
    <div style={{ display: 'flex', alignItems: 'flex-end', gap: '2px', height: '32px' }}>
      {daily.slice(-14).map((d, i) => (
        <div
          key={i}
          title={`${d.date}: ${d.count} calls`}
          style={{
            flex: 1,
            height: `${Math.max(4, (d.count / max) * 32)}px`,
            background: 'var(--primary)',
            borderRadius: '2px',
            opacity: 0.7,
            cursor: 'default',
          }}
        />
      ))}
    </div>
  );
};

// ── Expiry badge ─────────────────────────────────────────────────────────────
const ExpiryBadge = ({ daysLeft, expiresAt }) => {
  if (!expiresAt) return <span className="text-muted small">Never</span>;
  if (daysLeft <= 0)  return <Badge bg="danger">Expired</Badge>;
  if (daysLeft <= 7)  return <Badge bg="warning" text="dark"><FaExclamationTriangle className="me-1" />{daysLeft}d left</Badge>;
  if (daysLeft <= 30) return <Badge bg="warning" text="dark">{daysLeft}d left</Badge>;
  return <span className="text-muted small">{new Date(expiresAt).toLocaleDateString()}</span>;
};

// ── Main component ───────────────────────────────────────────────────────────
const ApiKeys = () => {
  const [keys, setKeys]           = useState([]);
  const [loading, setLoading]     = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newKeyName, setNewKeyName] = useState('');
  const [expiresIn, setExpiresIn] = useState('');
  const [creating, setCreating]   = useState(false);
  const [newKey, setNewKey]       = useState(null);
  const [copied, setCopied]       = useState(false);
  const [error, setError]         = useState('');

  // Usage modal state
  const [usageKey, setUsageKey]   = useState(null);  // key object
  const [usageData, setUsageData] = useState(null);
  const [usageLoading, setUsageLoading] = useState(false);

  const fetchKeys = useCallback(async () => {
    try {
      const res = await api.get('/api-keys');
      setKeys(res.data.api_keys || []);
    } catch {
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
      const payload = { name: newKeyName.trim() };
      if (expiresIn) payload.expires_in_days = expiresIn;
      const res = await api.post('/api-keys', payload);
      setNewKey(res.data.key);
      setKeys(prev => [...prev, {
        id:           res.data.id,
        name:         res.data.name,
        key_prefix:   res.data.key_prefix,
        created_at:   res.data.created_at,
        expires_at:   res.data.expires_at,
        days_left:    expiresIn || null,
        usage_count:  0,
        last_used_at: null,
      }]);
      setNewKeyName('');
      setExpiresIn('');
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

  const openUsage = async (key) => {
    setUsageKey(key);
    setUsageData(null);
    setUsageLoading(true);
    try {
      const res = await api.get(`/api-keys/${key.id}/usage`);
      setUsageData(res.data);
    } catch {
      setUsageData({ error: 'Failed to load usage data' });
    } finally {
      setUsageLoading(false);
    }
  };

  const handleCloseCreate = () => {
    setShowCreate(false);
    setNewKey(null);
    setNewKeyName('');
    setExpiresIn('');
    setError('');
  };

  return (
    <Layout>
      <div className="mb-4 d-flex justify-content-between align-items-center">
        <div>
          <h2><FaKey className="me-2 text-primary" />API Keys</h2>
          <p className="text-muted mb-0">
            Programmatic access for CI/CD pipelines and integrations.
            Use <code>X-API-Key: &lt;key&gt;</code> header.
          </p>
        </div>
        <Button variant="primary" onClick={() => { setShowCreate(true); setNewKey(null); }}>
          <FaPlus className="me-2" />New Key
        </Button>
      </div>

      {error && <Alert variant="danger" dismissible onClose={() => setError('')}>{error}</Alert>}

      <Card>
        <Card.Header><h6 className="mb-0">Your API Keys</h6></Card.Header>
        <Card.Body className="p-0">
          {loading ? (
            <div className="text-center p-4 text-muted">Loading…</div>
          ) : keys.length === 0 ? (
            <div className="text-center p-5">
              <FaKey className="text-muted mb-3" style={{ fontSize: '2.5rem' }} />
              <h5>No API keys yet</h5>
              <p className="text-muted">Create your first API key to access the platform programmatically.</p>
              <Button variant="primary" size="sm" onClick={() => setShowCreate(true)}>
                <FaPlus className="me-1" />Create API Key
              </Button>
            </div>
          ) : (
            <Table responsive hover className="mb-0">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Key</th>
                  <th>Calls</th>
                  <th>Expires</th>
                  <th>Last Used</th>
                  <th>Created</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {keys.map((k) => {
                  const isExpired = k.days_left !== null && k.days_left !== undefined && k.days_left <= 0;
                  return (
                    <tr key={k.id} style={{ opacity: isExpired ? 0.55 : 1 }}>
                      <td className="fw-semibold">
                        {k.name}
                        {isExpired && <Badge bg="danger" className="ms-2">Expired</Badge>}
                      </td>
                      <td><code className="text-muted">{k.key_prefix}</code></td>
                      <td>
                        <span className="fw-semibold">{k.usage_count ?? 0}</span>
                        <Button
                          variant="link"
                          size="sm"
                          className="p-0 ms-2 text-muted"
                          title="View usage details"
                          onClick={() => openUsage(k)}
                        >
                          <FaChartBar />
                        </Button>
                      </td>
                      <td><ExpiryBadge daysLeft={k.days_left} expiresAt={k.expires_at} /></td>
                      <td className="text-muted small">
                        {k.last_used_at ? new Date(k.last_used_at).toLocaleDateString() : 'Never'}
                      </td>
                      <td className="text-muted small">{new Date(k.created_at).toLocaleDateString()}</td>
                      <td>
                        <Button variant="outline-danger" size="sm" onClick={() => handleRevoke(k.id)} title="Revoke key">
                          <FaTrash />
                        </Button>
                      </td>
                    </tr>
                  );
                })}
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
          <pre className="bg-dark text-light p-3 rounded" style={{ fontSize: '0.8rem', overflow: 'auto' }}>
{`curl -X POST ${process.env.REACT_APP_API_URL || 'http://localhost:5000/api'}/reviews/submit \\
  -H "X-API-Key: rai_your_key_here" \\
  -H "Content-Type: application/json" \\
  -d '{"title":"My Review","code":"def hello(): print(hello)","language":"python","review_type":"quick"}'`}
          </pre>
          <p className="text-muted small mt-2 mb-0">
            The response includes a <code>review_id</code> you can poll at{' '}
            <code>GET /reviews/submission/:id</code>.
          </p>
        </Card.Body>
      </Card>

      {/* ── Create key modal ─────────────────────────────────────────────── */}
      <Modal show={showCreate} onHide={handleCloseCreate} centered>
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
              <Form.Group className="mb-3">
                <Form.Label>Key Name <span className="text-danger">*</span></Form.Label>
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

              <Form.Group>
                <Form.Label><FaClock className="me-1" />Expiry</Form.Label>
                <Form.Select value={expiresIn} onChange={(e) => setExpiresIn(e.target.value ? Number(e.target.value) : '')}>
                  {EXPIRY_OPTIONS.map(opt => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </Form.Select>
                <Form.Text className="text-muted">
                  Keys without expiry stay active until manually revoked.
                </Form.Text>
              </Form.Group>

              {error && <Alert variant="danger" className="mt-3">{error}</Alert>}
            </>
          )}
        </Modal.Body>
        <Modal.Footer>
          {newKey ? (
            <Button variant="primary" onClick={handleCloseCreate}>Done</Button>
          ) : (
            <>
              <Button variant="secondary" onClick={handleCloseCreate}>Cancel</Button>
              <Button variant="primary" onClick={handleCreate} disabled={creating || !newKeyName.trim()}>
                {creating ? 'Creating…' : 'Create Key'}
              </Button>
            </>
          )}
        </Modal.Footer>
      </Modal>

      {/* ── Usage details modal ──────────────────────────────────────────── */}
      <Modal show={!!usageKey} onHide={() => setUsageKey(null)} centered size="lg">
        <Modal.Header closeButton>
          <Modal.Title><FaChartBar className="me-2" />Usage — {usageKey?.name}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {usageLoading && <div className="text-center p-4 text-muted">Loading usage data…</div>}
          {usageData?.error && <Alert variant="danger">{usageData.error}</Alert>}
          {usageData && !usageData.error && (
            <>
              {/* Summary */}
              <div className="d-flex gap-4 mb-4">
                <div className="text-center">
                  <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--primary)' }}>
                    {usageData.total_calls.toLocaleString()}
                  </div>
                  <div className="text-muted small">Total Calls</div>
                </div>
              </div>

              {/* Daily chart */}
              <h6 className="fw-semibold mb-2">Last 14 Days</h6>
              <UsageSparkline daily={usageData.daily} />
              {usageData.daily.length > 0 && (
                <div className="d-flex justify-content-between mt-1">
                  <small className="text-muted">{usageData.daily[0]?.date}</small>
                  <small className="text-muted">{usageData.daily[usageData.daily.length - 1]?.date}</small>
                </div>
              )}

              {/* Endpoint breakdown */}
              {usageData.endpoints?.length > 0 && (
                <div className="mt-4">
                  <h6 className="fw-semibold mb-3">Top Endpoints</h6>
                  {usageData.endpoints.map((e, i) => {
                    const pct = usageData.total_calls > 0
                      ? Math.round((e.count / usageData.total_calls) * 100)
                      : 0;
                    return (
                      <div key={i} className="mb-2">
                        <div className="d-flex justify-content-between mb-1">
                          <code style={{ fontSize: '0.8rem' }}>{e.endpoint}</code>
                          <small className="text-muted">{e.count} ({pct}%)</small>
                        </div>
                        <ProgressBar now={pct} style={{ height: '6px' }} />
                      </div>
                    );
                  })}
                </div>
              )}
            </>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setUsageKey(null)}>Close</Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default ApiKeys;
