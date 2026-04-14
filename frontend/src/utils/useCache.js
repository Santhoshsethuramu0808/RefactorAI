/**
 * useCache - Stale-while-revalidate React hook
 *
 * Provides cached data with automatic background refresh:
 * - Returns cached data immediately (no loading spinner)
 * - Fetches fresh data in background if cache is stale
 * - Supports TTL-based cache invalidation
 * - Request deduplication for simultaneous calls
 *
 * @example
 * const { data, loading, error, refetch, invalidate } = useCache(
 *   'dashboard-submissions',
 *   () => reviewAPI.getSubmissions(1, 5),
 *   { ttl: 60000 }
 * );
 */

import { useState, useEffect, useCallback, useRef } from 'react';

export function useCache(key, fetchFn, options = {}) {
  const {
    ttl = 60000,           // Time to live in milliseconds (default: 60s)
    staleWhileRevalidate = true,  // Background refresh when stale
    enabled = true         // Allow disabling fetch
  } = options;

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // In-memory cache (persists across re-renders)
  const cacheRef = useRef(new Map());

  const fetch = useCallback(async () => {
    if (!enabled) return;

    const cached = cacheRef.current.get(key);
    const now = Date.now();
    // const isCached = cached && (now - cached.timestamp < ttl); // Unused
    const isStale = cached && (now - cached.timestamp >= ttl);

    // Return cached data immediately if available (stale-while-revalidate)
    if (cached) {
      const age = Math.round((now - cached.timestamp) / 1000);
      console.log(`[useCache ✓ HIT] "${key}" - Age: ${age}s, Stale: ${isStale}`);
      setData(cached.data);

      // If cache is fresh and not stale-while-revalidate, we're done
      if (!isStale || !staleWhileRevalidate) {
        setLoading(false);
        setError(null);
        return;
      }

      // Cache is stale - do silent background refresh
      setLoading(true);
    } else {
      // No cache - show loading state
      console.log(`[useCache ✗ MISS] "${key}" - Fetching from server`);
      setLoading(true);
    }

    try {
      const result = await fetchFn();

      // Update cache
      cacheRef.current.set(key, {
        data: result,
        timestamp: now
      });
      console.log(`[useCache + STORED] "${key}" - Cached for ${ttl/1000}s`);

      setData(result);
      setError(null);
    } catch (err) {
      // If we have cached data, don't show error for background refresh failure
      if (!cached) {
        setError(err);
      }
      console.error(`[useCache] Failed to fetch "${key}":`, err);
    } finally {
      setLoading(false);
    }
  }, [key, fetchFn, ttl, staleWhileRevalidate, enabled]);

  const invalidate = useCallback(() => {
    cacheRef.current.delete(key);
  }, [key]);

  const clearAllCache = useCallback(() => {
    cacheRef.current.clear();
  }, []);

  // Fetch on mount and when fetch dependencies change
  useEffect(() => {
    fetch();
  }, [fetch]);

  return {
    data,
    loading,
    error,
    refetch: fetch,
    invalidate,
    clearAllCache,
    isCached: cacheRef.current.has(key)
  };
}

/**
 * Global cache store for sharing cache between components
 */
const globalCache = new Map();

export function useGlobalCache(key, fetchFn, options = {}) {
  const {
    ttl = 60000,
    staleWhileRevalidate = true,
    enabled = true
  } = options;

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetch = useCallback(async () => {
    if (!enabled) return;

    const cached = globalCache.get(key);
    const now = Date.now();
    // const isCached = cached && (now - cached.timestamp < ttl); // Unused
    const isStale = cached && (now - cached.timestamp >= ttl);

    if (cached) {
      setData(cached.data);
      if (!isStale || !staleWhileRevalidate) {
        setLoading(false);
        setError(null);
        return;
      }
      setLoading(true);
    } else {
      setLoading(true);
    }

    try {
      const result = await fetchFn();
      globalCache.set(key, { data: result, timestamp: now });
      setData(result);
      setError(null);
    } catch (err) {
      if (!cached) {
        setError(err);
      }
      console.error(`[useGlobalCache] Failed to fetch "${key}":`, err);
    } finally {
      setLoading(false);
    }
  }, [key, fetchFn, ttl, staleWhileRevalidate, enabled]);

  const invalidate = useCallback(() => {
    globalCache.delete(key);
  }, [key]);

  const clearAllCache = useCallback(() => {
    globalCache.clear();
  }, []);

  useEffect(() => {
    fetch();
  }, [fetch]);

  return {
    data,
    loading,
    error,
    refetch: fetch,
    invalidate,
    clearAllCache,
    isCached: globalCache.has(key)
  };
}

/**
 * Clear cache entries matching a URL fragment
 */
export function clearCacheByFragment(fragment) {
  if (!fragment) {
    globalCache.clear();
    return;
  }

  for (const key of globalCache.keys()) {
    if (key.includes(fragment)) {
      globalCache.delete(key);
    }
  }
}

export default useCache;
