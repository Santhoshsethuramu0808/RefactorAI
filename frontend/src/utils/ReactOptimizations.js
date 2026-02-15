/**
 * React Performance Optimization Utilities
 */

import { memo, useMemo, useCallback, useRef, useEffect } from 'react';

/**
 * Memoized component factory with custom comparison
 * @param {Component} component - React component to memoize
 * @param {Function} areEqual - Custom comparison function
 * @returns {Component} Memoized component
 */
export function memoize(component, areEqual) {
  return memo(component, areEqual);
}

/**
 * Optimized component with shallow props comparison
 */
export function withOptimization(Component) {
  return memo(Component, (prevProps, nextProps) => {
    // Shallow comparison for all props
    const prevKeys = Object.keys(prevProps);
    const nextKeys = Object.keys(nextProps);

    if (prevKeys.length !== nextKeys.length) {
      return false;
    }

    for (const key of prevKeys) {
      if (prevProps[key] !== nextProps[key]) {
        return false;
      }
    }

    return true;
  });
}

/**
 * Custom hook for debounced async operations
 */
export function useDebouncedAsync(asyncFn, delay = 500) {
  const timeoutRef = useRef(null);
  const isPendingRef = useRef(false);

  const execute = useCallback(
    (...args) => {
      return new Promise((resolve, reject) => {
        if (timeoutRef.current) {
          clearTimeout(timeoutRef.current);
        }

        timeoutRef.current = setTimeout(async () => {
          isPendingRef.current = true;
          try {
            const result = await asyncFn(...args);
            resolve(result);
          } catch (error) {
            reject(error);
          } finally {
            isPendingRef.current = false;
          }
        }, delay);
      });
    },
    [asyncFn, delay]
  );

  const cancel = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      isPendingRef.current = false;
    }
  }, []);

  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  return { execute, cancel, isPending: () => isPendingRef.current };
}

/**
 * Custom hook for virtual scrolling
 */
export function useVirtualScroll(options) {
  const {
    items = [],
    itemHeight = 50,
    containerHeight = 400,
    overscan = 3
  } = options;

  const [scrollTop, setScrollTop] = useRef(0);

  const visibleRange = useMemo(() => {
    const start = Math.max(0, Math.floor(scrollTop.current / itemHeight) - overscan);
    const end = Math.min(
      items.length,
      Math.ceil((scrollTop.current + containerHeight) / itemHeight) + overscan
    );
    return { start, end };
  }, [items.length, itemHeight, containerHeight, overscan, scrollTop.current]);

  const visibleItems = useMemo(() => {
    return items.slice(visibleRange.start, visibleRange.end).map((item, index) => ({
      item,
      index: visibleRange.start + index
    }));
  }, [items, visibleRange]);

  const totalHeight = useMemo(() => items.length * itemHeight, [items.length, itemHeight]);

  const offsetY = useMemo(() => visibleRange.start * itemHeight, [visibleRange.start, itemHeight]);

  const handleScroll = useCallback((e) => {
    setScrollTop.current = e.target.scrollTop;
  }, []);

  return {
    visibleItems,
    totalHeight,
    offsetY,
    handleScroll,
    scrollInfo: {
      start: visibleRange.start,
      end: visibleRange.end,
      total: items.length
    }
  };
}

/**
 * Custom hook for lazy loading components
 */
export function useLazyLoad(threshold = 0.1) {
  const elementRef = useRef(null);
  const [isVisible, setIsVisible] = useRef(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setIsVisible.current = true;
            observer.disconnect();
          }
        });
      },
      { threshold }
    );

    if (elementRef.current) {
      observer.observe(elementRef.current);
    }

    return () => {
      if (elementRef.current) {
        observer.unobserve(elementRef.current);
      }
    };
  }, [threshold]);

  return [elementRef, () => isVisible.current];
}

/**
 * Custom hook for cached async data
 */
