import React, { createContext, useState, useContext, useEffect } from 'react';
import { authAPI } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) {
      fetchProfile();
    } else {
      setLoading(false);
    }
  }, []);

  const fetchProfile = async () => {
    try {
      const res = await authAPI.getProfile();
      setUser(res.data);
    } catch (error) {
      localStorage.removeItem('access_token');
    }
    setLoading(false);
  };

  const login = async (email, password) => {
    const res = await authAPI.login(email, password);
    const { access_token, user } = res.data;
    localStorage.setItem('access_token', access_token);
    setUser(user);
    return user;
  };

  const register = async (userData) => {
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
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    setUser(null);
  };

  const updateProfile = async (updates) => {
    const res = await authAPI.updateProfile(updates);
    setUser(res.data.user);
    return res.data.user;
  };

  const value = {
    user,
    login,
    register,
    logout,
    updateProfile,
    loading
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};