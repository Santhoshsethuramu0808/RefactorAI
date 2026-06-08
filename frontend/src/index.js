import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
// Import PaaS theme for modern platform look
import './styles/paas-theme.css';
import App from './App';

// Must be set before any Monaco component mounts.
// Redirects worker loading to empty blob workers so Monaco doesn't try
// to fetch hashed worker bundles from cdn.jsdelivr.net (which fails).
// Monaco degrades gracefully to single-threaded mode — fine for code input.
window.MonacoEnvironment = {
  getWorker: function (_workerId, _label) {
    return new Worker(
      URL.createObjectURL(new Blob([''], { type: 'application/javascript' }))
    );
  }
};

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
