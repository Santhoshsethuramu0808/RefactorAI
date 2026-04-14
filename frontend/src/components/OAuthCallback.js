import React, { useEffect, useState, useRef } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const OAuthCallback = () => {
  const [searchParams] = useSearchParams();
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const isProcessing = useRef(false);

  useEffect(() => {
    // Prevent double invocation due to React StrictMode
    if (isProcessing.current) {
      return;
    }
    isProcessing.current = true;

    const handleOAuthCallback = async () => {
      const code = searchParams.get('code');
      const action = searchParams.get('action');

      if (!code) {
        setError('No authorization code received');
        setLoading(false);
        return;
      }

      try {
        // Exchange one-time code for JWT tokens
        const tokenResponse = await axios.post(`${API_BASE_URL}/oauth/exchange-token`, { code });
        const { access_token } = tokenResponse.data;

        // Store access token
        localStorage.setItem('access_token', access_token);
        localStorage.setItem('token', access_token);

        // Get user profile
        const profileResponse = await axios.get(`${API_BASE_URL}/auth/me`, {
          headers: { Authorization: `Bearer ${access_token}` }
        });

        const user = profileResponse.data.user;

        // Store user in localStorage for AuthContext to pick up
        localStorage.setItem('user', JSON.stringify(user));
        localStorage.setItem('userFetchedAt', Date.now().toString());

        // Navigate based on action (login vs register)
        // Use window.location.href to force a full page reload which refreshes AuthContext
        const destination = action === 'register' ? '/dashboard' :
                           (user?.role === 'admin' ? '/admin' : '/dashboard');
        window.location.href = destination;
      } catch (error) {
        console.error('OAuth callback error:', error);
        const errorMessage = error.response?.data?.error || error.message || 'Authentication failed';

        // Handle the case where one-time code was already used (React StrictMode double invocation)
        if (errorMessage.includes('Invalid') || errorMessage.includes('expired')) {
          // Check if we already have a valid token
          const existingToken = localStorage.getItem('access_token');
          if (existingToken) {
            console.log('Code already used, but we have a token - proceeding to dashboard');
            window.location.href = '/dashboard';
            return;
          }
        }

        setError(errorMessage);
        setLoading(false);

        // Redirect to login after 3 seconds
        setTimeout(() => {
          navigate('/login', { replace: true });
        }, 3000);
      }
    };

    handleOAuthCallback();
  }, [searchParams, navigate]);

  if (loading) {
    return (
      <div className="min-vh-100 d-flex align-items-center justify-content-center" style={{ background: 'var(--bg-gradient)' }}>
        <div className="text-center">
          <div className="spinner-border text-primary mb-3" role="status">
            <span className="visually-hidden">Loading...</span>
          </div>
          <p style={{ color: 'var(--text-secondary)' }}>Completing sign in...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-vh-100 d-flex align-items-center justify-content-center" style={{ background: 'var(--bg-gradient)' }}>
        <div className="text-center p-4">
          <div style={{ fontSize: '3rem', color: 'var(--danger)', marginBottom: '1rem' }}>✕</div>
          <h4 style={{ color: 'var(--text-secondary)' }}>Authentication Failed</h4>
          <p style={{ color: 'var(--text-muted)' }}>{error}</p>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>Redirecting to login...</p>
        </div>
      </div>
    );
  }

  return null;
};

export default OAuthCallback;
