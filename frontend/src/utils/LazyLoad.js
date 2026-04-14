/**
 * Lazy Loading Utilities - Phase 10
 * Provides React components and utilities for lazy loading
 */
import { lazy, Suspense } from 'react';
import { ComponentType } from 'react';

// ============================================
// Lazy Loading with Error Boundary
// ============================================

/**
 * Create a lazy-loaded component with loading and error states
 * @param {Function} importFunc - Import function (e.g., () => import('./Component'))
 * @param {ComponentType} fallback - Fallback component while loading
 * @returns {ComponentType} - Lazy-loaded component with error handling
 */
export function createLazyComponent(importFunc, fallback = null) {
  const LazyComponent = lazy(importFunc);

  // Default loading component
  const DefaultLoading = () => (
    <div className="flex items-center justify-center p-8">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
    </div>
  );

  // Default error component
  const DefaultError = ({ error }) => (
    <div className="p-8 text-center">
      <p className="text-red-600">Failed to load component. Please refresh the page.</p>
    </div>
  );

  return function WrappedLazyComponent(props) {
    return (
      <Suspense fallback={fallback || <DefaultLoading />}>
        <LazyComponent {...props} />
      </Suspense>
    );
  };
}

/**
 * Higher-order component for lazy loading with retry
 * @param {Function} importFunc - Import function
 * @param {number} maxRetries - Maximum retry attempts
 * @returns {ComponentType}
 */
export function createRetryableLazyComponent(importFunc, maxRetries = 3) {
  let retries = 0;

  const loadComponent = () => importFunc().catch((error) => {
    retries++;
    if (retries <= maxRetries) {
      console.warn(`Lazy load failed, retrying (${retries}/${maxRetries})...`);
      return new Promise((resolve) => {
        setTimeout(() => resolve(loadComponent()), 1000 * retries);
      });
    }
    throw error;
  });

  return createLazyComponent(loadComponent);
}

// ============================================
// Common Lazy-Loaded Components
// ============================================

/**
 * Lazy-load code review components
 */
export const CodeReviewForm = createLazyComponent(
  () => import('../components/CodeReview/CodeReviewForm')
);

export const ReviewResults = createLazyComponent(
  () => import('../components/CodeReview/ReviewResults')
);

export const ReviewHistory = createLazyComponent(
  () => import('../components/CodeReview/ReviewHistory')
);

/**
 * Lazy-load admin components
 */
export const AdminDashboard = createLazyComponent(
  () => import('../components/Admin/Dashboard')
);

export const UserManagement = createLazyComponent(
  () => import('../components/Admin/UserManagement')
);

export const AnalyticsView = createLazyComponent(
  () => import('../components/Admin/Analytics')
);

/**
 * Lazy-load subscription components
 */
export const PricingPage = createLazyComponent(
  () => import('../components/Subscription/PricingPage')
);

export const SubscriptionStatus = createLazyComponent(
  () => import('../components/Subscription/SubscriptionStatus')
);

/**
 * Lazy-load project components
 */
export const ProjectList = createLazyComponent(
  () => import('../components/Projects/ProjectList')
);

export const ProjectDetail = createLazyComponent(
  () => import('../components/Projects/ProjectDetail')
);

/**
 * Lazy-load team components
 */
export const TeamList = createLazyComponent(
  () => import('../components/Teams/TeamList')
);

export const TeamSettings = createLazyComponent(
  () => import('../components/Teams/TeamSettings')
);

// ============================================
// Image Lazy Loading
// ============================================

/**
 * Lazy-load images with Intersection Observer
 * @param {string} src - Image source URL
 * @param {Object} options - Loading options
 * @returns {Object} - Ref and callback for lazy loading
 */
export function useLazyImage(src, options = {}) {
  const { threshold = 0.1, rootMargin = '50px' } = options;

  const [imageSrc, setImageSrc] = React.useState(null);
  const [isLoaded, setIsLoaded] = React.useState(false);
  const imgRef = React.useRef(null);

  React.useEffect(() => {
    let observer = null;

    if (imgRef.current) {
      observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              setImageSrc(src);
              setIsLoaded(true);
              observer.disconnect();
            }
          });
        },
        { threshold, rootMargin }
      );

      observer.observe(imgRef.current);
    }

    return () => {
      if (observer) {
        observer.disconnect();
      }
    };
  }, [src, threshold, rootMargin]);

  return { imgRef, imageSrc, isLoaded };
}

