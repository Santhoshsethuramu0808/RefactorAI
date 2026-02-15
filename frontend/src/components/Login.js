import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import { Container, Form, Alert, Button } from 'react-bootstrap';
import { FaSignInAlt, FaEnvelope, FaLock, FaCode } from 'react-icons/fa';

const Login = () => {
  const [formData, setFormData] = useState({ email: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const { addNotification } = useNotifications();
  const navigate = useNavigate();

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const user = await login(formData.email, formData.password);
      addNotification('Login successful!', 'success');
      navigate(user.role === 'admin' ? '/admin' : '/dashboard');
    } catch (error) {
      const errorMessage = error.response?.data?.message || 'Login failed';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
    }
    setLoading(false);
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center position-relative">
      {/* Animated Background */}
      <div className="paas-background"></div>

      <Container className="position-relative" style={{ zIndex: 1 }}>
        <div className="row justify-content-center">
          <div className="col-md-6 col-lg-5">
            <div className="paas-glass-card paas-animate-fade-in" style={{ padding: 'var(--space-8)' }}>
              {/* Logo & Title */}
              <div className="text-center mb-5">
                <div className="paas-sidebar-brand-icon mx-auto mb-4" style={{ width: '64px', height: '64px' }}>
                  <FaCode style={{ fontSize: '1.75rem' }} />
                </div>
                <h2 className="fw-bold mb-2 paas-text-gradient" style={{ fontSize: '1.75rem' }}>AI Code Reviewer</h2>
                <p className="mb-0" style={{ color: 'var(--text-secondary)' }}>Sign in to your account</p>
              </div>

              {error && (
                <Alert
                  variant="danger"
                  className="paas-animate-slide-in mb-4"
                  style={{ border: '1px solid var(--danger)', background: 'var(--danger-light)', color: 'var(--danger)' }}
                >
                  {error}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-4">
                  <Form.Label className="paas-label">
                    <FaEnvelope className="me-2" style={{ color: 'var(--primary)' }} />Email Address
                  </Form.Label>
                  <Form.Control
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                    required
                    className="paas-input"
                    placeholder="Enter your email"
                  />
                </Form.Group>

                <Form.Group className="mb-5">
                  <Form.Label className="paas-label">
                    <FaLock className="me-2" style={{ color: 'var(--primary)' }} />Password
                  </Form.Label>
                  <Form.Control
                    type="password"
                    name="password"
                    value={formData.password}
                    onChange={handleChange}
                    required
                    className="paas-input"
                    placeholder="Enter your password"
                  />
                </Form.Group>

                <Button
                  type="submit"
                  className="paas-btn-primary w-100"
                  style={{ padding: 'var(--space-3)', fontSize: '1rem' }}
                  disabled={loading}
                >
                  {loading ? (
                    <>
                      <span className="spinner-border spinner-border-sm me-2" role="status"></span>
                      Signing in...
                    </>
                  ) : (
                    <>
                      <FaSignInAlt className="me-2" />
                      Sign In
                    </>
                  )}
                </Button>
              </Form>

              <div className="text-center mt-5">
                <p className="mb-0" style={{ color: 'var(--text-secondary)' }}>
                  Don't have an account?{' '}
                  <Link
                    to="/register"
                    className="text-decoration-none fw-bold"
                    style={{ color: 'var(--primary)' }}
                  >
                    Register Now
                  </Link>
                </p>
              </div>
            </div>

            {/* Additional Info */}
            <div className="text-center mt-4" style={{ color: 'var(--text-muted)' }}>
              <p className="mb-0">AI-powered code review · Secure · Fast</p>
            </div>
          </div>
        </div>
      </Container>
    </div>
  );
};

export default Login;
