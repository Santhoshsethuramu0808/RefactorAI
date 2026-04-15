import React, { useState, createContext, useContext } from 'react';
import { Toast, ToastContainer } from 'react-bootstrap';

const NotificationSystem = ({ notifications, removeNotification }) => {
  // Convert notifications array to individual toast components
  return (
    <ToastContainer
      position="top-end"
      className="p-3"
      style={{ position: 'fixed', top: '72px', right: '16px', zIndex: 9999 }}
    >
      {notifications.map((notification) => (
        <Toast
          key={notification.id}
          bg={notification.type || 'info'}
          onClose={() => removeNotification(notification.id)}
          delay={notification.duration || 5000}
          autohide
        >
          <Toast.Body className="text-white d-flex align-items-center justify-content-between gap-2">
            <span>{notification.message}</span>
          </Toast.Body>
        </Toast>
      ))}
    </ToastContainer>
  );
};

// Context to manage notifications globally

const NotificationContext = createContext();

export const useNotifications = () => {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error('useNotifications must be used within a NotificationProvider');
  }
  return context;
};

export const NotificationProvider = ({ children }) => {
  const [notifications, setNotifications] = useState([]);

  const addNotification = (message, type = 'info', duration) => {
    const id = Date.now() + Math.random(); // Unique ID
    setNotifications((prev) => [
      ...prev,
      { id, message, type, duration }
    ]);
  };

  const removeNotification = (id) => {
    setNotifications((prev) => prev.filter((n) => n.id !== id));
  };

  const value = {
    notifications,
    addNotification,
    removeNotification
  };

  return (
    <NotificationContext.Provider value={value}>
      {children}
      <NotificationSystem 
        notifications={value.notifications} 
        removeNotification={value.removeNotification} 
      />
    </NotificationContext.Provider>
  );
};
