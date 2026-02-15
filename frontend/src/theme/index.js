/**
 * Design System
 * Centralized design tokens for consistent styling
 */
export { default as colors, semanticColors, languageColors, getScoreColor, getSeverityColor } from './colors';
export { default as spacing, componentSpacing } from './spacing';
export { default as typography, textUtilities, fonts } from './typography';
export { default as effects, borderRadius, shadows, transitions, zIndex } from './effects';

// CSS Custom Properties Generator
export const generateCSSVariables = () => {
  return {
    // Colors
    '--color-primary': semanticColors.text.primary,
    '--color-secondary': semanticColors.text.secondary,
    '--color-success': semanticColors.status.success,
    '--color-warning': semanticColors.status.warning,
    '--color-danger': semanticColors.status.error,
    '--color-info': semanticColors.text.primary,

    '--bg-primary': semanticColors.background.default,
    '--bg-secondary': semanticColors.background.light,
    '--bg-overlay': semanticColors.background.overlay,

    '--text-primary': semanticColors.text.primary,
    '--text-secondary': semanticColors.text.secondary,
    '--text-disabled': semanticColors.text.disabled,
    '--text-inverse': semanticColors.text.inverse,

    '--border-light': semanticColors.border.light,
    '--border-default': semanticColors.border.default,
    '--border-dark': semanticColors.border.dark,

    // Spacing
    '--space-xs': spacing.xs,
    '--space-sm': spacing.sm,
    '--space-md': spacing.md,
    '--space-lg': spacing.lg,
    '--space-xl': spacing.xl,
    '--space-2xl': spacing.xl,
    '--space-3xl': spacing.xl,

    // Typography
    '--font-sans': fonts.sans,
    '--font-mono': fonts.mono,
    '--font-size-base': typography.body.fontSize,
    '--font-weight-normal': fonts.weights.normal,
    '--font-weight-medium': fonts.weights.medium,
    '--font-weight-bold': fonts.weights.bold,

    // Effects
    '--radius-sm': borderRadius.sm,
    '--radius-md': borderRadius.md,
    '--radius-lg': borderRadius.lg,
    '--radius-xl': borderRadius.xl,
    '--radius-full': borderRadius.full,

    '--shadow-sm': shadows.sm,
    '--shadow-md': shadows.md,
    '--shadow-lg': shadows.lg,

    '--transition-base': transitions.create(),
    '--transition-fast': transitions.create('all', 'fast'),
    '--transition-slow': transitions.create('all', 'slow'),
  };
};

// Complete design system export
export const designSystem = {
  colors: semanticColors,
  spacing,
  typography,
  effects,
  version: '1.0.0',
};

export default designSystem;
