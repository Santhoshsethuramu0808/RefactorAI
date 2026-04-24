import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import api, { reviewAPI } from '../services/api';
import { Row, Col, Card, Button, Form } from 'react-bootstrap';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import { FaRobot, FaPaperPlane, FaCode, FaTrash, FaHistory } from 'react-icons/fa';

const STORAGE_KEY = 'ai_chat_history';
const MAX_STORED = 50; // keep last 50 messages in localStorage

// Inline code block style used by ReactMarkdown
const markdownComponents = {
  code({ inline, className, children, ...props }) {
    return inline ? (
      <code
        style={{
          background: 'var(--surface-container-highest)',
          padding: '1px 5px',
          borderRadius: '4px',
          fontSize: '0.88em',
          fontFamily: 'monospace',
        }}
        {...props}
      >
        {children}
      </code>
    ) : (
      <pre
        style={{
          background: 'var(--surface-code)',
          color: 'var(--code-text)',
          padding: '12px',
          borderRadius: '8px',
          overflowX: 'auto',
          fontSize: '0.85em',
          margin: '8px 0 0',
        }}
      >
        <code className={className} {...props}>{children}</code>
      </pre>
    );
  },
  p({ children }) {
    return <p style={{ margin: '0 0 6px' }}>{children}</p>;
  },
};

