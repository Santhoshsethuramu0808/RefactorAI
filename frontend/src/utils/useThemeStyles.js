/**
 * useThemeStyles - Hook to generate theme-aware styles
 * Ensures components use CSS variables instead of hardcoded colors for proper dark/light mode support
 */

import { useEffect, useMemo } from 'react';

/**
 * Generate theme-aware styles
 * Returns style object with CSS variables for colors
 */
export const useThemeStyles = () => {
  const styles = {
    // Primary colors from theme
    '--primary': 'var(--primary)',
    '--primary-light': 'var(--primary-light)',
    '--primary-dark': 'var(--primary-dark)',

    // Background colors
    '--background': 'var(--background)',
    '--surface': 'var(--surface)',

    // Text colors
    '--text-primary': 'var(--text-primary)',
    '--text-secondary': 'var(--text-secondary)',
    '--text-muted': 'var(--text-muted)',
    '--text-inverted': 'var(--text-inverted)',

    // Border colors
    '--border': 'var(--border)',
    '--border-light': 'var(--border-light)',

    // Accent colors
    '--accent': 'var(--accent)',

    // Gradient backgrounds
    '--gradient-primary': 'var(--gradient-primary)',
    '--gradient-surface': 'var(--gradient-surface)',

    // Shadow
    '--shadow-sm': 'var(--shadow-sm)',
    '--shadow-md': 'var(--shadow-md)',
    '--shadow-lg': 'var(--shadow-lg)',

    // Radius
    '--radius-sm': 'var(--radius-sm)',
    '--radius-md': 'var(--radius-md)',
    '--radius-lg': 'var(--radius-lg)',
  };

  return styles;
};

/**
 * Helper function to create styled component props
 * @param {string} className - Optional CSS class name
 * @param {Object} style - Style object with CSS variables
 * @returns {string} Style string
 */
export const createThemedStyle = (className, style = {}) => {
  const styleStr = Object.entries(style)
    .map(([key, value]) => `${key}: ${value};`)
    .join('; ');

  return `${className ? className + ' ' : ''}{styleStr}`;
};
