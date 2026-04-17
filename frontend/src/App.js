import React, { lazy, Suspense, Component } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import 'bootstrap/dist/css/bootstrap.min.css';
import './App.css';
import './styles/Theme.css';

// Context
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ThemeProvider } from './contexts/ThemeContext';
import { NotificationProvider } from './components/NotificationSystem';
import { PageLoadingSkeleton } from './components/loading';

// Error Boundary to catch component errors
class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Error caught by ErrorBoundary:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          minHeight: '100vh',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '20px',
          backgroundColor: '#f8f9fa'
        }}>
          <h2 style={{ color: '#dc3545' }}>Something went wrong</h2>
          <p style={{ color: '#6c757d' }}>
            {this.state.error?.message || 'An unexpected error occurred. Please refresh the page.'}
          </p>
          <button
            onClick={() => window.location.reload()}
            style={{
              padding: '10px 20px',
              backgroundColor: '#0d6efd',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer'
            }}
          >
            Refresh Page
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

// Lazy load all components for code splitting
const Login = lazy(() => import('./components/Login'));
const Register = lazy(() => import('./components/Register'));
const ForgotPassword = lazy(() => import('./components/ForgotPassword'));
const ResetPassword = lazy(() => import('./components/ResetPassword'));
const OAuthCallback = lazy(() => import('./components/OAuthCallback'));
const Dashboard = lazy(() => import('./components/Dashboard'));
const CodeEditor = lazy(() => import('./components/CodeEditor'));
const ReviewResults = lazy(() => import('./components/ReviewResults'));
const Chat = lazy(() => import('./components/Chat'));
const AdminDashboard = lazy(() => import('./components/AdminDashboard'));
const UserManagement = lazy(() => import('./components/UserManagement'));
const Analytics = lazy(() => import('./components/Analytics'));
const ReviewHistory = lazy(() => import('./components/ReviewHistory'));
const CustomReviewRules = lazy(() => import('./components/CustomReviewRules'));
const OfflineDashboard = lazy(() => import('./components/OfflineDashboard'));
const TicketSubmission = lazy(() => import('./components/TicketSubmission'));
const MyTickets = lazy(() => import('./components/MyTickets'));
const AdminTickets = lazy(() => import('./components/AdminTickets'));
const BugReports = lazy(() => import('./components/BugReports'));
const Subscription = lazy(() => import('./components/Subscription'));
const Profile = lazy(() => import('./components/Profile'));
const Settings = lazy(() => import('./components/Settings'));
const AdminLogs = lazy(() => import('./components/AdminLogs'));
const AICodeGenerator = lazy(() => import('./components/AICodeGenerator'));
const ProjectManagement = lazy(() => import('./components/ProjectManagement'));
const ProjectDetail = lazy(() => import('./components/ProjectDetail'));
const ScheduledReviews = lazy(() => import('./components/ScheduledReviews'));
const PRAssignment = lazy(() => import('./components/PRAssignment'));
const LandingPage = lazy(() => import('./components/LandingPage'));
const ApiKeys = lazy(() => import('./components/ApiKeys'));
const AdminApiKeys = lazy(() => import('./components/AdminApiKeys'));
const CompareReviews = lazy(() => import('./components/CompareReviews'));
const Teams = lazy(() => import('./components/Teams'));

function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <AuthProvider>
          <NotificationProvider>
            <Router>
              <div className="App">
                <Suspense fallback={<PageLoadingSkeleton />}>
                  <Routes>
                  <Route path="/login" element={<Login />} />
                  <Route path="/register" element={<Register />} />
                  <Route path="/forgot-password" element={<ForgotPassword />} />
                  <Route path="/reset-password" element={<ResetPassword />} />
                  <Route path="/oauth/callback" element={<OAuthCallback />} />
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
                  <Route path="/bugs" element={<DeveloperRoute><BugReports /></DeveloperRoute>} />
                  <Route path="/subscription" element={<PrivateRoute><Subscription /></PrivateRoute>} />
                  <Route path="/profile" element={<PrivateRoute><Profile /></PrivateRoute>} />
                  <Route path="/settings" element={<PrivateRoute><Settings /></PrivateRoute>} />
                  <Route path="/admin/logs" element={<AdminRoute><AdminLogs /></AdminRoute>} />
                  <Route path="/admin/api-keys" element={<AdminRoute><AdminApiKeys /></AdminRoute>} />
                  <Route path="/ai-generator" element={<PrivateRoute><AICodeGenerator /></PrivateRoute>} />
                  <Route path="/projects/:id" element={<PrivateRoute><ProjectDetail /></PrivateRoute>} />
                  <Route path="/projects" element={<PrivateRoute><ProjectManagement /></PrivateRoute>} />
                  <Route path="/schedules" element={<PrivateRoute><ScheduledReviews /></PrivateRoute>} />
                  <Route path="/pr-assignment" element={<PrivateRoute><PRAssignment /></PrivateRoute>} />
                  <Route path="/api-keys" element={<PrivateRoute><ApiKeys /></PrivateRoute>} />
                  <Route path="/compare" element={<PrivateRoute><CompareReviews /></PrivateRoute>} />
                  <Route path="/teams" element={<PrivateRoute><Teams /></PrivateRoute>} />
                  <Route path="/pricing" element={<LandingPage />} />
                  {/* Default route: redirect logged-in users to dashboard */}
                  <Route path="/" element={<RootRoute />} />
                </Routes>
              </Suspense>
            </div>
          </Router>
        </NotificationProvider>
      </AuthProvider>
    </ThemeProvider>
    </ErrorBoundary>
  );
}

// Root Route: redirect authenticated users to dashboard, show landing page otherwise
function RootRoute() {
  const { user, loading } = useAuth();
  if (loading) return <PageLoadingSkeleton />;
  return user ? <Navigate to="/dashboard" replace /> : <LandingPage />;
}

// Private Route Component
function PrivateRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) return <PageLoadingSkeleton />;
  return user ? children : <Navigate to="/login" />;
}

// Developer Route Component (developers and admins)
function DeveloperRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) return <PageLoadingSkeleton />;
  // Admins can also access developer routes
  return user && (user.role === 'developer' || user.role === 'admin')
    ? children
    : <Navigate to="/dashboard" replace />;
}

// Admin Route Component
function AdminRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) return <PageLoadingSkeleton />;
  return user && user.role === 'admin' ? children : <Navigate to="/dashboard" />;
}

export default App;
