/**
 * Offline Queue Utility - Phase 10
 * Manages failed requests when offline and syncs when back online
 */

const QUEUE_DB_NAME = 'OfflineQueue';
const QUEUE_DB_VERSION = 1;
const QUEUE_STORE_NAME = 'requests';
const MAX_QUEUE_SIZE = 50;

// ============================================
// IndexedDB Setup
// ============================================

/**
 * Open IndexedDB for offline queue
 * @returns {Promise<IDBDatabase>}
 */
async function openQueueDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(QUEUE_DB_NAME, QUEUE_DB_VERSION);

    request.onerror = () => {
      reject(new Error('Failed to open offline queue database'));
    };

    request.onsuccess = () => {
      resolve(request.result);
    };

    request.onupgradeneeded = (event) => {
      const db = event.target.result;

      // Create object store for requests
      if (!db.objectStoreNames.contains(QUEUE_STORE_NAME)) {
        const store = db.createObjectStore(QUEUE_STORE_NAME, {
          keyPath: 'id',
          autoIncrement: true
        });

        // Create indexes
        store.createIndex('url', 'url', { unique: false });
        store.createIndex('timestamp', 'timestamp', { unique: false });
        store.createIndex('synced', 'synced', { unique: false });
      }
    };
  });
}

// ============================================
// Queue Management
// ============================================

/**
 * Add request to offline queue
 * @param {Object} options - Request options
 * @returns {Promise<number>} - Queue item ID
 */
export async function addToQueue(options) {
  const {
    url,
    method = 'POST',
    headers = {},
    body = null,
    metadata = {}
  } = options;

  const db = await openQueueDB();

  return new Promise((resolve, reject) => {
    const transaction = db.transaction([QUEUE_STORE_NAME], 'readwrite');
    const store = transaction.objectStore(QUEUE_STORE_NAME);

    const item = {
      url,
      method,
      headers,
      body,
      metadata,
      timestamp: Date.now(),
      synced: false,
      retries: 0
    };

    const request = store.add(item);

    request.onsuccess = () => {
      const id = request.result;
      console.log('[OfflineQueue] Added to queue:', id);

      // Update badge
      updateQueueBadge();

      resolve(id);
    };

    request.onerror = () => {
      reject(new Error('Failed to add to offline queue'));
    };
  });
}

/**
 * Get all items from queue
 * @returns {Promise<Array>}
 */
export async function getQueueItems() {
  const db = await openQueueDB();

  return new Promise((resolve, reject) => {
    const transaction = db.transaction([QUEUE_STORE_NAME], 'readonly');
    const store = transaction.objectStore(QUEUE_STORE_NAME);
    const request = store.getAll();

    request.onsuccess = () => {
      const items = request.result || [];
      // Sort by timestamp (oldest first)
      items.sort((a, b) => a.timestamp - b.timestamp);
      resolve(items);
    };

    request.onerror = () => {
      reject(new Error('Failed to get queue items'));
    };
  });
}

/**
 * Get unsynced items from queue
 * @returns {Promise<Array>}
 */
export async function getUnsyncedItems() {
  const db = await openQueueDB();

  return new Promise((resolve, reject) => {
    const transaction = db.transaction([QUEUE_STORE_NAME], 'readonly');
    const store = transaction.objectStore(QUEUE_STORE_NAME);
    const index = store.index('synced');
    const request = index.getAll(false);

    request.onsuccess = () => {
      const items = request.result || [];
      // Sort by timestamp (oldest first)
      items.sort((a, b) => a.timestamp - b.timestamp);
      resolve(items);
    };

    request.onerror = () => {
      reject(new Error('Failed to get unsynced items'));
    };
  });
}

/**
 * Remove item from queue
 * @param {number} id
 */
export async function removeFromQueue(id) {
  const db = await openQueueDB();

  return new Promise((resolve, reject) => {
    const transaction = db.transaction([QUEUE_STORE_NAME], 'readwrite');
    const store = transaction.objectStore(QUEUE_STORE_NAME);
    const request = store.delete(id);

    request.onsuccess = () => {
      console.log('[OfflineQueue] Removed from queue:', id);
      updateQueueBadge();
      resolve();
    };

    request.onerror = () => {
      reject(new Error('Failed to remove from queue'));
    };
  });
}

/**
 * Clear all items from queue
 */
