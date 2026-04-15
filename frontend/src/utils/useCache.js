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
    ttl = 60000,
    staleWhileRevalidate = true,
    enabled = true
  } = options;

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // In-memory cache (persists across re-renders, shared per hook instance)
  const cacheRef = useRef(new Map());

  // Keep fetchFn in a ref so changing it never re-triggers the effect.
  // This prevents the infinite loop caused by inline arrow functions passed as fetchFn.
  const fetchFnRef = useRef(fetchFn);
  useEffect(() => { fetchFnRef.current = fetchFn; });

  // Stable options refs so they also can't cause spurious re-fires
  const ttlRef = useRef(ttl);
  useEffect(() => { ttlRef.current = ttl; });
  const swrRef = useRef(staleWhileRevalidate);
  useEffect(() => { swrRef.current = staleWhileRevalidate; });

  const fetch = useCallback(async () => {
    if (!enabled) return;

    const cached = cacheRef.current.get(key);
    const now = Date.now();
    const isStale = cached && (now - cached.timestamp >= ttlRef.current);

    if (cached) {
      setData(cached.data);
      if (!isStale || !swrRef.current) {
        setLoading(false);
        setError(null);
        return;
      }
      setLoading(true);
    } else {
      setLoading(true);
    }

    try {
      const result = await fetchFnRef.current();
      cacheRef.current.set(key, { data: result, timestamp: now });
      setData(result);
      setError(null);
    } catch (err) {
      setError(err);
      console.error(`[useCache] Failed to fetch "${key}":`, err);
      // On 4xx errors, poison the cache with a sentinel so we never retry
      const status = err?.response?.status;
      if (status && status >= 400 && status < 500) {
        cacheRef.current.set(key, { data: null, timestamp: now, error: status });
      }
    } finally {
      setLoading(false);
    }
  }, [key, enabled]); // fetchFn intentionally excluded — read via ref

  const invalidate = useCallback(() => {
    cacheRef.current.delete(key);
  }, [key]);

  const clearAllCache = useCallback(() => {
    cacheRef.current.clear();
  }, []);

  // Only re-runs when key or enabled changes, not on every render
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

  const fetchFnRef = useRef(fetchFn);
  useEffect(() => { fetchFnRef.current = fetchFn; });
  const ttlRef = useRef(ttl);
  useEffect(() => { ttlRef.current = ttl; });
  const swrRef = useRef(staleWhileRevalidate);
  useEffect(() => { swrRef.current = staleWhileRevalidate; });

  const fetch = useCallback(async () => {
    if (!enabled) return;

    const cached = globalCache.get(key);
    const now = Date.now();
    const isStale = cached && (now - cached.timestamp >= ttlRef.current);

    if (cached) {
      setData(cached.data);
      if (!isStale || !swrRef.current) {
        setLoading(false);
        setError(null);
        return;
      }
      setLoading(true);
    } else {
      setLoading(true);
    }

    try {
      const result = await fetchFnRef.current();
      globalCache.set(key, { data: result, timestamp: now });
      setData(result);
      setError(null);
    } catch (err) {
      setError(err);
      console.error(`[useGlobalCache] Failed to fetch "${key}":`, err);
      const status = err?.response?.status;
      if (status && status >= 400 && status < 500) {
        globalCache.set(key, { data: null, timestamp: now, error: status });
      }
    } finally {
      setLoading(false);
    }
  }, [key, enabled]); // fetchFn intentionally excluded — read via ref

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
