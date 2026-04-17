import React, { useState, useEffect, useCallback } from 'react';
import Layout from './Layout';
import { adminAPI } from '../services/api';
import { useNotifications } from './NotificationSystem';
import { Card, Table, Badge, Button, Form, Pagination } from 'react-bootstrap';
import { FaKey, FaTrash, FaSearch, FaFilter, FaExclamationTriangle } from 'react-icons/fa';

const StatusBadge = ({ isActive, isExpired }) => {
  if (isExpired)  return <Badge bg="danger">Expired</Badge>;
  if (!isActive)  return <Badge bg="secondary">Revoked</Badge>;
  return <Badge bg="success">Active</Badge>;
};

const ExpiryCell = ({ expiresAt }) => {
  if (!expiresAt) return <span className="text-muted">Never</span>;
  const dt   = new Date(expiresAt);
  const days = Math.ceil((dt - Date.now()) / 86400000);
  if (days <= 0)  return <span className="text-danger fw-semibold">Expired</span>;
  if (days <= 7)  return <span className="text-warning fw-semibold"><FaExclamationTriangle className="me-1" />{days}d left</span>;
  if (days <= 30) return <span className="text-warning">{days}d left</span>;
  return <span className="text-muted">{dt.toLocaleDateString()}</span>;
};

const AdminApiKeys = () => {
  const [keys, setKeys]         = useState([]);
  const [total, setTotal]       = useState(0);
  const [pages, setPages]       = useState(1);
  const [page, setPage]         = useState(1);
  const [loading, setLoading]   = useState(true);
  const [status, setStatus]     = useState('all');   // all | active | expired
  const [search, setSearch]     = useState('');
  const { addNotification }     = useNotifications();

  const fetchKeys = useCallback(async (pg = page, st = status) => {
    setLoading(true);
    try {
      const res = await adminAPI.getApiKeys({ status: st, page: pg, per_page: 25 });
      setKeys(res.data.api_keys || []);
      setTotal(res.data.total || 0);
      setPages(res.data.pages || 1);
    } catch {
      addNotification('Failed to load API keys', 'danger');
    } finally {
      setLoading(false);
    }
  }, [page, status, addNotification]);

  useEffect(() => { fetchKeys(); }, [fetchKeys]);

  const handleStatusChange = (val) => {
    setStatus(val);
    setPage(1);
    fetchKeys(1, val);
  };

  const handleRevoke = async (keyId, keyName) => {
    if (!window.confirm(`Revoke API key "${keyName}"? The owner's integrations will stop working.`)) return;
    try {
      await adminAPI.revokeApiKey(keyId);
      setKeys(prev => prev.filter(k => k.id !== keyId));
      setTotal(prev => prev - 1);
      addNotification('API key revoked', 'success');
    } catch (e) {
      addNotification(e.response?.data?.error || 'Failed to revoke key', 'danger');
    }
  };

  // Client-side search filter (by user email or key name)
  const filtered = search.trim()
    ? keys.filter(k =>
        k.user_email?.toLowerCase().includes(search.toLowerCase()) ||
        k.name?.toLowerCase().includes(search.toLowerCase())
      )
    : keys;

  return (
    <Layout>
      <div className="mb-4 d-flex justify-content-between align-items-center flex-wrap gap-3">
        <div>
          <h2><FaKey className="me-2 text-primary" />API Key Management</h2>
          <p className="text-muted mb-0">
            View and manage all users' API keys.
            Total: <strong>{total}</strong> keys.
          </p>
        </div>
      </div>

      {/* Filters */}
      <Card className="mb-4">
        <Card.Body className="py-3">
          <div className="d-flex gap-3 flex-wrap align-items-center">
            <div style={{ minWidth: '200px' }}>
              <Form.Group className="d-flex align-items-center gap-2">
                <FaFilter className="text-muted" />
                <Form.Select
                  size="sm"
                  value={status}
                  onChange={(e) => handleStatusChange(e.target.value)}
                >
                  <option value="all">All Keys</option>
                  <option value="active">Active Only</option>
                  <option value="expired">Expired / Revoked</option>
                </Form.Select>
              </Form.Group>
            </div>
            <div className="flex-grow-1" style={{ maxWidth: '320px' }}>
              <Form.Group className="d-flex align-items-center gap-2">
                <FaSearch className="text-muted" />
                <Form.Control
                  size="sm"
                  placeholder="Search by email or key name…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </Form.Group>
            </div>
          </div>
        </Card.Body>
      </Card>

      {/* Table */}
      <Card>
        <Card.Body className="p-0">
          {loading ? (
            <div className="text-center p-5 text-muted">Loading…</div>
          ) : filtered.length === 0 ? (
            <div className="text-center p-5 text-muted">
              <FaKey style={{ fontSize: '2.5rem', opacity: 0.3, marginBottom: '12px' }} />
              <p>No API keys found.</p>
            </div>
          ) : (
            <Table responsive hover className="mb-0">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Key Name</th>
                  <th>Prefix</th>
                  <th className="text-center">Status</th>
                  <th className="text-center">Total Calls</th>
                  <th>Last Used</th>
                  <th>Expires</th>
                  <th>Created</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((k) => (
                  <tr key={k.id}>
                    <td>
                      <span className="text-muted small">{k.user_email}</span>
                    </td>
                    <td className="fw-semibold">{k.name}</td>
                    <td><code className="text-muted small">{k.key_prefix}</code></td>
                    <td className="text-center">
                      <StatusBadge isActive={k.is_active} isExpired={k.is_expired} />
                    </td>
                    <td className="text-center fw-bold">{(k.usage_count || 0).toLocaleString()}</td>
                    <td className="text-muted small">
                      {k.last_used_at ? new Date(k.last_used_at).toLocaleDateString() : 'Never'}
                    </td>
                    <td><ExpiryCell expiresAt={k.expires_at} /></td>
                    <td className="text-muted small">{new Date(k.created_at).toLocaleDateString()}</td>
                    <td>
                      {k.is_active && !k.is_expired && (
                        <Button
                          variant="outline-danger"
                          size="sm"
                          title="Force revoke"
                          onClick={() => handleRevoke(k.id, k.name)}
                        >
                          <FaTrash />
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>

      {/* Pagination */}
      {pages > 1 && (
        <div className="d-flex justify-content-center mt-4">
          <Pagination>
            <Pagination.Prev disabled={page === 1} onClick={() => { const p = page - 1; setPage(p); fetchKeys(p); }} />
            {[...Array(pages)].map((_, i) => (
              <Pagination.Item
                key={i + 1}
                active={page === i + 1}
                onClick={() => { setPage(i + 1); fetchKeys(i + 1); }}
              >
                {i + 1}
              </Pagination.Item>
            ))}
            <Pagination.Next disabled={page === pages} onClick={() => { const p = page + 1; setPage(p); fetchKeys(p); }} />
          </Pagination>
        </div>
      )}
    </Layout>
  );
};

export default AdminApiKeys;
