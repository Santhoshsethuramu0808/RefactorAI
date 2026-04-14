import React, { useState, useEffect, useCallback } from 'react';
import { Container } from 'react-bootstrap';
import Sidebar from './Sidebar';
import Header from './Header';

const MOBILE_BREAKPOINT = 992;

const Layout = ({ children }) => {
  const [isMobile, setIsMobile] = useState(window.innerWidth < MOBILE_BREAKPOINT);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false); // desktop icon-only mode
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false); // mobile overlay open

  const handleResize = useCallback(() => {
    const mobile = window.innerWidth < MOBILE_BREAKPOINT;
    setIsMobile(mobile);
    if (!mobile) setMobileSidebarOpen(false); // close mobile overlay when going to desktop
  }, []);

  useEffect(() => {
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [handleResize]);

  const toggleSidebar = () => {
    if (isMobile) {
      setMobileSidebarOpen(prev => !prev);
    } else {
      setSidebarCollapsed(prev => !prev);
    }
  };

  // On mobile, navigation takes no space (sidebar overlays as fixed)
  const navWidth = isMobile ? 0 : (sidebarCollapsed ? 80 : 260);

  return (
    <div className="paas-root">
      <div className="paas-canvas" aria-hidden="true"></div>

      {/* Mobile overlay backdrop */}
      {isMobile && mobileSidebarOpen && (
        <div
          onClick={() => setMobileSidebarOpen(false)}
          style={{
            position: 'fixed', inset: 0, zIndex: 999,
            background: 'rgba(0,0,0,0.45)', backdropFilter: 'blur(2px)'
          }}
        />
      )}

      <div className="paas-app-grid">
        <nav
          className={`paas-navigation ${!isMobile && sidebarCollapsed ? 'collapsed' : ''}`}
          style={{ width: navWidth, flexShrink: 0 }}
          aria-label="Main Navigation"
        >
          <Sidebar
            isCollapsed={!isMobile && sidebarCollapsed}
            showOnMobile={isMobile && mobileSidebarOpen}
          />
        </nav>

        <main className="paas-viewport" role="main">
          <header className="paas-top-bar">
            <Header
              sidebarCollapsed={isMobile ? true : sidebarCollapsed}
              onToggleSidebar={toggleSidebar}
            />
          </header>

          <section className="paas-content-surface">
            <Container fluid>
              {children}
            </Container>
          </section>

          <footer className="paas-micro-footer">
            <div className="container-fluid d-flex justify-content-between align-items-center">
              <span className="text-muted small">Refactor AI &copy; 2026</span>
              <div className="d-flex gap-3">
                <span className="text-muted small">v1.2.0</span>
                <span className="text-muted small">
                  Status: <span className="text-success">Operational</span>
                </span>
              </div>
            </div>
          </footer>
        </main>
      </div>
    </div>
  );
};

export default Layout;
