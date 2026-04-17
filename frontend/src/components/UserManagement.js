import React, { useState, useEffect } from 'react';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { adminAPI } from '../services/api';
import { Row, Col, Card, Button, Table, Badge, Modal, Form, Alert } from 'react-bootstrap';
import { FaUsers, FaEdit, FaTrash, FaUser, FaSync } from 'react-icons/fa';

const UserManagement = () => {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [formData, setFormData] = useState({ isActive: true, role: 'user', firstName: '', lastName: '' });
  const [error, setError] = useState('');
  const { addNotification } = useNotifications();

  const fetchUsers = React.useCallback(async () => {
    try {
      const res = await adminAPI.getUsers();
      setUsers(res.data.users);
    } catch (error) {
      console.error('Error fetching users:', error);
      addNotification('Error fetching users', 'danger');
    }
    setLoading(false);
  }, [addNotification]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const handleEdit = (user) => {
    setSelectedUser(user);
    setFormData({
      is_active: user.is_active,
      role: user.role,
      first_name: user.first_name || '',
      last_name: user.last_name || ''
    });
    setShowModal(true);
  };

  const handleSave = async () => {
    try {
      await adminAPI.updateUser(selectedUser.id, formData);
      setShowModal(false);
      fetchUsers();
      addNotification('User updated successfully', 'success');
    } catch (error) {
      const errorMessage = error.response?.data?.error || error.response?.data?.message || 'Failed to update user';
      setError(errorMessage);
      addNotification(errorMessage, 'danger');
    }
  };

  const handleDelete = async (userId) => {
    if (window.confirm('Are you sure you want to delete this user? This action cannot be undone.')) {
      try {
        await adminAPI.deleteUser(userId);
        fetchUsers();
        addNotification('User deleted successfully', 'success');
      } catch (error) {
        const errorMessage = error.response?.data?.error || error.response?.data?.message || 'Failed to delete user';
        addNotification(errorMessage, 'danger');
      }
    }
  };

  return (
    <Layout>
      <div className="mb-4">
        <h2><FaUsers className="me-2" />User Management</h2>
        <p className="text-muted">Manage user accounts, roles, and access</p>
      </div>

      {error && <Alert variant="danger">{error}</Alert>}

      <Row>
        <Col>
          <Card>
            <Card.Header className="d-flex justify-content-between align-items-center">
              <h5>All Users</h5>
              <Button variant="outline-primary" onClick={fetchUsers}>
                <FaSync className="me-2" />Refresh
              </Button>
            </Card.Header>
            <Card.Body>
              {loading ? (
                <p>Loading users...</p>
              ) : users.length === 0 ? (
                <p>No users found</p>
              ) : (
                <Table striped bordered hover responsive>
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Email</th>
                      <th>Role</th>
                      <th>Status</th>
                      <th>Joined</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.map((user) => (
                      <tr key={user.id}>
                        <td>
                          <FaUser className="me-2" />
                          {user.first_name} {user.last_name}
                        </td>
                        <td>{user.email}</td>
                        <td>
                          <Badge bg={user.role === 'admin' ? 'danger' : 'primary'}>
                            {user.role}
                          </Badge>
                        </td>
                        <td>
                          <Badge bg={user.is_active ? 'success' : 'secondary'}>
                            {user.is_active ? 'Active' : 'Inactive'}
                          </Badge>
                        </td>
                        <td>{new Date(user.created_at).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })}</td>
                        <td>
                          <Button
                            variant="outline-primary"
                            size="sm"
                            className="me-2"
                            onClick={() => handleEdit(user)}
                          >
                            <FaEdit className="me-1" /> Edit
                          </Button>
                          <Button
                            variant="outline-danger"
                            size="sm"
                            onClick={() => handleDelete(user.id)}
                          >
                            <FaTrash className="me-1" /> Delete
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Modal show={showModal} onHide={() => setShowModal(false)}>
        <Modal.Header closeButton>
          <Modal.Title>Edit User</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form>
            <Form.Group className="mb-3">
              <Form.Label>First Name</Form.Label>
              <Form.Control
                type="text"
                value={formData.first_name}
                onChange={(e) => setFormData({ ...formData, first_name: e.target.value })}
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Last Name</Form.Label>
              <Form.Control
                type="text"
                value={formData.last_name}
                onChange={(e) => setFormData({ ...formData, last_name: e.target.value })}
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Role</Form.Label>
              <Form.Select
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
              >
                <option value="user">User</option>
                <option value="admin">Admin</option>
              </Form.Select>
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Check
                type="checkbox"
                label="Active"
                checked={formData.is_active}
                onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
              />
            </Form.Group>
          </Form>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowModal(false)}>
            Cancel
          </Button>
          <Button variant="primary" onClick={handleSave}>
            Save Changes
          </Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default UserManagement;