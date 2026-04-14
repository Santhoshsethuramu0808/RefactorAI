/**
 * CDN Integration Utilities - Phase 10
 * Handles CDN configuration, asset loading, and cache management
 */

// ============================================
// CDN Configuration
// ============================================

const CDN_CONFIG = {
  // Base CDN URL (set via environment variable)
  baseURL: process.env.REACT_APP_CDN_URL || '',
  // Asset paths
  paths: {
    images: '/images',
    icons: '/icons',
    fonts: '/fonts',
    videos: '/videos',
    documents: '/documents',
  },
  // Enable/disable CDN
  enabled: !!process.env.REACT_APP_CDN_URL,
  // Cache TTL (in seconds)
  cacheTTL: process.env.REACT_APP_CDN_CACHE_TTL || 3600,
};

// ============================================
// CDN URL Generator
// ============================================

/**
 * Get CDN URL for an asset
 * @param {string} path - Asset path (e.g., '/images/logo.png')
 * @param {Object} options - Options
 * @returns {string} - Full CDN URL or local path
 */
export function getCDNUrl(path, options = {}) {
  const { version = null, useCache = true } = options;

  // If CDN is not enabled, return local path
  if (!CDN_CONFIG.enabled) {
    return path;
  }

  // Build CDN URL
  let url = CDN_CONFIG.baseURL + path;

  // Add version query parameter for cache busting
  if (version && useCache) {
    url += `?v=${version}`;
  }

  return url;
}

/**
 * Get image URL with CDN
 * @param {string} imagePath - Image path
 * @param {Object} options - Options
 * @returns {string} - CDN URL
 */
export function getImageUrl(imagePath, options = {}) {
  const { width = null, height = null, quality = 80 } = options;

  let url = getCDNUrl(imagePath, options);

  // Add image optimization parameters (for Cloudflare Images, imgix, etc.)
  const params = [];
  if (width) params.push(`w=${width}`);
  if (height) params.push(`h=${height}`);
  if (quality) params.push(`q=${quality}`);

  if (params.length > 0) {
    const separator = url.includes('?') ? '&' : '?';
    url += separator + params.join('&');
  }

  return url;
}

/**
 * Get responsive image URLs for srcset
 * @param {string} imagePath - Image path
 * @param {Array<number>} widths - Widths to generate
 * @returns {string} - srcset string
 */
export function getResponsiveSrcset(imagePath, widths = [320, 640, 960, 1280, 1920]) {
  return widths
    .map((width) => `${getImageUrl(imagePath, { width })} ${width}w`)
    .join(', ');
}

// ============================================
// CDN Cache Management
// ============================================

/**
 * Clear CDN cache for an asset
 * Note: This requires CDN API integration
 * @param {string} path - Asset path to purge
 */
export async function purgeCDNCache(path) {
  try {
    // This would integrate with CDN API (Cloudflare, AWS CloudFront, etc.)
    if (process.env.REACT_APP_CDN_PURGE_API_URL) {
      await fetch(process.env.REACT_APP_CDN_PURGE_API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ files: [path] }),
      });
      console.log(`Purged CDN cache for: ${path}`);
    }
  } catch (error) {
    console.error('Failed to purge CDN cache:', error);
  }
}

/**
 * Batch purge CDN cache
 * @param {string[]} paths - Array of asset paths to purge
 */
export async function batchPurgeCDNCache(paths) {
  try {
    if (process.env.REACT_APP_CDN_PURGE_API_URL) {
      await fetch(process.env.REACT_APP_CDN_PURGE_API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ files: paths }),
      });
      console.log(`Purged CDN cache for ${paths.length} files`);
    }
  } catch (error) {
    console.error('Failed to batch purge CDN cache:', error);
  }
}

// ============================================
// Asset Preloading
// ============================================

/**
 * Preload an asset from CDN
 * @param {string} url - Asset URL
 * @param {string} as - Resource type (e.g., 'image', 'script', 'style')
 */
export function preloadAsset(url, as = 'image') {
  const link = document.createElement('link');
  link.rel = 'preload';
  link.href = url;
  link.as = as;
  document.head.appendChild(link);
}

/**
 * Preload multiple assets
 * @param {Array} assets - Array of { url, as } objects
 */
export function preloadAssets(assets) {
  assets.forEach((asset) => {
    preloadAsset(asset.url, asset.as);
  });
}

