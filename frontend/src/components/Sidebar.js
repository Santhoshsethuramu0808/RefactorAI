import React from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { useNavigate, useLocation } from 'react-router-dom';
import { FaHome, FaCode, FaCog, FaSun, FaMoon, FaSignOutAlt, FaRocket, FaFire, FaBrain, FaUsers, FaChartLine, FaMagic, FaBug, FaCrown, FaUserShield, FaFolder, FaDesktop, FaClock, FaCodeBranch } from 'react-icons/fa';

const Sidebar = ({ isCollapsed, showOnMobile }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  // Role-based access controls
  const isAdmin = user?.role === 'admin';
  const isDeveloper = user?.role === 'developer' || isAdmin;

  // Get role display info
  const getRoleInfo = () => {
    const role = user?.role || 'user';
    switch (role) {
      case 'admin':
        return {
          label: 'Admin',
          emoji: '🔴',
          color: '#ef4444',
          bgColor: 'rgba(239, 68, 68, 0.15)',
          borderColor: 'rgba(239, 68, 68, 0.3)',
          icon: FaUserShield
        };
      case 'developer':
        return {
          label: 'Developer',
          emoji: '🟣',
          color: '#8b5cf6',
          bgColor: 'rgba(139, 92, 246, 0.15)',
          borderColor: 'rgba(139, 92, 246, 0.3)',
          icon: FaCode
        };
      default:
        return {
          label: 'User',
          emoji: '🟢',
          color: '#10b981',
          bgColor: 'rgba(16, 185, 129, 0.15)',
          borderColor: 'rgba(16, 185, 129, 0.3)',
          icon: FaRocket
        };
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleNavClick = (path) => {
    navigate(path);
  };

  const isActive = (path) => location.pathname === path;

  const roleInfo = getRoleInfo();

  return (
    <aside className={`paas-sidebar ${isCollapsed ? 'collapsed' : ''} ${showOnMobile ? 'show' : ''}`}>
      {/* Brand Section */}
      <div className="paas-sidebar-brand" style={{ padding: 'var(--space-6) var(--space-4)' }}>
        <div className="paas-sidebar-brand-icon" style={{
          background: 'var(--gradient-primary)',
          color: 'white',
          borderRadius: 'var(--radius-lg)',
          width: '32px', height: '32px',
          display: 'flex', alignItems: 'center', justifyContent: 'center'
        }}>
          <FaCode size={16} />
        </div>
        {!isCollapsed && (
          <div className="ms-3 mb-0">
            <span className="fw-bold mb-0" style={{ fontSize: '0.9375rem', letterSpacing: '-0.3px', fontFamily: 'var(--font-heading)', color: 'var(--text-primary)' }}>
              Refactor AI
            </span>
          </div>
        )}
      </div>

      {/* Role Indicator */}
      <div className="sidebar-role-indicator" style={{
        padding: isCollapsed ? 'var(--space-2)' : 'var(--space-3)',
        margin: 'var(--space-4) var(--space-4) var(--space-2)',
        borderRadius: 'var(--radius-md)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: isCollapsed ? 'center' : 'flex-start',
        gap: 'var(--space-3)'
      }}>
        <div style={{
          width: '32px', height: '32px', borderRadius: '50%',
          background: roleInfo.bgColor, color: roleInfo.color,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          flexShrink: 0
        }}>
          <roleInfo.icon size={14} />
        </div>
        {!isCollapsed && (
          <div className="d-flex flex-column text-start overflow-hidden">
            <span className="text-truncate fw-medium" style={{ fontSize: '0.875rem', color: 'var(--text-primary)' }}>
              {user?.firstName ? `${user.firstName} ${user.lastName}` : user?.email}
            </span>
            <span style={{
              color: roleInfo.color,
              fontSize: '0.7rem',
              fontWeight: '600',
              textTransform: 'uppercase',
              letterSpacing: '0.5px'
            }}>
              {roleInfo.label} Plan
            </span>
          </div>
        )}
      </div>

      {/* Main Navigation */}
      <nav className="paas-sidebar-nav" style={{ padding: '0 var(--space-3)', marginTop: 'var(--space-2)' }}>
        <div style={{ padding: '0 var(--space-2) var(--space-2)', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
          {!isCollapsed && 'Navigation'}
        </div>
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
          onClick={() => handleNavClick('/projects')}
          className={`paas-nav-item ${isActive('/projects') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaFolder />
          </div>
          {!isCollapsed && <span>Projects</span>}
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
          onClick={() => handleNavClick('/schedules')}
          className={`paas-nav-item ${isActive('/schedules') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaClock />
          </div>
          {!isCollapsed && <span>Scheduled Reviews</span>}
        </button>

        <button
          onClick={() => handleNavClick('/pr-assignment')}
          className={`paas-nav-item ${isActive('/pr-assignment') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaCodeBranch />
          </div>
          {!isCollapsed && <span>PR Auto-Assign</span>}
        </button>

        {/* Bug Reports - Developer+ */}
        {isDeveloper && (
          <button
            onClick={() => handleNavClick('/bugs')}
            className={`paas-nav-item paas-nav-item-developer ${isActive('/bugs') ? 'active' : ''}`}
            type="button"
          >
            <div className="paas-nav-icon" style={{ color: isAdmin ? '#ef4444' : '#8b5cf6' }}>
              <FaBug />
            </div>
            {!isCollapsed && <span style={{ color: isAdmin ? '#ef4444' : '#8b5cf6' }}>Bug Reports</span>}
          </button>
        )}

        <button
          onClick={() => handleNavClick('/subscription')}
          className={`paas-nav-item ${isActive('/subscription') ? 'active' : ''}`}
          type="button"
        >
          <div className="paas-nav-icon">
            <FaCrown />
          </div>
          {!isCollapsed && <span>Subscription</span>}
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
        {isAdmin && (
          <>
            <div style={{ padding: 'var(--space-4) var(--space-2) var(--space-2)', fontSize: '0.75rem', fontWeight: 600, color: '#ef4444', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
              {!isCollapsed && 'Administration'}
            </div>

            <button
              onClick={() => handleNavClick('/admin')}
              className={`paas-nav-item paas-nav-item-admin ${isActive('/admin') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon" style={{ color: '#ef4444' }}>
                <FaUserShield />
              </div>
              {!isCollapsed && <span style={{ color: '#ef4444' }}>Admin Panel</span>}
            </button>

            <button
              onClick={() => handleNavClick('/admin/users')}
              className={`paas-nav-item paas-nav-item-admin ${isActive('/admin/users') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon" style={{ color: '#ef4444' }}>
                <FaUsers />
              </div>
              {!isCollapsed && <span style={{ color: '#ef4444' }}>User Management</span>}
            </button>

            <button
              onClick={() => handleNavClick('/admin/analytics')}
              className={`paas-nav-item paas-nav-item-admin ${isActive('/admin/analytics') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon" style={{ color: '#ef4444' }}>
                <FaChartLine />
              </div>
              {!isCollapsed && <span style={{ color: '#ef4444' }}>Analytics</span>}
            </button>

            <button
              onClick={() => handleNavClick('/admin/tickets')}
              className={`paas-nav-item paas-nav-item-admin ${isActive('/admin/tickets') ? 'active' : ''}`}
              type="button"
            >
              <div className="paas-nav-icon" style={{ color: '#ef4444' }}>
                <FaFire />
              </div>
              {!isCollapsed && <span style={{ color: '#ef4444' }}>Ticket Management</span>}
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
            {theme === 'dark' ? <FaSun /> : theme === 'light' ? <FaMoon /> : <FaDesktop />}
          </div>
          {!isCollapsed && (
            <span>
              {theme === 'dark' ? 'Light Mode' : theme === 'light' ? 'Dark Mode' : 'System Theme'}
            </span>
          )}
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

export default React.memo(Sidebar);
