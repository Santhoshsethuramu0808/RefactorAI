/**
 * Modern Dashboard component with recent design trends
 * Features responsive layout, animated stats cards, and interactive elements
 */

import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../contexts/NotificationsContext';
import { useTheme } from '../contexts/ThemeContext';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import './Dashboard.css';

const Dashboard = () => {
  const { user } = useAuth();
  const { addNotification } = useNotifications();
  const { theme } = useTheme();
  const [stats, setStats] = useState({
    totalReviews: 0,
    completedReviews: 0,
    pendingReviews: 0,
    averageScore: 0,
  });
  const [recentReviews, setRecentReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      // Mock data for demonstration
      const mockStats = {
        totalReviews: 47,
        completedReviews: 38,
        pendingReviews: 9,
        averageScore: 85,
      };

      const mockReviews = [
        {
          id: '1',
          title: 'Authentication Service',
          language: 'JavaScript',
          score: 92,
          status: 'completed',
          date: '2024-01-15',
        },
        {
          id: '2',
          title: 'User Profile Component',
          language: 'React',
          score: 88,
          status: 'completed',
          date: '2024-01-14',
        },
        {
          id: '3',
          title: 'Database Migration',
          language: 'SQL',
          score: 76,
          status: 'pending',
          date: '2024-01-13',
        },
      ];

      setStats(mockStats);
      setRecentReviews(mockReviews);
    } catch (error) {
      addNotification('Error loading dashboard data', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateReview = () => {
    // Navigate to code editor page
    addNotification('Navigate to code editor', 'info');
  };

  const StatCard = ({ title, value, icon, change, trend }) => (
    <Card variant="elevated" hoverable className="stat-card">
      <div className="stat-card-content">
        <div className="stat-icon">
          {icon}
        </div>
        <div className="stat-info">
          <h3 className="stat-title">{title}</h3>
          <div className="stat-value">{value}</div>
          {change && (
            <div className={`stat-change ${trend}`}>
              <span>{change}</span>
              <span>{trend}</span>
            </div>
          )}
        </div>
      </div>
    </Card>
  );

  const RecentReviewCard = ({ review }) => {
    const getStatusColor = (status) => {
      switch (status) {
        case 'completed': return 'success';
        case 'pending': return 'warning';
        case 'failed': return 'danger';
        default: return 'secondary';
      }
    };

    const getScoreColor = (score) => {
      if (score >= 90) return '#10b981';
      if (score >= 80) return '#3b82f6';
      if (score >= 70) return '#f59e0b';
      return '#ef4444';
    };

    return (
      <Card hoverable className="recent-review-card">
        <div className="review-card-header">
          <div className="review-info">
            <h4 className="review-title">{review.title}</h4>
            <div className="review-meta">
              <span className="review-language">{review.language}</span>
              <span className="review-date">{review.date}</span>
            </div>
          </div>
          <div className="review-status">
            <Button variant="ghost" size="small" className={`status-${getStatusColor(review.status)}`}>
              {review.status}
            </Button>
          </div>
        </div>
        <div className="review-score">
          <div className="score-circle" style={{ backgroundColor: getScoreColor(review.score) }}>
            <span className="score-value">{review.score}</span>
          </div>
          <div className="score-details">
            <span>Quality Score</span>
          </div>
        </div>
      </Card>
    );
  };

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="loading-spinner">
          <svg className="animate-spin" width="48" height="48" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
        </div>
        <p>Loading dashboard...</p>
      </div>
    );
  }

  return (
    <div className={`dashboard ${theme}`}>
      <div className="dashboard-header">
        <div className="dashboard-title">
          <h1>Welcome back, {user?.firstName}!</h1>
          <p>Here's your code review overview</p>
        </div>
        <div className="dashboard-actions">
          <Button
            variant="primary"
            size="large"
            leftIcon={
              <svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor">
                <path d="M10.894 2.553a1 1 0 00-1.788 0l-7 14a1 1 0 001.169 1.409l5-1.429A1 1 0 009 15.571V11a1 1 0 112 0v4.571a1 1 0 00.725.962l5 1.428a1 1 0 001.17-1.408l-7-14z" />
              </svg>
            }
            onClick={handleCreateReview}
          >
            New Code Review
          </Button>
        </div>
      </div>

      {/* Stats Overview */}
      <div className="dashboard-section">
        <div className="section-header">
          <h2>Overview</h2>
          <div className="section-tabs">
            <Button
              variant={activeTab === 'overview' ? 'primary' : 'ghost'}
              size="small"
              onClick={() => setActiveTab('overview')}
            >
              Overview
            </Button>
            <Button
              variant={activeTab === 'analytics' ? 'primary' : 'ghost'}
              size="small"
              onClick={() => setActiveTab('analytics')}
            >
              Analytics
            </Button>
            <Button
              variant={activeTab === 'activity' ? 'primary' : 'ghost'}
              size="small"
              onClick={() => setActiveTab('activity')}
            >
              Activity
            </Button>
          </div>
        </div>

        <div className="stats-grid">
          <StatCard
            title="Total Reviews"
            value={stats.totalReviews}
            icon={
              <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
                <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            change="+12%"
            trend="up"
          />
          <StatCard
            title="Completed"
            value={stats.completedReviews}
            icon={
              <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
                <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            change="+8%"
            trend="up"
          />
          <StatCard
            title="Pending"
            value={stats.pendingReviews}
            icon={
              <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            change="-3%"
            trend="down"
          />
          <StatCard
            title="Average Score"
            value={`${stats.averageScore}%`}
            icon={
              <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
                <path d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
            }
            change="+5%"
            trend="up"
          />
        </div>
      </div>

      {/* Recent Reviews */}
      <div className="dashboard-section">
        <div className="section-header">
          <h2>Recent Reviews</h2>
          <Button variant="ghost" size="small">
            View All
          </Button>
        </div>

        <div className="reviews-grid">
          {recentReviews.map((review) => (
            <RecentReviewCard key={review.id} review={review} />
          ))}
        </div>
      </div>

      {/* Quick Actions */}
      <div className="dashboard-section">
        <div className="section-header">
          <h2>Quick Actions</h2>
        </div>

        <div className="actions-grid">
          <Card
            variant="filled"
            hoverable
            clickable
            className="action-card"
          >
            <div className="action-icon">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="currentColor">
                <path d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <div className="action-content">
              <h3>Quick Review</h3>
              <p>Get instant feedback on your code</p>
            </div>
          </Card>

          <Card
            variant="filled"
            hoverable
            clickable
            className="action-card"
          >
            <div className="action-icon">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="currentColor">
                <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <div className="action-content">
              <h3>Review History</h3>
              <p>View all your past reviews</p>
            </div>
          </Card>

          <Card
            variant="filled"
            hoverable
            clickable
            className="action-card"
          >
            <div className="action-icon">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="currentColor">
                <path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <div className="action-content">
              <h3>Reports</h3>
              <p>Generate detailed reports</p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;