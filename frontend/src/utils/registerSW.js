/**
 * Service Worker Registration Utility - Phase 10
 * Handles service worker registration, updates, and communication
 */

const SW_VERSION = '1.0.0';
const SW_FILE = '/sw.js';

// ============================================
// Service Worker Registration
// ============================================

/**
 * Register the service worker
 * @returns {Promise<ServiceWorkerRegistration|null>}
 */
export async function registerServiceWorker() {
  // Check if service workers are supported
  if (!('serviceWorker' in navigator)) {
    console.warn('[SW] Service workers not supported');
    return null;
  }

  try {
    // Register service worker
    const registration = await navigator.serviceWorker.register(SW_FILE, {
      updateViaCache: 'none', // Always fetch latest SW
      scope: '/'
    });

    console.log('[SW] Service worker registered:', SW_FILE);

    // Handle updates
    handleServiceWorkerUpdate(registration);

    // Listen for service worker messages
    setupMessageListener(registration);

    return registration;
  } catch (error) {
    console.error('[SW] Service worker registration failed:', error);
    return null;
  }
}

/**
 * Handle service worker updates
 * @param {ServiceWorkerRegistration} registration
 */
function handleServiceWorkerUpdate(registration) {
  // Listen for updates
  registration.addEventListener('updatefound', () => {
    const newWorker = registration.installing;

    if (newWorker) {
      newWorker.addEventListener('statechange', () => {
        switch (newWorker.state) {
          case 'installed':
            if (navigator.serviceWorker.controller) {
              // New version available
              console.log('[SW] New version available');
              showUpdateNotification();
            } else {
              // First install
              console.log('[SW] Service worker installed');
            }
            break;

          case 'activated':
            console.log('[SW] Service worker activated');
            break;

          case 'redundant':
            console.error('[SW] Service worker became redundant');
            break;
        }
      });
    }
  });
}

/**
 * Show update notification to user
 */
function showUpdateNotification() {
  // Create notification element
  const notification = document.createElement('div');
  notification.id = 'sw-update-notification';
  notification.innerHTML = `
    <div style="
      position: fixed;
      bottom: 20px;
      right: 20px;
      background: white;
      padding: 16px 20px;
      border-radius: 8px;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
      display: flex;
      align-items: center;
      gap: 16px;
      z-index: 10000;
      max-width: 350px;
      animation: slideIn 0.3s ease-out;
    ">
      <div style="flex: 1;">
        <div style="font-weight: 600; color: #1a202c; margin-bottom: 4px;">Update Available</div>
        <div style="font-size: 14px; color: #718096;">A new version is ready to install.</div>
      </div>
      <div style="display: flex; gap: 8px;">
        <button id="sw-update-later" style="
          padding: 8px 16px;
          border: 1px solid #e2e8f0;
          background: white;
          border-radius: 6px;
          cursor: pointer;
          font-size: 14px;
        ">Later</button>
        <button id="sw-update-now" style="
          padding: 8px 16px;
          border: none;
          background: #6366f1;
          color: white;
          border-radius: 6px;
          cursor: pointer;
          font-size: 14px;
        ">Update Now</button>
      </div>
    </div>
    <style>
      @keyframes slideIn {
        from { transform: translateY(100px); opacity: 0; }
        to { transform: translateY(0); opacity: 1; }
      }
    </style>
  `;

  document.body.appendChild(notification);

  // Handle button clicks
  document.getElementById('sw-update-later').addEventListener('click', () => {
    notification.remove();
  });

  document.getElementById('sw-update-now').addEventListener('click', () => {
    // Tell service worker to skip waiting
    navigator.serviceWorker.getRegistration().then(registration => {
      if (registration && registration.waiting) {
        registration.waiting.postMessage({ type: 'SKIP_WAITING' });
      }
    });
  });
}

/**
 * Setup message listener for service worker
 * @param {ServiceWorkerRegistration} registration
 */
function setupMessageListener(registration) {
  navigator.serviceWorker.addEventListener('message', (event) => {
    const { type, data } = event.data;

    switch (type) {
      case 'CACHE_UPDATED':
        console.log('[SW] Cache updated:', data);
        break;

      case 'OFFLINE_QUEUE_SYNCED':
        console.log('[SW] Offline queue synced:', data);
        break;

      default:
        console.log('[SW] Message from service worker:', event.data);
    }
  });
}

// ============================================
// Service Worker Control Functions
// ============================================

/**
 * Get service worker registration
 * @returns {Promise<ServiceWorkerRegistration|null>}
 */
export async function getSWRegistration() {
  if (!('serviceWorker' in navigator)) {
    return null;
  }

  try {
    return await navigator.serviceWorker.getRegistration();
  } catch (error) {
    return null;
  }
}

/**
 * Get service worker version
 * @returns {Promise<string|null>}
 */
export async function getSWVersion() {
  const registration = await getSWRegistration();

  if (!registration || !registration.active) {
    return null;
  }

  return new Promise((resolve) => {
    const messageChannel = new MessageChannel();

    messageChannel.port1.onmessage = (event) => {
      resolve(event.data.version || null);
    };

    // Add timeout
    setTimeout(() => resolve(null), 1000);

    registration.active.postMessage(
      { type: 'GET_VERSION' },
      [messageChannel.port2]
    );
  });
}

/**
 * Skip waiting and activate new service worker
 */
export async function skipWaiting() {
  const registration = await getSWRegistration();

  if (registration && registration.waiting) {
    registration.waiting.postMessage({ type: 'SKIP_WAITING' });
  }
}

