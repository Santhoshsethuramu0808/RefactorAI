import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
// Import PaaS theme for modern platform look
import './styles/paas-theme.css';
import './styles/Theme.css';
import App from './App';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
