import React, { useState, useEffect } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from './NotificationSystem';
import { Container, Form, Alert, Button } from 'react-bootstrap';
import { FaLock, FaCheckCircle, FaArrowLeft } from 'react-icons/fa';

const ResetPassword = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');

  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [tokenValid, setTokenValid] = useState(null);
  const { resetPassword, verifyResetToken } = useAuth();
  const { addNotification } = useNotifications();
  const navigate = useNavigate();

  useEffect(() => {
    const verifyToken = async () => {
      if (!token) {
        setTokenValid(false);
        setError('Invalid reset link. Please request a new password reset.');
        return;
      }

      try {
        await verifyResetToken(token);
        setTokenValid(true);
      } catch (error) {
        setTokenValid(false);
        setError('Invalid or expired reset link. Please request a new password reset.');
      }
    };

    verifyToken();
  }, [token, verifyResetToken]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    // Password validation
    if (password.length < 6) {
      setError('Password must be at least 6 characters long');
      return;
    }

    const hasUpperCase = /[A-Z]/.test(password);
    const hasLowerCase = /[a-z]/.test(password);
    const hasDigit = /[0-9]/.test(password);
    const hasSpecial = /[^A-Za-z0-9]/.test(password);

    const strengthScore = [hasUpperCase, hasLowerCase, hasDigit, hasSpecial].filter(Boolean).length;

    if (strengthScore < 2) {
      setError('Password must contain at least 2 of: uppercase letters, lowercase letters, numbers, or special characters');
      return;
    }

    setLoading(true);

    try {
      await resetPassword(token, password);
      addNotification('Password reset successfully! Please login with your new password.', 'success');
      navigate('/login');
    } catch (error) {
      const errorMessage = error.response?.data?.error || 'Failed to reset password';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
    }
    setLoading(false);
  };

  if (tokenValid === null) {
    return (
      <div className="min-vh-100 d-flex align-items-center justify-content-center">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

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
                  {tokenValid ? (
                    <FaLock style={{ fontSize: '1.75rem' }} />
                  ) : (
                    <FaCheckCircle style={{ fontSize: '1.75rem', color: 'var(--danger)' }} />
                  )}
                </div>
                <h2 className="auth-title fw-bold mb-2 paas-text-gradient" style={{ fontSize: '1.75rem' }}>
                  {tokenValid ? 'Reset Password' : 'Invalid Link'}
                </h2>
                <p className="auth-subtitle">
                  {tokenValid ? 'Enter your new password' : 'Password reset link is invalid or expired'}
                </p>
              </div>

              {error && (
                <Alert
                  variant="danger"
                  className="auth-alert paas-animate-slide-in mb-4"
                >
                  {error}
                </Alert>
              )}

              {tokenValid && (
                <Form onSubmit={handleSubmit}>
                  <Form.Group className="mb-4">
                    <Form.Label className="paas-label">
                      <FaLock className="me-2" style={{ color: 'var(--primary)' }} />New Password
                    </Form.Label>
                    <Form.Control
                      type="password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      required
                      className="paas-input auth-input"
                      placeholder="Enter new password"
                    />
                    <Form.Text className="text-muted">
                      Must be at least 6 characters with 2 of: uppercase, lowercase, numbers, special chars
                    </Form.Text>
                  </Form.Group>

                  <Form.Group className="mb-5">
                    <Form.Label className="paas-label">Confirm New Password</Form.Label>
                    <Form.Control
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      required
                      className="paas-input auth-input"
                      placeholder="Confirm new password"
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
                        Resetting...
                      </>
                    ) : (
                      'Reset Password'
                    )}
                  </Button>
                </Form>
              )}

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

export default ResetPassword;
