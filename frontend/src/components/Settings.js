import React, { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Form, Button, Alert, Tab, Nav, Spinner } from 'react-bootstrap';
import Layout from './Layout';
import { FaCog, FaBell, FaLock, FaPalette, FaSave, FaGithub, FaSync } from 'react-icons/fa';
import { githubAPI } from '../services/api';

const Settings = () => {
  const [activeTab, setActiveTab] = useState('profile');
  const [message, setMessage] = useState('');
  const [messageType, setMessageType] = useState('info');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  // User settings state - initialized with defaults
  const [settings, setSettings] = useState({
    // Profile settings
    firstName: '',
    lastName: '',
    email: '',
    bio: '',

    // Notification settings
    emailNotifications: true,
    pushNotifications: false,
    smsNotifications: false,

    // Privacy settings
    profileVisibility: 'public',
    twoFactorAuth: false,

    // Appearance settings
    theme: 'light',
    language: 'en'
  });

  const [githubToken, setGithubToken] = useState('');
  const [isConnecting, setIsConnecting] = useState(false);

  // Fetch user settings on component mount
  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem('token');
      if (!token) {
        throw new Error('No authentication token found');
      }

      const response = await fetch('/api/auth/profile', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (!response.ok) {
        throw new Error('Failed to fetch settings');
      }

      const data = await response.json();

      // Map backend field names to frontend state
      setSettings({
        firstName: data.first_name || '',
        lastName: data.last_name || '',
        email: data.email || '',
        bio: data.bio || '',
        emailNotifications: data.email_notifications !== undefined ? data.email_notifications : true,
        pushNotifications: data.push_notifications !== undefined ? data.push_notifications : false,
        smsNotifications: data.sms_notifications !== undefined ? data.sms_notifications : false,
        profileVisibility: data.profile_visibility || 'public',
        twoFactorAuth: data.two_factor_auth || false,
        theme: data.theme || 'light',
        language: data.language_preference || 'en'
      });
    } catch (error) {
      console.error('Error fetching settings:', error);
      setMessage('Failed to load settings. Please refresh the page.');
      setMessageType('danger');
    } finally {
      setIsLoading(false);
    }
  };

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setSettings({
      ...settings,
      [name]: type === 'checkbox' ? checked : value
    });
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setIsSaving(true);
    setMessage('');

    try {
      const token = localStorage.getItem('token');
      if (!token) {
        throw new Error('No authentication token found');
      }

      // Map frontend field names to backend field names
      const updateData = {
        first_name: settings.firstName,
        last_name: settings.lastName,
        email: settings.email,
        bio: settings.bio,
        email_notifications: settings.emailNotifications,
        push_notifications: settings.pushNotifications,
        sms_notifications: settings.smsNotifications,
        profile_visibility: settings.profileVisibility,
        two_factor_auth: settings.twoFactorAuth,
        theme: settings.theme,
        language_preference: settings.language
      };

      const response = await fetch('/api/auth/profile', {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(updateData)
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.message || 'Failed to save settings');
      }

      const data = await response.json();

      // Update settings from response
      setSettings(prev => ({
        ...prev,
        firstName: data.user.first_name,
        lastName: data.user.last_name,
        email: data.user.email
      }));

      setMessage('Settings saved successfully!');
      setMessageType('success');

      // Clear message after 3 seconds
      setTimeout(() => {
        setMessage('');
      }, 3000);
    } catch (error) {
      console.error('Error saving settings:', error);
      setMessage(error.message || 'Failed to save settings. Please try again.');
      setMessageType('danger');
    } finally {
      setIsSaving(false);
    }
  };

  const handleGitHubConnect = async (e) => {
    e.preventDefault();
    if (!githubToken) {
      setMessage('Please enter a GitHub token');
      setMessageType('danger');
      return;
    }

    setIsConnecting(true);
    setMessage('');
    try {
      await githubAPI.connect(githubToken);
      setMessage('GitHub connected successfully!');
      setMessageType('success');
      setGithubToken(''); // Clear token for security
    } catch (error) {
      setMessage(error.response?.data?.error || 'Failed to connect GitHub');
      setMessageType('danger');
    } finally {
      setIsConnecting(false);
      // Clear message after 3 seconds
      setTimeout(() => {
        setMessage('');
      }, 3000);
    }
  };

  if (isLoading) {
    return (
      <Layout>
        <Container fluid className="py-4">
          <Row className="justify-content-center">
            <Col lg={10} className="text-center py-5">
              <Spinner animation="border" role="status" variant="primary">
                <span className="visually-hidden">Loading...</span>
              </Spinner>
              <p className="mt-3 text-muted">Loading your settings...</p>
            </Col>
          </Row>
        </Container>
      </Layout>
    );
  }

  return (
    <Layout>
      <Container fluid className="py-4">
        <Row className="justify-content-center">
          <Col lg={10}>
            <div className="mb-4">
              <h2 className="display-6 fw-bold mb-2">
                <FaCog className="me-2 text-primary" /> Account Settings
              </h2>
              <p className="text-muted mb-0">Manage your account preferences and settings</p>
            </div>

            {message && (
              <Alert variant={messageType} className="rounded-3" dismissible onClose={() => setMessage('')}>
                {message}
              </Alert>
            )}

            <Card className="border-0 shadow-sm">
              <Card.Body className="p-0">
                <Tab.Container activeKey={activeTab}>
                  <Row className="g-0">
                    <Col md={3}>
                      <Nav variant="pills" className="flex-column p-3 bg-light rounded-start">
                        <Nav.Item>
                          <Nav.Link
                            eventKey="profile"
                            onClick={() => setActiveTab('profile')}
                            className="rounded-pill mb-2"
                          >
                            <FaCog className="me-2" /> Profile
                          </Nav.Link>
                        </Nav.Item>
                        <Nav.Item>
                          <Nav.Link
                            eventKey="notifications"
                            onClick={() => setActiveTab('notifications')}
                            className="rounded-pill mb-2"
                          >
                            <FaBell className="me-2" /> Notifications
                          </Nav.Link>
                        </Nav.Item>
                        <Nav.Item>
                          <Nav.Link
                            eventKey="privacy"
                            onClick={() => setActiveTab('privacy')}
                            className="rounded-pill mb-2"
                          >
                            <FaLock className="me-2" /> Privacy
                          </Nav.Link>
                        </Nav.Item>
                        <Nav.Item>
                          <Nav.Link
                            eventKey="appearance"
                            onClick={() => setActiveTab('appearance')}
                            className="rounded-pill"
                          >
                            <FaPalette className="me-2" /> Appearance
                          </Nav.Link>
                        </Nav.Item>
                        <Nav.Item>
                          <Nav.Link
                            eventKey="integrations"
                            onClick={() => setActiveTab('integrations')}
                            className="rounded-pill mt-2"
                          >
                            <FaGithub className="me-2" /> Integrations
                          </Nav.Link>
                        </Nav.Item>
                      </Nav>
                    </Col>
                    <Col md={9}>
                      <Tab.Content className="p-4">
                        <Tab.Pane eventKey="profile">
                          <h5 className="mb-4">Profile Information</h5>
                          <Form onSubmit={handleSave}>
                            <Row>
                              <Col md={6}>
                                <Form.Group className="mb-3">
                                  <Form.Label className="fw-semibold">First Name</Form.Label>
                                  <Form.Control
                                    type="text"
                                    name="firstName"
                                    value={settings.firstName}
                                    onChange={handleInputChange}
                                    className="rounded-pill"
                                    required
                                  />
                                </Form.Group>
                              </Col>
                              <Col md={6}>
                                <Form.Group className="mb-3">
                                  <Form.Label className="fw-semibold">Last Name</Form.Label>
                                  <Form.Control
                                    type="text"
                                    name="lastName"
                                    value={settings.lastName}
                                    onChange={handleInputChange}
                                    className="rounded-pill"
                                    required
                                  />
                                </Form.Group>
                              </Col>
                            </Row>
                            <Form.Group className="mb-3">
                              <Form.Label className="fw-semibold">Email Address</Form.Label>
                              <Form.Control
                                type="email"
                                name="email"
                                value={settings.email}
                                onChange={handleInputChange}
                                className="rounded-pill"
                                required
                              />
                            </Form.Group>
                            <Form.Group className="mb-3">
                              <Form.Label className="fw-semibold">Bio</Form.Label>
                              <Form.Control
                                as="textarea"
                                name="bio"
                                value={settings.bio}
                                onChange={handleInputChange}
                                rows={3}
                                className="rounded-3"
                                placeholder="Tell us about yourself..."
                              />
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                              disabled={isSaving}
                            >
                              {isSaving ? (
                                <>
                                  <Spinner as="span" animation="border" size="sm" role="status" aria-hidden="true" className="me-2" />
                                  Saving...
                                </>
                              ) : (
                                <>
                                  <FaSave className="me-2" />
                                  Save Profile
                                </>
                              )}
                            </Button>
                          </Form>
                        </Tab.Pane>

                        <Tab.Pane eventKey="notifications">
                          <h5 className="mb-4">Notification Preferences</h5>
                          <Form onSubmit={handleSave}>
                            <Form.Group className="mb-3">
                              <Form.Check
                                type="switch"
                                id="emailNotifications"
                                name="emailNotifications"
                                checked={settings.emailNotifications}
                                onChange={handleInputChange}
                                label="Email Notifications"
                              />
                              <Form.Text className="text-muted ms-4">
                                Receive email updates about your code reviews and account activity
                              </Form.Text>
                            </Form.Group>
                            <Form.Group className="mb-3">
                              <Form.Check
                                type="switch"
                                id="pushNotifications"
                                name="pushNotifications"
                                checked={settings.pushNotifications}
                                onChange={handleInputChange}
                                label="Push Notifications"
                              />
                              <Form.Text className="text-muted ms-4">
                                Receive push notifications in your browser
                              </Form.Text>
                            </Form.Group>
                            <Form.Group className="mb-3">
                              <Form.Check
                                type="switch"
                                id="smsNotifications"
                                name="smsNotifications"
                                checked={settings.smsNotifications}
                                onChange={handleInputChange}
                                label="SMS Notifications"
                              />
                              <Form.Text className="text-muted ms-4">
                                Receive SMS updates (coming soon)
                              </Form.Text>
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                              disabled={isSaving}
                            >
                              {isSaving ? (
                                <>
                                  <Spinner as="span" animation="border" size="sm" role="status" aria-hidden="true" className="me-2" />
                                  Saving...
                                </>
                              ) : (
                                <>
                                  <FaSave className="me-2" />
                                  Save Preferences
                                </>
                              )}
                            </Button>
                          </Form>
                        </Tab.Pane>

                        <Tab.Pane eventKey="privacy">
                          <h5 className="mb-4">Privacy Settings</h5>
                          <Form onSubmit={handleSave}>
                            <Form.Group className="mb-3">
                              <Form.Label className="fw-semibold">Profile Visibility</Form.Label>
                              <Form.Select
                                name="profileVisibility"
                                value={settings.profileVisibility}
                                onChange={handleInputChange}
                                className="rounded-pill"
                              >
                                <option value="public">Public</option>
                                <option value="private">Private</option>
                                <option value="friends">Friends Only</option>
                              </Form.Select>
                              <Form.Text className="text-muted">
                                Control who can see your profile and activity
                              </Form.Text>
                            </Form.Group>
                            <Form.Group className="mb-3">
                              <Form.Check
                                type="switch"
                                id="twoFactorAuth"
                                name="twoFactorAuth"
                                checked={settings.twoFactorAuth}
                                onChange={handleInputChange}
                                label="Two-Factor Authentication"
                              />
                              <Form.Text className="text-muted ms-4">
                                Add an extra layer of security to your account (coming soon)
                              </Form.Text>
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                              disabled={isSaving}
                            >
                              {isSaving ? (
                                <>
                                  <Spinner as="span" animation="border" size="sm" role="status" aria-hidden="true" className="me-2" />
                                  Saving...
                                </>
                              ) : (
                                <>
                                  <FaSave className="me-2" />
                                  Save Privacy Settings
                                </>
                              )}
                            </Button>
                          </Form>
                        </Tab.Pane>

                        <Tab.Pane eventKey="appearance">
                          <h5 className="mb-4">Appearance Settings</h5>
                          <Form onSubmit={handleSave}>
                            <Form.Group className="mb-3">
                              <Form.Label className="fw-semibold">Theme</Form.Label>
                              <Form.Select
                                name="theme"
                                value={settings.theme}
                                onChange={handleInputChange}
                                className="rounded-pill"
                              >
                                <option value="light">Light</option>
                                <option value="dark">Dark</option>
                                <option value="auto">Auto</option>
                              </Form.Select>
                              <Form.Text className="text-muted">
                                Choose your preferred theme appearance
                              </Form.Text>
                            </Form.Group>
                            <Form.Group className="mb-3">
                              <Form.Label className="fw-semibold">Language</Form.Label>
                              <Form.Select
                                name="language"
                                value={settings.language}
                                onChange={handleInputChange}
                                className="rounded-pill"
                              >
                                <option value="en">English</option>
                                <option value="es">Spanish</option>
                                <option value="fr">French</option>
                                <option value="de">German</option>
                              </Form.Select>
                              <Form.Text className="text-muted">
                                Select your preferred language
                              </Form.Text>
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                              disabled={isSaving}
                            >
                              {isSaving ? (
                                <>
                                  <Spinner as="span" animation="border" size="sm" role="status" aria-hidden="true" className="me-2" />
                                  Saving...
                                </>
                              ) : (
                                <>
                                  <FaSave className="me-2" />
                                  Save Appearance
                                </>
                              )}
                            </Button>
                          </Form>
                        </Tab.Pane>

                        <Tab.Pane eventKey="integrations">
                          <h5 className="mb-4">Integrations</h5>
                          <Card className="border-0 shadow-sm bg-light">
                            <Card.Body>
                              <div className="d-flex align-items-center mb-3">
                                <FaGithub size={32} className="me-3" />
                                <div>
                                  <h6 className="mb-1">GitHub Integration</h6>
                                  <p className="text-muted mb-0 small">Connect to access your repositories</p>
                                </div>
                              </div>
                              <Form onSubmit={handleGitHubConnect}>
                                <Form.Group className="mb-3">
                                  <Form.Label className="fw-semibold">Personal Access Token</Form.Label>
                                  <Form.Control
                                    type="password"
                                    placeholder="ghp_..."
                                    value={githubToken}
                                    onChange={(e) => setGithubToken(e.target.value)}
                                    className="rounded-pill"
                                  />
                                  <Form.Text className="text-muted">
                                    Generate a token with 'repo' scope from GitHub Developer Settings.
                                  </Form.Text>
                                </Form.Group>
                                <Button
                                  type="submit"
                                  variant="dark"
                                  disabled={isConnecting}
                                  className="rounded-pill d-flex align-items-center"
                                >
                                  {isConnecting ? (
                                    <>
                                      <Spinner as="span" animation="border" size="sm" role="status" aria-hidden="true" className="me-2" />
                                      Connecting...
                                    </>
                                  ) : (
                                    <>
                                      <FaGithub className="me-2" />
                                      Connect GitHub
                                    </>
                                  )}
                                </Button>
                              </Form>
                            </Card.Body>
                          </Card>
                        </Tab.Pane>
                      </Tab.Content>
                    </Col>
                  </Row>
                </Tab.Container>
              </Card.Body>
            </Card>

            <div className="text-center mt-4">
              <Button
                variant="outline-secondary"
                size="sm"
                onClick={fetchSettings}
                className="rounded-pill"
              >
                <FaSync className="me-2" />
                Refresh Settings
              </Button>
            </div>
          </Col>
        </Row>
      </Container>
    </Layout>
  );
};

export default Settings;
