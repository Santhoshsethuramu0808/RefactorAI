import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Container, Button, Badge, Dropdown } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { useNavigate, useLocation } from 'react-router-dom';
import api from '../services/api';
import { FaBars, FaBell, FaUser, FaCaretDown, FaSun, FaMoon, FaDesktop, FaCog, FaSignOutAlt, FaChartLine, FaRocket } from 'react-icons/fa';
import { formatToIST } from '../utils/dateUtils';

const PAGE_TITLES = {
  '/dashboard':        'Dashboard',
  '/editor':           'Code Editor',
  '/review-history':   'Review History',
  '/chat':             'AI Assistant',
  '/ai-generator':     'AI Generator',
  '/projects':         'Projects',
  '/schedules':        'Scheduled Reviews',
  '/teams':            'Teams',
  '/pr-assignment':    'PR Auto-Assign',
  '/compare':          'Compare Reviews',
  '/api-keys':         'API Keys',
  '/subscription':     'Subscription',
  '/submit-ticket':    'Submit Ticket',
  '/my-tickets':       'My Tickets',
  '/settings':         'Settings',
  '/profile':          'Profile',
  '/bugs':             'Bug Reports',
  '/admin':            'Admin Panel',
  '/admin/users':      'User Management',
  '/admin/analytics':  'Analytics',
  '/admin/tickets':    'Ticket Management',
  '/admin/logs':       'System Logs',
};

const getPageTitle = (pathname) => {
  if (PAGE_TITLES[pathname]) return PAGE_TITLES[pathname];
  if (pathname.startsWith('/review/')) return 'Review Results';
  if (pathname.startsWith('/projects/')) return 'Project Detail';
  return '';
};

