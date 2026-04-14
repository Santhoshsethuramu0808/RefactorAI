/**
 * PageLoadingSkeleton - Full-page skeleton loader for route transitions
 *
 * Mimics the dashboard layout during auth checks or lazy route loads:
 * - Sidebar shape (collapsed: 80px, expanded: 260px)
 * - Header bar (64px height)
 * - Stats card placeholders
 * - List item placeholders
 */

import React from 'react';
import './SkeletonLoader.css';

const PageLoadingSkeleton = ({ collapsed = false }) => {
  return (
    <div className="page-loading-skeleton" style={{ minHeight: '100vh', background: 'var(--background)' }}>
      {/* Background */}
      <div className="paas-background"></div>

      <div className="d-flex">
        {/* Sidebar Skeleton */}
        <div
          className="skeleton-sidebar"
          style={{
            width: collapsed ? '80px' : '260px',
            height: '100vh',
            background: 'var(--surface)',
            borderRight: '1px solid var(--border)',
            position: 'fixed',
            top: 0,
            left: 0,
            zIndex: 1000
          }}
        >
          {/* Sidebar Header */}
          <div
            className="skeleton-sidebar-header"
            style={{
              height: '64px',
              borderBottom: '1px solid var(--border)',
              display: 'flex',
              alignItems: 'center',
              padding: '0 var(--space-4)',
              gap: 'var(--space-3)'
            }}
          >
            <div
              className="skeleton-shimmer"
              style={{
                width: '36px',
                height: '36px',
                borderRadius: 'var(--radius-md)',
                background: 'var(--surface-light)'
              }}
            ></div>
            {!collapsed && (
              <div
                className="skeleton-shimmer"
                style={{
                  width: '120px',
                  height: '20px',
                  borderRadius: 'var(--radius-sm)',
                  background: 'var(--surface-light)'
                }}
              ></div>
            )}
          </div>

          {/* Sidebar Menu Items */}
          <div style={{ padding: 'var(--space-4)' }}>
            {[...Array(6)].map((_, i) => (
              <div
                key={i}
                className="skeleton-shimmer"
                style={{
                  height: '40px',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--surface-light)',
                  marginBottom: 'var(--space-2)'
                }}
              ></div>
            ))}
          </div>
        </div>

        {/* Main Content Area */}
        <div
          className="skeleton-main"
          style={{
            marginLeft: collapsed ? '80px' : '260px',
            flex: 1,
            minHeight: '100vh'
          }}
        >
          {/* Header Skeleton */}
          <div
            className="skeleton-header"
            style={{
              height: '64px',
              borderBottom: '1px solid var(--border)',
              display: 'flex',
              alignItems: 'center',
              padding: '0 var(--space-6)',
              background: 'var(--surface)'
            }}
          >
            <div
              className="skeleton-shimmer"
              style={{
                width: '200px',
                height: '24px',
                borderRadius: 'var(--radius-sm)',
                background: 'var(--surface-light)',
                marginRight: 'auto'
              }}
            ></div>

            {/* Header Actions */}
            <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
              <div
                className="skeleton-shimmer"
                style={{
                  width: '36px',
                  height: '36px',
                  borderRadius: '50%',
                  background: 'var(--surface-light)'
                }}
              ></div>
              <div
                className="skeleton-shimmer"
                style={{
                  width: '36px',
                  height: '36px',
                  borderRadius: '50%',
                  background: 'var(--surface-light)'
                }}
              ></div>
              <div
                className="skeleton-shimmer"
                style={{
                  width: '120px',
                  height: '36px',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--surface-light)'
                }}
              ></div>
            </div>
          </div>

          {/* Content Area */}
          <div style={{ padding: 'var(--space-6)' }}>
            {/* Page Title */}
            <div
              className="skeleton-shimmer"
              style={{
                width: '250px',
                height: '32px',
                borderRadius: 'var(--radius-sm)',
                background: 'var(--surface-light)',
                marginBottom: 'var(--space-6)'
              }}
            ></div>

            {/* Stats Cards */}
            <div className="row g-4 mb-5">
              {[...Array(4)].map((_, i) => (
                <div key={i} className="col-md-3 col-sm-6">
                  <div
                    className="skeleton-shimmer"
                    style={{
                      height: '120px',
                      borderRadius: 'var(--radius-lg)',
                      background: 'var(--surface)',
                      border: '1px solid var(--border)'
                    }}
                  ></div>
                </div>
              ))}
            </div>

            {/* Content Cards */}
            <div className="row g-4">
              <div className="col-lg-8">
                <div
                  className="skeleton-shimmer"
                  style={{
                    height: '400px',
                    borderRadius: 'var(--radius-lg)',
                    background: 'var(--surface)',
                    border: '1px solid var(--border)'
                  }}
                ></div>
              </div>
              <div className="col-lg-4">
                <div
                  className="skeleton-shimmer"
                  style={{
                    height: '200px',
                    borderRadius: 'var(--radius-lg)',
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    marginBottom: 'var(--space-4)'
                  }}
                ></div>
                <div
                  className="skeleton-shimmer"
                  style={{
                    height: '200px',
                    borderRadius: 'var(--radius-lg)',
                    background: 'var(--surface)',
                    border: '1px solid var(--border)'
                  }}
                ></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <style>{`
        .skeleton-shimmer {
          animation: skeleton-pulse 1.5s ease-in-out infinite;
        }
        @keyframes skeleton-pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
      `}</style>
    </div>
  );
};

export default PageLoadingSkeleton;
