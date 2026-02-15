/**
 * Design System - Spacing
 * Consistent spacing scale using 4px base unit
 */

// Base spacing unit (4px)
const base = 4;

// Spacing scale
export const spacing = {
  xs: base * 1,      // 4px
  sm: base * 2,      // 8px
  md: base * 3,      // 12px
  lg: base * 4,      // 16px
  xl: base * 5,      // 20px
  2xl: base * 6,     // 24px
  3xl: base * 8,     // 32px
  4xl: base * 10,    // 40px
  5xl: base * 12,    // 48px
  6xl: base * 16,    // 64px
  7xl: base * 20,    // 80px
  8xl: base * 24,    // 96px
};

// Component-specific spacing
export const componentSpacing = {
  // Buttons
  button: {
    padding: {
      sm: { x: spacing.md, y: spacing.sm },
      md: { x: spacing.lg, y: spacing.md },
      lg: { x: spacing.xl, y: spacing.lg },
    },
    gap: spacing.sm,
    iconGap: spacing.sm,
  },

  // Cards
  card: {
    padding: spacing.lg,
    margin: spacing.lg,
    gap: spacing.md,
  },

  // Forms
  form: {
    label: spacing.sm,
    input: spacing.md,
    group: spacing.lg,
    error: spacing.xs,
  },

  // Lists
  list: {
    item: spacing.md,
    section: spacing.xl,
    group: spacing.lg,
  },

  // Layout
  layout: {
    section: spacing.xl,
    container: spacing.xl,
    gutter: spacing.lg,
  },
};

export default {
  spacing,
  componentSpacing,
};
