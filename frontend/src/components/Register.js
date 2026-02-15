import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import { Container, Form, Button, Alert } from 'react-bootstrap';
import { FaUserPlus, FaUser, FaEnvelope, FaLock } from 'react-icons/fa';

const Register = () => {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    firstName: '',
    lastName: '',
    role: 'user' // enforced on backend as well
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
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
      await register(formData);
      addNotification('Registration successful!', 'success');
      navigate('/login');
    } catch (error) {
      const errorMessage = error.response?.data?.message || 'Registration failed';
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
                  <FaUserPlus style={{ fontSize: '1.75rem' }} />
                </div>
                <h2 className="fw-bold mb-2 paas-text-gradient" style={{ fontSize: '1.75rem' }}>AI Code Reviewer</h2>
                <p className="mb-0" style={{ color: 'var(--text-secondary)' }}>Create your account</p>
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
                <div className="row">
                  <Form.Group className="mb-4 col-md-6">
                    <Form.Label className="paas-label">
                      <FaUser className="me-2" style={{ color: 'var(--primary)' }} />First Name
                    </Form.Label>
                    <Form.Control
                      type="text"
                      name="firstName"
                      value={formData.firstName}
                      onChange={handleChange}
                      required
                      className="paas-input"
                      placeholder="First name"
                    />
                  </Form.Group>

                  <Form.Group className="mb-4 col-md-6">
                    <Form.Label className="paas-label">
                      <FaUser className="me-2" style={{ color: 'var(--primary)' }} />Last Name
                    </Form.Label>
                    <Form.Control
                      type="text"
                      name="lastName"
                      value={formData.lastName}
                      onChange={handleChange}
                      required
                      className="paas-input"
                      placeholder="Last name"
                    />
                  </Form.Group>
                </div>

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
                    placeholder="Create a password"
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
                      Creating account...
                    </>
                  ) : (
                    <>
                      <FaUserPlus className="me-2" />
                      Create Account
                    </>
                  )}
                </Button>
              </Form>

              <div className="text-center mt-5">
                <p className="mb-0" style={{ color: 'var(--text-secondary)' }}>
                  Already have an account?{' '}
                  <Link
                    to="/login"
                    className="text-decoration-none fw-bold"
                    style={{ color: 'var(--primary)' }}
                  >
                    Login
                  </Link>
                </p>
              </div>
            </div>
          </div>
        </div>
      </Container>
    </div>
  );
};

export default Register;