export async function clearQueue() {
  const db = await openQueueDB();

  return new Promise((resolve, reject) => {
    const transaction = db.transaction([QUEUE_STORE_NAME], 'readwrite');
    const store = transaction.objectStore(QUEUE_STORE_NAME);
    const request = store.clear();

    request.onsuccess = () => {
      console.log('[OfflineQueue] Queue cleared');
      updateQueueBadge();
      resolve();
    };

    request.onerror = () => {
      reject(new Error('Failed to clear queue'));
    };
  });
}

/**
 * Get queue size
 * @returns {Promise<number>}
 */
export async function getQueueSize() {
  const db = await openQueueDB();

  return new Promise((resolve, reject) => {
    const transaction = db.transaction([QUEUE_STORE_NAME], 'readonly');
    const store = transaction.objectStore(QUEUE_STORE_NAME);
    const request = store.count();

    request.onsuccess = () => {
      resolve(request.result);
    };

    request.onerror = () => {
      reject(new Error('Failed to get queue size'));
    };
  });
}

// ============================================
// Sync Functionality
// ============================================

/**
 * Sync all queued requests
 * @param {Function} onProgress - Progress callback (synced, total, errors)
 * @returns {Promise<Object>}
 */
export async function syncQueue(onProgress) {
  const items = await getUnsyncedItems();

  if (items.length === 0) {
    return { synced: 0, total: 0, errors: [] };
  }

  let synced = 0;
  const errors = [];

  for (const item of items) {
    try {
      await syncItem(item);
      synced++;

      if (onProgress) {
        onProgress(synced, items.length, errors);
      }
    } catch (error) {
      errors.push({ item, error: error.message });

      // Increment retry count
      await incrementRetries(item.id);

      // Remove if too many retries
      if (item.retries >= 3) {
        await removeFromQueue(item.id);
        console.warn('[OfflineQueue] Removed after max retries:', item.id);
      }
    }
  }

  if (onProgress) {
    onProgress(synced, items.length, errors);
  }

  return { synced, total: items.length, errors };
}

/**
 * Sync a single queue item
 * @param {Object} item - Queue item
 */
