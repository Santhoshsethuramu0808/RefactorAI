import React from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { useNavigate, useLocation } from 'react-router-dom';
import { FaHome, FaCode, FaCog, FaSun, FaMoon, FaSignOutAlt, FaRocket, FaFire, FaBrain, FaUsers, FaChartLine, FaMagic } from 'react-icons/fa';

const Sidebar = ({ isCollapsed }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleNavClick = (path) => {
    navigate(path);
  };

  const isActive = (path) => location.pathname === path;

  return (
    <aside className={`paas-sidebar ${isCollapsed ? 'collapsed' : ''}`}>
      {/* Brand Section */}
      <div className="paas-sidebar-brand">
        <div className="paas-sidebar-brand-icon">
          <FaRocket />
        </div>
        {!isCollapsed && (
          <div>
            <div className="paas-text-gradient fw-bold" style={{ fontSize: '1.1rem' }}>
              AI Code Reviewer
            </div>
            <small style={{ color: 'var(--text-muted)', fontSize: '0.65rem' }}>
              Intelligent Analysis
            </small>
          </div>
        )}
      </div>

      {/* Main Navigation */}
      <nav className="paas-sidebar-nav">
        <button
          onClick={() => handleNavClick('/dashboard')}
          className={`paas-nav-item ${isActive('/dashboard') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaHome />
          </div>
          {!isCollapsed && <span>Dashboard</span>}
        </button>

        <button
          onClick={() => handleNavClick('/editor')}
          className={`paas-nav-item ${isActive('/editor') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaCode />
          </div>
          {!isCollapsed && <span>Code Editor</span>}
        </button>

        <button
          onClick={() => handleNavClick('/chat')}
          className={`paas-nav-item ${isActive('/chat') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaBrain />
          </div>
          {!isCollapsed && <span>AI Assistant</span>}
        </button>

        <button
          onClick={() => handleNavClick('/ai-generator')}
          className={`paas-nav-item ${isActive('/ai-generator') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaMagic />
          </div>
          {!isCollapsed && <span>AI Generator</span>}
        </button>

        <button
          onClick={() => handleNavClick('/review-history')}
          className={`paas-nav-item ${isActive('/review-history') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaFire />
          </div>
          {!isCollapsed && <span>Review History</span>}
        </button>

        <button
          onClick={() => handleNavClick('/submit-ticket')}
          className={`paas-nav-item ${isActive('/submit-ticket') || isActive('/my-tickets') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaFire />
          </div>
          {!isCollapsed && <span>Support Tickets</span>}
        </button>

        <button
          onClick={() => handleNavClick('/settings')}
          className={`paas-nav-item ${isActive('/settings') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaCog />
          </div>
          {!isCollapsed && <span>Settings</span>}
        </button>

        {/* Admin Section */}
        {user?.role === 'admin' && (
          <>
            <div style={{ borderTop: '1px solid var(--border)', margin: 'var(--space-4) 0' }}></div>

            <button
              onClick={() => handleNavClick('/admin')}
              className={`paas-nav-item ${isActive('/admin') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon">
                <FaCog />
              </div>
              {!isCollapsed && <span>Admin Panel</span>}
            </button>

            <button
              onClick={() => handleNavClick('/admin/users')}
              className={`paas-nav-item ${isActive('/admin/users') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon">
                <FaUsers />
              </div>
              {!isCollapsed && <span>User Management</span>}
            </button>

            <button
              onClick={() => handleNavClick('/admin/analytics')}
              className={`paas-nav-item ${isActive('/admin/analytics') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon">
                <FaChartLine />
              </div>
              {!isCollapsed && <span>Analytics</span>}
            </button>

            <button
              onClick={() => handleNavClick('/admin/tickets')}
              className={`paas-nav-item ${isActive('/admin/tickets') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon">
                <FaFire />
              </div>
              {!isCollapsed && <span>Ticket Management</span>}
            </button>
          </>
        )}
      </nav>

      {/* Bottom Section */}
      <div style={{ marginTop: 'auto', paddingTop: 'var(--space-4)' }}>
        <button
          onClick={toggleTheme}
          className="paas-nav-item"
          type="button"
        >
          <div className="paas-nav-icon">
            {theme === 'dark' ? <FaSun /> : <FaMoon />}
          </div>
          {!isCollapsed && <span>{theme === 'dark' ? 'Light Mode' : 'Dark Mode'}</span>}
        </button>

        <button
          onClick={handleLogout}
          className="paas-nav-item"
          type="button"
          style={{ color: 'var(--danger)' }}
        >
          <div className="paas-nav-icon" style={{ color: 'var(--danger)' }}>
            <FaSignOutAlt />
          </div>
          {!isCollapsed && <span>Logout</span>}
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
