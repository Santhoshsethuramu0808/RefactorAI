import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import api, { clearApiCache } from '../services/api';
import {
  FaCrown,
  FaRocket,
  FaStar,
  FaCheck,
  FaTimes,
  FaDownload,
  FaFileInvoice,
  FaChartBar,
  FaSync,
  FaCreditCard,
  FaTag,
  FaLock
} from 'react-icons/fa';
import {
  Container,
  Row,
  Col,
  Card,
  Button,
  Badge,
  Table,
  ProgressBar,
  Alert,
  Modal
} from 'react-bootstrap';
import { LoadingOverlay } from './loading';

const Subscription = () => {
  const [subscription, setSubscription] = useState(null);
  const [plans, setPlans] = useState(null);
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [upgrading, setUpgrading] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [showUpgradeModal, setShowUpgradeModal] = useState(false);

  const { addNotification } = useNotifications();

  const fetchSubscription = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/subscription/current');
      setSubscription(response.data);
    } catch (error) {
      console.error('Error fetching subscription:', error);
      addNotification('Failed to load subscription details', 'danger');
    } finally {
      setLoading(false);
    }
  }, [addNotification]);

  const fetchPlans = useCallback(async () => {
    try {
      const response = await api.get('/subscription/plans');
      setPlans(response.data.plans);
    } catch (error) {
      console.error('Error fetching plans:', error);
    }
  }, []);

  const fetchInvoices = useCallback(async () => {
    try {
      const response = await api.get('/subscription/invoices');
      setInvoices(response.data.invoices || []);
    } catch (error) {
      console.error('Error fetching invoices:', error);
    }
  }, []);

  useEffect(() => {
    fetchSubscription();
    fetchPlans();
    fetchInvoices();
  }, [fetchSubscription, fetchPlans, fetchInvoices]);

  const handleUpgrade = async (planName) => {
    setSelectedPlan(planName);
    setShowUpgradeModal(true);
  };

  const confirmUpgrade = async () => {
    setUpgrading(true);
    try {
      await api.post('/subscription/upgrade', { plan_name: selectedPlan });

      // Clear cached subscription data so the refreshes below fetch fresh state
      clearApiCache('/subscription/');

      addNotification(`Successfully upgraded to ${selectedPlan}!`, 'success');
      setShowUpgradeModal(false);
      fetchSubscription();
      fetchInvoices();
    } catch (error) {
      console.error('Error upgrading:', error);
      addNotification(error.response?.data?.error || error.response?.data?.message || 'Failed to upgrade subscription', 'danger');
    } finally {
      setUpgrading(false);
    }
  };

  const downloadInvoice = async (invoiceId) => {
    try {
      const response = await api.get(`/subscription/invoices/${invoiceId}/pdf`, {
        responseType: 'blob'
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `invoice-${invoiceId}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);

      addNotification('Invoice downloaded successfully', 'success');
    } catch (error) {
      console.error('Error downloading invoice:', error);
      addNotification('Failed to download invoice', 'danger');
    }
  };

  const getPlanIcon = (planName) => {
    switch (planName) {
      case 'premium': return <FaCrown className="text-warning" />;
      case 'pro': return <FaStar className="text-primary" />;
      default: return <FaTag className="text-muted" />;
    }
  };

  const getPlanBadge = (planName) => {
    const variant = planName === 'premium' ? 'warning' : planName === 'pro' ? 'primary' : 'secondary';
    return <Badge bg={variant} className="text-uppercase ms-2">{planName}</Badge>;
  };

  const getUsagePercentage = (used, limit) => {
    if (limit === 0) return 0;
    return Math.min(100, Math.round((used / limit) * 100));
  };

  const getUsageColor = (percentage) => {
    if (percentage >= 90) return 'var(--danger)';
    if (percentage >= 70) return 'var(--warning)';
    return 'var(--primary)';
  };

  return (
    <Layout>
      <LoadingOverlay isLoading={loading} message="Loading subscription details..." />
      <div className="paas-background"></div>

      <Container fluid className="position-relative" style={{ zIndex: 1, paddingBottom: '3rem' }}>

        {/* Page Hero */}
        <div className="page-hero paas-animate-fade-in d-flex justify-content-between align-items-end mb-4">
          <div>
            <h1 className="fw-bold mb-1 paas-text-gradient">
              <FaCrown className="me-2" style={{ color: 'var(--warning)' }} />
              Subscription & Billing
            </h1>
            <p className="mb-0 text-muted" style={{ fontSize: '0.875rem' }}>
              Manage your current plan, usage limits, and invoices.
            </p>
          </div>
          <Button
            variant="outline-primary"
            onClick={fetchSubscription}
            className="paas-btn-secondary d-flex align-items-center"
          >
            <FaSync className="me-2" />
            Refresh
          </Button>
        </div>

        {subscription && (
          <>
            {/* Current Plan & Usage Summary Card */}
            <div className="paas-card mb-5 paas-animate-slide-in" style={{ padding: 'var(--space-4)', borderTop: '4px solid var(--primary)' }}>
              <Row>
                {/* Left Side: Plan Info */}
                <Col md={5} className="border-end px-4">
                  <div className="d-flex align-items-center mb-3">
                    <div className="paas-stat-icon" style={{ marginBottom: 0, width: '48px', height: '48px', fontSize: '1.5rem', background: 'var(--surface-light)' }}>
                      {getPlanIcon(subscription.plan_details.name)}
                    </div>
                    <div className="ms-3">
                      <h4 className="fw-bold mb-0 text-capitalize text-primary" style={{ fontFamily: 'var(--font-heading)' }}>
                        {subscription.plan_details.name} Plan
                      </h4>
                      <div className="d-flex align-items-center mt-1">
                        <span className="paas-badge bg-success bg-opacity-10 text-success border border-success border-opacity-25 d-flex align-items-center gap-1">
                          <FaCheck size={10} /> Active
                        </span>
                      </div>
                    </div>
                  </div>
                  <h2 className="fw-bold mb-0 mt-3" style={{ fontSize: '1.75rem', color: 'var(--text-primary)' }}>
                    &#8377;{subscription.plan_details.price}
                    <span className="text-muted fw-normal" style={{ fontSize: '0.9rem' }}>/month</span>
                  </h2>
                  <p className="text-muted small mt-2">
                    Billed monthly. Auto-renews on {new Date(subscription.usage.last_reset).toLocaleDateString()}.
                  </p>
                </Col>

                {/* Right Side: Usage */}
                <Col md={7} className="px-5">
                  <h6 className="fw-bold mb-4 d-flex align-items-center" style={{ color: 'var(--text-primary)' }}>
                    <FaChartBar className="me-2 text-primary" />
                    Usage This Month
                  </h6>

                  {/* Reviews Bar */}
                  <div className="mb-4">
                    <div className="d-flex justify-content-between mb-2">
                      <span className="fw-semibold text-muted" style={{ fontSize: '0.9rem' }}>Code Reviews</span>
                      <span className="fw-bold" style={{ fontSize: '0.9rem' }}>
                        {subscription.usage.reviews_this_month} / {subscription.usage.reviews_limit}
                        <span className="text-muted fw-normal ms-1">used</span>
                      </span>
                    </div>
                    <div className="paas-progress" style={{ height: '10px' }}>
                      <div
                        className="paas-progress-bar paas-animate-slide-in"
                        style={{
                          width: `${getUsagePercentage(subscription.usage.reviews_this_month, subscription.usage.reviews_limit)}%`,
                          background: getUsageColor(getUsagePercentage(subscription.usage.reviews_this_month, subscription.usage.reviews_limit)),
                        }}
                      />
                    </div>
                  </div>

                  {/* Code Gen Bar */}
                  <div className="mb-3">
                    <div className="d-flex justify-content-between mb-2">
                      <span className="fw-semibold text-muted" style={{ fontSize: '0.9rem' }}>Code Generation</span>
                      <span className="fw-bold" style={{ fontSize: '0.9rem' }}>
                        {subscription.usage.code_gen_count} / {subscription.usage.code_gen_limit}
                        <span className="text-muted fw-normal ms-1">used</span>
                      </span>
                    </div>
                    <div className="paas-progress" style={{ height: '10px' }}>
                      <div
                        className="paas-progress-bar paas-animate-slide-in"
                        style={{
                          width: `${getUsagePercentage(subscription.usage.code_gen_count, subscription.usage.code_gen_limit)}%`,
                          background: getUsageColor(getUsagePercentage(subscription.usage.code_gen_count, subscription.usage.code_gen_limit)),
                          animationDelay: '100ms'
                        }}
                      />
                    </div>
                  </div>
                </Col>
              </Row>
            </div>

            {/* Plan Locked Alert */}
            {subscription.subscription.plan_locked_until && (
              <Alert
                className="mb-5 d-flex align-items-center paas-animate-slide-in"
                style={{
                  background: 'var(--warning-light)',
                  border: '1px solid rgba(245, 158, 11, 0.3)',
                  color: '#b45309',
                  borderRadius: 'var(--radius-md)'
                }}
              >
                <div className="rounded-circle p-2 me-3" style={{ background: 'rgba(245, 158, 11, 0.2)' }}>
                  <FaLock size={20} />
                </div>
                <div>
                  <h6 className="fw-bold mb-1">Plan Configuration Locked</h6>
                  <p className="mb-0" style={{ fontSize: '0.9rem' }}>
                    You've already started a new billing cycle this month. You can switch to a different paid plan starting <strong className="fw-bold">{new Date(subscription.subscription.plan_locked_until).toLocaleDateString()}</strong>.
                    Downgrades to the Free plan are always available.
                  </p>
                </div>
              </Alert>
            )}

            {/* Upgrade Plans Grid */}
            <div className="mb-5">
              <h3 className="fw-bold mb-4 text-primary" style={{ fontFamily: 'var(--font-heading)' }}>Available Plans</h3>
              <Row className="g-4">
                {plans && Object.entries(plans).map(([key, plan]) => {
                  const isCurrentPlan = key === subscription.subscription.plan_name;
                  const isLocked = subscription.subscription.plan_locked_until && key !== 'free' && !isCurrentPlan;
                  const isRecommended = key === 'pro'; // Highlight Pro plan

                  return (
                    <Col key={key} lg={4}>
                      <div
                        className={`paas-card h-100 d-flex flex-column paas-animate-slide-in ${isCurrentPlan ? 'border-primary shadow-sm' : ''} ${isRecommended && !isCurrentPlan ? 'border-accent' : ''}`}
                        style={{
                          transform: isCurrentPlan ? 'scale(1.02)' : 'none',
                          opacity: isLocked ? 0.8 : 1,
                          padding: 'var(--space-4)',
                          position: 'relative',
                          borderWidth: isCurrentPlan || isRecommended ? '2px' : '1px'
                        }}
                      >
                        {isCurrentPlan && (
                          <div className="position-absolute top-0 end-0 mt-3 me-3">
                            <span className="paas-badge paas-badge-primary">Current Plan</span>
                          </div>
                        )}
                        {isRecommended && !isCurrentPlan && (
                          <div className="position-absolute" style={{
                            top: '-12px', left: '50%', transform: 'translateX(-50%)',
                            background: 'var(--gradient-accent)',
                            color: 'white', padding: '4px 16px', borderRadius: '20px',
                            fontSize: '0.8rem', fontWeight: 'bold', textTransform: 'uppercase', letterSpacing: '1px'
                          }}>
                            Most Popular
                          </div>
                        )}

                        <div className="text-center mb-4 mt-2">
                          <div
                            className="mx-auto mb-3 d-flex align-items-center justify-content-center rounded-circle"
                            style={{
                              width: '64px', height: '64px', fontSize: '1.8rem',
                              background: isCurrentPlan ? 'var(--primary-light)' : 'var(--surface-light)',
                              color: isCurrentPlan ? 'var(--primary)' : 'var(--text-primary)'
                            }}
                          >
                            {getPlanIcon(plan.name)}
                          </div>
                          <h4 className="fw-bold text-capitalize text-primary mb-1" style={{ fontFamily: 'var(--font-heading)' }}>
                            {plan.name}
                          </h4>
                          <h2 className="fw-bold mb-0" style={{ fontSize: '1.75rem' }}>
                            &#8377;{plan.price}
                            <span className="text-muted fw-normal" style={{ fontSize: '1rem' }}>/mo</span>
                          </h2>
                        </div>

                        <div className="mb-4">
                          <div className="d-flex justify-content-between mb-2 pb-2 border-bottom">
                            <span className="text-muted fw-semibold" style={{ fontSize: '0.9rem' }}>Code Reviews</span>
                            <span className="fw-bold">{plan.reviews_per_month} / mo</span>
                          </div>
                          <div className="d-flex justify-content-between mb-2">
                            <span className="text-muted fw-semibold" style={{ fontSize: '0.9rem' }}>Code Gen</span>
                            <span className="fw-bold">{plan.code_gen_per_month} / mo</span>
                          </div>
                        </div>

                        <ul className="list-unstyled mb-4 flex-grow-1">
                          {plan.features.slice(0, 5).map((feature, idx) => (
                            <li key={idx} className="mb-3 d-flex align-items-start" style={{ fontSize: '0.9rem' }}>
                              <div className="rounded-circle p-1 me-3 flex-shrink-0" style={{ background: 'var(--success-light)', color: 'var(--success)', display: 'flex' }}>
                                <FaCheck size={10} />
                              </div>
                              <span style={{ color: 'var(--text-secondary)' }}>{feature}</span>
                            </li>
                          ))}
                        </ul>

                        <div className="mt-auto">
                          {isLocked ? (
                            <Button
                              variant="secondary"
                              className="w-100 py-3 fw-bold bg-secondary border-0"
                              disabled
                              style={{ borderRadius: 'var(--radius-md)' }}
                            >
                              <FaLock className="me-2" />
                              Available {new Date(subscription.subscription.plan_locked_until).toLocaleDateString([], { month: 'short', day: 'numeric' })}
                            </Button>
                          ) : (
                            <Button
                              className={`w-100 py-3 fw-bold border-0 ${isCurrentPlan ? 'paas-btn-secondary' : isRecommended ? 'paas-btn-primary' : 'paas-btn-primary shadow-sm'}`}
                              disabled={isCurrentPlan}
                              onClick={() => handleUpgrade(key)}
                              style={{
                                borderRadius: 'var(--radius-md)',
                                background: isCurrentPlan ? 'var(--surface-light)' : isRecommended ? 'var(--gradient-accent)' : 'var(--primary)'
                              }}
                            >
                              {isCurrentPlan ? 'Active Plan' : `Upgrade to ${plan.name}`}
                            </Button>
                          )}
                        </div>
                      </div>
                    </Col>
                  );
                })}
              </Row>
            </div>

            {/* Feature Comparison Table */}
            <div className="mb-5 paas-animate-slide-in">
              <h3 className="fw-bold mb-4 text-primary" style={{ fontFamily: 'var(--font-heading)' }}>Feature Comparison</h3>
              <div className="paas-card p-0 overflow-hidden">
                <Table responsive hover className="mb-0" style={{ borderCollapse: 'collapse' }}>
                  <thead className="bg-light border-bottom">
                    <tr>
                      <th className="py-4 ps-4 border-end-0 bg-transparent text-muted text-uppercase" style={{ fontSize: '0.85rem' }}>Feature</th>
                      <th className="text-center py-4 bg-transparent text-primary fw-bold">Free</th>
                      <th className="text-center py-4 bg-transparent text-primary fw-bold position-relative">
                        Pro
                        <span className="position-absolute top-0 start-50 translate-middle-x badge bg-accent rounded-pill" style={{ fontSize: '0.6rem', marginTop: '12px' }}>POPULAR</span>
                      </th>
                      <th className="text-center py-4 bg-transparent text-primary fw-bold">Premium</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-bottom">
                      <td className="ps-4 py-3 fw-semibold text-secondary">History Retention</td>
                      <td className="text-center py-3 text-muted">7 days</td>
                      <td className="text-center py-3 fw-semibold text-primary" style={{ background: 'var(--surface-light)' }}>90 days</td>
                      <td className="text-center py-3 text-muted">Unlimited</td>
                    </tr>
                    <tr className="border-bottom">
                      <td className="ps-4 py-3 fw-semibold text-secondary">Security Analysis</td>
                      <td className="text-center py-3"><FaTimes className="text-muted opacity-50" /></td>
                      <td className="text-center py-3" style={{ background: 'var(--surface-light)' }}><FaCheck className="text-success" /></td>
                      <td className="text-center py-3"><FaCheck className="text-success" /></td>
                    </tr>
                    <tr className="border-bottom">
                      <td className="ps-4 py-3 fw-semibold text-secondary">Performance Optimization</td>
                      <td className="text-center py-3"><FaTimes className="text-muted opacity-50" /></td>
                      <td className="text-center py-3" style={{ background: 'var(--surface-light)' }}><FaCheck className="text-success" /></td>
                      <td className="text-center py-3"><FaCheck className="text-success" /></td>
                    </tr>
                    <tr className="border-bottom">
                      <td className="ps-4 py-3 fw-semibold text-secondary">PDF Export</td>
                      <td className="text-center py-3"><FaTimes className="text-muted opacity-50" /></td>
                      <td className="text-center py-3" style={{ background: 'var(--surface-light)' }}><FaCheck className="text-success" /></td>
                      <td className="text-center py-3"><FaCheck className="text-success" /></td>
                    </tr>
                    <tr className="border-bottom">
                      <td className="ps-4 py-3 fw-semibold text-secondary">Custom Rules</td>
                      <td className="text-center py-3"><FaTimes className="text-muted opacity-50" /></td>
                      <td className="text-center py-3" style={{ background: 'var(--surface-light)' }}><FaCheck className="text-success" /></td>
                      <td className="text-center py-3"><FaCheck className="text-success" /></td>
                    </tr>
                    <tr>
                      <td className="ps-4 py-3 fw-semibold text-secondary">Team Collaboration</td>
                      <td className="text-center py-3"><FaTimes className="text-muted opacity-50" /></td>
                      <td className="text-center py-3" style={{ background: 'var(--surface-light)' }}><FaTimes className="text-muted opacity-50" /></td>
                      <td className="text-center py-3"><FaCheck className="text-success" /></td>
                    </tr>
                  </tbody>
                </Table>
              </div>
            </div>

            {/* Invoices */}
            <div className="paas-animate-slide-in">
              <h3 className="fw-bold mb-4 text-primary" style={{ fontFamily: 'var(--font-heading)' }}>
                Billing History
              </h3>
              <div className="paas-card p-0 overflow-hidden">
                {invoices.length === 0 ? (
                  <div className="text-center py-5">
                    <div className="mx-auto mb-3 rounded-circle d-flex align-items-center justify-content-center" style={{ width: '80px', height: '80px', background: 'var(--surface-light)' }}>
                      <FaFileInvoice className="text-muted" style={{ fontSize: '2rem' }} />
                    </div>
                    <h5 className="fw-bold text-primary">No invoices yet</h5>
                    <p className="text-muted mb-0">Your billing history will appear here once you subscribe.</p>
                  </div>
                ) : (
                  <Table responsive hover className="mb-0" style={{ borderCollapse: 'collapse' }}>
                    <thead className="bg-light border-bottom">
                      <tr>
                        <th className="py-3 ps-4 border-end-0 bg-transparent text-muted text-uppercase" style={{ fontSize: '0.85rem' }}>Invoice #</th>
                        <th className="py-3 bg-transparent text-muted text-uppercase" style={{ fontSize: '0.85rem' }}>Date</th>
                        <th className="py-3 bg-transparent text-muted text-uppercase" style={{ fontSize: '0.85rem' }}>Amount</th>
                        <th className="py-3 bg-transparent text-muted text-uppercase" style={{ fontSize: '0.85rem' }}>Status</th>
                        <th className="py-3 text-end pe-4 bg-transparent text-muted text-uppercase" style={{ fontSize: '0.85rem' }}>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {invoices.map((invoice) => (
                        <tr key={invoice.id} className="border-bottom">
                          <td className="ps-4 py-3 align-middle">
                            <span className="fw-semibold font-monospace" style={{ fontSize: '0.9rem' }}>{invoice.invoice_number}</span>
                          </td>
                          <td className="py-3 align-middle">
                            <span className="text-muted" style={{ fontSize: '0.9rem' }}>{new Date(invoice.created_at).toLocaleDateString([], { year: 'numeric', month: 'short', day: 'numeric' })}</span>
                          </td>
                          <td className="py-3 align-middle">
                            <span className="fw-bold text-primary">
                              {invoice.currency === 'INR' ? '\u20B9' : ''}{invoice.total}
                            </span>
                          </td>
                          <td className="py-3 align-middle">
                            <span className={`paas-badge bg-${invoice.status === 'paid' ? 'success' : 'warning'} bg-opacity-10 text-${invoice.status === 'paid' ? 'success' : 'warning'} border border-${invoice.status === 'paid' ? 'success' : 'warning'} border-opacity-25`}>
                              {invoice.status}
                            </span>
                          </td>
                          <td className="text-end pe-4 py-3 align-middle">
                            <Button
                              variant="ghost"
                              size="sm"
                              className="paas-btn-ghost text-primary"
                              onClick={() => downloadInvoice(invoice.id)}
                            >
                              <FaDownload className="me-2" /> PDF
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                )}
              </div>
            </div>
          </>
        )}
      </Container>

      {/* Upgrade Confirmation Modal */}
      <Modal show={showUpgradeModal} onHide={() => setShowUpgradeModal(false)} centered contentClassName="border-0 shadow-lg paas-card">
        <Modal.Header closeButton className="border-bottom-0 pb-0">
          <Modal.Title className="fw-bold text-primary" style={{ fontFamily: 'var(--font-heading)' }}>
            <div className="d-flex align-items-center">
              <div className="rounded-circle d-flex justify-content-center align-items-center me-3" style={{ width: '40px', height: '40px', background: 'var(--primary-light)', color: 'var(--primary)' }}>
                <FaRocket />
              </div>
              Confirm Upgrade
            </div>
          </Modal.Title>
        </Modal.Header>
        <Modal.Body className="py-4 px-4">
          {plans && selectedPlan && (
            <div>
              <p className="text-muted" style={{ fontSize: '1.1rem' }}>
                You're upgrading to the <strong className="text-primary text-capitalize fw-bold">{plans[selectedPlan]?.name}</strong> plan.
              </p>

              <div className="paas-card paas-background-light p-4 mb-4" style={{ border: '2px solid var(--primary-light)' }}>
                <div className="d-flex justify-content-between align-items-center mb-3 border-bottom pb-3">
                  <div className="d-flex align-items-center">
                    <FaCreditCard className="me-2 text-primary" />
                    <span className="fw-semibold">Monthly Total</span>
                  </div>
                  <strong className="fs-4 text-primary">&#8377;{plans[selectedPlan]?.price}</strong>
                </div>
                <div className="d-flex align-items-start">
                  <FaStar className="me-2 mt-1 text-warning flex-shrink-0" />
                  <small className="text-muted">
                    This is a simulated billing flow. In production, you would securely checkout via Stripe.
                  </small>
                </div>
              </div>

              <h6 className="fw-bold text-primary mb-3">Plan includes:</h6>
              <ul className="list-unstyled mb-0">
                {plans[selectedPlan]?.features.slice(0, 4).map((feature, idx) => (
                  <li key={idx} className="mb-2 d-flex align-items-center">
                    <div className="rounded-circle p-1 me-2" style={{ background: 'var(--success-light)', color: 'var(--success)', display: 'flex' }}>
                      <FaCheck size={8} />
                    </div>
                    <span className="text-secondary">{feature}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Modal.Body>
        <Modal.Footer className="border-top-0 pt-0 px-4 pb-4">
          <Button variant="ghost" className="paas-btn-ghost text-muted shadow-none" onClick={() => setShowUpgradeModal(false)}>
            Cancel
          </Button>
          <Button className="paas-btn-primary px-4 py-2 shadow-sm rounded-pill border-0" onClick={confirmUpgrade} disabled={upgrading}>
            {upgrading ? (
              <span className="d-flex align-items-center"><span className="spinner-border spinner-border-sm me-2" role="status" /> Processing...</span>
            ) : (
              'Confirm Subscription'
            )}
          </Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default Subscription;
