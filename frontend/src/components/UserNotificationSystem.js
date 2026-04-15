import React, { useState, useEffect, useCallback } from 'react';
import { Badge } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { FaBell, FaCheckDouble } from 'react-icons/fa';
import { formatToIST } from '../utils/dateUtils';
import api from '../services/api';

const UserNotificationSystem = () => {
  const { user } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);

  // Fetch user notifications from backend using the shared api instance (handles auth automatically)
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

  // Mark a notification as read
  const markAsRead = async (notificationId) => {
    try {
      await api.post(`/notifications/mark-as-read/${notificationId}`);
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

  // Fetch on mount and when user changes; no separate polling — Header.js polls at 60s
  useEffect(() => {
    if (user) {
      fetchNotifications();
    }
  }, [user, fetchNotifications]);

  // Count unread notifications
  const unreadCount = notifications.filter(n => !n.read).length;

  return (
    <>
      {/* Notification Bell Icon with Unread Count */}
      <div className="position-relative d-inline">
        <FaBell className="text-white" style={{ fontSize: '1.2rem' }} />
        {unreadCount > 0 && (
          <Badge
            bg="danger"
            className="position-absolute top-0 start-100 translate-middle rounded-pill"
            style={{ fontSize: '0.7rem' }}
          >
            {unreadCount}
          </Badge>
        )}
      </div>

      {/* Notification Dropdown */}
      <div className="dropdown-menu dropdown-menu-end p-0" style={{ minWidth: '350px', maxWidth: '400px' }}>
        <div className="p-3 border-bottom d-flex justify-content-between align-items-center">
          <h6 className="mb-0">Notifications</h6>
          {notifications.length > 0 && (
            <button
              className="btn btn-sm btn-outline-primary"
              onClick={markAllAsRead}
              disabled={unreadCount === 0}
            >
              <FaCheckDouble className="me-1" /> Mark All Read
            </button>
          )}
        </div>

        <div className="notification-list" style={{ maxHeight: '400px', overflowY: 'auto' }}>
          {loading ? (
            <div className="p-3 text-center text-muted">Loading notifications...</div>
          ) : notifications.length === 0 ? (
            <div className="p-3 text-center text-muted">No notifications</div>
          ) : (
            notifications.map(notification => (
              <div
                key={notification._id}
                className="p-3 border-bottom"
                style={{ cursor: 'pointer', background: !notification.read ? 'var(--surface-container-high)' : 'transparent' }}
                onClick={() => markAsRead(notification._id)}
              >
                <div className="d-flex justify-content-between">
                  <strong style={{ color: 'var(--text-primary)' }}>{notification.title}</strong>
                  {!notification.read && (
                    <span className="paas-badge paas-badge-danger">New</span>
                  )}
                </div>
                <div className="small text-muted mt-1">
                  {formatToIST(notification.created_at)}
                </div>
                <div className="mt-2">{notification.message}</div>
              </div>
            ))
          )}
        </div>
      </div>
    </>
  );
};

export default UserNotificationSystem;
