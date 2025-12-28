import React, { useState, useEffect, useCallback } from 'react';
import { Navbar, Container, Button, Badge, Dropdown } from 'react-bootstrap';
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
    <Navbar
      variant={theme === 'dark' ? 'dark' : 'light'}
      bg={theme === 'dark' ? 'dark' : 'light'}
      expand="lg"
      className={`header ${sidebarCollapsed ? 'header-full' : ''}`}
      style={{
        boxShadow: '0 2px 10px rgba(0,0,0,0.1)',
        borderBottom: '1px solid rgba(0,0,0,0.1)',
        transition: 'all 0.3s ease'
      }}
    >
      <Container fluid>
        <div className="d-flex align-items-center">
          <Button
            variant="outline-primary"
            className="me-3 d-lg-none shadow-sm"
            onClick={onToggleSidebar}
            style={{
              background: 'transparent',
              border: 'none',
              boxShadow: 'none',
              width: '40px',
              height: '40px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            <FaBars />
          </Button>
          <div className="d-flex align-items-center">
            <div className="bg-primary rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '40px', height: '40px' }}>
              <FaRocket className="text-white" />
            </div>
            <div>
              <Navbar.Brand
                className="mb-0"
                style={{
                  fontSize: '1.5rem',
                  fontWeight: '700',
                  background: 'linear-gradient(45deg, #007bff, #6610f2)',
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                  backgroundClip: 'text'
                }}
              >
                AI Code Reviewer
              </Navbar.Brand>
              <small className="text-muted d-block">Intelligent Code Analysis</small>
            </div>
          </div>
        </div>

        <div className="d-flex align-items-center gap-3">
          {/* Theme Toggle */}
          <Button
            variant="outline-primary"
            className="rounded-circle p-2 shadow-sm"
            onClick={toggleTheme}
            style={{ width: '40px', height: '40px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
            title="Toggle Theme"
          >
            {theme === 'dark' ? <FaSun className="text-warning" /> : <FaMoon className="text-primary" />}
          </Button>

          {/* Notifications Dropdown */}
          <Dropdown>
            <Dropdown.Toggle
              variant="outline-primary"
              className="rounded-circle p-2 position-relative shadow-sm"
              style={{ width: '40px', height: '40px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
            >
              <FaBell />
              {unreadCount > 0 && (
                <Badge
                  bg="danger"
                  className="position-absolute top-0 start-100 translate-middle rounded-circle p-1"
                  style={{ fontSize: '0.6rem', width: '18px', height: '18px' }}
                >
                  {unreadCount}
                </Badge>
              )}
            </Dropdown.Toggle>

            <Dropdown.Menu className="shadow-lg" style={{ minWidth: '350px', right: 0, left: 'auto' }}>
              <Dropdown.Header className="border-bottom">
                <div className="d-flex justify-content-between align-items-center">
                  <span>Notifications</span>
                  <small className="text-muted">{unreadCount} unread</small>
                </div>
              </Dropdown.Header>

              <div className="list-group list-group-flush">
                {loading ? (
                  <div className="list-group-item border-0 p-3 text-center text-muted">
                    Loading notifications...
                  </div>
                ) : notifications.length === 0 ? (
                  <div className="list-group-item border-0 p-3 text-center text-muted">
                    No notifications
                  </div>
                ) : (
                  notifications.map(notification => (
                    <div
                      key={notification._id}
                      className={`list-group-item border-0 p-3 ${!notification.read ? 'bg-light' : ''}`}
                      style={{ cursor: 'pointer' }}
                      onClick={() => markAsRead(notification._id)}
                    >
                      <div className="d-flex">
                        <div className={`rounded-circle p-2 me-3 ${!notification.read ? 'bg-primary bg-opacity-10' : 'bg-secondary bg-opacity-10'}`}>
                          <FaBell className={!notification.read ? 'text-primary' : 'text-secondary'} />
                        </div>
                        <div className="flex-grow-1">
                          <div className="d-flex justify-content-between">
                            <strong>{notification.title}</strong>
                            {!notification.read && (
                              <span className="badge bg-danger">New</span>
                            )}
                          </div>
                          <p className="mb-1">{notification.message}</p>
                          <small className="text-muted">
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
                className="text-center text-primary"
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
              variant="outline-primary"
              className="d-flex align-items-center text-decoration-none shadow-sm"
              style={{ padding: '0.5rem 1rem' }}
            >
              <div className="bg-primary rounded-circle me-2 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                <FaUser className="text-white" />
              </div>
              <span className="d-none d-md-inline">{user?.firstName || user?.first_name || user?.name || user?.email.split('@')[0]}</span>
              <FaCaretDown className="ms-1 d-none d-md-inline" />
            </Dropdown.Toggle>

            <Dropdown.Menu className="shadow-lg">
              <Dropdown.Header>Signed in as <br/><strong>{user?.email}</strong></Dropdown.Header>
              <Dropdown.Divider />
              <Dropdown.Item href="/profile">
                <FaUser className="me-2" /> Profile
              </Dropdown.Item>
              <Dropdown.Item href="/settings">
                <FaCog className="me-2" /> Settings
              </Dropdown.Item>
              <Dropdown.Divider />
              <Dropdown.Item href="/analytics" className="text-primary">
                <FaChartLine className="me-2" /> Analytics
              </Dropdown.Item>
              <Dropdown.Divider />
              <Dropdown.Item onClick={logout} className="text-danger">
                <FaSignOutAlt className="me-2" /> Sign Out
              </Dropdown.Item>
            </Dropdown.Menu>
          </Dropdown>
        </div>
      </Container>
    </Navbar>
  );
};

export default Header;