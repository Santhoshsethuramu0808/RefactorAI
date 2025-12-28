import React from 'react';
import { Nav, Navbar, Container } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { useNavigate, useLocation } from 'react-router-dom';
import { FaHome, FaCode, FaCog, FaSun, FaMoon, FaSignOutAlt, FaRocket, FaFire, FaBrain, FaUsers, FaChartLine } from 'react-icons/fa';

const Sidebar = ({ isCollapsed, onToggle }) => {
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

  // Reserved for future nested menu support
  // const toggleSubmenu = (menu) => {
  //   setActiveSubmenu(activeSubmenu === menu ? null : menu);
  // };
  return (
    <>
      {/* Sidebar */}
      <Navbar
        variant={theme === 'dark' ? 'dark' : 'light'}
        expand="lg"
        className={`d-lg-flex flex-column sidebar ${isCollapsed ? 'sidebar-collapsed' : ''}`}
        style={{
          background: theme === 'dark' ? 'linear-gradient(180deg, #1a1a2e 0%, #16213e 100%)' : 'linear-gradient(180deg, #ffffff 0%, #f8f9fa 100%)',
          boxShadow: '0 0 20px rgba(0,0,0,0.1)',
          transition: 'all 0.3s ease',
          borderRight: theme === 'dark' ? '1px solid rgba(255,255,255,0.1)' : '1px solid rgba(0,0,0,0.1)'
        }}
      >
        <Container fluid className="flex-column h-100 p-3">
          {/* Brand Section */}
          <div className="d-flex align-items-center mb-4" style={{ display: isCollapsed ? 'none' : 'flex' }}>
            <div className="bg-primary rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '40px', height: '40px' }}>
              <FaRocket className="text-white" />
            </div>
            <div>
              <div className="fw-bold mb-0" style={{
                fontSize: '1.2rem',
                background: 'linear-gradient(45deg, #007bff, #6610f2)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                backgroundClip: 'text'
              }}>
                AI Code Reviewer
              </div>
              <small className="text-muted" style={{ fontSize: '0.7rem' }}>Intelligent Analysis</small>
            </div>
          </div>

          {/* Main Navigation */}
          <Nav className="flex-column w-100 gap-1">
            <Nav.Link
              active={isActive('/dashboard')}
              onClick={() => handleNavClick('/dashboard')}
              className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/dashboard') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
              style={{
                transition: 'all 0.2s ease',
                borderLeft: isActive('/dashboard') ? '3px solid var(--bs-primary)' : '3px solid transparent'
              }}
            >
              <div className="bg-primary bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                <FaHome className={isActive('/dashboard') ? 'text-primary' : 'text-muted'} />
              </div>
              {!isCollapsed && <span className="fw-semibold">Dashboard</span>}
            </Nav.Link>

            <Nav.Link
              active={isActive('/editor')}
              onClick={() => handleNavClick('/editor')}
              className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/editor') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
              style={{
                transition: 'all 0.2s ease',
                borderLeft: isActive('/editor') ? '3px solid var(--bs-primary)' : '3px solid transparent'
              }}
            >
              <div className="bg-success bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                <FaCode className={isActive('/editor') ? 'text-success' : 'text-muted'} />
              </div>
              {!isCollapsed && <span className="fw-semibold">Code Editor</span>}
            </Nav.Link>

            <Nav.Link
              active={isActive('/chat')}
              onClick={() => handleNavClick('/chat')}
              className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/chat') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
              style={{
                transition: 'all 0.2s ease',
                borderLeft: isActive('/chat') ? '3px solid var(--bs-primary)' : '3px solid transparent'
              }}
            >
              <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                <FaBrain className={isActive('/chat') ? 'text-info' : 'text-muted'} />
              </div>
              {!isCollapsed && <span className="fw-semibold">AI Assistant</span>}
            </Nav.Link>

            {/* Review History */}
            <Nav.Link
              active={isActive('/review-history')}
              onClick={() => handleNavClick('/review-history')}
              className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/review-history') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
              style={{
                transition: 'all 0.2s ease',
                borderLeft: isActive('/review-history') ? '3px solid var(--bs-primary)' : '3px solid transparent'
              }}
            >
              <div className="bg-warning bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                <FaFire className={isActive('/review-history') ? 'text-warning' : 'text-muted'} />
              </div>
              {!isCollapsed && <span className="fw-semibold">Review History</span>}
            </Nav.Link>

            {/* Ticket Submission */}
            <Nav.Link
              active={isActive('/submit-ticket') || isActive('/my-tickets')}
              onClick={() => handleNavClick('/submit-ticket')}
              className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/submit-ticket') || isActive('/my-tickets') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
              style={{
                transition: 'all 0.2s ease',
                borderLeft: (isActive('/submit-ticket') || isActive('/my-tickets')) ? '3px solid var(--bs-primary)' : '3px solid transparent'
              }}
            >
              <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                <FaFire className={(isActive('/submit-ticket') || isActive('/my-tickets')) ? 'text-info' : 'text-muted'} />
              </div>
              {!isCollapsed && <span className="fw-semibold">Support Tickets</span>}
            </Nav.Link>

            {/* Admin Section */}
            {user?.role === 'admin' && (
              <>
                <div className="border-top my-2" style={{ borderColor: theme === 'dark' ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.1)' }}></div>

                <Nav.Link
                  active={isActive('/admin')}
                  onClick={() => handleNavClick('/admin')}
                  className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/admin') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
                  style={{
                    transition: 'all 0.2s ease',
                    borderLeft: isActive('/admin') ? '3px solid var(--bs-primary)' : '3px solid transparent'
                  }}
                >
                  <div className="bg-secondary bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                    <FaCog className={isActive('/admin') ? 'text-secondary' : 'text-muted'} />
                  </div>
                  {!isCollapsed && <span className="fw-semibold">Admin Panel</span>}
                </Nav.Link>

                <Nav.Link
                  active={isActive('/admin/users')}
                  onClick={() => handleNavClick('/admin/users')}
                  className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/admin/users') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
                  style={{
                    transition: 'all 0.2s ease',
                    borderLeft: isActive('/admin/users') ? '3px solid var(--bs-primary)' : '3px solid transparent'
                  }}
                >
                  <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                    <FaUsers className={isActive('/admin/users') ? 'text-info' : 'text-muted'} />
                  </div>
                  {!isCollapsed && <span className="fw-semibold">User Management</span>}
                </Nav.Link>

                <Nav.Link
                  active={isActive('/admin/analytics')}
                  onClick={() => handleNavClick('/admin/analytics')}
                  className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/admin/analytics') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
                  style={{
                    transition: 'all 0.2s ease',
                    borderLeft: isActive('/admin/analytics') ? '3px solid var(--bs-primary)' : '3px solid transparent'
                  }}
                >
                  <div className="bg-success bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                    <FaChartLine className={isActive('/admin/analytics') ? 'text-success' : 'text-muted'} />
                  </div>
                  {!isCollapsed && <span className="fw-semibold">Analytics</span>}
                </Nav.Link>

                <Nav.Link
                  active={isActive('/admin/tickets')}
                  onClick={() => handleNavClick('/admin/tickets')}
                  className={`d-flex align-items-center rounded-3 p-3 mb-1 ${isActive('/admin/tickets') ? 'active bg-primary bg-opacity-10 text-primary' : 'text-decoration-none'}`}
                  style={{
                    transition: 'all 0.2s ease',
                    borderLeft: isActive('/admin/tickets') ? '3px solid var(--bs-primary)' : '3px solid transparent'
                  }}
                >
                  <div className="bg-warning bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                    <FaFire className={isActive('/admin/tickets') ? 'text-warning' : 'text-muted'} />
                  </div>
                  {!isCollapsed && <span className="fw-semibold">Ticket Management</span>}
                </Nav.Link>
              </>
            )}
          </Nav>

          {/* Bottom Section */}
          <div className="mt-auto pt-4">
            <Nav className="flex-column w-100 gap-1">
              <Nav.Link
                onClick={toggleTheme}
                className="d-flex align-items-center rounded-3 p-3 text-decoration-none"
                style={{
                  transition: 'all 0.2s ease',
                  borderLeft: '3px solid transparent'
                }}
              >
                <div className="bg-warning bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                  {theme === 'dark' ? <FaSun className="text-warning" /> : <FaMoon className="text-primary" />}
                </div>
                {!isCollapsed && <span className="fw-semibold">{theme === 'dark' ? 'Light Mode' : 'Dark Mode'}</span>}
              </Nav.Link>

              <Nav.Link
                onClick={handleLogout}
                className="d-flex align-items-center rounded-3 p-3 text-decoration-none text-danger"
                style={{
                  transition: 'all 0.2s ease',
                  borderLeft: '3px solid transparent'
                }}
              >
                <div className="bg-danger bg-opacity-10 rounded-circle p-2 me-3 d-flex align-items-center justify-content-center" style={{ width: '32px', height: '32px' }}>
                  <FaSignOutAlt className="text-danger" />
                </div>
                {!isCollapsed && <span className="fw-semibold">Logout</span>}
              </Nav.Link>
            </Nav>
          </div>
        </Container>
      </Navbar>
    </>
  );
};

export default Sidebar;