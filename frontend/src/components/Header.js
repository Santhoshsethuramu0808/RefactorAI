import React from 'react';
import { Navbar, Container, Button, Badge } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { FaBars, FaBell, FaUser } from 'react-icons/fa';

const Header = ({ sidebarCollapsed, onToggleSidebar }) => {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <Navbar 
      variant={theme === 'dark' ? 'dark' : 'light'} 
      bg={theme === 'dark' ? 'dark' : 'light'} 
      expand="lg" 
      className={`header ${sidebarCollapsed ? 'header-full' : ''}`}
    >
      <Container fluid>
        <div className="d-flex align-items-center">
          <Button 
            variant="outline-secondary" 
            className="me-3 d-lg-none" 
            onClick={onToggleSidebar}
          >
            <FaBars />
          </Button>
          <Navbar.Brand>AI Code Reviewer</Navbar.Brand>
        </div>
        
        <div className="d-flex align-items-center">
          <Button variant="outline-secondary" className="me-2" onClick={toggleTheme}>
            {theme === 'dark' ? '☀️' : '🌙'}
          </Button>
          
          <Button variant="outline-secondary" className="me-2 position-relative">
            <FaBell />
            <Badge bg="danger" pill style={{ position: 'absolute', top: '-5px', right: '-5px' }}>
              3
            </Badge>
          </Button>
          
          <div className="d-flex align-items-center ms-2">
            <FaUser className="me-2" />
            <span>{user?.firstName || user?.email}</span>
          </div>
        </div>
      </Container>
    </Navbar>
  );
};

export default Header;