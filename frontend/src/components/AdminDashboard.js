import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import { adminAPI } from '../services/api';
import { Row, Col, Button, Badge, Modal, Form } from 'react-bootstrap';
import {
  FaChartBar, FaUsers, FaCode, FaHistory, FaSync, FaTerminal,
  FaHeartbeat, FaCheckCircle, FaExclamationTriangle, FaTimesCircle,
  FaUserShield, FaKey, FaTicketAlt, FaArrowRight, FaBug, FaRocket
} from 'react-icons/fa';
import { formatToIST } from '../utils/dateUtils';

/* ── helpers ─────────────────────────────────────────────── */
const LANG_COLORS = {
  python: '#3b82f6', java: '#ef4444', cpp: '#f59e0b',
  javascript: '#10b981', js: '#10b981', php: '#8b5cf6',
  html: '#ec4899', css: '#06b6d4', sql: '#64748b',
};
const langColor = (l) => LANG_COLORS[l?.toLowerCase()] || '#64748b';

/* ── Stat card ───────────────────────────────────────────── */
const StatCard = ({ icon: Icon, value, label, color, bg, delay = 0 }) => (
  <div
    className="paas-stat-card paas-animate-fade-in"
    style={{ animationDelay: `${delay}ms` }}
  >
    <div className="paas-stat-icon" style={{ background: bg, color }}>
      <Icon />
    </div>
    <div className="paas-stat-value">{value}</div>
    <div className="paas-stat-label">{label}</div>
  </div>
);

/* ── Service indicator ────────────────────────────────────── */
const ServiceBadge = ({ name, info }) => {
  const statusStr = typeof info === 'object' ? info?.status : info;
  const ok       = statusStr === 'healthy' || statusStr === 'ok' || info === true;
  const degraded = statusStr === 'degraded';
  const color    = ok ? 'var(--success)' : degraded ? 'var(--warning)' : 'var(--danger)';
  const Icon     = ok ? FaCheckCircle : degraded ? FaExclamationTriangle : FaTimesCircle;
  return (
    <div
      style={{
        display: 'flex', alignItems: 'center', gap: '8px',
        padding: '10px 14px', borderRadius: 'var(--radius-md)',
        background: `color-mix(in srgb, ${color} 8%, transparent)`,
        border: `1px solid color-mix(in srgb, ${color} 22%, transparent)`,
      }}
    >
      <Icon style={{ color, flexShrink: 0 }} />
      <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'capitalize' }}>
        {name.replace(/_/g, ' ')}
      </span>
    </div>
  );
};

/* ── QuickAction button ───────────────────────────────────── */
const QuickAction = ({ label, icon: Icon, onClick, color = 'var(--primary)' }) => (
  <button
    type="button"
    onClick={onClick}
    style={{
      display: 'flex', alignItems: 'center', gap: '10px',
      width: '100%', padding: '12px 16px',
      borderRadius: 'var(--radius-md)',
      background: `color-mix(in srgb, ${color} 10%, transparent)`,
      border: `1px solid color-mix(in srgb, ${color} 22%, transparent)`,
      color, cursor: 'pointer', fontWeight: 600, fontSize: '0.85rem',
      transition: 'all var(--transition-fast)',
    }}
    onMouseEnter={e => { e.currentTarget.style.background = `color-mix(in srgb, ${color} 18%, transparent)`; }}
    onMouseLeave={e => { e.currentTarget.style.background = `color-mix(in srgb, ${color} 10%, transparent)`; }}
  >
    <Icon size={15} />
    <span>{label}</span>
    <FaArrowRight size={11} style={{ marginLeft: 'auto', opacity: 0.6 }} />
  </button>
);

/* ─────────────────────────────────────────────────────────── */

