import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from './NotificationSystem';
import { Container, Form, Alert, Button } from 'react-bootstrap';
import { FaKey, FaEnvelope, FaArrowLeft } from 'react-icons/fa';

const ForgotPassword = () => {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { forgotPassword } = useAuth();
  const { addNotification } = useNotifications();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setMessage('');

    try {
      await forgotPassword(email);
      setMessage('If an account exists with this email, a password reset link has been sent.');
      addNotification('Password reset email sent!', 'success');
    } catch (error) {
      const errorMessage = error.response?.data?.error || 'Failed to send reset email';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
    }
    setLoading(false);
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center position-relative">
      {/* Animated Background */}
      <div className="paas-canvas" aria-hidden="true"></div>

      <Container className="position-relative" style={{ zIndex: 1 }}>
        <div className="row justify-content-center">
          <div className="col-md-6 col-lg-5 auth-standalone-shell">
            <div className="paas-glass-card auth-standalone-card paas-animate-fade-in">
              {/* Logo & Title */}
              <div className="text-center mb-5">
                <div className="paas-sidebar-brand-icon mx-auto mb-4" style={{ width: '64px', height: '64px' }}>
                  <FaKey style={{ fontSize: '1.75rem' }} />
                </div>
                <h2 className="auth-title fw-bold mb-2 paas-text-gradient" style={{ fontSize: '1.75rem' }}>Forgot Password</h2>
                <p className="auth-subtitle">Enter your email to reset password</p>
              </div>

              {error && (
                <Alert
                  variant="danger"
                  className="auth-alert paas-animate-slide-in mb-4"
                >
                  {error}
                </Alert>
              )}

              {message && (
                <Alert
                  variant="success"
                  className="paas-animate-slide-in mb-4"
                  style={{
                    border: '1px solid color-mix(in srgb, var(--success) 30%, transparent)',
                    background: 'color-mix(in srgb, var(--success) 12%, transparent)',
                    color: 'var(--success)'
                  }}
                >
                  {message}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-4">
                  <Form.Label className="paas-label">
                    <FaEnvelope className="me-2" style={{ color: 'var(--primary)' }} />Email Address
                  </Form.Label>
                  <Form.Control
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    className="paas-input auth-input"
                    placeholder="Enter your email"
                  />
                </Form.Group>

                <Button
                  type="submit"
                  className="auth-primary-btn paas-btn paas-btn-primary w-100"
                  style={{ padding: 'var(--space-3)', fontSize: '1rem' }}
                  disabled={loading}
                >
                  {loading ? (
                    <>
                      <span className="spinner-border spinner-border-sm me-2" role="status"></span>
                      Sending...
                    </>
                  ) : (
                    <>
                      <FaKey className="me-2" />
                      Send Reset Link
                    </>
                  )}
                </Button>
              </Form>

              <div className="text-center mt-5">
                <Link
                  to="/login"
                  className="auth-link fw-bold d-inline-flex align-items-center"
                >
                  <FaArrowLeft className="me-2" />
                  Back to Login
                </Link>
              </div>
            </div>
          </div>
        </div>
      </Container>
    </div>
  );
};

export default ForgotPassword;
