import React, { useState, useEffect, useContext } from 'react';
import { Toast, ToastContainer, Badge } from 'react-bootstrap';
import { AuthContext } from '../contexts/AuthContext';
import { FaBell, FaCheck, FaCheckDouble } from 'react-icons/fa';
import { formatToIST } from '../utils/dateUtils';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const UserNotificationSystem = () => {
  const { user, token } = useContext(AuthContext);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);

  // Fetch user notifications from backend
  const fetchNotifications = async () => {
    if (!user || !token) return;

    try {
      setLoading(true);
      const response = await fetch(`${API_BASE_URL}/notifications/my-notifications`, {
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
  };

  // Mark a notification as read
  const markAsRead = async (notificationId) => {
    if (!token) return;

    try {
      const response = await fetch(`${API_BASE_URL}/notifications/mark-as-read/${notificationId}`, {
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
      const response = await fetch(`${API_BASE_URL}/notifications/mark-all-as-read`, {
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

  // Fetch notifications when user logs in or component mounts
  useEffect(() => {
    if (user && token) {
      fetchNotifications();
    }
  }, [user, token]);

  // Refresh notifications every 30 seconds
  useEffect(() => {
    if (user && token) {
      const interval = setInterval(fetchNotifications, 30000);
      return () => clearInterval(interval);
    }
  }, [user, token]);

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
                className={`p-3 border-bottom ${!notification.read ? 'bg-light' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => markAsRead(notification._id)}
              >
                <div className="d-flex justify-content-between">
                  <strong>{notification.title}</strong>
                  {!notification.read && (
                    <span className="badge bg-danger">New</span>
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
