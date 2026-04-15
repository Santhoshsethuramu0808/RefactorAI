import React, { useState } from 'react';
import api from '../services/api';
import { Row, Col, Card, Button, Form, ListGroup } from 'react-bootstrap';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { FaRobot, FaPaperPlane, FaCode } from 'react-icons/fa';

const Chat = () => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [codeContext, setCodeContext] = useState('');
  const [loading, setLoading] = useState(false);
  const { addNotification } = useNotifications();

  const handleSendMessage = async () => {
    if (!inputMessage.trim()) return;

    const userMessage = { type: 'user', content: inputMessage, codeContext };
    setMessages(prev => [...prev, userMessage]);
    setLoading(true);

    try {
      const res = await api.post('/reviews/chat', {
        message: inputMessage,
        code_context: codeContext
      });

      const aiMessage = { type: 'ai', content: res.data.response };
      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      const errorMessage = {
        type: 'ai',
        content: 'Sorry, I encountered an error. Please try again.'
      };
      setMessages(prev => [...prev, errorMessage]);
      addNotification('Failed to get response from AI', 'danger');
    }

    setInputMessage('');
    setLoading(false);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  return (
    <Layout>
      <div className="mb-4">
        <h2><FaRobot className="me-2" />AI Assistant</h2>
        <p className="text-muted">Ask questions about programming, debugging, or get help with your code</p>
      </div>

      <Row>
        <Col lg={4}>
          <Card className="mb-4">
            <Card.Header>
              <h5><FaCode className="me-2" />Code Context (Optional)</h5>
            </Card.Header>
            <Card.Body>
              <Form.Group>
                <Form.Label>Paste your code here for context:</Form.Label>
                <Form.Control
                  as="textarea"
                  rows={10}
                  value={codeContext}
                  onChange={(e) => setCodeContext(e.target.value)}
                  placeholder="Paste your code here to give the AI context about what you're working on..."
                />
              </Form.Group>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={8}>
          <Card>
            <Card.Header>
              <h5>Chat with AI Assistant</h5>
            </Card.Header>
            <Card.Body className="d-flex flex-column" style={{ height: '600px' }}>
              <div className="flex-grow-1 overflow-auto mb-3" style={{ maxHeight: '450px' }}>
                {messages.length === 0 ? (
                  <div className="text-center text-muted mt-5">
                    <FaRobot className="fs-1 mb-3" />
                    <p>Start a conversation with the AI assistant!</p>
                    <p>Ask about programming concepts, debugging help, or code improvements.</p>
                  </div>
                ) : (
                  <ListGroup variant="flush">
                    {messages.map((message, index) => (
                      <ListGroup.Item
                        key={index}
                        className={`py-3 ${message.type === 'user' ? 'text-end' : ''}`}
                      >
                        <div
                          className="d-inline-block p-3 rounded"
                          style={{
                            maxWidth: '85%',
                            background: message.type === 'user' ? 'var(--primary)' : 'var(--surface-container-high)',
                            color: message.type === 'user' ? 'var(--surface)' : 'var(--text-primary)',
                            border: message.type === 'ai' ? '1px solid var(--outline-variant)' : 'none',
                          }}
                        >
                          <div className="d-flex align-items-center mb-1">
                            <strong>{message.type === 'user' ? 'You' : 'AI Assistant'}</strong>
                          </div>
                          <div style={{ whiteSpace: 'pre-wrap' }}>{message.content}</div>
                          {message.codeContext && (
                            <div className="mt-2">
                              <small className="text-muted"><FaCode className="me-1" />Code context provided</small>
                            </div>
                          )}
                        </div>
                      </ListGroup.Item>
                    ))}
                  </ListGroup>
                )}
                {loading && (
                  <div className="text-center py-2">
                    <div className="spinner-border spinner-border-sm" role="status">
                      <span className="visually-hidden">Loading...</span>
                    </div>
                    <span className="ms-2">AI is thinking...</span>
                  </div>
                )}
              </div>

              <Form onSubmit={(e) => { e.preventDefault(); handleSendMessage(); }}>
                <Form.Group>
                  <Form.Control
                    type="text"
                    placeholder="Ask a question about programming, debugging, or code improvement..."
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyPress={handleKeyPress}
                    disabled={loading}
                    className="py-2"
                  />
                </Form.Group>
                <Button
                  type="submit"
                  className="mt-2 w-100 d-flex align-items-center justify-content-center"
                  disabled={loading || !inputMessage.trim()}
                >
                  <FaPaperPlane className="me-2" />
                  {loading ? 'Sending...' : 'Send Message'}
                </Button>
              </Form>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default Chat;
