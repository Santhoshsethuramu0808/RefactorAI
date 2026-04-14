# App Icons & Splash Screens

This directory should contain the app icons for the PWA.

## Required Icon Sizes

| Size | Usage |
|------|-------|
| 72x72 | Android (mdpi) |
| 96x96 | Android (xhdpi) |
| 128x128 | Android (xxhdpi) |
| 144x144 | Android (xxxhdpi) |
| 152x152 | iPad |
| 192x192 | Android (xxxhdpi), PWA |
| 384x384 | PWA (splash) |
| 512x512 | PWA (splash), App Store |

## Generation Instructions

### Option 1: Online Tool
Visit https://realfavicongenerator.net/ or https://www.pwabuilder.com/imageGenerator

Upload a 512x512 PNG of your logo and download the generated icons.

### Option 2: Using ImageMagick
```bash
# Install ImageMagick
# macOS: brew install imagemagick
# Ubuntu: sudo apt-get install imagemagick
# Windows: Download from https://imagemagick.org/

# Generate all sizes from a single source icon
magick convert icon-512x512.png -resize 72x72 icon-72x72.png
magick convert icon-512x512.png -resize 96x96 icon-96x96.png
magick convert icon-512x512.png -resize 128x128 icon-128x128.png
magick convert icon-512x512.png -resize 144x144 icon-144x144.png
magick convert icon-512x512.png -resize 152x152 icon-152x152.png
magick convert icon-512x512.png -resize 192x192 icon-192x192.png
magick convert icon-512x512.png -resize 384x384 icon-384x384.png
```

### Option 3: Using Node.js Script
Run `node scripts/generate-icons.js` with a source icon.

## Icon Design Guidelines

- **Format**: PNG with transparency
- **Source Size**: 512x512 pixels or larger
- **Safe Zone**: Keep logo within 80% of the canvas (padding for rounded corners)
- **Colors**: Use solid colors, avoid gradients (they don't render well on all platforms)
- **Background**: Include a background color or use transparent (will use theme_color)
- **Contrast**: Ensure good contrast between icon and background

## Current Status

The manifest.json references these icons but they need to be created.

Place the generated icons in this directory:
- `icon-72x72.png`
- `icon-96x96.png`
- `icon-128x128.png`
- `icon-144x144.png`
- `icon-152x152.png`
- `icon-192x192.png`
- `icon-384x384.png`
- `icon-512x512.png`
