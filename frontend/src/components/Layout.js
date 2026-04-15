import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Container } from 'react-bootstrap';
import { useLocation, useNavigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import Header from './Header';
import { FaArrowUp, FaHome, FaCode, FaHistory, FaBrain, FaCog } from 'react-icons/fa';

const MOBILE_NAV_ITEMS = [
  { path: '/dashboard',     icon: FaHome,    label: 'Home' },
  { path: '/editor',        icon: FaCode,    label: 'Editor' },
  { path: '/review-history', icon: FaHistory, label: 'History' },
  { path: '/chat',          icon: FaBrain,   label: 'AI' },
  { path: '/settings',      icon: FaCog,     label: 'Settings' },
];

const MOBILE_BREAKPOINT = 992;

const MobileBottomNav = () => {
  const location = useLocation();
  const navigate = useNavigate();
  return (
    <nav className="paas-mobile-nav" aria-label="Mobile navigation">
      {MOBILE_NAV_ITEMS.map(({ path, icon: Icon, label }) => (
        <button
          key={path}
          className={`paas-mobile-nav-item ${location.pathname === path ? 'active' : ''}`}
          onClick={() => navigate(path)}
          aria-label={label}
          aria-current={location.pathname === path ? 'page' : undefined}
        >
          <Icon />
          <span>{label}</span>
        </button>
      ))}
    </nav>
  );
};

const Layout = ({ children }) => {
  const [isMobile, setIsMobile] = useState(window.innerWidth < MOBILE_BREAKPOINT);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [showScrollTop, setShowScrollTop] = useState(false);
  const viewportRef = useRef(null);

  const handleResize = useCallback(() => {
    const mobile = window.innerWidth < MOBILE_BREAKPOINT;
    setIsMobile(mobile);
    if (!mobile) setMobileSidebarOpen(false);
  }, []);

  useEffect(() => {
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [handleResize]);

  // Track scroll position inside the viewport pane
  const handleScroll = useCallback(() => {
    if (viewportRef.current) {
      setShowScrollTop(viewportRef.current.scrollTop > 300);
    }
  }, []);

  useEffect(() => {
    const el = viewportRef.current;
    if (!el) return;
    el.addEventListener('scroll', handleScroll, { passive: true });
    return () => el.removeEventListener('scroll', handleScroll);
  }, [handleScroll]);

  const scrollToTop = () => {
    viewportRef.current?.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const toggleSidebar = () => {
    if (isMobile) {
      setMobileSidebarOpen(prev => !prev);
    } else {
      setSidebarCollapsed(prev => !prev);
    }
  };

  const navWidth = isMobile ? 0 : (sidebarCollapsed ? 80 : 260);

  return (
    <div className="paas-root" style={{ height: '100%', overflow: 'hidden' }}>
      {/* Skip-to-content for keyboard users */}
      <a href="#main-content" className="skip-link">Skip to content</a>

      <div className="paas-canvas" aria-hidden="true" />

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

        <main
          id="main-content"
          className="paas-viewport"
          role="main"
          ref={viewportRef}
        >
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
        </main>
      </div>

      {/* Mobile bottom navigation */}
      <MobileBottomNav />

      {/* Scroll-to-top button */}
      <button
        className={`scroll-top-btn ${showScrollTop ? 'visible' : ''}`}
        onClick={scrollToTop}
        aria-label="Scroll to top"
        title="Back to top"
      >
        <FaArrowUp />
      </button>
    </div>
  );
};

export default Layout;
