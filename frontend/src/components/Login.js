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
      <div className="modern-background"></div>

      <Container className="position-relative" style={{ zIndex: 1 }}>
        <div className="row justify-content-center">
          <div className="col-md-6 col-lg-5">
            <div className="glass-card animate-fade-in p-4">
              {/* Logo & Title */}
              <div className="text-center mb-4">
                <div className="bg-primary bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center mx-auto mb-3" style={{ width: '64px', height: '64px' }}>
                  <FaCode className="text-primary" style={{ fontSize: '1.5rem' }} />
                </div>
                <h2 className="fw-bold mb-2">AI Code Reviewer</h2>
                <p className="text-secondary mb-0">Sign in to your account</p>
              </div>

              {error && (
                <Alert
                  variant="danger"
                  className="animate-slide-in"
                >
                  {error}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-3">
                  <Form.Label className="form-label-modern">
                    <FaEnvelope className="me-2" />Email Address
                  </Form.Label>
                  <Form.Control
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                    required
                    className="form-control-modern"
                  />
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Label className="form-label-modern">
                    <FaLock className="me-2" />Password
                  </Form.Label>
                  <Form.Control
                    type="password"
                    name="password"
                    value={formData.password}
                    onChange={handleChange}
                    required
                    className="form-control-modern"
                  />
                </Form.Group>

                <Button
                  variant="primary"
                  type="submit"
                  className="w-100 py-2"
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

              <div className="text-center mt-4">
                <p className="text-secondary mb-0">
                  Don't have an account?{' '}
                  <Link
                    to="/register"
                    className="text-decoration-none"
                  >
                    <span className="fw-bold text-primary">Register Now</span>
                  </Link>
                </p>
              </div>
            </div>

            {/* Additional Info */}
            <div className="text-center mt-4 text-muted">
              <p className="mb-0">AI-powered code review · Secure · Fast</p>
            </div>
          </div>
        </div>
      </Container>
    </div>
  );
};

export default Login;