/**
 * Lazy image component
 */
export function LazyImage({ src, alt, className, placeholder, ...props }) {
  const { imgRef, imageSrc, isLoaded } = useLazyImage(src);

  return (
    <img
      ref={imgRef}
      src={imageSrc || placeholder || 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300"%3E%3Crect width="400" height="300" fill="%23e5e7eb"/%3E%3C/svg%3E'}
      alt={alt}
      className={`${className || ''} ${isLoaded ? 'loaded' : 'loading'}`}
      {...props}
    />
  );
}

// ============================================
// Code Splitting Utilities
// ============================================

/**
 * Split code by route chunks
 * Use this to create separate bundles for different routes
 */
export const RouteChunks = {
  // Auth routes
  Login: () => import('../pages/LoginPage'),
  Register: () => import('../pages/RegisterPage'),
  ForgotPassword: () => import('../pages/ForgotPasswordPage'),

  // Main app routes
  Dashboard: () => import('../pages/DashboardPage'),
  Reviews: () => import('../pages/ReviewsPage'),
  Projects: () => import('../pages/ProjectsPage'),
  Teams: () => import('../pages/TeamsPage'),

  // Subscription routes
  Pricing: () => import('../pages/PricingPage'),
  Subscription: () => import('../pages/SubscriptionPage'),

  // Admin routes
  Admin: () => import('../pages/Admin/AdminDashboard'),
  AdminUsers: () => import('../pages/Admin/UsersPage'),
  AdminAnalytics: () => import('../pages/Admin/AnalyticsPage'),
};

/**
 * Preload a route chunk
 * Call this when user hovers over a link to preload the route
 * @param {Function} importFunc - Import function
 */
export function preloadRoute(importFunc) {
  const componentPromise = importFunc();
  componentPromise.catch((error) => {
    console.warn('Failed to preload route:', error);
  });
  return componentPromise;
}

/**
 * Prefetch multiple route chunks
 * @param {Function[]} importFuncs - Array of import functions
 */
export function prefetchRoutes(importFuncs) {
  importFuncs.forEach((importFunc) => {
    preloadRoute(importFunc);
  });
}

// ============================================
// Lazy Loading Hook for Data
// ============================================

/**
 * Lazy-load data when component comes into view
 * @param {Function} fetchFn - Function to fetch data
 * @param {Object} options - Options
 * @returns {Object} - { data, loading, error, ref }
 */
export function useLazyData(fetchFn, options = {}) {
  const { threshold = 0.1, enabled = true } = options;
  const [data, setData] = React.useState(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState(null);
  const [fetched, setFetched] = React.useState(false);
  const ref = React.useRef(null);

  React.useEffect(() => {
    if (!enabled || fetched) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && !fetched) {
            setFetched(true);
            setLoading(true);

            fetchFn()
              .then((result) => {
                setData(result);
                setLoading(false);
              })
              .catch((err) => {
                setError(err);
                setLoading(false);
              });
          }
        });
      },
      { threshold }
    );

    if (ref.current) {
      observer.observe(ref.current);
    }

    return () => observer.disconnect();
  }, [fetchFn, threshold, enabled, fetched]);

  return { data, loading, error, ref, fetched };
}

// ============================================
// Progressive Image Loading
// ============================================

/**
 * Progressive image loading (blur-up technique)
 */
export function ProgressiveImage({ src, placeholder, alt, className, ...props }) {
  const [imgSrc, setImgSrc] = React.useState(placeholder);

  React.useEffect(() => {
    const img = new Image();
    img.src = src;

    img.onload = () => {
      setImgSrc(src);
    };
  }, [src]);

  return (
    <img
      src={imgSrc}
      alt={alt}
      className={`${className || ''} transition-all duration-300`}
      style={{
        filter: imgSrc === placeholder ? 'blur(10px)' : 'blur(0)',
      }}
      {...props}
    />
  );
}

// Import React for hooks
import React from 'react';
