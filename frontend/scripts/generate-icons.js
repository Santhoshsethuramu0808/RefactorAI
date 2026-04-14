#!/usr/bin/env node

/**
 * Icon Generation Script for ReFactorAI PWA
 * Generates app icons in multiple sizes from a source image
 *
 * Requirements:
 * - sharp: npm install sharp
 * - Source icon: public/icons/source.png (min 512x512)
 *
 * Usage: node scripts/generate-icons.js
 */

const fs = require('fs');
const path = require('path');

const SIZES = [72, 96, 128, 144, 152, 192, 384, 512];
const SOURCE_ICON = path.join(__dirname, '../public/icons/source.png');
const OUTPUT_DIR = path.join(__dirname, '../public/icons');

/**
 * Generate icons using sharp
 */
async function generateIcons() {
  try {
    // Try to import sharp
    let sharp;
    try {
      sharp = require('sharp');
    } catch (error) {
      console.error('❌ sharp not installed. Run: npm install sharp');
      process.exit(1);
    }

    // Check if source icon exists
    if (!fs.existsSync(SOURCE_ICON)) {
      console.error(`❌ Source icon not found: ${SOURCE_ICON}`);
      console.error('Please place a 512x512 PNG file at: public/icons/source.png');
      process.exit(1);
    }

    console.log('🎨 Generating app icons...\n');

    // Generate each size
    for (const size of SIZES) {
      const outputFile = path.join(OUTPUT_DIR, `icon-${size}x${size}.png`);

      await sharp(SOURCE_ICON)
        .resize(size, size, {
          fit: 'cover',
          position: 'center'
        })
        .png()
        .toFile(outputFile);

      console.log(`✅ Generated icon-${size}x${size}.png`);
    }

    console.log('\n🎉 All icons generated successfully!');
    console.log(`📁 Output directory: ${OUTPUT_DIR}`);

  } catch (error) {
    console.error('❌ Error generating icons:', error.message);
    process.exit(1);
  }
}

/**
 * Generate favicon.ico (fallback)
 */
async function generateFavicon() {
  try {
    const sharp = require('sharp');

    const faviconPath = path.join(__dirname, '../public/favicon.ico');

    // Generate 16x16 favicon
    await sharp(SOURCE_ICON)
      .resize(16, 16, { fit: 'cover', position: 'center' })
      .toFile(faviconPath.replace('.ico', '-16.png'));

    console.log('✅ Generated favicon-16.png (rename to favicon.ico if needed)');

  } catch (error) {
    console.warn('⚠️  Could not generate favicon:', error.message);
  }
}

/**
 * Generate app splash screens
 */
async function generateSplashScreens() {
  try {
    const sharp = require('sharp');

    const screenshotsDir = path.join(__dirname, '../public/screenshots');

    // Create screenshots directory if it doesn't exist
    if (!fs.existsSync(screenshotsDir)) {
      fs.mkdirSync(screenshotsDir, { recursive: true });
    }

    // Generate wide screenshot (1280x720)
    const widePath = path.join(screenshotsDir, 'dashboard-wide.png');
    await sharp({
      create: {
        width: 1280,
        height: 720,
        channels: 4,
        background: { r: 99, g: 102, b: 241, alpha: 1 } // #6366f1
      }
    })
      .composite([
        {
          input: SOURCE_ICON,
          gravity: 'center'
        }
      ])
      .png()
      .toFile(widePath);

    console.log('✅ Generated screenshot/dashboard-wide.png');

    // Generate narrow screenshot (750x1334)
    const narrowPath = path.join(screenshotsDir, 'dashboard-narrow.png');
    await sharp({
      create: {
        width: 750,
        height: 1334,
        channels: 4,
        background: { r: 99, g: 102, b: 241, alpha: 1 }
      }
    })
      .composite([
        {
          input: SOURCE_ICON,
          gravity: 'center'
        }
      ])
      .png()
      .toFile(narrowPath);

    console.log('✅ Generated screenshot/dashboard-narrow.png');

  } catch (error) {
    console.warn('⚠️  Could not generate splash screens:', error.message);
  }
}

// Main execution
(async () => {
  console.log('═══════════════════════════════════════════════════════');
  console.log('  ReFactorAI - App Icon Generator');
  console.log('═══════════════════════════════════════════════════════\n');

  await generateIcons();
  await generateFavicon();
  await generateSplashScreens();

  console.log('\n✨ Done! Your PWA icons are ready.');
  console.log('\n📝 Next steps:');
  console.log('   1. Test the PWA install prompt');
  console.log('   2. Verify icons appear correctly');
  console.log('   3. Commit the generated files\n');
})();