export function useCachedAsync(asyncFn, key, ttl = 60000) {
  const [data, setData] = useRef(null);
  const [loading, setLoading] = useRef(false);
  const [error, setError] = useRef(null);
  const cacheRef = useRef(new Map());

  const fetchData = useCallback(async () => {
    // Check cache
    const cached = cacheRef.current.get(key);
    if (cached && Date.now() - cached.timestamp < ttl) {
      setData.current = cached.data;
      return cached.data;
    }

    setLoading.current = true;
    setError.current = null;

    try {
      const result = await asyncFn();
      const cachedData = {
        data: result,
        timestamp: Date.now()
      };
      cacheRef.current.set(key, cachedData);
      setData.current = result;
      return result;
    } catch (err) {
      setError.current = err;
      throw err;
    } finally {
      setLoading.current = false;
    }
  }, [asyncFn, key, ttl]);

  const invalidate = useCallback(() => {
    cacheRef.current.delete(key);
  }, [key]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return {
    data: () => data.current,
    loading: () => loading.current,
    error: () => error.current,
    refetch: fetchData,
    invalidate
  };
}

/**
 * Batch state updates to reduce re-renders
 */
export function useBatchState(initialState) {
  const stateRef = useRef(initialState);
  const listenersRef = useRef(new Set());
  const batchRef = useRef([]);
  const timeoutRef = useRef(null);

  const setState = useCallback((updates) => {
    batchRef.current.push(updates);

    if (!timeoutRef.current) {
      timeoutRef.current = setTimeout(() => {
        const finalUpdates = batchRef.current.reduce(
          (acc, update) => ({ ...acc, ...update }),
          stateRef.current
        );

        stateRef.current = finalUpdates;
        batchRef.current = [];
        timeoutRef.current = null;

        listenersRef.current.forEach((listener) => {
          listener(finalUpdates);
        });
      }, 0);
    }
  }, []);

  const subscribe = useCallback((listener) => {
    listenersRef.current.add(listener);
    return () => {
      listenersRef.current.delete(listener);
    };
  }, []);

  const getState = useCallback(() => stateRef.current, []);

  return { getState, setState, subscribe };
}

/**
 * Memoized list component for large datasets
 */
export function VirtualizedList({ items, renderItem, itemHeight = 50, containerHeight = 400 }) {
  const containerRef = useRef(null);
  const [scrollTop, setScrollTop] = useRef(0);

  const { visibleItems, totalHeight, offsetY, handleScroll } = useVirtualScroll({
    items,
    itemHeight,
    containerHeight,
    overscan: 3
  });

  return (
    <div
      ref={containerRef}
      onScroll={handleScroll}
      style={{
        height: containerHeight,
        overflow: 'auto',
        position: 'relative'
      }}
    >
      <div style={{ height: totalHeight, position: 'relative' }}>
        <div style={{ transform: `translateY(${offsetY}px)` }}>
          {visibleItems.map(({ item, index }) => (
            <div key={index} style={{ height: itemHeight }}>
              {renderItem(item, index)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

/**
 * Optimized image component with lazy loading and caching
 */
export const OptimizedImage = memo(function OptimizedImage({
  src,
  alt,
  placeholder = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="1" height="1"%3E%3C/svg%3E',
  className,
  ...props
}) {
  const [imageSrc, setImageSrc] = useRef(placeholder);
  const [imageRef, isVisible] = useLazyLoad(0.1);

  useEffect(() => {
    if (isVisible && src) {
      const img = new Image();
      img.src = src;
      img.onload = () => {
        setImageSrc.current = src;
      };
    }
  }, [isVisible, src]);

  return (
    <img
      ref={imageRef}
      src={imageSrc.current}
      alt={alt}
      className={className}
      {...props}
    />
  );
});

/**
 * Performance monitor for development
 */
export function usePerformanceMonitor(componentName) {
  useEffect(() => {
    if (process.env.NODE_ENV === 'development') {
      const startTime = performance.now();

      return () => {
        const endTime = performance.now();
        console.log(
          `[Performance] ${componentName} rendered in ${(endTime - startTime).toFixed(2)}ms`
        );
      };
    }
  }, [componentName]);
}

/**
 * Export all utilities
 */
export default {
  memoize,
  withOptimization,
  useDebouncedAsync,
  useVirtualScroll,
  useLazyLoad,
  useCachedAsync,
  useBatchState,
  VirtualizedList,
  OptimizedImage,
  usePerformanceMonitor
};
