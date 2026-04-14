/**
 * Service Worker for ReFactorAI - Phase 10
 * Enables offline functionality, caching, and background sync
 */

const CACHE_VERSION = 'v1.0.0';
const CACHE_NAME = `refactorai-${CACHE_VERSION}`;

// ============================================
// Cache Configuration
// ============================================

const CACHE_CONFIG = {
  // Static assets to cache on install
  staticAssets: [
    '/',
    '/index.html',
    '/offline.html',
    '/manifest.json',
    '/icons/icon-192x192.png',
    '/icons/icon-512x512.png'
  ],

  // API routes to cache with network-first strategy
  apiRoutes: [
    '/api/auth/me',
    '/api/subscription/current',
    '/api/projects',
    '/api/reviews/submissions'
  ],

  // Dynamic cache settings
  dynamicCache: {
    maxAge: 5 * 60 * 1000, // 5 minutes
    maxEntries: 50
  },

  // API cache settings
  apiCache: {
    maxAge: 2 * 60 * 1000, // 2 minutes
    maxEntries: 20
  }
};

// ============================================
// Cache Strategies
// ============================================

const CacheStrategies = {
  /**
   * Cache First: Try cache first, fallback to network
   * Best for: Static assets, images, fonts
   */
  cacheFirst: async (request, cacheName = CACHE_NAME) => {
    const cache = await caches.open(cacheName);
    const cached = await cache.match(request);

    if (cached) {
      // Update cache in background
      fetch(request).then(response => {
        if (response.ok) {
          cache.put(request, response.clone());
        }
      });
      return cached;
    }

    const response = await fetch(request);
    if (response.ok) {
      cache.put(request, response.clone());
    }
    return response;
  },

  /**
   * Network First: Try network first, fallback to cache
   * Best for: API requests, frequently updated content
   */
  networkFirst: async (request, cacheName = CACHE_NAME) => {
    const cache = await caches.open(cacheName);

    try {
      const response = await fetch(request);
      if (response.ok) {
        cache.put(request, response.clone());
      }
      return response;
    } catch (error) {
      const cached = await cache.match(request);
      if (cached) {
        return cached;
      }
      throw error;
    }
  },

  /**
   * Stale While Revalidate: Serve from cache, update in background
   * Best for: User profiles, settings
   */
  staleWhileRevalidate: async (request, cacheName = CACHE_NAME) => {
    const cache = await caches.open(cacheName);
    const cached = await cache.match(request);

    // Fetch in background
    const fetchPromise = fetch(request).then(response => {
      if (response.ok) {
        cache.put(request, response.clone());
      }
      return response;
    });

    // Return cached version immediately if available
    if (cached) {
      return cached;
    }

    return fetchPromise;
  },

  /**
   * Network Only: Never cache, always fetch from network
   * Best for: Auth requests, mutations, real-time data
   */
  networkOnly: async (request) => {
    return fetch(request);
  },

  /**
   * Cache Only: Never fetch, always serve from cache
   * Best for: Offline-only assets
   */
  cacheOnly: async (request, cacheName = CACHE_NAME) => {
    const cache = await caches.open(cacheName);
    const cached = await cache.match(request);
    if (!cached) {
      throw new Error('No cached response available');
    }
    return cached;
  }
};

// ============================================
// Service Worker Event Handlers
// ============================================

/**
 * Install event - Cache static assets
 */
self.addEventListener('install', (event) => {
  console.log('[SW] Installing service worker...');

  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      console.log('[SW] Caching static assets...');
      return cache.addAll(CACHE_CONFIG.staticAssets);
    }).then(() => {
      // Force activation
      return self.skipWaiting();
    }).catch((error) => {
      console.error('[SW] Install failed:', error);
    })
  );
});

/**
 * Activate event - Clean up old caches
 */
self.addEventListener('activate', (event) => {
  console.log('[SW] Activating service worker...');

  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((cacheName) => {
          // Delete old caches
          if (cacheName !== CACHE_NAME && cacheName.startsWith('refactorai-')) {
            console.log('[SW] Deleting old cache:', cacheName);
            return caches.delete(cacheName);
          }
        })
      );
    }).then(() => {
      // Take control of all pages immediately
      return self.clients.claim();
    })
  );
});