const AdminDashboard = () => {
  const [analytics, setAnalytics]         = useState({});
  const [recentActivity, setRecentActivity] = useState([]);
  const [health, setHealth]               = useState(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [loading, setLoading]             = useState(true);
  const [showReportModal, setShowReportModal] = useState(false);
  const [reportData, setReportData] = useState({
    type: 'General Report', title: '', description: '', priority: 'normal', category: 'general',
  });
  const [isSending, setIsSending] = useState(false);
  const navigate     = useNavigate();
  const { addNotification } = useNotifications();

  const fetchAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const res = await adminAPI.getAnalytics();
      setAnalytics(res.data);
      setRecentActivity(res.data.recent_activity || []);
    } catch {
      addNotification('Error fetching analytics', 'danger');
    } finally {
      setLoading(false);
    }
  }, [addNotification]);

  const fetchHealth = useCallback(async () => {
    setHealthLoading(true);
    try {
      const res = await adminAPI.getHealth();
      setHealth(res.data);
    } catch {
      setHealth({ status: 'error' });
    } finally {
      setHealthLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAnalytics();
    fetchHealth();
  }, [fetchAnalytics, fetchHealth]);

  /* ── Report submission (ticket-based, no hardcoded contacts) ── */
  const handleSubmitReport = async () => {
    if (!reportData.title.trim() || !reportData.description.trim()) return;
    setIsSending(true);
    try {
      // Submit as a support ticket via the tickets API instead of WhatsApp
      const { default: api } = await import('../services/api');
      await api.post('/tickets/submit', {
        subject: `[${reportData.type}] ${reportData.title}`,
        description: reportData.description,
        priority: reportData.priority,
        category: reportData.category,
        type: reportData.type,
      });
      addNotification('Report submitted successfully to the support queue.', 'success');
      setShowReportModal(false);
      setReportData({ type: 'General Report', title: '', description: '', priority: 'normal', category: 'general' });
    } catch {
      addNotification('Failed to submit report. Please try the Support Tickets page directly.', 'danger');
    } finally {
      setIsSending(false);
    }
  };

  const byLang      = analytics.reviews?.by_language || {};
  const langEntries = Object.entries(byLang).sort((a, b) => b[1] - a[1]).slice(0, 8);

  const overallHealth = health?.status;
  const healthColor   = overallHealth === 'healthy' ? 'var(--success)'
    : overallHealth === 'degraded' ? 'var(--warning)' : 'var(--danger)';

  return (
    <Layout>
      {/* ── Page Hero ──────────────────────────────────────── */}
      <div className="page-hero paas-animate-fade-in d-flex justify-content-between align-items-end mb-5">
        <div>
          <h1 className="fw-bold mb-1" style={{ color: 'var(--text-primary)' }}>
            <FaUserShield className="me-2" style={{ color: 'var(--danger)' }} />
            Admin Dashboard
          </h1>
          <p className="mb-0 text-muted" style={{ fontSize: '0.875rem' }}>
            System overview, health status, and administrative controls
          </p>
        </div>
        <Button
          className="paas-btn paas-btn-secondary d-flex align-items-center"
          onClick={fetchAnalytics}
          disabled={loading}
        >
          <FaSync className={`me-2 ${loading ? 'fa-spin' : ''}`} />
          {loading ? 'Refreshing...' : 'Refresh Data'}
        </Button>
      </div>

      {/* ── KPI Stats ──────────────────────────────────────── */}
      <div className="row g-3 mb-5">
        <div className="col-md-3 col-sm-6">
          <StatCard
            icon={FaUsers}
            value={analytics.users?.total ?? 0}
            label="Total Users"
            color="var(--primary)"
            bg="var(--primary-light)"
            delay={0}
          />
        </div>
        <div className="col-md-3 col-sm-6">
          <StatCard
            icon={FaRocket}
            value={analytics.system?.active_users_last_24h ?? 0}
            label="Active (24h)"
            color="var(--success)"
            bg="var(--success-light)"
            delay={50}
          />
        </div>
        <div className="col-md-3 col-sm-6">
          <StatCard
            icon={FaChartBar}
            value={analytics.reviews?.total ?? 0}
            label="Total Reviews"
            color="var(--info)"
            bg="var(--info-light)"
            delay={100}
          />
        </div>
        <div className="col-md-3 col-sm-6">
          <StatCard
            icon={FaCode}
            value={langEntries.length}
            label="Languages Used"
            color="var(--warning)"
            bg="var(--warning-light)"
            delay={150}
          />
        </div>
      </div>

      <div className="row g-4 mb-4">
        {/* ── Language breakdown ─────────────────────────────── */}
        <div className="col-lg-6">
          <div className="paas-card h-100 paas-animate-slide-in" style={{ animationDelay: '200ms' }}>
            <div className="d-flex justify-content-between align-items-center mb-4">
              <div>
                <h3 className="fw-bold mb-1">Language Usage</h3>
                <p className="mb-0 text-muted" style={{ fontSize: '0.8rem' }}>Reviews by programming language</p>
              </div>
              <FaCode style={{ color: 'var(--primary)', opacity: 0.5, fontSize: '1.2rem' }} />
            </div>

            {langEntries.length === 0 ? (
              <div className="text-center py-4" style={{ color: 'var(--text-muted)' }}>
                <FaCode size={32} style={{ opacity: 0.3, marginBottom: '8px' }} />
                <p style={{ fontSize: '0.85rem' }}>No language data yet</p>
              </div>
            ) : (
              <div className="d-flex flex-column gap-2">
                {langEntries.map(([lang, count]) => {
                  const max   = langEntries[0][1] || 1;
                  const pct   = Math.round((count / max) * 100);
                  const color = langColor(lang);
                  return (
                    <div key={lang}>
                      <div className="d-flex justify-content-between mb-1">
                        <span style={{ fontSize: '0.82rem', fontWeight: 600, textTransform: 'capitalize', color: 'var(--text-secondary)' }}>
                          {lang}
                        </span>
                        <span style={{ fontSize: '0.82rem', fontWeight: 700, color }}>
                          {count}
                        </span>
                      </div>
                      <div style={{ height: '6px', borderRadius: '4px', background: 'var(--surface-container-high)', overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${pct}%`, background: color, borderRadius: '4px', transition: 'width 0.6s ease' }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* ── Recent Activity ────────────────────────────────── */}
        <div className="col-lg-6">
          <div className="paas-card h-100 paas-animate-slide-in" style={{ animationDelay: '250ms' }}>
            <div className="d-flex justify-content-between align-items-center mb-4">
              <div>
                <h3 className="fw-bold mb-1">Recent Activity</h3>
                <p className="mb-0 text-muted" style={{ fontSize: '0.8rem' }}>Latest user actions across the platform</p>
              </div>
              <FaHistory style={{ color: 'var(--primary)', opacity: 0.5, fontSize: '1.2rem' }} />
            </div>

            {recentActivity.length === 0 ? (
              <div className="text-center py-4" style={{ color: 'var(--text-muted)' }}>
                <FaHistory size={32} style={{ opacity: 0.3, marginBottom: '8px' }} />
                <p style={{ fontSize: '0.85rem' }}>No recent activity</p>
              </div>
            ) : (
              <div style={{ maxHeight: '320px', overflowY: 'auto' }} className="d-flex flex-column gap-2">
                {recentActivity.slice(0, 12).map((activity, index) => (
                  <div
                    key={index}
                    style={{
                      display: 'flex', alignItems: 'flex-start', gap: '10px',
                      padding: '8px 10px', borderRadius: 'var(--radius-sm)',
                      background: 'color-mix(in srgb, var(--surface-container-highest) 50%, transparent)',
                    }}
                  >
                    <div style={{
                      width: '28px', height: '28px', borderRadius: '50%', flexShrink: 0,
                      background: 'var(--primary-light)', color: 'var(--primary)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.7rem',
                    }}>
                      {(activity.user?.email || 'U')[0].toUpperCase()}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {activity.user?.email || 'Unknown'}
                      </div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        {activity.action}
                      </div>
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', flexShrink: 0 }}>
                      {formatToIST(activity.timestamp)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ── System Health ──────────────────────────────────── */}
      <div className="paas-card mb-4 paas-animate-slide-in" style={{ animationDelay: '300ms' }}>
        <div className="d-flex justify-content-between align-items-center mb-4">
          <div>
            <h3 className="fw-bold mb-1 d-flex align-items-center gap-2">
              <FaHeartbeat style={{ color: 'var(--danger)' }} />
              System Health
              {overallHealth && (
                <span style={{
                  padding: '2px 10px', borderRadius: 'var(--radius-full)',
                  fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.5px',
                  background: `color-mix(in srgb, ${healthColor} 14%, transparent)`,
                  color: healthColor, border: `1px solid color-mix(in srgb, ${healthColor} 30%, transparent)`,
                }}>
                  {overallHealth}
                </span>
              )}
            </h3>
            <p className="mb-0 text-muted" style={{ fontSize: '0.8rem' }}>Live status of all platform services</p>
          </div>
          <Button
            className="paas-btn paas-btn-secondary d-flex align-items-center"
            onClick={fetchHealth}
            disabled={healthLoading}
            size="sm"
          >
            <FaSync className={`me-2 ${healthLoading ? 'fa-spin' : ''}`} />
            Refresh
          </Button>
        </div>

        {!health ? (
          <div className="text-center py-3 text-muted" style={{ fontSize: '0.85rem' }}>Checking services...</div>
        ) : (
          <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
            {Object.entries(health.services || health.checks || {}).length === 0 ? (
              <p className="text-muted mb-0" style={{ fontSize: '0.85rem' }}>No service data available.</p>
            ) : (
              Object.entries(health.services || health.checks || {}).map(([name, info]) => (
                <ServiceBadge key={name} name={name} info={info} />
              ))
            )}
          </div>
        )}
      </div>

      {/* ── Quick Actions ──────────────────────────────────── */}
      <div className="paas-card paas-animate-slide-in" style={{ animationDelay: '350ms' }}>
        <div className="mb-4">
          <h3 className="fw-bold mb-1">Quick Actions</h3>
          <p className="mb-0 text-muted" style={{ fontSize: '0.8rem' }}>Jump to common administrative tasks</p>
        </div>
        <div className="row g-3">
          <div className="col-md-4 col-sm-6">
            <QuickAction label="Manage Users"          icon={FaUsers}      onClick={() => navigate('/admin/users')}      color="var(--primary)" />
          </div>
          <div className="col-md-4 col-sm-6">
            <QuickAction label="View Analytics"        icon={FaChartBar}   onClick={() => navigate('/admin/analytics')}  color="var(--info)" />
          </div>
          <div className="col-md-4 col-sm-6">
            <QuickAction label="System Logs"           icon={FaTerminal}   onClick={() => navigate('/admin/logs')}       color="var(--warning)" />
          </div>
          <div className="col-md-4 col-sm-6">
            <QuickAction label="API Key Monitor"       icon={FaKey}        onClick={() => navigate('/admin/api-keys')}   color="var(--accent)" />
          </div>
          <div className="col-md-4 col-sm-6">
            <QuickAction label="Ticket Management"     icon={FaTicketAlt}  onClick={() => navigate('/admin/tickets')}    color="var(--success)" />
          </div>
          <div className="col-md-4 col-sm-6">
            <QuickAction label="Submit Dev Report"     icon={FaBug}        onClick={() => setShowReportModal(true)}      color="var(--danger)" />
          </div>
        </div>
      </div>

      {/* ── Report to Developers Modal ──────────────────────── */}
      <Modal show={showReportModal} onHide={() => !isSending && setShowReportModal(false)} centered size="lg">
        <Modal.Header closeButton className="border-0">
          <Modal.Title className="fw-bold d-flex align-items-center gap-2">
            <FaBug style={{ color: 'var(--danger)' }} />
            Submit Developer Report
          </Modal.Title>
        </Modal.Header>
        <Modal.Body className="pt-0">
          <p className="text-muted mb-4" style={{ fontSize: '0.875rem' }}>
            Reports are submitted as internal support tickets and will be reviewed by the development team.
          </p>
          <Form>
            <Row className="g-3">
              <Col md={6}>
                <Form.Group>
                  <Form.Label className="paas-label">Report Type</Form.Label>
                  <Form.Select value={reportData.type} onChange={e => setReportData(p => ({ ...p, type: e.target.value }))}>
                    <option value="General Report">General Report</option>
                    <option value="Bug Report">Bug Report</option>
                    <option value="Feature Request">Feature Request</option>
                    <option value="System Issue">System Issue</option>
                    <option value="Security Concern">Security Concern</option>
                    <option value="Performance Issue">Performance Issue</option>
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col md={3}>
                <Form.Group>
                  <Form.Label className="paas-label">Priority</Form.Label>
                  <Form.Select value={reportData.priority} onChange={e => setReportData(p => ({ ...p, priority: e.target.value }))}>
                    <option value="low">Low</option>
                    <option value="normal">Normal</option>
                    <option value="high">High</option>
                    <option value="urgent">Urgent</option>
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col md={3}>
                <Form.Group>
                  <Form.Label className="paas-label">Category</Form.Label>
                  <Form.Select value={reportData.category} onChange={e => setReportData(p => ({ ...p, category: e.target.value }))}>
                    <option value="general">General</option>
                    <option value="bug">Bug</option>
                    <option value="feature">Feature</option>
                    <option value="security">Security</option>
                    <option value="performance">Performance</option>
                    <option value="other">Other</option>
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col xs={12}>
                <Form.Group>
                  <Form.Label className="paas-label">Title</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="Brief summary of the issue or request"
                    value={reportData.title}
                    onChange={e => setReportData(p => ({ ...p, title: e.target.value }))}
                    disabled={isSending}
                  />
                </Form.Group>
              </Col>
              <Col xs={12}>
                <Form.Group>
                  <Form.Label className="paas-label">Description</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={5}
                    placeholder="Detailed description — include steps to reproduce, expected vs actual behavior, environment details, etc."
                    value={reportData.description}
                    onChange={e => setReportData(p => ({ ...p, description: e.target.value }))}
                    disabled={isSending}
                  />
                </Form.Group>
              </Col>
            </Row>
          </Form>
        </Modal.Body>
        <Modal.Footer className="border-0">
          <Button variant="link" style={{ color: 'var(--text-muted)' }} onClick={() => setShowReportModal(false)} disabled={isSending}>
            Cancel
          </Button>
          <Button
            className="paas-btn paas-btn-primary"
            onClick={handleSubmitReport}
            disabled={isSending || !reportData.title.trim() || !reportData.description.trim()}
          >
            {isSending ? (
              <><span className="spinner-border spinner-border-sm me-2" />Submitting...</>
            ) : (
              <><FaBug className="me-2" />Submit Report</>
            )}
          </Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default AdminDashboard;
