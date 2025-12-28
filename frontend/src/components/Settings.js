import React, { useState } from 'react';
import { Container, Row, Col, Card, Form, Button, Alert, Tab, Nav } from 'react-bootstrap';
import Layout from './Layout';
import { FaCog, FaBell, FaLock, FaPalette, FaSave } from 'react-icons/fa';

const Settings = () => {
  const [activeTab, setActiveTab] = useState('profile');
  const [message, setMessage] = useState('');
  const [messageType, setMessageType] = useState('info');
  
  // Mock user settings state
  const [settings, setSettings] = useState({
    // Profile settings
    firstName: 'John',
    lastName: 'Doe',
    email: 'john.doe@example.com',
    bio: 'Software developer with 5+ years of experience.',
    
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

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setSettings({
      ...settings,
      [name]: type === 'checkbox' ? checked : value
    });
  };

  const handleSave = (e) => {
    e.preventDefault();
    setMessage('Settings saved successfully!');
    setMessageType('success');
    
    // Clear message after 3 seconds
    setTimeout(() => {
      setMessage('');
    }, 3000);
  };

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
              <Alert variant={messageType} className="rounded-3">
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
                              />
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                            >
                              <FaSave className="me-2" />
                              Save Profile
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
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                            >
                              <FaSave className="me-2" />
                              Save Preferences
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
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                            >
                              <FaSave className="me-2" />
                              Save Privacy Settings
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
                            </Form.Group>
                            <Button
                              type="submit"
                              variant="primary"
                              className="rounded-pill d-flex align-items-center"
                            >
                              <FaSave className="me-2" />
                              Save Appearance
                            </Button>
                          </Form>
                        </Tab.Pane>
                      </Tab.Content>
                    </Col>
                  </Row>
                </Tab.Container>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      </Container>
    </Layout>
  );
};

export default Settings;