const Chat = () => {
  const [messages, setMessages] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    } catch {
      return [];
    }
  });
  const [inputMessage, setInputMessage] = useState('');
  const [codeContext, setCodeContext] = useState('');
  const [reviewContext, setReviewContext] = useState('');
  const [loading, setLoading] = useState(false);
  const { addNotification } = useNotifications();
  const bottomRef = useRef(null);

  // Build review context from last 5 completed reviews on mount
  useEffect(() => {
    reviewAPI.getSubmissions(1, 10).then(res => {
      const completed = (res.data.submissions || [])
        .filter(s => s.status === 'completed')
        .slice(0, 5);
      if (!completed.length) return;
      const summary = completed.map((s, i) => {
        const sc = s.scorecard || {};
        const vals = Object.values(sc).filter(v => typeof v === 'number' && v > 0);
        const avg = vals.length ? Math.round(vals.reduce((a, v) => a + v, 0) / vals.length) : null;
        return `${i + 1}. ${s.filename} (${s.language}, ${s.review_type})${avg ? ` — score ${avg}/100` : ''}`;
      }).join('\n');
      setReviewContext(`User's recent reviews:\n${summary}`);
    }).catch(() => {/* silently ignore */});
  }, []);

  // Persist messages to localStorage whenever they change
  useEffect(() => {
    const toStore = messages.slice(-MAX_STORED);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(toStore));
  }, [messages]);

  // Auto-scroll to latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || loading) return;

    const userMessage = { type: 'user', content: inputMessage, codeContext, ts: Date.now() };
    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setLoading(true);

    try {
      const res = await api.post('/reviews/chat', {
        message: inputMessage,
        code_context: codeContext,
        review_context: reviewContext,
      });
      setMessages(prev => [...prev, { type: 'ai', content: res.data.response, ts: Date.now() }]);
    } catch {
      setMessages(prev => [...prev, {
        type: 'ai',
        content: 'Sorry, I encountered an error. Please try again.',
        ts: Date.now(),
      }]);
      addNotification('Failed to get response from AI', 'danger');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const clearHistory = () => {
    setMessages([]);
    localStorage.removeItem(STORAGE_KEY);
  };

  return (
    <Layout>
      <div className="mb-4 d-flex justify-content-between align-items-center">
        <div>
          <h2><FaRobot className="me-2" />AI Assistant</h2>
          <p className="text-muted mb-0">Ask questions about programming, debugging, or get help with your code</p>
        </div>
        {messages.length > 0 && (
          <Button variant="outline-danger" size="sm" onClick={clearHistory} title="Clear chat history">
            <FaTrash className="me-1" />Clear history
          </Button>
        )}
      </div>

      <Row>
        <Col lg={4}>
          <Card className="mb-4">
            <Card.Header>
              <h5 className="mb-0"><FaCode className="me-2" />Code Context (Optional)</h5>
            </Card.Header>
            <Card.Body>
              <Form.Group>
                <Form.Label className="text-muted small">Paste your code here for context:</Form.Label>
                <Form.Control
                  as="textarea"
                  rows={10}
                  value={codeContext}
                  onChange={(e) => setCodeContext(e.target.value)}
                  placeholder="Paste your code here to give the AI context about what you're working on..."
                  style={{ fontFamily: 'monospace', fontSize: '0.83rem' }}
                />
              </Form.Group>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={8}>
          <Card>
            <Card.Header className="d-flex align-items-center justify-content-between">
              <h5 className="mb-0">Chat with AI Assistant</h5>
              {reviewContext && (
                <span style={{ fontSize: '0.75rem', color: 'var(--success)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <FaHistory size={11} /> Review history loaded
                </span>
              )}
            </Card.Header>
            <Card.Body className="d-flex flex-column" style={{ height: '600px' }}>
              {/* Message list */}
              <div className="flex-grow-1 overflow-auto mb-3" style={{ maxHeight: '480px' }}>
                {messages.length === 0 ? (
                  <div className="text-center text-muted mt-5">
                    <FaRobot style={{ fontSize: '2.5rem', marginBottom: '12px', opacity: 0.4 }} />
                    <p className="mb-1">Start a conversation with the AI assistant!</p>
                    <p className="small">Ask about programming concepts, debugging help, or code improvements.</p>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: '4px 2px' }}>
                    {messages.map((message, index) => (
                      <div
                        key={index}
                        style={{
                          display: 'flex',
                          justifyContent: message.type === 'user' ? 'flex-end' : 'flex-start',
                        }}
                      >
                        <div
                          style={{
                            maxWidth: '85%',
                            background: message.type === 'user'
                              ? 'var(--primary)'
                              : 'var(--surface-container-high)',
                            color: message.type === 'user' ? 'var(--surface)' : 'var(--text-primary)',
                            border: message.type === 'ai' ? '1px solid var(--outline-variant)' : 'none',
                            borderRadius: message.type === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                            padding: '10px 14px',
                          }}
                        >
                          <div style={{ fontSize: '0.72rem', opacity: 0.6, marginBottom: '4px', fontWeight: 600 }}>
                            {message.type === 'user' ? 'You' : 'AI Assistant'}
                          </div>
                          {message.type === 'ai' ? (
                            <ReactMarkdown
                              remarkPlugins={[remarkGfm]}
                              components={markdownComponents}
                            >
                              {message.content}
                            </ReactMarkdown>
                          ) : (
                            <div style={{ whiteSpace: 'pre-wrap' }}>{message.content}</div>
                          )}
                          {message.codeContext && (
                            <div className="mt-2">
                              <small style={{ opacity: 0.6 }}><FaCode className="me-1" />Code context provided</small>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                    {loading && (
                      <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
                        <div style={{
                          background: 'var(--surface-container-high)',
                          border: '1px solid var(--outline-variant)',
                          borderRadius: '16px 16px 16px 4px',
                          padding: '10px 16px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '8px',
                          color: 'var(--text-muted)',
                        }}>
                          <div className="spinner-border spinner-border-sm" role="status">
                            <span className="visually-hidden">Loading…</span>
                          </div>
                          <span style={{ fontSize: '0.85rem' }}>AI is thinking…</span>
                        </div>
                      </div>
                    )}
                    <div ref={bottomRef} />
                  </div>
                )}
              </div>

              {/* Input */}
              <Form onSubmit={(e) => { e.preventDefault(); handleSendMessage(); }}>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <Form.Control
                    as="textarea"
                    rows={2}
                    placeholder="Ask a question… (Shift+Enter for new line)"
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyDown={handleKeyDown}
                    disabled={loading}
                    style={{ resize: 'none', fontSize: '0.9rem' }}
                  />
                  <Button
                    type="submit"
                    disabled={loading || !inputMessage.trim()}
                    style={{ minWidth: '44px', alignSelf: 'flex-end' }}
                    title="Send message"
                  >
                    <FaPaperPlane />
                  </Button>
                </div>
              </Form>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default Chat;
