import React from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  FaHome, FaCode, FaCog, FaSun, FaMoon, FaSignOutAlt, FaRocket,
  FaFire, FaBrain, FaUsers, FaChartLine, FaMagic, FaBug, FaCrown,
  FaUserShield, FaFolder, FaDesktop, FaClock, FaCodeBranch, FaKey,
  FaBalanceScale, FaTicketAlt
} from 'react-icons/fa';

const Sidebar = ({ isCollapsed, showOnMobile }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  const isAdmin = user?.role === 'admin';
  const isDeveloper = user?.role === 'developer' || isAdmin;

  const getRoleInfo = () => {
    const role = user?.role || 'user';
    switch (role) {
      case 'admin':
        return { label: 'Admin', emoji: '🔴', color: 'var(--danger)', bgColor: 'var(--danger-light)', borderColor: 'color-mix(in srgb, var(--danger) 30%, transparent)', icon: FaUserShield };
      case 'developer':
        return { label: 'Developer', emoji: '🟣', color: 'var(--primary-container)', bgColor: 'var(--primary-light)', borderColor: 'var(--primary-lighter)', icon: FaCode };
      default:
        return { label: 'User', emoji: '🟢', color: 'var(--success)', bgColor: 'var(--success-light)', borderColor: 'color-mix(in srgb, var(--success) 30%, transparent)', icon: FaRocket };
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const isActive = (path) => location.pathname === path;
  const roleInfo = getRoleInfo();

  // Render a nav button — tooltip (title) always set for accessibility and collapsed hint
  const NavBtn = ({ path, icon: Icon, label, style = {}, iconStyle = {}, extraActive = false }) => (
    <button
      onClick={() => navigate(path)}
      className={`paas-nav-item ${isActive(path) || extraActive ? 'active' : ''}`}
      type="button"
      title={label}
      aria-label={label}
      aria-current={isActive(path) ? 'page' : undefined}
      style={style}
    >
      <div className="paas-nav-icon" style={iconStyle}>
        <Icon />
      </div>
      {!isCollapsed && <span>{label}</span>}
    </button>
  );

  return (
    <aside
      className={`paas-sidebar ${isCollapsed ? 'collapsed' : ''} ${showOnMobile ? 'show' : ''}`}
      aria-label="Application sidebar"
    >
      {/* Brand */}
      <div className="paas-sidebar-brand" style={{ padding: 'var(--space-6) var(--space-4)' }}>
        <div
          className="paas-sidebar-brand-icon"
          style={{ background: 'var(--gradient-primary)', color: 'white', borderRadius: 'var(--radius-lg)', width: '32px', height: '32px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
        >
          <FaCode size={16} />
        </div>
        {!isCollapsed && (
          <div className="ms-3 mb-0">
            <span className="fw-bold" style={{ fontSize: '0.9375rem', letterSpacing: '-0.3px', fontFamily: 'var(--font-heading)', color: 'var(--text-primary)' }}>
              Refactor AI
            </span>
          </div>
        )}
      </div>

      {/* Role indicator */}
      <div
        className="sidebar-role-indicator"
        title={isCollapsed ? `${roleInfo.label} — ${user?.firstName || user?.email}` : undefined}
        style={{
          padding: isCollapsed ? 'var(--space-2)' : 'var(--space-3)',
          margin: 'var(--space-4) var(--space-4) var(--space-2)',
          borderRadius: 'var(--radius-md)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: isCollapsed ? 'center' : 'flex-start',
          gap: 'var(--space-3)'
        }}
      >
        <div style={{ width: '32px', height: '32px', borderRadius: '50%', background: roleInfo.bgColor, color: roleInfo.color, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
          <roleInfo.icon size={14} />
        </div>
        {!isCollapsed && (
          <div className="d-flex flex-column text-start overflow-hidden">
            <span className="text-truncate fw-medium" style={{ fontSize: '0.875rem', color: 'var(--text-primary)' }}>
              {user?.firstName ? `${user.firstName} ${user.lastName || ''}`.trim() : user?.email}
            </span>
            <span style={{ color: roleInfo.color, fontSize: '0.7rem', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
              {roleInfo.label} Plan
            </span>
          </div>
        )}
      </div>

      {/* Navigation */}
      <nav className="paas-sidebar-nav" style={{ padding: '0 var(--space-3)', marginTop: 'var(--space-2)' }} aria-label="Main menu">
        {!isCollapsed && (
          <div style={{ padding: '0 var(--space-2) var(--space-2)', fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Navigation
          </div>
        )}

        <NavBtn path="/dashboard"     icon={FaHome}        label="Dashboard" />
        <NavBtn path="/projects"      icon={FaFolder}      label="Projects" />
        <NavBtn path="/editor"        icon={FaCode}        label="Code Editor" />
        <NavBtn path="/chat"          icon={FaBrain}       label="AI Assistant" />
        <NavBtn path="/ai-generator"  icon={FaMagic}       label="AI Generator" />
        <NavBtn path="/review-history" icon={FaFire}       label="Review History" />
        <NavBtn path="/schedules"     icon={FaClock}       label="Scheduled Reviews" />
        <NavBtn path="/teams"         icon={FaUsers}       label="Teams" />
        <NavBtn path="/pr-assignment" icon={FaCodeBranch}  label="PR Auto-Assign" />
        <NavBtn path="/compare"       icon={FaBalanceScale} label="Compare Reviews" />
        <NavBtn path="/api-keys"      icon={FaKey}         label="API Keys" />

        {isDeveloper && (
          <NavBtn
            path="/bugs"
            icon={FaBug}
            label="Bug Reports"
            style={{ color: isAdmin ? 'var(--danger)' : 'var(--primary-container)' }}
            iconStyle={{ color: isAdmin ? 'var(--danger)' : 'var(--primary-container)' }}
          />
        )}

        <NavBtn path="/subscription"  icon={FaCrown}        label="Subscription" />
        <NavBtn
          path="/submit-ticket"
          icon={FaTicketAlt}
          label="Support Tickets"
          extraActive={isActive('/my-tickets')}
        />
        <NavBtn path="/settings"      icon={FaCog}          label="Settings" />

        {/* Admin section */}
        {isAdmin && (
          <>
            <div style={{ padding: 'var(--space-4) var(--space-2) var(--space-2)', fontSize: '0.7rem', fontWeight: 600, color: 'var(--danger)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
              {!isCollapsed && 'Administration'}
              {isCollapsed && <span style={{ display: 'block', width: '16px', height: '2px', background: 'var(--danger)', borderRadius: '2px', margin: '0 auto' }} />}
            </div>
            <NavBtn path="/admin"            icon={FaUserShield} label="Admin Panel"       style={{ color: 'var(--danger)' }} iconStyle={{ color: 'var(--danger)' }} />
            <NavBtn path="/admin/users"      icon={FaUsers}      label="User Management"  style={{ color: 'var(--danger)' }} iconStyle={{ color: 'var(--danger)' }} />
            <NavBtn path="/admin/analytics"  icon={FaChartLine}  label="Analytics"        style={{ color: 'var(--danger)' }} iconStyle={{ color: 'var(--danger)' }} />
            <NavBtn path="/admin/tickets"    icon={FaFire}       label="Ticket Management" style={{ color: 'var(--danger)' }} iconStyle={{ color: 'var(--danger)' }} />
            <NavBtn path="/admin/api-keys"  icon={FaKey}        label="API Key Monitor"   style={{ color: 'var(--danger)' }} iconStyle={{ color: 'var(--danger)' }} />
          </>
        )}
      </nav>

      {/* Bottom actions */}
      <div style={{ marginTop: 'auto', paddingTop: 'var(--space-4)', padding: '0 var(--space-3) var(--space-4)' }}>
        <button
          onClick={toggleTheme}
          className="paas-nav-item"
          type="button"
          title={theme === 'dark' ? 'Switch to Light Mode' : theme === 'light' ? 'Switch to Dark Mode' : 'System Theme'}
          aria-label={theme === 'dark' ? 'Switch to Light Mode' : theme === 'light' ? 'Switch to Dark Mode' : 'System Theme'}
        >
          <div className="paas-nav-icon">
            {theme === 'dark' ? <FaSun /> : theme === 'light' ? <FaMoon /> : <FaDesktop />}
          </div>
          {!isCollapsed && (
            <span>{theme === 'dark' ? 'Light Mode' : theme === 'light' ? 'Dark Mode' : 'System Theme'}</span>
          )}
        </button>

        <button
          onClick={handleLogout}
          className="paas-nav-item"
          type="button"
          style={{ color: 'var(--danger)' }}
          title="Sign Out"
          aria-label="Sign Out"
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
