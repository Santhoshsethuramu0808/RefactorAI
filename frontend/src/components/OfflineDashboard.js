import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Button, Table, Badge, Alert } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { useOffline } from '../hooks/useOffline';
import Layout from './Layout';
import { FaCloud, FaCloudDownloadAlt, FaSync, FaTrash, FaDatabase, FaInfoCircle, FaCheckCircle } from 'react-icons/fa';
import { formatDateOnlyToIST } from '../utils/dateUtils';
import { syncAPI } from '../services/api';

const OfflineDashboard = () => {
  const {
    getOfflineSubmissions,
    getOfflineReviews,
    clearAll,
    clearSubmission,
    getStorageInfo,
    isOnline,
    status
  } = useOffline();
  
  const [submissions, setSubmissions] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [storageInfo, setStorageInfo] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [syncResult, setSyncResult] = useState(null);
  const navigate = useNavigate();

  const loadOfflineData = React.useCallback(() => {
    setSubmissions(getOfflineSubmissions());
    setReviews(getOfflineReviews());
    setStorageInfo(getStorageInfo());
  }, [getOfflineSubmissions, getOfflineReviews, getStorageInfo]);

  useEffect(() => {
    loadOfflineData();
  }, [loadOfflineData]);

  const handleSync = async () => {
    if (submissions.length === 0) return;
    setRefreshing(true);
    setSyncResult(null);
    try {
      const payload = submissions.map(s => ({
        offline_id: s.id,
        title: s.title || 'Offline Submission',
        code: s.code || '',
        language: s.language || 'python',
        review_type: s.reviewType || 'quick',
      }));

      const res = await syncAPI.batch(payload);
      const { synced = [], failed = [] } = res.data;

      // Remove successfully synced items from local storage
      synced.forEach(({ offline_id }) => {
        try { clearSubmission(offline_id); } catch (_) {}
      });

      setSyncResult({ synced: synced.length, failed: failed.length });
      loadOfflineData();
    } catch (err) {
      setSyncResult({ error: err.response?.data?.error || 'Sync failed. Please try again.' });
    } finally {
      setRefreshing(false);
    }
  };

  const handleClearAll = () => {
    if (window.confirm('Are you sure you want to clear all offline data? This cannot be undone.')) {
      clearAll();
      loadOfflineData();
    }
  };


  return (
    <Layout>
      <div className="mb-4 d-flex justify-content-between align-items-center">
        <div>
          <h2><FaCloud className="me-2" />Offline Dashboard</h2>
          <p className="text-muted">Manage your code reviews when offline</p>
        </div>
        <Badge bg={isOnline ? "success" : "warning"}>
          <FaCloud className={`me-1 ${!isOnline ? 'opacity-50' : ''}`} />
          {status ? status.charAt(0).toUpperCase() + status.slice(1) : 'N/A'}
        </Badge>
      </div>

      {status === 'online' && (
        <Alert variant="info">
          <FaInfoCircle className="me-2" />
          You are currently online. Use "Sync Now" to upload your offline submissions.
        </Alert>
      )}

      {syncResult && !syncResult.error && (
        <Alert variant="success" onClose={() => setSyncResult(null)} dismissible>
          <FaCheckCircle className="me-2" />
          Synced {syncResult.synced} submission(s) successfully.
          {syncResult.failed > 0 && ` ${syncResult.failed} failed.`}
          {syncResult.synced > 0 && (
            <Button variant="link" size="sm" className="ms-2 p-0" onClick={() => navigate('/review-history')}>
              View results →
            </Button>
          )}
        </Alert>
      )}

      {syncResult?.error && (
        <Alert variant="danger" onClose={() => setSyncResult(null)} dismissible>
          {syncResult.error}
        </Alert>
      )}

      <Row className="mb-4">
        <Col md={3} className="mb-3 mb-md-0">
          <Card className="text-center h-100">
            <Card.Body>
              <div className="mb-3">
                <FaDatabase className="text-primary fs-1" />
              </div>
              <h3>{storageInfo?.totalItems || 0}</h3>
              <p className="text-muted mb-0">Offline Items</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} className="mb-3 mb-md-0">
          <Card className="text-center h-100">
            <Card.Body>
              <div className="mb-3">
                <FaCloud className="text-info fs-1" />
              </div>
              <h3>{submissions.length}</h3>
              <p className="text-muted mb-0">Submissions</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3} className="mb-3 mb-md-0">
          <Card className="text-center h-100">
            <Card.Body>
              <div className="mb-3">
                <FaCloudDownloadAlt className="text-success fs-1" />
              </div>
              <h3>{reviews.length}</h3>
              <p className="text-muted mb-0">Reviews</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="text-center h-100">
            <Card.Body>
              <div className="mb-3">
                <FaDatabase className="text-warning fs-1" />
              </div>
              <h3>{storageInfo?.approximateSizeMB || '0.00'} MB</h3>
              <p className="text-muted mb-0">Storage Used</p>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row>
        <Col lg={8}>
          <Card className="mb-4">
            <Card.Header className="d-flex justify-content-between align-items-center">
              <h5><FaCloud className="me-2" />Offline Submissions</h5>
              <div className="d-flex gap-2">
                {status === 'online' && (
                  <Button 
                    variant="primary" 
                    size="sm"
                    onClick={handleSync}
                    disabled={refreshing}
                  >
                    <FaSync className="me-1" />
                    Sync Now
                  </Button>
                )}
              </div>
            </Card.Header>
            <Card.Body>
              {submissions.length === 0 ? (
                <div className="text-center py-4">
                  <FaCloud className="text-muted fs-1 mb-3" />
                  <h5>No offline submissions</h5>
                  <p className="text-muted mb-0">Your code submissions will appear here when offline</p>
                </div>
              ) : (
                <Table responsive hover>
                  <thead>
                    <tr>
                      <th>Title</th>
                      <th>Language</th>
                      <th>Review Type</th>
                      <th>Date</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {submissions.map((submission) => (
                      <tr key={submission.id}>
                        <td>
                          <div className="fw-bold">{submission.title}</div>
                          <small className="text-muted">ID: {submission.id.split('_').pop()}</small>
                        </td>
                        <td>
                          <Badge bg="info">{submission.language ? submission.language.toUpperCase() : 'N/A'}</Badge>
                        </td>
                        <td>
                          <Badge bg="secondary">{submission.reviewType}</Badge>
                        </td>
                        <td>
                          <small>{formatDateOnlyToIST(submission.createdAt)}</small>
                        </td>
                        <td>
                          <Badge bg="warning">Offline</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              )}
            </Card.Body>
          </Card>
        </Col>

        <Col lg={4}>
          <Card className="mb-4">
            <Card.Header>
              <h5><FaInfoCircle className="me-2" />Offline Information</h5>
            </Card.Header>
            <Card.Body>
              <div className="mb-3">
                <h6>How Offline Mode Works</h6>
                <p className="text-muted small">
                  When you're offline, you can continue to submit code for review. 
                  Your submissions will be stored locally and synced when you come online.
                </p>
              </div>
              
              <div className="mb-3">
                <h6>Storage Information</h6>
                <p className="text-muted small">
                  <strong>Total Items:</strong> {storageInfo?.totalItems || 0}<br />
                  <strong>Size:</strong> {storageInfo?.approximateSizeMB || '0.00'} MB<br />
                  <strong>Browser Limit:</strong> Browser storage limits vary
                </p>
              </div>
              
              <div className="d-grid gap-2">
                <Button 
                  variant="outline-danger" 
                  size="sm"
                  onClick={handleClearAll}
                  disabled={submissions.length === 0 && reviews.length === 0}
                >
                  <FaTrash className="me-1" />
                  Clear All Offline Data
                </Button>
                
                <Button 
                  variant="outline-primary" 
                  size="sm"
                  onClick={() => navigate('/editor')}
                >
                  <FaCloud className="me-1" />
                  Create Offline Submission
                </Button>
              </div>
            </Card.Body>
          </Card>

          {reviews.length > 0 && (
            <Card>
              <Card.Header>
                <h5><FaCloudDownloadAlt className="me-2" />Offline Reviews</h5>
              </Card.Header>
              <Card.Body>
                <div className="d-flex flex-column gap-2">
                  {reviews.map((review, index) => (
                    <div key={index} className="border p-3 rounded">
                      <div className="d-flex justify-content-between">
                        <strong>Review {index + 1}</strong>
                        <Badge bg="warning">Offline</Badge>
                      </div>
                      <small className="text-muted">
                        For submission ID: {review.submissionId}
                      </small>
                    </div>
                  ))}
                </div>
              </Card.Body>
            </Card>
          )}
        </Col>
      </Row>
    </Layout>
  );
};

export default OfflineDashboard;