async function syncItem(item) {
  const { url, method, headers, body } = item;

  const response = await fetch(url, {
    method,
    headers,
    body
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }

  // Remove from queue on success
  await removeFromQueue(item.id);
}

/**
 * Increment retry count for item
 * @param {number} id
 */
async function incrementRetries(id) {
  const db = await openQueueDB();

  return new Promise((resolve, reject) => {
    const transaction = db.transaction([QUEUE_STORE_NAME], 'readwrite');
    const store = transaction.objectStore(QUEUE_STORE_NAME);

    store.get(id).onsuccess = (event) => {
      const item = event.target.result;
      item.retries = (item.retries || 0) + 1;

      const updateRequest = store.put(item);

      updateRequest.onsuccess = () => resolve();
      updateRequest.onerror = () => reject(new Error('Failed to update retry count'));
    };
  });
}

// ============================================
// Auto-sync on Online
// ============================================

let autoSyncEnabled = true;
let syncInProgress = false;

/**
 * Enable auto-sync when coming online
 */
export function enableAutoSync() {
  autoSyncEnabled = true;
}

/**
 * Disable auto-sync
 */
export function disableAutoSync() {
  autoSyncEnabled = false;
}

/**
 * Setup auto-sync on online event
 */
export function setupAutoSync(onProgress) {
  window.addEventListener('online', async () => {
    if (!autoSyncEnabled || syncInProgress) {
      return;
    }

    syncInProgress = true;

    try {
      console.log('[OfflineQueue] Auto-syncing...');
      const result = await syncQueue(onProgress);
      console.log('[OfflineQueue] Sync complete:', result);

      // Show notification if there were errors
      if (result.errors.length > 0) {
        showSyncErrorNotification(result.errors);
      }
    } catch (error) {
      console.error('[OfflineQueue] Auto-sync failed:', error);
    } finally {
      syncInProgress = false;
    }
  });
}

/**
 * Show sync error notification
 * @param {Array} errors
 */
function showSyncErrorNotification(errors) {
  const outer = document.createElement('div');
  Object.assign(outer.style, {
    position: 'fixed', top: '20px', right: '20px',
    background: '#fef2f2', border: '1px solid #fecaca',
    padding: '16px', borderRadius: '8px', maxWidth: '350px',
    zIndex: '10000'
  });

  const title = document.createElement('div');
  Object.assign(title.style, { fontWeight: '600', color: '#991b1b', marginBottom: '8px' });
  title.textContent = 'Sync Issues';

  const body = document.createElement('div');
  Object.assign(body.style, { fontSize: '14px', color: '#7f1d1d' });
  body.textContent = `${errors.length} item(s) failed to sync. Please try again later.`;

  const btn = document.createElement('button');
  Object.assign(btn.style, {
    marginTop: '12px', padding: '6px 12px', background: '#dc2626',
    color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer'
  });
  btn.textContent = 'Close';
  btn.addEventListener('click', () => outer.remove());

  outer.appendChild(title);
  outer.appendChild(body);
  outer.appendChild(btn);
  document.body.appendChild(outer);

  setTimeout(() => outer.remove(), 5000);
}

// ============================================
// UI Helpers
// ============================================

/**
 * Update queue badge count
 */
async function updateQueueBadge() {
  const size = await getQueueSize();

  // Dispatch custom event
  window.dispatchEvent(new CustomEvent('offlinequeue-update', {
    detail: { size }
  }));

  // Update favicon badge if supported
  if (size > 0) {
    document.title = `(${size}) ReFactorAI`;
  } else {
    document.title = 'ReFactorAI';
  }
}

/**
 * Show queue status indicator
 * @returns {HTMLElement}
 */
export function createQueueStatusIndicator() {
  const container = document.createElement('div');
  container.id = 'offline-queue-status';

  const inner = document.createElement('div');
  Object.assign(inner.style, {
    position: 'fixed', bottom: '20px', right: '20px', background: 'white',
    padding: '12px 16px', borderRadius: '8px',
    boxShadow: '0 4px 12px rgba(0,0,0,0.15)', display: 'flex',
    alignItems: 'center', gap: '12px', zIndex: '9999', transition: 'all 0.3s'
  });

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('width', '20'); svg.setAttribute('height', '20');
  svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('fill', '#f59e0b');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', 'M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z');
  svg.appendChild(path);

  const info = document.createElement('div');

  const label = document.createElement('div');
  Object.assign(label.style, { fontWeight: '600', color: '#1a202c', fontSize: '14px' });
  label.textContent = 'Offline Queue';

  const countWrap = document.createElement('div');
  Object.assign(countWrap.style, { fontSize: '12px', color: '#718096' });
  const countSpan = document.createElement('span');
  countSpan.id = 'queue-count';
  countSpan.textContent = '0';
  countWrap.appendChild(countSpan);
  countWrap.appendChild(document.createTextNode(' items pending'));

  info.appendChild(label);
  info.appendChild(countWrap);

  const syncBtn = document.createElement('button');
  syncBtn.id = 'sync-now-btn';
  Object.assign(syncBtn.style, {
    padding: '6px 12px', background: '#6366f1', color: 'white',
    border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '12px'
  });
  syncBtn.textContent = 'Sync Now';

  inner.appendChild(svg);
  inner.appendChild(info);
  inner.appendChild(syncBtn);
  container.appendChild(inner);

  // Update count
  getQueueSize().then(size => {
    countSpan.textContent = size;
  });

  // Hide if queue is empty
  getQueueSize().then(size => {
    if (size === 0) container.style.display = 'none';
  });

  // Sync button handler
  syncBtn.addEventListener('click', async () => {
    syncBtn.disabled = true;
    syncBtn.textContent = 'Syncing...';

    await syncQueue((synced, total) => {
      countSpan.textContent = total - synced;
    });

    const finalSize = await getQueueSize();
    if (finalSize === 0) container.style.display = 'none';

    syncBtn.disabled = false;
    syncBtn.textContent = 'Sync Now';
  });

  // Listen for queue updates
  window.addEventListener('offlinequeue-update', (event) => {
    countSpan.textContent = event.detail.size;
    container.style.display = event.detail.size > 0 ? 'flex' : 'none';
  });

  return container;
}

// ============================================
// Interceptor Setup
// ============================================

/**
 * Queue a request explicitly when offline.
 * Prefer calling this directly over monkey-patching window.fetch.
 * @param {string} url
 * @param {object} options - fetch options (method, headers, body, metadata)
 * @returns {Promise<Response>} - mock 202 response indicating the request was queued
 */
export async function queueOfflineRequest(url, options = {}) {
  await addToQueue({
    url: url.toString(),
    method: options.method || 'GET',
    headers: options.headers || {},
    body: options.body || null,
    metadata: options.metadata || {}
  });
  return new Response(JSON.stringify({ queued: true, message: 'Request queued for later sync' }), {
    status: 202,
    headers: { 'Content-Type': 'application/json' }
  });
}

// ============================================
// Initialize
// ============================================

// Setup auto-sync on load
if (typeof window !== 'undefined') {
  setupAutoSync();
}