/**
 * Clear all caches
 */
export async function clearCaches() {
  const registration = await getSWRegistration();

  if (registration && registration.active) {
    registration.active.postMessage({ type: 'CLEAR_CACHE' });
  }
}

/**
 * Cache specific URLs
 * @param {string[]} urls
 */
export async function cacheUrls(urls) {
  const registration = await getSWRegistration();

  if (registration && registration.active) {
    registration.active.postMessage({ type: 'CACHE_URLS', payload: { urls } });
  }
}

/**
 * Unregister service worker
 */
export async function unregisterServiceWorker() {
  if (!('serviceWorker' in navigator)) {
    return false;
  }

  try {
    const registrations = await navigator.serviceWorker.getRegistrations();

    for (const registration of registrations) {
      await registration.unregister();
    }

    console.log('[SW] Service worker unregistered');
    return true;
  } catch (error) {
    console.error('[SW] Unregister failed:', error);
    return false;
  }
}

// ============================================
// Install Prompt
// ============================================]

let deferredPrompt = null;

/**
 * Setup install prompt listener
 * Call this when user interacts with the app
 */
export function setupInstallPrompt() {
  window.addEventListener('beforeinstallprompt', (e) => {
    // Prevent the mini-infobar from appearing
    e.preventDefault();

    // Save the event for later use
    deferredPrompt = e;

    // Show custom install button
    showInstallButton();
  });

  // Handle app installed
  window.addEventListener('appinstalled', () => {
    console.log('[PWA] App installed');
    deferredPrompt = null;
    hideInstallButton();
  });
}

/**
 * Show install button in UI
 */
function showInstallButton() {
  // Remove existing button if present
  const existingBtn = document.getElementById('pwa-install-btn');
  if (existingBtn) {
    existingBtn.remove();
  }

  // Create install button
  const installBtn = document.createElement('button');
  installBtn.id = 'pwa-install-btn';
  installBtn.innerHTML = `
    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
      <path d="M19 9h-4V3H9v6H5l7 7 7-7zM5 18v2h14v-2H5z"/>
    </svg>
    Install App
  `;
  installBtn.style.cssText = `
    position: fixed;
    bottom: 20px;
    left: 20px;
    background: #6366f1;
    color: white;
    border: none;
    padding: 12px 20px;
    border-radius: 8px;
    cursor: pointer;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
    z-index: 9999;
    transition: all 0.2s;
  `;
  installBtn.onmouseenter = () => {
    installBtn.style.transform = 'translateY(-2px)';
    installBtn.style.boxShadow = '0 6px 16px rgba(99, 102, 241, 0.4)';
  };
  installBtn.onmouseleave = () => {
    installBtn.style.transform = 'translateY(0)';
    installBtn.style.boxShadow = '0 4px 12px rgba(99, 102, 241, 0.3)';
  };

  installBtn.addEventListener('click', promptInstall);

  document.body.appendChild(installBtn);
}

/**
 * Hide install button
 */
function hideInstallButton() {
  const installBtn = document.getElementById('pwa-install-btn');
  if (installBtn) {
    installBtn.remove();
  }
}

/**
 * Prompt user to install app
 */
export async function promptInstall() {
  if (!deferredPrompt) {
    console.log('[PWA] No install prompt available');
    return false;
  }

  try {
    // Show the install prompt
    deferredPrompt.prompt();

    // Wait for user choice
    const { outcome } = await deferredPrompt.userChoice;

    console.log('[PWA] Install prompt outcome:', outcome);

    // Clear the prompt
    deferredPrompt = null;

    // Hide install button regardless of outcome
    hideInstallButton();

    return outcome === 'accepted';
  } catch (error) {
    console.error('[PWA] Install prompt error:', error);
    return false;
  }
}

/**
 * Check if app is installed
 * @returns {boolean}
 */
export function isAppInstalled() {
  return window.matchMedia('(display-mode: standalone)').matches ||
         window.navigator.standalone === true;
}

// ============================================
// Online/Offline Status
// ============================================

/**
 * Setup online/offline listeners
 * @param {Function} onOnline - Callback when online
 * @param {Function} onOffline - Callback when offline
 */
export function setupOnlineStatus(onOnline, onOffline) {
  window.addEventListener('online', () => {
    console.log('[PWA] Back online');
    if (onOnline) onOnline();
  });

  window.addEventListener('offline', () => {
    console.log('[PWA] Gone offline');
    if (onOffline) onOffline();
  });

  // Initial status
  if (!navigator.onLine && onOffline) {
    onOffline();
  }
}

/**
 * Get current online status
 * @returns {boolean}
 */
export function isOnline() {
  return navigator.onLine;
}

// ============================================
// PWA Detection
// ============================================

/**
 * Check if running as PWA
 * @returns {boolean}
 */
export function isPWA() {
  return isAppInstalled();
}

/**
 * Check if service worker is supported
 * @returns {boolean}
 */
export function isServiceWorkerSupported() {
  return 'serviceWorker' in navigator;
}

/**
 * Check if installed app is supported
 * @returns {boolean}
 */
export function isInstallSupported() {
  // Check for beforeinstallprompt support
  return 'BeforeInstallPromptEvent' in window ||
         'onbeforeinstallprompt' in window;
}

// ============================================
// Auto-registration on load
// ============================================

if (typeof window !== 'undefined') {
  // Auto-register service worker when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      registerServiceWorker();
      setupInstallPrompt();
    });
  } else {
    registerServiceWorker();
    setupInstallPrompt();
  }
}