/**
 * Fetch event - Handle all network requests
 */
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);

  // Skip non-GET requests
  if (request.method !== 'GET') {
    return;
  }

  // Skip chrome extensions and other protocols
  if (!url.protocol.startsWith('http')) {
    return;
  }

  // Determine cache strategy based on URL
  let strategy;

  // API routes
  if (url.pathname.startsWith('/api/')) {
    // Auth requests - network only
    if (url.pathname.startsWith('/api/auth/') &&
        !url.pathname.includes('/me') &&
        !url.pathname.includes('/profile')) {
      strategy = 'networkOnly';
    }
    // Safe GET API requests - network first with cache fallback
    else if (CACHE_CONFIG.apiRoutes.some(route => url.pathname.startsWith(route))) {
      strategy = 'networkFirst';
    }
    // Other API requests - network only
    else {
      strategy = 'networkOnly';
    }
  }
  // Static assets (images, fonts, etc.)
  else if (url.pathname.match(/\.(jpg|jpeg|png|gif|svg|webp|ico|woff|woff2|ttf|eot)$/)) {
    strategy = 'cacheFirst';
  }
  // Static assets from CDN
  else if (url.hostname.includes('cdn') || url.hostname.includes('cloudflare')) {
    strategy = 'cacheFirst';
  }
  // HTML pages - network first, offline fallback
  else if (url.pathname.endsWith('.html') || url.pathname === '/') {
    strategy = 'networkFirst';
  }
  // JS/CSS files - cache first
  else if (url.pathname.match(/\.(js|css)$/)) {
    strategy = 'cacheFirst';
  }
  // Default - network first
  else {
    strategy = 'networkFirst';
  }

  // Apply strategy
  event.respondWith(
    CacheStrategies[strategy](request).catch((error) => {
      console.error('[SW] Request failed:', error);

      // Return offline page for HTML requests
      if (request.headers.get('accept')?.includes('text/html')) {
        return caches.match('/offline.html');
      }

      throw error;
    })
  );
});

// ============================================
// Background Sync
// ============================================

self.addEventListener('sync', (event) => {
  console.log('[SW] Background sync:', event.tag);

  if (event.tag === 'sync-queue') {
    event.waitUntil(syncOfflineQueue());
  }
});

/**
 * Sync offline queue - Retry failed requests
 */
async function syncOfflineQueue() {
  try {
    const queue = await getOfflineQueue();
    const { requests } = queue;

    for (const item of requests) {
      try {
        const response = await fetch(item.url, {
          method: item.method,
          headers: item.headers,
          body: item.body
        });

        if (response.ok) {
          // Remove from queue on success
          await removeFromQueue(item.id);
          console.log('[SW] Synced request:', item.id);
        }
      } catch (error) {
        console.error('[SW] Sync failed for:', item.id, error);
      }
    }
  } catch (error) {
    console.error('[SW] Background sync failed:', error);
  }
}

// ============================================
// Push Notifications
// ============================================

self.addEventListener('push', (event) => {
  if (!event.data) {
    return;
  }

  const data = event.data.json();
  const options = {
    body: data.body || 'New notification from ReFactorAI',
    icon: '/icons/icon-192x192.png',
    badge: '/icons/icon-96x96.png',
    vibrate: [200, 100, 200],
    data: {
      url: data.url || '/'
    },
    actions: [
      {
        action: 'view',
        title: 'View'
      },
      {
        action: 'close',
        title: 'Close'
      }
    ]
  };

  event.waitUntil(
    self.registration.showNotification(data.title || 'ReFactorAI', options)
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();

  if (event.action === 'view') {
    event.waitUntil(
      self.clients.openWindow(event.notification.data.url)
    );
  }
});

// ============================================
// Message Handling
// ============================================

self.addEventListener('message', (event) => {
  const { type, payload } = event.data;

  switch (type) {
    case 'SKIP_WAITING':
      self.skipWaiting();
      break;

    case 'CLEAR_CACHE':
      clearCache();
      break;

    case 'GET_VERSION':
      event.ports[0].postMessage({ version: CACHE_VERSION });
      break;

    case 'CACHE_URLS':
      cacheUrls(payload.urls);
      break;

    default:
      console.warn('[SW] Unknown message type:', type);
  }
});

// ============================================
// Helper Functions
// ============================================

/**
 * Get offline queue from IndexedDB
 */
async function getOfflineQueue() {
  // This would integrate with IndexedDB
  // For now, return empty queue
  return { requests: [] };
}

/**
 * Remove item from offline queue
 */
async function removeFromQueue(id) {
  // This would integrate with IndexedDB
  console.log('[SW] Removed from queue:', id);
}

/**
 * Clear all caches
 */
async function clearCache() {
  const cacheNames = await caches.keys();
  await Promise.all(
    cacheNames.map(cacheName => caches.delete(cacheName))
  );
  console.log('[SW] All caches cleared');
}

/**
 * Cache specific URLs
 */
async function cacheUrls(urls) {
  const cache = await caches.open(CACHE_NAME);
  await cache.addAll(urls);
  console.log('[SW] Cached URLs:', urls);
}

// ============================================
// Cache Cleanup on Periodic Interval
// ============================================

setInterval(async () => {
  try {
    const cache = await caches.open(CACHE_NAME);
    const requests = await cache.keys();

    // Remove old entries if limit exceeded
    if (requests.length > CACHE_CONFIG.dynamicCache.maxEntries) {
      const toDelete = requests.slice(CACHE_CONFIG.dynamicCache.maxEntries);
      await Promise.all(toDelete.map(request => cache.delete(request)));
      console.log('[SW] Cleaned up old cache entries');
    }
  } catch (error) {
    console.error('[SW] Cache cleanup failed:', error);
  }
}, 60 * 60 * 1000); // Every hour
