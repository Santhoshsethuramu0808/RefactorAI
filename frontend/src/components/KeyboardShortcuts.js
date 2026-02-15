/**
 * Keyboard Shortcuts Help Modal
 */

import React, { useState, useEffect } from 'react';
import { SHORTCUT_CATEGORIES, formatShortcut } from '../utils/useKeyboardShortcuts';
import './KeyboardShortcuts.css';

function KeyboardShortcuts({ onClose }) {
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    // Trigger animation on mount
    setIsVisible(true);

    // Handle escape key to close
    const handleEscape = (e) => {
      if (e.key === 'Escape') {
        handleClose();
      }
    };

    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, []);

  const handleClose = () => {
    setIsVisible(false);
    setTimeout(onClose, 200);
  };

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      handleClose();
    }
  };

  return (
    <div
      className={`keyboard-shortcuts-overlay ${isVisible ? 'visible' : ''}`}
      onClick={handleBackdropClick}
    >
      <div className={`keyboard-shortcuts-modal ${isVisible ? 'visible' : ''}`}>
        <div className="keyboard-shortcuts-header">
          <h2>Keyboard Shortcuts</h2>
          <button
            className="close-btn"
            onClick={handleClose}
            aria-label="Close"
          >
            ×
          </button>
        </div>

        <div className="keyboard-shortcuts-content">
          {Object.entries(SHORTCUT_CATEGORIES).map(([category, shortcuts]) => (
            <div key={category} className="shortcut-category">
              <h3>{category}</h3>
              <ul className="shortcut-list">
                {shortcuts.map(({ shortcut }, index) => (
                  <li key={index} className="shortcut-item">
                    <span className="shortcut-description">{shortcut.description}</span>
                    <kbd className="shortcut-key">{formatShortcut(shortcut)}</kbd>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="keyboard-shortcuts-footer">
          <p>Press <kbd>Esc</kbd> or <kbd>?</kbd> to close</p>
        </div>
      </div>
    </div>
  );
}

export default KeyboardShortcuts;
