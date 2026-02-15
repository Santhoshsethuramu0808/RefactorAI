/**
 * Design System - Typography
 * Consistent typography scale and font families
 */

export const fonts = {
  // Font families
  sans: '-apple-system, BlinkMacSystemFont, "Segoe UI", "Roboto", "Helvetica Neue", Arial, sans-serif',
  mono: '"Fira Code", "JetBrains Mono", "Monaco", "Consolas", "Liberation Mono", "Courier New", monospace',
  display: '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", "Roboto", sans-serif',

  // Font sizes (using major scale 1.250)
  sizes: {
    xs: '0.75rem',    // 12px
    sm: '0.875rem',   // 14px
    base: '1rem',     // 16px
    lg: '1.125rem',   // 18px
    xl: '1.25rem',    // 20px
    2xl: '1.5rem',    // 24px
    3xl: '1.875rem',  // 30px
    4xl: '2.25rem',   // 36px
    5xl: '3rem',      // 48px
    6xl: '3.75rem',   // 60px
  },

  // Font weights
  weights: {
    thin: 100,
    extralight: 200,
    light: 300,
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
    extrabold: 800,
    black: 900,
  },

  // Line heights
  lineHeights: {
    none: 1,
    tight: 1.25,
    snug: 1.375,
    normal: 1.5,
    relaxed: 1.625,
    loose: 2,
  },
};

export const typography = {
  // Text components
  h1: {
    fontSize: fonts.sizes[6xl],
    fontWeight: fonts.weights.bold,
    lineHeight: fonts.lineHeights.tight,
    letterSpacing: '-0.02em',
  },
  h2: {
    fontSize: fonts.sizes[5xl],
    fontWeight: fonts.weights.bold,
    lineHeight: fonts.lineHeights.tight,
  },
  h3: {
    fontSize: fonts.sizes[4xl],
    fontWeight: fonts.weights.semibold,
    lineHeight: fonts.lineHeights.snug,
  },
  h4: {
    fontSize: fonts.sizes[2xl],
    fontWeight: fonts.weights.semibold,
    lineHeight: fonts.lineHeights.snug,
  },
  h5: {
    fontSize: fonts.sizes.xl,
    fontWeight: fonts.weights.semibold,
    lineHeight: fonts.lineHeights.normal,
  },
  h6: {
    fontSize: fonts.sizes.lg,
    fontWeight: fonts.weights.semibold,
    lineHeight: fonts.lineHeights.normal,
  },

  // Body text
  body: {
    fontSize: fonts.sizes.base,
    fontWeight: fonts.weights.normal,
    lineHeight: fonts.lineHeights.normal,
  },

  // Small text
  small: {
    fontSize: fonts.sizes.sm,
    fontWeight: fonts.weights.normal,
    lineHeight: fonts.lineHeights.normal,
  },

  // Code text
  code: {
    fontFamily: fonts.mono,
    fontSize: fonts.sizes.sm,
    fontWeight: 400,
    lineHeight: fonts.lineHeights.relaxed,
  },
};

// Text utilities
export const textUtilities = {
  // Alignment
  alignment: {
    left: 'text-left',
    center: 'text-center',
    right: 'text-right',
    justify: 'text-justify',
  },

  // Transformation
  transform: {
    uppercase: 'uppercase',
    lowercase: 'lowercase',
    capitalize: 'capitalize',
  },

  // Overflow
  overflow: {
    truncate: 'text-truncate',     // single line
    clamp: 'line-clamp',        // multi-line
    ellipsis: 'text-ellipsis',    // CSS grid
  },
};

export default {
  fonts,
  typography,
  textUtilities,
};
