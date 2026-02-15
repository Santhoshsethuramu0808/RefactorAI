import React, { useState, useEffect, useCallback } from 'react';
import { Container, Button, Badge, Dropdown } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { FaBars, FaBell, FaUser, FaCaretDown, FaSun, FaMoon, FaCog, FaSignOutAlt, FaChartLine, FaRocket } from 'react-icons/fa';
import { formatToIST } from '../utils/dateUtils';

const Header = ({ sidebarCollapsed, onToggleSidebar }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);

  // Get token from localStorage
  const token = localStorage.getItem('access_token');

  // Mark a notification as read
  const markAsRead = async (notificationId) => {
    if (!token) return;

    try {
      const response = await fetch(`/api/notifications/mark-as-read/${notificationId}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        // Update local state to reflect the change
        setNotifications(prev =>
          prev.map(notif =>
            notif._id === notificationId ? { ...notif, read: true } : notif
          )
        );
      }
    } catch (error) {
      console.error('Error marking notification as read:', error);
    }
  };

  // Mark all notifications as read
  const markAllAsRead = async () => {
    if (!token) return;

    try {
      const response = await fetch('/api/notifications/mark-all-as-read', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        setNotifications(prev =>
          prev.map(notif => ({ ...notif, read: true }))
        );
      }
    } catch (error) {
      console.error('Error marking all notifications as read:', error);
    }
  };

  // Fetch user notifications from backend - using useCallback to prevent infinite re-renders
  const fetchNotifications = useCallback(async () => {
    if (!user || !token) return;

    try {
      setLoading(true);
      const response = await fetch('/api/notifications/my-notifications', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        setNotifications(data.notifications || []);
      }
    } catch (error) {
      console.error('Error fetching notifications:', error);
    } finally {
      setLoading(false);
    }
  }, [user, token]);

  // Fetch notifications when user logs in or component mounts
  useEffect(() => {
    if (user && token) {
      fetchNotifications();
    }
  }, [user, token, fetchNotifications]);

  // Refresh notifications every 30 seconds
  useEffect(() => {
    if (user && token) {
      const interval = setInterval(fetchNotifications, 30000);
      return () => clearInterval(interval);
    }
  }, [user, token, fetchNotifications]);

  // Count unread notifications
  const unreadCount = notifications.filter(n => !n.read).length;

  return (
    <header className="paas-header" style={{ left: sidebarCollapsed ? '80px' : '260px' }}>
      <Container fluid style={{ padding: '0 var(--space-6)' }}>
        <div className="d-flex align-items-center justify-content-between" style={{ height: '64px' }}>
          {/* Left Section - Brand */}
          <div className="d-flex align-items-center">
            <Button
              variant="link"
              className="me-3 d-lg-none paas-btn-ghost"
              onClick={onToggleSidebar}
              style={{ width: '36px', height: '36px', padding: '0' }}
            >
              <FaBars />
            </Button>
            <div className="d-flex align-items-center">
              <div className="paas-sidebar-brand-icon" style={{ width: '36px', height: '36px' }}>
                <FaRocket style={{ fontSize: '1rem' }} />
              </div>
              <div className="ms-3">
                <div className="paas-header-brand" style={{ fontSize: '1.25rem' }}>
                  AI Code Reviewer
                </div>
                <small style={{ color: 'var(--text-muted)', fontSize: '0.7rem' }}>Intelligent Code Analysis</small>
              </div>
            </div>
          </div>

          {/* Right Section - Actions */}
          <div className="d-flex align-items-center gap-3">
            {/* Theme Toggle */}
            <Button
              variant="link"
              className="paas-btn-ghost rounded-circle"
              onClick={toggleTheme}
              style={{ width: '36px', height: '36px', padding: '0' }}
              title="Toggle Theme"
            >
              {theme === 'dark' ? <FaSun /> : <FaMoon />}
            </Button>

            {/* Notifications Dropdown */}
            <Dropdown>
              <Dropdown.Toggle
                variant="link"
                className="paas-btn-ghost rounded-circle position-relative"
                style={{ width: '36px', height: '36px', padding: '0' }}
              >
                <FaBell />
                {unreadCount > 0 && (
                  <Badge
                    className="paas-badge paas-badge-danger position-absolute top-0 start-100 translate-middle"
                    style={{ fontSize: '0.6rem', minWidth: '18px', height: '18px', padding: '0' }}
                  >
                    {unreadCount}
                  </Badge>
                )}
              </Dropdown.Toggle>

              <Dropdown.Menu className="paas-card shadow-lg" style={{ minWidth: '350px', right: 0, left: 'auto', border: '1px solid var(--border)' }}>
                <Dropdown.Header className="border-bottom pb-2">
                  <div className="d-flex justify-content-between align-items-center">
                    <span className="fw-bold">Notifications</span>
                    <span className="paas-badge paas-badge-info">{unreadCount} unread</span>
                  </div>
                </Dropdown.Header>

                <div style={{ maxHeight: '400px', overflowY: 'auto' }}>
                  {loading ? (
                    <div className="text-center p-4" style={{ color: 'var(--text-muted)' }}>
                      Loading notifications...
                    </div>
                  ) : notifications.length === 0 ? (
                    <div className="text-center p-4" style={{ color: 'var(--text-muted)' }}>
                      No notifications
                    </div>
                  ) : (
                    notifications.map(notification => (
                      <div
                        key={notification._id}
                        className="p-3 border-bottom"
                        style={{
                          cursor: 'pointer',
                          background: !notification.read ? 'var(--surface-light)' : 'transparent',
                          transition: 'background var(--transition-base)'
                        }}
                        onClick={() => markAsRead(notification._id)}
                        onMouseEnter={(e) => { e.currentTarget.style.background = 'var(--surface-lighter)'; }}
                        onMouseLeave={(e) => { e.currentTarget.style.background = !notification.read ? 'var(--surface-light)' : 'transparent'; }}
                      >
                        <div className="d-flex">
                          <div className="rounded-circle p-2 me-3" style={{
                            width: '32px',
                            height: '32px',
                            background: !notification.read ? 'var(--primary-50)' : 'var(--surface-light)',
                            color: !notification.read ? 'var(--primary)' : 'var(--text-muted)',
                            flexShrink: 0
                          }}>
                            <FaBell style={{ fontSize: '0.875rem' }} />
                          </div>
                          <div className="flex-grow-1">
                            <div className="d-flex justify-content-between align-items-start">
                              <strong style={{ color: 'var(--text-primary)', fontSize: '0.875rem' }}>{notification.title}</strong>
                              {!notification.read && (
                                <span className="paas-badge paas-badge-success" style={{ fontSize: '0.6rem' }}>New</span>
                              )}
                            </div>
                            <p className="mb-1" style={{ color: 'var(--text-secondary)', fontSize: '0.8rem' }}>{notification.message}</p>
                            <small style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                              {formatToIST(notification.created_at)}
                            </small>
                          </div>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <Dropdown.Divider />
                <Dropdown.Item
                  className="text-center py-2"
                  style={{ color: 'var(--primary)' }}
                  onClick={markAllAsRead}
                  disabled={unreadCount === 0}
                >
                  Mark All as Read
                </Dropdown.Item>
              </Dropdown.Menu>
            </Dropdown>

            {/* User Profile Dropdown */}
            <Dropdown>
              <Dropdown.Toggle
                variant="link"
                className="paas-btn-ghost d-flex align-items-center"
                style={{ padding: 'var(--space-2) var(--space-3)' }}
              >
                <div className="rounded-circle me-2 d-flex align-items-center justify-content-center" style={{
                  width: '32px',
                  height: '32px',
                  background: 'var(--gradient-primary)',
                  color: 'white'
                }}>
                  <FaUser style={{ fontSize: '0.875rem' }} />
                </div>
                <span className="d-none d-md-inline" style={{ color: 'var(--text-primary)' }}>
                  {user?.firstName || user?.first_name || user?.name || user?.email?.split('@')[0]}
                </span>
                <FaCaretDown className="ms-1 d-none d-md-inline" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }} />
              </Dropdown.Toggle>

              <Dropdown.Menu className="paas-card shadow-lg" style={{ minWidth: '200px', right: 0, left: 'auto', border: '1px solid var(--border)' }}>
                <Dropdown.Header className="pb-2">
                  <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Signed in as</div>
                  <div className="fw-bold mt-1" style={{ color: 'var(--text-primary)', wordBreak: 'break-all' }}>{user?.email}</div>
                </Dropdown.Header>
                <Dropdown.Divider />
                <Dropdown.Item href="/profile" className="d-flex align-items-center gap-2" style={{ color: 'var(--text-primary)' }}>
                  <FaUser /> Profile
                </Dropdown.Item>
                <Dropdown.Item href="/settings" className="d-flex align-items-center gap-2" style={{ color: 'var(--text-primary)' }}>
                  <FaCog /> Settings
                </Dropdown.Item>
                <Dropdown.Divider />
                <Dropdown.Item href="/analytics" className="d-flex align-items-center gap-2" style={{ color: 'var(--primary)' }}>
                  <FaChartLine /> Analytics
                </Dropdown.Item>
                <Dropdown.Divider />
                <Dropdown.Item onClick={logout} className="d-flex align-items-center gap-2" style={{ color: 'var(--danger)' }}>
                  <FaSignOutAlt /> Sign Out
                </Dropdown.Item>
              </Dropdown.Menu>
            </Dropdown>
          </div>
        </div>
      </Container>
    </header>
  );
};

export default Header;