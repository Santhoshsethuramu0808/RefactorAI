import React from 'react';
import { Nav, Navbar, Container } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { useNavigate, useLocation } from 'react-router-dom';
import { FaHome, FaCode, FaComments, FaCog, FaUser, FaChartBar, FaSun, FaMoon } from 'react-icons/fa';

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

  return (
    <>
      {/* Sidebar */}
      <Navbar 
        variant={theme === 'dark' ? 'dark' : 'light'} 
        expand="lg" 
        className={`d-lg-flex flex-column sidebar ${isCollapsed ? 'sidebar-collapsed' : ''}`}
      >
        <Container fluid className="flex-column h-100">
          <Navbar.Brand className="mb-4 text-center" style={{ display: isCollapsed ? 'none' : 'block' }}>
            <span className="fs-4 fw-bold">AI Code Reviewer</span>
          </Navbar.Brand>
          
          <Nav className="flex-column w-100">
            <Nav.Link 
              active={isActive('/dashboard')} 
              onClick={() => handleNavClick('/dashboard')}
              className={`d-flex align-items-center ${isActive('/dashboard') ? 'active' : ''}`}
            >
              <FaHome className="me-3" />
              {!isCollapsed && <span>Dashboard</span>}
            </Nav.Link>
            
            <Nav.Link 
              active={isActive('/editor')} 
              onClick={() => handleNavClick('/editor')}
              className={`d-flex align-items-center ${isActive('/editor') ? 'active' : ''}`}
            >
              <FaCode className="me-3" />
              {!isCollapsed && <span>Code Editor</span>}
            </Nav.Link>
            
            <Nav.Link 
              active={isActive('/chat')} 
              onClick={() => handleNavClick('/chat')}
              className={`d-flex align-items-center ${isActive('/chat') ? 'active' : ''}`}
            >
              <FaComments className="me-3" />
              {!isCollapsed && <span>AI Chat</span>}
            </Nav.Link>
            
            {user?.role === 'admin' && (
              <>
                <Nav.Link 
                  active={isActive('/admin')} 
                  onClick={() => handleNavClick('/admin')}
                  className={`d-flex align-items-center ${isActive('/admin') ? 'active' : ''}`}
                >
                  <FaCog className="me-3" />
                  {!isCollapsed && <span>Admin Panel</span>}
                </Nav.Link>
                
                <Nav.Link 
                  active={isActive('/admin/users')} 
                  onClick={() => handleNavClick('/admin/users')}
                  className={`d-flex align-items-center ${isActive('/admin/users') ? 'active' : ''}`}
                >
                  <FaUser className="me-3" />
                  {!isCollapsed && <span>User Management</span>}
                </Nav.Link>
                
                <Nav.Link 
                  active={isActive('/admin/analytics')} 
                  onClick={() => handleNavClick('/admin/analytics')}
                  className={`d-flex align-items-center ${isActive('/admin/analytics') ? 'active' : ''}`}
                >
                  <FaChartBar className="me-3" />
                  {!isCollapsed && <span>Analytics</span>}
                </Nav.Link>
              </>
            )}
          </Nav>
          
          <div className="mt-auto">
            <Nav className="flex-column w-100">
              <Nav.Link 
                onClick={toggleTheme}
                className="d-flex align-items-center"
              >
                {theme === 'dark' ? <FaSun className="me-3" /> : <FaMoon className="me-3" />}
                {!isCollapsed && <span>{theme === 'dark' ? 'Light Mode' : 'Dark Mode'}</span>}
              </Nav.Link>
              
              <Nav.Link 
                onClick={handleLogout}
                className="d-flex align-items-center text-danger"
              >
                <FaCog className="me-3" />
                {!isCollapsed && <span>Logout</span>}
              </Nav.Link>
            </Nav>
          </div>
        </Container>
      </Navbar>
    </>
  );
};

export default Sidebar;