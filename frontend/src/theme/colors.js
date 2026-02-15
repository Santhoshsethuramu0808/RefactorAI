/**
 * Design System - Color Palette
 * Centralized color definitions for consistent theming
 */

// Primary Colors - Main brand colors
export const colors = {
  primary: {
    50: '#eff6ff',  // Lightest
    100: '#dbeafe',
    200: '#93c5fd',
    300: '#3b82f6',  // Main primary
    400: '#2563eb',
    500: '#1d4ed8',
    600: '#1e40af',
    700: '#1e3a8a',
    800: '#1e3a8a',
    900: '#172554',  // Darkest
  },

  // Secondary Colors - Accent colors
  secondary: {
    50: '#f1faee',
    100: '#d1fae5',
    200: '#a7f3d0',
    300: '#6ee7b7',  // Main secondary
    400: '#22c55e',
    500: '#16a34a',
    600: '#15803d',
    700: '#166534',
    800: '#14532d',
    900: '#052e16',
  },

  // Success Colors
  success: {
    50: '#f0fdf4',
    100: '#dcfce7',
    200: '#bbf7d0',
    300: '#86efac',
    400: '#4ade80',  // Main success
    500: '#22c55e',
    600: '#16a34a',
    700: '#15803d',
    800: '#166534',
    900: '#14532d',
  },

  // Warning Colors
  warning: {
    50: '#fffbeb',
    100: '#fef3c7',
    200: '#fde68a',
    300: '#fcd34d',
    400: '#fbbf24',  // Main warning
    500: '#f59e0b',
    600: '#d97706',
    700: '#b45309',
    800: '#856404',
    900: '#713f12',
  },

  // Error/Danger Colors
  danger: {
    50: '#fef2f2',
    100: '#fee2e2',
    200: '#fecaca',
    300: '#fca5a5',
    400: '#f87171',  // Main danger
    500: '#ef4444',
    600: '#dc2626',
    700: '#b91c1c',
    800: '#991b1b',
    900: '#7f1d1d',
  },

  // Neutral Colors - Text, borders, backgrounds
  gray: {
    50: '#f9fafb',
    100: '#f3f4f6',
    200: '#e5e7eb',
    300: '#d1d5db',
    400: '#9ca3af',
    500: '#6b7280',  // Main neutral
    600: '#4b5563',
    700: '#374151',
    800: '#1f2937',
    900: '#111827',
  },
};

// Semantic Color Mappings
export const semanticColors = {
  // Background colors
  background: {
    default: '#ffffff',
    light: '#f9fafb',
    dark: '#1f2937',
    overlay: 'rgba(0, 0, 0, 0.5)',
  },

  // Text colors
  text: {
    primary: '#111827',
    secondary: '#6b7280',
    disabled: '#9ca3af',
    inverse: '#ffffff',
  },

  // Border colors
  border: {
    light: '#e5e7eb',
    default: '#d1d5db',
    dark: '#4b5563',
  },

  // Status colors
  status: {
    online: colors.success[400],
    offline: colors.gray[400],
    busy: colors.warning[400],
    error: colors.danger[500],
    success: colors.success[500],
  },
};

// Language-specific colors (for syntax highlighting badges)
export const languageColors = {
  python: colors.primary[300],
  javascript: '#f7df1e',
  java: colors.danger[400],
  cpp: colors.warning[400],
  php: '#8b5cf6',
  html: '#ec4899',
  css: '#06b6d4',
  sql: colors.secondary[400],
  go: colors.primary[500],
  default: colors.gray[400],
};

// Score-based colors
export const getScoreColor = (score) => {
  if (score >= 90) return colors.success[500];
  if (score >= 80) return colors.success[400];
  if (score >= 70) return colors.warning[400];
  if (score >= 60) return colors.warning[500];
  return colors.danger[500];
};

// Severity-based colors
export const getSeverityColor = (severity) => {
  const severityMap = {
    info: colors.primary[500],
    warning: colors.warning[500],
    error: colors.danger[500],
    critical: colors.danger[700],
  };
  return severityMap[severity] || colors.gray[500];
};

export default {
  colors,
  semanticColors,
  languageColors,
  getScoreColor,
  getSeverityColor,
};
