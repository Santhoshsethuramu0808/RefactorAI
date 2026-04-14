# PWA Testing Guide

Complete guide for testing ReFactorAI as a Progressive Web App on various platforms.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Desktop Testing (Chrome)](#desktop-testing-chrome)
3. [Android Testing (Chrome)](#android-testing-chrome)
4. [iOS Testing (Safari)](#ios-testing-safari)
5. [Functionality Testing](#functionality-testing)
6. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Files
Ensure all required files are in place:

```
frontend/public/
├── manifest.json
├── sw.js
├── offline.html
├── favicon.svg
└── icons/
    ├── icon-72x72.png
    ├── icon-96x96.png
    ├── icon-128x128.png
    ├── icon-144x144.png
    ├── icon-152x152.png
    ├── icon-192x192.png
    ├── icon-384x384.png
    └── icon-512x512.png
```

### Build the App
```bash
cd frontend
npm run build
```

### Serve the App
For testing, you need to serve the app over HTTPS (or localhost):

```bash
# Option 1: Using Python
python -m http.server 8443 --directory build

# Option 2: Using Node.js serve
npx serve -s build -l 8443

# Option 3: Using Vite dev server (HTTPS)
npm run dev -- --host
```

---

## Desktop Testing (Chrome)

### 1. Install Prompt Test

1. Open Chrome and navigate to `https://localhost:3000` (or your dev URL)
2. Open DevTools (F12)
3. Go to **Application** tab
4. Under **Manifest**, verify:
   - [ ] Name: "ReFactorAI - Code Reviewer"
   - [ ] Short name: "ReFactorAI"
   - [ ] Theme color: #6366f1
   - [ ] Icons are displayed correctly
   - [ ] Shortcuts are listed (New Review, Projects, History)

5. Look for install prompt in address bar (💳 icon or "Install" button)
   - If no prompt appears, click the install icon in the address bar

6. Click "Install"
7. Verify:
   - [ ] App opens in standalone window
   - [ ] Chrome UI (address bar, tabs) is hidden
   - [ ] App icon appears in taskbar/dock
   - [ ] "Open as window" checkbox works

### 2. Service Worker Test

1. Open DevTools → **Application** → **Service Workers**
2. Verify:
   - [ ] Service worker is registered: `sw.js`
   - [ ] Status is "activated"
   - [ ] Service worker source is shown

### 3. Cache Test

1. Open DevTools → **Application** → **Cache Storage**
2. Look for cache named `refactorai-v1.0.0`
3. Verify cached resources:
   - [ ] Static assets (HTML, CSS, JS)
   - [ ] Icons
   - [ ] API responses (after navigation)

4. Go to **Network** tab
5. Reload page
6. Verify some requests show "from ServiceWorker"

### 4. Offline Test

1. Open DevTools → **Network** tab
2. Check "Offline" checkbox
3. Reload page
4. Verify:
   - [ ] Offline page is displayed
   - [ ] App shows "You're Offline" message
   - [ ] Cached content is accessible

5. Uncheck "Offline"
6. Verify:
   - [ ] App automatically redirects to home page
   - [ ] "Back online" message appears

---

## Android Testing (Chrome)

### 1. Install Test

1. Open Chrome on Android device
2. Navigate to your app URL (must be HTTPS or same network)
3. Tap the menu (⋮) → "Add to Home Screen" or "Install App"
4. Verify:
   - [ ] Install prompt appears with app name and icon
   - [ ] "Add" button is available
   - [ ] App is added to home screen

5. Tap the app icon from home screen
6. Verify:
   - [ ] App launches in fullscreen (no browser UI)
   - [ ] Splash screen may appear briefly
   - [ ] App loads correctly

### 2. Standalone Mode Test

1. Open app from home screen
2. Verify:
   - [ ] No address bar visible
   - [ ] No browser navigation buttons
   - [ ] Back button exits app (Android behavior)
   - [ ] App icon in recent apps shows custom icon

### 3. Offline Test (Android)

1. Open app
2. Turn off WiFi and Mobile Data
3. Navigate within app
4. Verify:
   - [ ] Previously visited pages load from cache
   - [ ] Offline indicator appears
   - [ ] "You're Offline" page shows on uncached pages

5. Turn WiFi back on
6. Verify:
   - [ ] App detects connection
   - [ ] Queued requests sync (if applicable)

### 4. Push Notifications Test

1. Log in to the app
2. Grant notification permissions
3. Trigger a notification from backend
4. Verify:
   - [ ] Notification appears in system tray
   - [ ] Tapping opens app to correct screen
   - [ ] Notification has app icon

---

## iOS Testing (Safari)

### 1. Add to Home Screen Test

1. Open Safari on iOS device
2. Navigate to your app URL (must be HTTPS)
3. Tap Share button (□ with ↑)
4. Scroll down and tap "Add to Home Screen"
5. Verify:
   - [ ] App name is "ReFactorAI"
   - [ ] App icon is displayed (512x512)
   - [ ] "Add" button is available

6. Tap "Add"
7. Locate app icon on home screen
8. Tap to open
9. Verify:
   - [ ] App launches in fullscreen
   - [ ] Safari UI is hidden
   - [ ] Status bar matches theme color (#6366f1)

### 2. Standalone Mode Test

1. Open app from home screen
2. Verify:
   - [ ] No Safari UI (address bar, tabs)
   - [ ] Swipe down gesture shows Safari UI briefly
   - [ ] Links open within app (not in Safari)
   - [ ] Back swipe gesture works

### 3. Offline Test (iOS)

1. Open app
2. Enable Airplane Mode
3. Navigate within app
4. Verify:
   - [ ] Cached pages load
   - [ ] Offline page shows for uncached content
   - [ ] App remains functional with cached data

### 4. Limitations to Note

iOS has some PWA limitations:
- Service worker install prompt NOT shown automatically
- Push notifications NOT supported (use web push alternatives)
- Background sync NOT supported
- Badges NOT supported

---

## Functionality Testing

### 1. App Shortcuts

1. Long-press app icon (Android) or use 3D touch (iOS)
2. Verify shortcuts appear:
   - [ ] "New Review"
   - [ ] "My Projects"
   - [ ] "History"

3. Tap a shortcut
4. Verify:
   - [ ] App opens to correct page
   - [ ] Page loads correctly

### 2. Theme Color

1. Verify in various places:
   - [ ] Browser toolbar (when in browser)
   - [ ] Splash screen background
   - [ ] Taskbar/dock icon highlight color

### 3. Display Mode

1. Check app behavior:
   - [ ] `display: standalone` - No browser UI
   - [ ] Fullscreen on supported devices
   - [ ] Proper viewport scaling

### 4. Screen Orientation

1. Rotate device
2. Verify:
   - [ ] Layout adapts to portrait/landscape
   - [ ] `orientation: portrait-primary` in manifest works

---

## Lighthouse Testing

### Run Lighthouse Audit

1. Open Chrome DevTools
2. Go to **Lighthouse** tab
3. Select:
   - Device: Mobile
   - Categories: Progressive Web App
4. Click "Analyze page load"

### PWA Checklist to Pass

- [ ] **Has a manifest**
- [ ] **Manifest has name**
- [ ] **Manifest has short_name**
- [ ] **Manifest has start_url**
- [ ] **Manifest has icons (at least 192x192)**
- [ ] **Manifest has icons (at least 512x512)**
- [ ] **Manifest has theme_color**
- [ ] **Manifest has background_color**
- [ ] **Service worker registered**
- [ ] **Responds with a 200 when offline**
- [ ] **Has a <meta name="theme-color">**
- [ ] **Has a <meta name="viewport">**
- [ ] **Content is sized correctly for viewport**
- [ **Avoids enormous network payloads**
- [ ] **Uses HTTPS**
- [ ] **Redirects HTTP to HTTPS**
- [ ] **User can be prompted to install**
- [ ] **Is configured for a custom splash screen**

---

## Troubleshooting

### Install Prompt Not Showing

**Problem:** No install prompt appears

**Solutions:**
1. Check DevTools Console for errors
2. Verify manifest.json is accessible
3. Ensure app is served over HTTPS (or localhost)
4. Check manifest has required fields
5. Verify service worker is registered
6. Try in Incognito mode

### Service Worker Not Registering

**Problem:** Service worker shows "red" or error

**Solutions:**
1. Check sw.js path is correct
2. Verify sw.js has no syntax errors
3. Check Content-Type header is `application/javascript`
4. Look for CORS issues

### Icons Not Displaying

**Problem:** Icons appear as default or broken

**Solutions:**
1. Verify icon files exist
2. Check icon paths in manifest.json
3. Ensure icons are PNG or WebP format
4. Verify icon sizes are correct

### Offline Mode Not Working

**Problem:** Pages don't load offline

**Solutions:**
1. Check service worker cache strategy
2. Verify static assets are cached on install
3. Check offline.html is cached
4. Ensure cache first strategy for static assets

### iOS "Add to Home Screen" Missing

**Problem:** No option to add to home screen

**Solutions:**
1. Ensure HTTPS is used
2. Clear Safari cache and reload
3. Check device has enough storage
4. Verify manifest is valid

---

## Automated Testing Commands

### Using Lighthouse CI

```bash
# Install Lighthouse CI
npm install -g @lhci/cli

# Run PWA audit
lhci autorun --collect.url="https://your-app.com"
```

### Using Puppeteer

```javascript
// test-pwa.js
const puppeteer = require('puppeteer');

(async () => {
  const browser = await puppeteer.launch();
  const page = await browser.newPage();

  // Check manifest
  const manifest = await page.evaluate(() => {
    const link = document.querySelector('link[rel="manifest"]');
    return fetch(link.href).then(r => r.json());
  });
  console.log('Manifest:', manifest);

  // Check service worker
  const sw = await page.evaluate(() => {
    return navigator.serviceWorker.getRegistration();
  });
  console.log('Service Worker:', sw);

  await browser.close();
})();
```

---

## Pre-Launch Checklist

### Before Production Launch

- [ ] All icon sizes generated and tested
- [ ] Manifest validates with online tools
- [ ] Lighthouse PWA score: 90+
- [ ] Tested on Chrome Desktop
- [ ] Tested on Android Chrome
- [ ] Tested on iOS Safari
- [ ] Offline functionality works
- [ ] Service worker updates correctly
- [ ] App shortcuts work
- [ ] Theme color is applied everywhere
- [ ] No console errors in production build
- [ ] HTTPS is properly configured
- [ ] Performance is acceptable (L2CP < 2.5s)

### Tools for Validation

- [Manifest Validator](https://manifest-validator.appspot.com/)
- [PWA Builder](https://www.pwabuilder.com/)
- [Lighthouse](chrome://lighthouse/)
- [Service Worker Tester](https://mozilla.github.io/service-worker-simulator/)

---

## Resources

- [PWA Best Practices](https://web.dev/pwa/)
- [MDN Progressive Web Apps](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps)
- [Web.dev Install Criteria](https://web.dev/install-criteria/)
- [PWA Checklist](https://www.pwachecklist.com/)