const Header = ({ sidebarCollapsed, onToggleSidebar }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const pageTitle = getPageTitle(location.pathname);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);
  const intervalRef = useRef(null);

  // Role-based access controls
  const isAdmin = user?.role === 'admin';
  const isDeveloper = user?.role === 'developer' || isAdmin;

  // Mark a notification as read
  const markAsRead = async (notificationId) => {
    try {
      await api.post(`/notifications/mark-as-read/${notificationId}`);
      // Update local state to reflect the change
      setNotifications(prev =>
        prev.map(notif =>
          notif._id === notificationId ? { ...notif, read: true } : notif
        )
      );
    } catch (error) {
      console.error('Error marking notification as read:', error);
    }
  };

  // Mark all notifications as read
  const markAllAsRead = async () => {
    try {
      await api.post('/notifications/mark-all-as-read');
      setNotifications(prev =>
        prev.map(notif => ({ ...notif, read: true }))
      );
    } catch (error) {
      console.error('Error marking all notifications as read:', error);
    }
  };

  // Fetch user notifications from backend - using useCallback to prevent infinite re-renders
  const fetchNotifications = useCallback(async () => {
    if (!user) return;

    try {
      setLoading(true);
      const response = await api.get('/notifications/my-notifications');
      setNotifications(response.data?.notifications || response.data?.data || []);
    } catch (error) {
      console.error('Error fetching notifications:', error);
    } finally {
      setLoading(false);
    }
  }, [user]);

  // Start polling
  const startPolling = useCallback(() => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    intervalRef.current = setInterval(fetchNotifications, 60000); // Increased from 30s to 60s
  }, [fetchNotifications]);

  // Stop polling
  const stopPolling = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  // Fetch notifications when user logs in or component mounts
  useEffect(() => {
    if (user) {
      fetchNotifications();
      startPolling();
    }
    return () => stopPolling();
  }, [user, fetchNotifications, startPolling, stopPolling]);

  // Handle visibility change - pause polling when tab is hidden
  useEffect(() => {
    const handleVisibility = () => {
      if (document.hidden) {
        stopPolling();
      } else if (user) {
        fetchNotifications();
        startPolling();
      }
    };

    document.addEventListener('visibilitychange', handleVisibility);
    return () => document.removeEventListener('visibilitychange', handleVisibility);
  }, [user, fetchNotifications, startPolling, stopPolling]);

  // Count unread notifications
  const unreadCount = notifications.filter(n => !n.read).length;

  // Get role badge info
  const getRoleBadge = () => {
    const role = user?.role || 'user';
    switch (role) {
      case 'admin':
        return { emoji: '🔴', label: 'Admin', color: 'var(--danger)', bgColor: 'var(--danger-light)', borderColor: 'color-mix(in srgb, var(--danger) 30%, transparent)' };
      case 'developer':
        return { emoji: '🟣', label: 'Developer', color: 'var(--primary-container)', bgColor: 'var(--primary-light)', borderColor: 'var(--primary-lighter)' };
      default:
        return null; // No badge for regular users
    }
  };

  const roleBadge = getRoleBadge();

  return (
    <header className="paas-header">
      <Container fluid style={{ padding: '0 var(--space-5)' }}>
        <div className="d-flex align-items-center justify-content-between" style={{ height: '64px' }}>
          {/* Left Section — hamburger + current page title */}
          <div className="d-flex align-items-center gap-3">
            <Button
              variant="link"
              className="paas-btn-ghost d-lg-none"
              onClick={onToggleSidebar}
              style={{ width: '36px', height: '36px', padding: '0', flexShrink: 0 }}
              aria-label="Toggle sidebar"
            >
              <FaBars />
            </Button>
            {/* Desktop sidebar-toggle */}
            <Button
              variant="link"
              className="paas-btn-ghost d-none d-lg-flex"
              onClick={onToggleSidebar}
              style={{ width: '36px', height: '36px', padding: '0', flexShrink: 0 }}
              aria-label="Toggle sidebar"
              title="Toggle sidebar"
            >
              <FaBars />
            </Button>
            {pageTitle && (
              <div>
                <h1 className="mb-0" style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)', letterSpacing: '-0.01em' }}>
                  {pageTitle}
                </h1>
              </div>
            )}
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
              {theme === 'dark' ? <FaSun /> : theme === 'light' ? <FaMoon /> : <FaDesktop />}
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

              <Dropdown.Menu className="paas-card shadow-lg" style={{ minWidth: '350px', right: 0, left: 'auto' }}>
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

              <Dropdown.Menu className="paas-card shadow-lg" style={{ minWidth: '220px', right: 0, left: 'auto' }}>
                <Dropdown.Header className="pb-2">
                  <div className="d-flex align-items-center gap-2 flex-wrap">
                    <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Signed in as</div>
                    {roleBadge && (
                      <span className="role-badge" style={{
                        padding: '2px 8px',
                        borderRadius: '12px',
                        fontSize: '0.7rem',
                        fontWeight: '600',
                        textTransform: 'uppercase',
                        letterSpacing: '0.5px',
                        background: roleBadge.bgColor,
                        color: roleBadge.color,
                        border: `1px solid ${roleBadge.borderColor}`
                      }}>
                        {roleBadge.emoji} {roleBadge.label}
                      </span>
                    )}
                  </div>
                  <div className="fw-bold mt-1" style={{ color: 'var(--text-primary)', wordBreak: 'break-all' }}>{user?.email}</div>
                </Dropdown.Header>
                <Dropdown.Divider />
                <Dropdown.Item onClick={() => navigate('/profile')} className="d-flex align-items-center gap-2" style={{ color: 'var(--text-primary)' }}>
                  <FaUser /> Profile
                </Dropdown.Item>
                <Dropdown.Item onClick={() => navigate('/settings')} className="d-flex align-items-center gap-2" style={{ color: 'var(--text-primary)' }}>
                  <FaCog /> Settings
                </Dropdown.Item>
                <Dropdown.Divider />
                {/* Developer/Admin only links */}
                {isDeveloper && (
                  <Dropdown.Item onClick={() => navigate('/bugs')} className="d-flex align-items-center gap-2" style={{ color: 'var(--accent)' }}>
                    <FaRocket /> Bug Reports
                  </Dropdown.Item>
                )}
                {/* Admin-only links */}
                {isAdmin && (
                  <Dropdown.Item onClick={() => navigate('/admin/analytics')} className="d-flex align-items-center gap-2" style={{ color: 'var(--primary)' }}>
                    <FaChartLine /> Analytics
                  </Dropdown.Item>
                )}
                {/* Admin only links */}
                {isAdmin && (
                  <Dropdown.Item onClick={() => navigate('/admin')} className="d-flex align-items-center gap-2" style={{ color: 'var(--danger)' }}>
                    <FaCog /> Admin Panel
                  </Dropdown.Item>
                )}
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