/**
 * Preload critical images for the current page
 * @param {string[]} imagePaths - Array of image paths
 */
export function preloadImages(imagePaths) {
  imagePaths.forEach((path) => {
    preloadAsset(getCDNUrl(path), 'image');
  });
}

// ============================================
// Script Loading
// ============================================

/**
 * Load external script from CDN
 * @param {string} src - Script source
 * @param {Object} options - Options
 * @returns {Promise} - Resolves when script loads
 */
export function loadScript(src, options = {}) {
  const { async = true, defer = true, id = null } = options;

  return new Promise((resolve, reject) => {
    // Check if script already exists
    if (id && document.getElementById(id)) {
      resolve();
      return;
    }

    const script = document.createElement('script');
    script.src = getCDNUrl(src, { useCache: false });
    script.async = async;
    script.defer = defer;

    if (id) {
      script.id = id;
    }

    script.onload = () => resolve();
    script.onerror = () => reject(new Error(`Failed to load script: ${src}`));

    document.head.appendChild(script);
  });
}

/**
 * Load Google Fonts from CDN
 * @param {string[]} fontFamilies - Array of font family names
 * @param {Object} options - Options
 */
export function loadGoogleFonts(fontFamilies, options = {}) {
  const { display = 'swap', weights = [400, 500, 600, 700] } = options;

  const familyParams = fontFamilies.map((family) => {
    const weightsStr = weights.join(',');
    return `${family.replace(' ', '+')}:wght@${weightsStr}`;
  });

  const href = `https://fonts.googleapis.com/css2?family=${familyParams.join('&family=')}&display=${display}`;

  const link = document.createElement('link');
  link.rel = 'preload';
  link.as = 'style';
  link.href = href;
  document.head.appendChild(link);

  const styleLink = document.createElement('link');
  styleLink.rel = 'stylesheet';
  styleLink.href = href;
  document.head.appendChild(styleLink);
}

// ============================================
// Service Worker CDN Integration
// ============================================

/**
 * Register service worker with CDN assets
 * Service worker will cache CDN assets for offline access
 */
export function setupServiceWorkerCDN() {
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.ready.then((registration) => {
      // Send CDN configuration to service worker
      registration.active.postMessage({
        type: 'CDN_CONFIG',
        config: CDN_CONFIG,
      });
    });
  }
}

// ============================================
// Asset Versioning
// ============================================

/**
 * Get current asset version
 * Uses build timestamp or git hash
 */
export function getAssetVersion() {
  return process.env.REACT_APP_ASSET_VERSION || Date.now().toString();
}

/**
 * Build asset URL with cache busting
 * @param {string} path - Asset path
 * @returns {string} - URL with version parameter
 */
export function getVersionedAssetUrl(path) {
  return getCDNUrl(path, { version: getAssetVersion() });
}

// ============================================
// Analytics and Monitoring
// ============================================

/**
 * Track CDN asset performance
 * @param {string} assetPath - Asset path
 * @param {number} loadTime - Load time in milliseconds
 */
export function trackAssetPerformance(assetPath, loadTime) {
  if (process.env.NODE_ENV === 'production') {
    // Send to analytics service
    if (window.gtag) {
      window.gtag('event', 'asset_load_time', {
        asset_path: assetPath,
        load_time: loadTime,
      });
    }
  }
}

/**
 * Monitor CDN asset loading errors
 */
export function setupCDNErrorMonitoring() {
  window.addEventListener('error', (event) => {
    if (event.target && (event.target.tagName === 'IMG' || event.target.tagName === 'SCRIPT')) {
      const assetUrl = event.target.src || event.target.href;

      // Check if it's a CDN asset
      if (assetUrl.includes(CDN_CONFIG.baseURL)) {
        console.error('CDN asset failed to load:', assetUrl);

        // Track error
        if (window.Sentry) {
          window.Sentry.captureMessage('CDN asset load failed', {
            level: 'warning',
            extra: { assetUrl },
          });
        }
      }
    }
  }, true);
}

// ============================================
// Export configuration
// ============================================

export { CDN_CONFIG };

/**
 * Initialize CDN integration
 * Call this in app initialization
 */
export function initCDN() {
  if (CDN_CONFIG.enabled) {
    console.log('CDN enabled:', CDN_CONFIG.baseURL);
    setupServiceWorkerCDN();
    setupCDNErrorMonitoring();
  } else {
    console.log('CDN disabled, using local assets');
  }
}
