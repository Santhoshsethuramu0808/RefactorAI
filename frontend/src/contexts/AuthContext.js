import React, { createContext, useState, useContext, useEffect, useMemo, useCallback } from 'react';
import api, { authAPI } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

  const ensureCsrfToken = async () => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      // Skip CSRF token fetch if not authenticated
      console.log('[AuthContext] Skipping CSRF token fetch - not authenticated');
      return;
    }
    try {
      await authAPI.getCsrfToken();
    } catch (error) {
      // Non-fatal for app bootstrap; protected endpoints will surface hard failures.
      console.warn('Failed to initialize CSRF token', error);
    }
  };

  useEffect(() => {
    ensureCsrfToken();
    const token = localStorage.getItem('access_token');
    const storedUser = localStorage.getItem('user');
    const userFetchedAt = localStorage.getItem('userFetchedAt');

    if (token) {
      if (storedUser) {
        try {
          const parsedUser = JSON.parse(storedUser);
          const cacheAge = userFetchedAt ? Date.now() - parseInt(userFetchedAt) : CACHE_TTL + 1;
          console.log(`[AuthContext] Cached user found, age: ${Math.round(cacheAge / 1000)}s, TTL: ${CACHE_TTL / 1000}s`);
          setUser(parsedUser);

          // Check if cache is still fresh (< 5 minutes old)
          if (cacheAge < CACHE_TTL) {
            // Cache is fresh - no need to fetch profile
            console.log(`[AuthContext] ✓ Cache FRESH - using stored user, no API call`);
            setLoading(false);
            return;
          } else {
            // Cache is stale - fetch in background without blocking UI
            console.log(`[AuthContext] ⚠ Cache STALE - background refresh...`);
            setLoading(false);
            fetchProfile().catch(() => {
              // If background fetch fails, keep using cached user
              console.warn('Background profile refresh failed, using cached user');
            });
            return;
          }
        } catch {
          // Invalid stored user - fetch fresh
          fetchProfile();
        }
      } else {
        console.log(`[AuthContext] ✗ No cache - fetching profile from server`);
        fetchProfile();
      }
    } else {
      console.log(`[AuthContext] No token found - skipping auth`);
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchProfile = async () => {
    console.log(`[AuthContext] → Calling GET /auth/me`);
    try {
      const res = await authAPI.getMe();
      setUser(res.data.user);
      // Update localStorage user for consistency
      localStorage.setItem('user', JSON.stringify(res.data.user));
      localStorage.setItem('userFetchedAt', Date.now().toString());
      console.log(`[AuthContext] ✓ Profile fetched and cached`);
    } catch (error) {
      console.error('Failed to fetch profile:', error);
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      localStorage.removeItem('userFetchedAt');
    }
    setLoading(false);
  };

  const login = useCallback(async (email, password) => {
    const res = await authAPI.login(email, password);
    const { access_token, user } = res.data;
    await ensureCsrfToken();
    localStorage.setItem('access_token', access_token);
    localStorage.setItem('user', JSON.stringify(user));
    localStorage.setItem('userFetchedAt', Date.now().toString());
    setUser(user);
    return user;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const register = useCallback(async (userData) => {
    // Convert camelCase to snake_case for backend
    const backendData = {
      email: userData.email,
      password: userData.password,
      first_name: userData.firstName,
      last_name: userData.lastName,
      role: userData.role
    };
    const res = await authAPI.register(backendData);
    return res.data;
  }, []);

  const logout = useCallback(() => {
    // Clear all auth-related tokens and data
    localStorage.removeItem('access_token');
    localStorage.removeItem('user');
    localStorage.removeItem('userFetchedAt');
    setUser(null);
  }, []);

  const refreshToken = useCallback(async () => {
    try {
      const res = await authAPI.refreshToken();
      const { access_token } = res.data;

      // Update tokens
      localStorage.setItem('access_token', access_token);

      // Update API instance with new token
      api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;

      return access_token;
    } catch (error) {
      console.error('Token refresh failed:', error);
      // If refresh fails, logout the user
      logout();
      throw error;
    }
  }, [logout]);

  const updateProfile = useCallback(async (updates) => {
    const res = await authAPI.updateProfile(updates);
    const updatedUser = res.data?.user || res.data;
    if (updatedUser && updatedUser.email) setUser(prev => ({ ...prev, ...updatedUser }));
    return updatedUser;
  }, []);

  const forgotPassword = useCallback(async (email) => {
    const res = await authAPI.forgotPassword(email);
    return res.data;
  }, []);

  const resetPassword = useCallback(async (token, newPassword) => {
    const res = await authAPI.resetPassword(token, newPassword);
    return res.data;
  }, []);

  const verifyResetToken = useCallback(async (token) => {
    const res = await authAPI.verifyResetToken(token);
    return res.data;
  }, []);

  const value = useMemo(() => ({
    user,
    login,
    register,
    logout,
    updateProfile,
    forgotPassword,
    resetPassword,
    verifyResetToken,
    refreshToken,
    loading
  }), [user, loading, login, register, logout, updateProfile, forgotPassword, resetPassword, verifyResetToken, refreshToken]);

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};
