import React, { useState, useEffect, useCallback } from 'react';
import { Form, Button, Spinner, Badge } from 'react-bootstrap';
import {
  FaComment, FaCheck, FaUndo, FaTrash, FaEdit, FaUser
} from 'react-icons/fa';
import { commentsAPI } from '../services/api';
import { useAuth } from '../contexts/AuthContext';

const ReviewComments = ({ reviewId }) => {
  const { user } = useAuth();
  const [comments, setComments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [text, setText] = useState('');
  const [lineNumber, setLineNumber] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [editText, setEditText] = useState('');
  const [error, setError] = useState('');

  const fetchComments = useCallback(async () => {
    if (!reviewId) return;
    setLoading(true);
    try {
      const res = await commentsAPI.list(reviewId);
      setComments(res.data || []);
    } catch {
      setError('Failed to load comments');
    } finally {
      setLoading(false);
    }
  }, [reviewId]);

  useEffect(() => { fetchComments(); }, [fetchComments]);

  const handleAdd = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setSubmitting(true);
    setError('');
    try {
      const payload = { text: text.trim() };
      const ln = parseInt(lineNumber);
      if (lineNumber && !isNaN(ln) && ln > 0) payload.line_number = ln;
      const res = await commentsAPI.create(reviewId, payload);
      setComments(prev => [...prev, res.data]);
      setText('');
      setLineNumber('');
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to add comment');
    } finally {
      setSubmitting(false);
    }
  };

  const handleResolve = async (comment) => {
    try {
      const res = await commentsAPI.resolve(reviewId, comment.id, !comment.is_resolved);
      setComments(prev => prev.map(c => c.id === comment.id ? res.data : c));
    } catch {
      setError('Failed to update comment');
    }
  };

  const handleDelete = async (id) => {
    try {
      await commentsAPI.delete(reviewId, id);
      setComments(prev => prev.filter(c => c.id !== id));
    } catch {
      setError('Failed to delete comment');
    }
  };

  const startEdit = (c) => {
    setEditingId(c.id);
    setEditText(c.text);
  };

  const submitEdit = async (id) => {
    if (!editText.trim()) return;
    try {
      const res = await commentsAPI.update(reviewId, id, { text: editText.trim() });
      setComments(prev => prev.map(c => c.id === id ? res.data : c));
      setEditingId(null);
      setEditText('');
    } catch {
      setError('Failed to update comment');
    }
  };

  const resolved = comments.filter(c => c.is_resolved).length;
  const open = comments.length - resolved;

  return (
    <div className="paas-card mt-4 border-0">
      {/* Header */}
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h5 className="fw-bold mb-0 d-flex align-items-center gap-2">
          <FaComment style={{ color: 'var(--primary)' }} />
          Comments
          {comments.length > 0 && (
            <span style={{ display: 'flex', gap: '6px' }}>
              {open > 0 && <Badge bg="warning" text="dark">{open} open</Badge>}
              {resolved > 0 && <Badge bg="success">{resolved} resolved</Badge>}
            </span>
          )}
        </h5>
      </div>

      {error && (
        <div className="alert alert-danger py-2 mb-3" style={{ fontSize: '0.85rem' }}>
          {error}
        </div>
      )}

      {/* Comment List */}
      {loading ? (
        <div className="text-center py-3"><Spinner animation="border" size="sm" /></div>
      ) : comments.length === 0 ? (
        <p className="text-muted small text-center py-3">No comments yet. Be the first to comment.</p>
      ) : (
        <div className="d-flex flex-column gap-3 mb-4">
          {comments.map(c => (
            <div
              key={c.id}
              style={{
                borderLeft: `3px solid ${c.is_resolved ? 'var(--success)' : 'var(--primary)'}`,
                paddingLeft: '12px',
                opacity: c.is_resolved ? 0.65 : 1,
              }}
            >
              <div className="d-flex justify-content-between align-items-start gap-2 flex-wrap">
                <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                  <FaUser size={10} className="me-1" />
                  <strong>{c.author_name}</strong>
                  {c.line_number && (
                    <span className="ms-2">
                      <code style={{ fontSize: '0.75rem', background: 'var(--surface-high, rgba(99,102,241,0.1))', padding: '1px 5px', borderRadius: '4px' }}>
                        Line {c.line_number}
                      </code>
                    </span>
                  )}
                  <span className="ms-2">{new Date(c.created_at).toLocaleString()}</span>
                </div>
                <div className="d-flex gap-1">
                  <button
                    title={c.is_resolved ? 'Reopen' : 'Mark resolved'}
                    onClick={() => handleResolve(c)}
                    style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: c.is_resolved ? 'var(--success)' : 'var(--text-muted)', padding: '2px 4px' }}
                  >
                    {c.is_resolved ? <FaUndo size={11} /> : <FaCheck size={11} />}
                  </button>
                  {user && c.user_id === user?.id && (
                    <>
                      <button
                        title="Edit"
                        onClick={() => startEdit(c)}
                        style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--text-muted)', padding: '2px 4px' }}
                      >
                        <FaEdit size={11} />
                      </button>
                      <button
                        title="Delete"
                        onClick={() => handleDelete(c.id)}
                        style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--danger)', padding: '2px 4px' }}
                      >
                        <FaTrash size={11} />
                      </button>
                    </>
                  )}
                </div>
              </div>

              {editingId === c.id ? (
                <div className="mt-2 d-flex gap-2">
                  <Form.Control
                    size="sm"
                    as="textarea"
                    rows={2}
                    value={editText}
                    onChange={e => setEditText(e.target.value)}
                    className="paas-input"
                  />
                  <div className="d-flex flex-column gap-1">
                    <Button size="sm" className="paas-btn-primary" onClick={() => submitEdit(c.id)}>Save</Button>
                    <Button size="sm" variant="ghost" onClick={() => setEditingId(null)}>Cancel</Button>
                  </div>
                </div>
              ) : (
                <p className="mb-0 mt-1" style={{ fontSize: '0.88rem', color: 'var(--text-primary)' }}>
                  {c.text}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Add Comment Form */}
      <Form onSubmit={handleAdd}>
        <div className="d-flex gap-2 mb-2">
          <Form.Control
            className="paas-input"
            as="textarea"
            rows={2}
            placeholder="Add a comment..."
            value={text}
            onChange={e => setText(e.target.value)}
            disabled={submitting}
            style={{ resize: 'none', fontSize: '0.88rem' }}
          />
        </div>
        <div className="d-flex gap-2 align-items-center">
          <Form.Control
            className="paas-input"
            type="number"
            min="1"
            max="99999"
            placeholder="Line # (optional)"
            value={lineNumber}
            onChange={e => setLineNumber(e.target.value)}
            disabled={submitting}
            style={{ width: '160px', fontSize: '0.82rem' }}
          />
          <Button
            type="submit"
            size="sm"
            className="paas-btn-primary"
            disabled={submitting || !text.trim()}
          >
            {submitting ? <Spinner animation="border" size="sm" /> : <><FaComment className="me-1" size={11} />Comment</>}
          </Button>
        </div>
      </Form>
    </div>
  );
};

export default ReviewComments;
