import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import 'bootstrap/dist/css/bootstrap.min.css';
import './App.css';
import './styles/Theme.css';

// Components
import Login from './components/Login';
import Register from './components/Register';
import Dashboard from './components/Dashboard';
import CodeEditor from './components/CodeEditor';
import ReviewResults from './components/ReviewResults';
import Chat from './components/Chat';
import AdminDashboard from './components/AdminDashboard';
import UserManagement from './components/UserManagement';
import Analytics from './components/Analytics';
import ReviewHistory from './components/ReviewHistory';
import CustomReviewRules from './components/CustomReviewRules';
import OfflineDashboard from './components/OfflineDashboard';
import TicketSubmission from './components/TicketSubmission';
import MyTickets from './components/MyTickets';
import AdminTickets from './components/AdminTickets';
import Profile from './components/Profile';
import Settings from './components/Settings';
import AdminLogs from './components/AdminLogs';
import AICodeGenerator from './components/AICodeGenerator';

// Context
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ThemeProvider } from './contexts/ThemeContext';
import { NotificationProvider } from './components/NotificationSystem';

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <NotificationProvider>
          <Router>
            <div className="App">
              <Routes>
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
                <Route path="/dashboard" element={<PrivateRoute><Dashboard /></PrivateRoute>} />
                <Route path="/editor" element={<PrivateRoute><CodeEditor /></PrivateRoute>} />
                <Route path="/review/:id" element={<PrivateRoute><ReviewResults /></PrivateRoute>} />
                <Route path="/chat" element={<PrivateRoute><Chat /></PrivateRoute>} />
                <Route path="/admin" element={<AdminRoute><AdminDashboard /></AdminRoute>} />
                <Route path="/admin/users" element={<AdminRoute><UserManagement /></AdminRoute>} />
                <Route path="/admin/analytics" element={<AdminRoute><Analytics /></AdminRoute>} />
                <Route path="/review-history" element={<PrivateRoute><ReviewHistory /></PrivateRoute>} />
                <Route path="/custom-rules" element={<PrivateRoute><CustomReviewRules /></PrivateRoute>} />
                <Route path="/offline" element={<PrivateRoute><OfflineDashboard /></PrivateRoute>} />
                <Route path="/submit-ticket" element={<PrivateRoute><TicketSubmission /></PrivateRoute>} />
                <Route path="/my-tickets" element={<PrivateRoute><MyTickets /></PrivateRoute>} />
                <Route path="/admin/tickets" element={<AdminRoute><AdminTickets /></AdminRoute>} />
                <Route path="/profile" element={<PrivateRoute><Profile /></PrivateRoute>} />
                <Route path="/settings" element={<PrivateRoute><Settings /></PrivateRoute>} />
                <Route path="/admin/logs" element={<AdminRoute><AdminLogs /></AdminRoute>} />
                <Route path="/ai-generator" element={<PrivateRoute><AICodeGenerator /></PrivateRoute>} />
                {/* Default route: go to login first */}
                <Route path="/" element={<Navigate to="/login" />} />
              </Routes>
            </div>
          </Router>
        </NotificationProvider>
      </AuthProvider>
    </ThemeProvider>
  );
}

// Private Route Component
function PrivateRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) return <div>Loading...</div>;
  return user ? children : <Navigate to="/login" />;
}

// Admin Route Component
function AdminRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) return <div>Loading...</div>;
  return user && user.role === 'admin' ? children : <Navigate to="/dashboard" />;
}

export default App;