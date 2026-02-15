/**
 * Keyboard Shortcuts Utility
 * Global keyboard shortcuts for the application
 */

import { useEffect, useCallback } from 'react';

// Shortcut definitions
export const SHORTCUTS = {
  // Navigation
  DASHBOARD: { key: 'g', shiftKey: false, ctrlKey: false, description: 'Go to Dashboard' },
  EDITOR: { key: 'e', shiftKey: false, ctrlKey: false, description: 'Go to Code Editor' },
  HISTORY: { key: 'h', shiftKey: false, ctrlKey: false, description: 'Go to Review History' },
  SETTINGS: { key: 's', shiftKey: false, ctrlKey: false, description: 'Go to Settings' },

  // Actions
  NEW_REVIEW: { key: 'n', shiftKey: false, ctrlKey: false, description: 'New Review' },
  SUBMIT_REVIEW: { key: 'Enter', shiftKey: false, ctrlKey: true, description: 'Submit Review' },
  SAVE_CODE: { key: 's', shiftKey: false, ctrlKey: true, description: 'Save Code' },
  COPY_CODE: { key: 'c', shiftKey: false, ctrlKey: true, description: 'Copy Code' },

  // View
  TOGGLE_THEME: { key: 't', shiftKey: false, ctrlKey: false, description: 'Toggle Dark/Light Mode' },
  TOGGLE_SIDEBAR: { key: 'b', shiftKey: false, ctrlKey: false, description: 'Toggle Sidebar' },
  FOCUS_SEARCH: { key: '/', shiftKey: false, ctrlKey: false, description: 'Focus Search' },

  // Help
  SHOW_SHORTCUTS: { key: '?', shiftKey: false, ctrlKey: false, description: 'Show Keyboard Shortcuts' },
};

/**
 * Hook to register keyboard shortcuts
 */
export function useKeyboardShortcuts(shortcuts, dependencies = []) {
  useEffect(() => {
    const handleKeyDown = (event) => {
      // Ignore if user is typing in an input field
      const target = event.target;
      if (
        target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.contentEditable === 'true' ||
        target.closest('.monaco-editor')
      ) {
        return;
      }

      // Check each shortcut
      for (const [name, shortcut] of Object.entries(shortcuts)) {
        if (
          event.key.toLowerCase() === shortcut.key.toLowerCase() &&
          event.shiftKey === (shortcut.shiftKey || false) &&
          event.ctrlKey === (shortcut.ctrlKey || false) &&
          event.metaKey === (shortcut.metaKey || false) &&
          event.altKey === (shortcut.altKey || false)
        ) {
          event.preventDefault();
          shortcut.handler(event);
          break;
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, dependencies);
}

/**
 * Hook for global app shortcuts
 */
export function useGlobalShortcuts(navigate) {
  const shortcuts = {
    [SHORTCUTS.DASHBOARD.key]: {
      ...SHORTCUTS.DASHBOARD,
      handler: () => navigate('/dashboard'),
    },
    [SHORTCUTS.EDITOR.key]: {
      ...SHORTCUTS.EDITOR,
      handler: () => navigate('/editor'),
    },
    [SHORTCUTS.HISTORY.key]: {
      ...SHORTCUTS.HISTORY,
      handler: () => navigate('/history'),
    },
    [SHORTCUTS.SETTINGS.key]: {
      ...SHORTCUTS.SETTINGS,
      handler: () => navigate('/settings'),
    },
    [SHORTCUTS.NEW_REVIEW.key]: {
      ...SHORTCUTS.NEW_REVIEW,
      handler: () => navigate('/editor'),
    },
    [SHORTCUTS.SHOW_SHORTCUTS.key]: {
      ...SHORTCUTS.SHOW_SHORTCUTS,
      handler: () => {
        const event = new CustomEvent('show-shortcuts');
        window.dispatchEvent(event);
      },
    },
  };

  useKeyboardShortcuts(shortcuts, [navigate]);
}

/**
 * Check if a key combination matches a shortcut
 */
export function matchShortcut(event, shortcut) {
  return (
    event.key.toLowerCase() === shortcut.key.toLowerCase() &&
    event.shiftKey === (shortcut.shiftKey || false) &&
    event.ctrlKey === (shortcut.ctrlKey || false) &&
    event.metaKey === (shortcut.metaKey || false) &&
    event.altKey === (shortcut.altKey || false)
  );
}

/**
 * Format shortcut for display
 */
export function formatShortcut(shortcut) {
  const parts = [];
  if (shortcut.ctrlKey) parts.push('Ctrl');
  if (shortcut.metaKey) parts.push('Cmd');
  if (shortcut.shiftKey) parts.push('Shift');
  if (shortcut.altKey) parts.push('Alt');
  parts.push(shortcut.key);
  return parts.join(' + ');
}

/**
 * Keyboard Shortcuts Help Component Data
 */
export const SHORTCUT_CATEGORIES = {
  Navigation: [
    { shortcut: SHORTCUTS.DASHBOARD },
    { shortcut: SHORTCUTS.EDITOR },
    { shortcut: SHORTCUTS.HISTORY },
    { shortcut: SHORTCUTS.SETTINGS },
  ],
  Actions: [
    { shortcut: SHORTCUTS.NEW_REVIEW },
    { shortcut: SHORTCUTS.SUBMIT_REVIEW },
    { shortcut: SHORTCUTS.SAVE_CODE },
  ],
  View: [
    { shortcut: SHORTCUTS.TOGGLE_THEME },
    { shortcut: SHORTCUTS.TOGGLE_SIDEBAR },
    { shortcut: SHORTCUTS.FOCUS_SEARCH },
  ],
  Help: [
    { shortcut: SHORTCUTS.SHOW_SHORTCUTS },
  ],
};
