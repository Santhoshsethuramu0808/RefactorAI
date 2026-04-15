import React, { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Form, Button, Alert, Spinner } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import Layout from './Layout';
import { FaUser, FaSave } from 'react-icons/fa';
import { formatDateOnlyToIST } from '../utils/dateUtils';

const Profile = () => {
  const { user, updateProfile, loading } = useAuth();
  const [formData, setFormData] = useState({
    firstName: '',
    lastName: '',
    email: '',
    role: '',
    createdAt: ''
  });

  const [editMode, setEditMode] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [messageType, setMessageType] = useState('info'); // 'success', 'danger', or 'info'

  useEffect(() => {
    if (user) {
      setFormData({
        firstName: user.firstName || user.first_name || user.name || '',
        lastName: user.lastName || user.last_name || '',
        email: user.email || '',
        role: user.role || '',
        createdAt: user.createdAt || user.created_at || ''
      });
    }
  }, [user]);

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (saving) return;
    setSaving(true);
    setMessage('');

    try {
      await updateProfile({
        first_name: formData.firstName,
        last_name: formData.lastName
      });
      setMessage('Profile updated successfully!');
      setMessageType('success');
      setEditMode(false);
    } catch (error) {
      setMessage(error.response?.data?.error || 'Failed to update profile');
      setMessageType('danger');
    } finally {
      setSaving(false);
    }
  };

  if (loading && !user) {
    return (
      <Layout>
        <div className="text-center mt-5">
          <Spinner animation="border" role="status">
            <span className="visually-hidden">Loading...</span>
          </Spinner>
          <p className="mt-2">Loading profile...</p>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <Container fluid className="py-4">
        <Row className="justify-content-center">
          <Col lg={8}>
            <div className="mb-4">
              <h2 className="display-6 fw-bold mb-2">
                <FaUser className="me-2 text-primary" /> Profile Settings
              </h2>
              <p className="text-muted mb-0">Manage your account information</p>
            </div>

            {message && (
              <Alert variant={messageType} className="rounded-3">
                {message}
              </Alert>
            )}

            <Card className="border-0 shadow-sm">
              <Card.Body className="p-4">
                <Form onSubmit={handleSubmit}>
                  <Row>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label className="fw-semibold">First Name</Form.Label>
                        <Form.Control
                          type="text"
                          name="firstName"
                          value={formData.firstName}
                          onChange={handleChange}
                          disabled={!editMode}
                          className="rounded-pill"
                        />
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label className="fw-semibold">Last Name</Form.Label>
                        <Form.Control
                          type="text"
                          name="lastName"
                          value={formData.lastName}
                          onChange={handleChange}
                          disabled={!editMode}
                          className="rounded-pill"
                        />
                      </Form.Group>
                    </Col>
                  </Row>

                  <Form.Group className="mb-3">
                    <Form.Label className="fw-semibold">Email Address</Form.Label>
                    <Form.Control
                      type="email"
                      name="email"
                      value={formData.email}
                      onChange={handleChange}
                      disabled
                      className="rounded-pill bg-light"
                      style={{ color: 'var(--bs-body-color)' }}
                    />
                  </Form.Group>

                  <Row>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label className="fw-semibold">Role</Form.Label>
                        <Form.Control
                          type="text"
                          name="role"
                          value={formData.role}
                          onChange={handleChange}
                          disabled
                          className="rounded-pill bg-light"
                          style={{ color: 'var(--bs-body-color)' }}
                        />
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label className="fw-semibold">Member Since</Form.Label>
                        <Form.Control
                          type="text"
                          name="createdAt"
                          value={formData.createdAt ? formatDateOnlyToIST(formData.createdAt) : 'N/A'}
                          onChange={handleChange}
                          disabled
                          className="rounded-pill bg-light"
                          style={{ color: 'var(--bs-body-color)' }}
                        />
                      </Form.Group>
                    </Col>
                  </Row>

                  <div className="d-flex justify-content-end gap-2">
                    {!editMode ? (
                      <Button
                        variant="primary"
                        onClick={() => setEditMode(true)}
                        className="rounded-pill px-4"
                      >
                        Edit Profile
                      </Button>
                    ) : (
                      <>
                        <Button
                          variant="outline-secondary"
                          onClick={() => {
                            setEditMode(false);
                            // Reset form to original values using same mapping as useEffect
                            setFormData({
                              firstName: user.firstName || user.first_name || user.name || '',
                              lastName: user.lastName || user.last_name || '',
                              email: user.email || '',
                              role: user.role || '',
                              createdAt: user.createdAt || user.created_at || ''
                            });
                            setMessage('');
                          }}
                          className="rounded-pill px-4"
                        >
                          Cancel
                        </Button>
                        <Button
                          type="submit"
                          variant="primary"
                          className="rounded-pill px-4 d-flex align-items-center"
                          disabled={saving}
                        >
                          <FaSave className="me-2" />
                          {saving ? 'Saving...' : 'Save Changes'}
                        </Button>
                      </>
                    )}
                  </div>
                </Form>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      </Container>
    </Layout>
  );
};

export default Profile;