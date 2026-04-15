import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import { Alert, Button } from 'react-bootstrap';
import { FaUserPlus, FaUser, FaEnvelope, FaLock, FaCode, FaGoogle, FaGithub } from 'react-icons/fa';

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
  const [exiting, setExiting] = useState(false);
  const { register } = useAuth();
  const { addNotification } = useNotifications();
  const navigate = useNavigate();

  const getApiBaseUrl = () => {
    const configured = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';
    if (/^https?:\/\//i.test(configured)) {
      return configured.replace(/\/+$/, '');
    }
    const normalized = configured.startsWith('/') ? configured : `/${configured}`;
    return `${window.location.origin}${normalized}`.replace(/\/+$/, '');
  };

  const handleSocialLogin = async (provider) => {
    setLoading(true);
    setError('');
    try {
      const apiBaseUrl = getApiBaseUrl();
      const redirectUri = encodeURIComponent(`${apiBaseUrl}/oauth/callback/${provider}`);
      const response = await fetch(`${apiBaseUrl}/oauth/auth/${provider}?redirect_uri=${redirectUri}`);
      const data = await response.json();
      if (!response.ok || !data.auth_url) {
        throw new Error(data.error || `Failed to initialize ${provider} OAuth`);
      }
      window.location.assign(data.auth_url);
    } catch (error) {
      const errorMessage = error.message || `Failed to connect to ${provider}`;
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
      setLoading(false);
    }
  };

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
      // Fade-out transition before navigation
      setExiting(true);
      // Send user to login first; onboarding shown after first login via Dashboard
      setTimeout(() => {
        navigate('/login?registered=1');
      }, 180);
    } catch (error) {
      const errorMessage = error.response?.data?.error || error.response?.data?.message || 'Registration failed';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
      setLoading(false);
    }
  };

  const handleGoogleLogin = async () => {
    await handleSocialLogin('google');
  };

  const handleGithubLogin = async () => {
    await handleSocialLogin('github');
  };

  return (
    <div className="split-auth-container flex-row-reverse">
      {/* Right Panel: Hero */}
      <div className="split-hero">
        <div className="paas-animate-fade-in" style={{ zIndex: 1, paddingLeft: '2rem' }}>
          <div className="d-flex align-items-center mb-5">
            <div className="auth-brand-icon me-3">
              <FaCode size={24} />
            </div>
            <h2 className="text-white mb-0 fw-bold m-0" style={{ letterSpacing: '-1px' }}>Refactor AI</h2>
          </div>
          <h1 className="text-white fw-bold mb-4" style={{ fontSize: '2.25rem', lineHeight: '1.25', letterSpacing: '-1px' }}>
            Start shipping<br />better code.
          </h1>
          <p className="text-white-50 mb-5" style={{ maxWidth: '400px', lineHeight: '1.6', fontSize: '0.9375rem' }}>
            Join thousands of developers using AI to automate code reviews and find bugs before they hit production.
          </p>

          <div className="d-flex flex-column gap-3 text-white-50">
            <div className="d-flex align-items-center">
              <div className="rounded-circle bg-success me-3" style={{ width: '8px', height: '8px' }}></div>
              Automated PR reviews
            </div>
            <div className="d-flex align-items-center">
              <div className="rounded-circle bg-warning me-3" style={{ width: '8px', height: '8px' }}></div>
              Security vulnerability scanning
            </div>
            <div className="d-flex align-items-center">
              <div className="rounded-circle bg-info me-3" style={{ width: '8px', height: '8px' }}></div>
              Performance optimizations
            </div>
          </div>
        </div>

        {/* Decorative Grid */}
        <div className="auth-grid-overlay" />
      </div>

      {/* Left Panel: Register Form */}
      <div className="split-form">
        <div className={`auth-panel w-100 paas-animate-slide-in ${exiting ? 'opacity-0' : ''}`} style={{ transition: 'opacity 0.2s' }}>
          <div className="mb-4">
            <h2 className="auth-title fw-bold mb-2">Create an account</h2>
            <p className="auth-subtitle">Enter your details to get started.</p>
          </div>

          {error && (
            <Alert variant="danger" className="auth-alert mb-4 d-flex align-items-center py-3">
              <div className="bg-white text-danger rounded-circle p-1 me-3 d-flex align-items-center justify-content-center" style={{ width: '20px', height: '20px' }}>!</div>
              <small className="fw-medium">{error}</small>
            </Alert>
          )}

          <div className="d-grid gap-3 mb-4">
            <Button
              className="auth-social-btn d-flex align-items-center justify-content-center py-2"
              onClick={handleGoogleLogin} disabled={loading}
            >
              <FaGoogle className="me-2 text-danger" /> Sign up with Google
            </Button>
            <Button
              className="auth-social-btn d-flex align-items-center justify-content-center py-2"
              onClick={handleGithubLogin} disabled={loading}
            >
              <FaGithub className="me-2" /> Sign up with GitHub
            </Button>
          </div>

          <div className="d-flex align-items-center mb-4">
            <div className="auth-divider-line"></div>
            <span className="px-3 text-muted small fw-medium">or sign up with email</span>
            <div className="auth-divider-line"></div>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="row g-3 mb-3">
              <div className="col-md-6 position-relative auth-input-group">
                <FaUser className="auth-field-icon position-absolute top-50 translate-middle-y" />
                <input
                  type="text"
                  name="firstName"
                  value={formData.firstName}
                  onChange={handleChange}
                  required
                  className="form-control auth-input py-3"
                  placeholder="First name"
                />
              </div>
              <div className="col-md-6 position-relative auth-input-group">
                <FaUser className="auth-field-icon position-absolute top-50 translate-middle-y" />
                <input
                  type="text"
                  name="lastName"
                  value={formData.lastName}
                  onChange={handleChange}
                  required
                  className="form-control auth-input py-3"
                  placeholder="Last name"
                />
              </div>
            </div>

            <div className="auth-input-group position-relative">
              <FaEnvelope className="auth-field-icon position-absolute top-50 translate-middle-y" />
              <input
                type="email"
                name="email"
                value={formData.email}
                onChange={handleChange}
                required
                className="form-control auth-input py-3"
                placeholder="Email address"
              />
            </div>

            <div className="mb-4 position-relative auth-input-group">
              <FaLock className="auth-field-icon position-absolute top-50 translate-middle-y" />
              <input
                type="password"
                name="password"
                value={formData.password}
                onChange={handleChange}
                required
                className="form-control auth-input py-3"
                placeholder="Create a password"
              />
            </div>

            <Button
              type="submit"
              className="auth-primary-btn paas-btn paas-btn-primary w-100 py-3 mb-4 d-flex justify-content-center align-items-center"
              disabled={loading}
            >
              {loading ? (
                <><span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true" /> Creating account...</>
              ) : (
                <><FaUserPlus className="me-2" /> Create Account</>
              )}
            </Button>
          </form>

          <p className="text-center text-muted small mb-0">
            Already have an account?{' '}
            <Link to="/login" className="auth-link fw-bold">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export default Register;
