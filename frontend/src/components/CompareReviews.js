import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, Row, Col, Form, Badge, Alert } from 'react-bootstrap';
import Layout from './Layout';
import { reviewAPI } from '../services/api';
import { FaBalanceScale, FaArrowUp, FaArrowDown, FaMinus } from 'react-icons/fa';

const SCORE_DIMS = ['overall_score', 'code_quality', 'security', 'performance', 'readability', 'maintainability'];
const DIM_LABELS = {
  overall_score:   'Overall',
  code_quality:    'Code Quality',
  security:        'Security',
  performance:     'Performance',
  readability:     'Readability',
  maintainability: 'Maintainability',
};

const ScoreBar = ({ score, max = 100 }) => {
  const pct = Math.min(100, Math.round((score / max) * 100));
  const color = score >= 80 ? 'var(--success)' : score >= 60 ? 'var(--warning)' : 'var(--danger)';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
      <div style={{ flex: 1, height: '8px', background: 'color-mix(in srgb, var(--outline-variant) 30%, transparent)', borderRadius: '4px', overflow: 'hidden' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: '4px', transition: 'width .4s' }} />
      </div>
      <span style={{ fontSize: '0.85rem', fontWeight: 700, color, minWidth: '36px', textAlign: 'right' }}>{score}</span>
    </div>
  );
};

const Delta = ({ a, b }) => {
  const diff = b - a;
  if (diff === 0) return <span className="text-muted"><FaMinus /></span>;
  if (diff > 0) return <span className="text-success"><FaArrowUp className="me-1" />{diff}</span>;
  return <span className="text-danger"><FaArrowDown className="me-1" />{Math.abs(diff)}</span>;
};

const CompareReviews = () => {
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [idA, setIdA] = useState('');
  const [idB, setIdB] = useState('');
  const [reviewA, setReviewA] = useState(null);
  const [reviewB, setReviewB] = useState(null);
  const [fetchErr, setFetchErr] = useState('');

  const loadSubmissions = useCallback(async () => {
    try {
      const res = await reviewAPI.getSubmissions(1, 100);
      const completed = (res.data.submissions || []).filter(s => s.status === 'completed');
      setSubmissions(completed);
    } catch (_) {
      setFetchErr('Failed to load reviews.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadSubmissions(); }, [loadSubmissions]);

  const fetchReview = useCallback(async (id, setter) => {
    if (!id) { setter(null); return; }
    try {
      const res = await reviewAPI.getSubmission(id);
      // API returns the submission object directly as res.data
      setter(res.data);
    } catch (_) {
      setter(null);
    }
  }, []);

  useEffect(() => { fetchReview(idA, setReviewA); }, [idA, fetchReview]);
  useEffect(() => { fetchReview(idB, setReviewB); }, [idB, fetchReview]);

  // Scorecard lives at review_result.scorecard (backend structure)
  const scoreOf = (review, dim) =>
    review?.review_result?.scorecard?.[dim] ??
    review?.results?.scorecard?.[dim] ??
    review?.scorecard?.[dim] ??
    0;

  const comparison = useMemo(() => {
    if (!reviewA || !reviewB) return null;
    return SCORE_DIMS.map(dim => ({
      dim,
      label: DIM_LABELS[dim],
      a: scoreOf(reviewA, dim),
      b: scoreOf(reviewB, dim),
    }));
  }, [reviewA, reviewB]);

  // Determine which review is the winner (higher overall score)
  const winnerSide = useMemo(() => {
    if (!reviewA || !reviewB) return null;
    const sa = scoreOf(reviewA, 'overall_score');
    const sb = scoreOf(reviewB, 'overall_score');
    if (sa === sb) return null;
    return sa > sb ? 'A' : 'B';
  }, [reviewA, reviewB]);

  const renderSelect = (label, value, onChange, excludeId) => (
    <Form.Group>
      <Form.Label className="fw-semibold">{label}</Form.Label>
      <Form.Select value={value} onChange={e => onChange(e.target.value)}>
        <option value="">— Select a review —</option>
        {submissions
          .filter(s => s.id !== excludeId && s._id !== excludeId)
          .map(s => (
            <option key={s.id || s._id} value={s.id || s._id}>
              {s.title || s.filename || 'Untitled'} · {s.language?.toUpperCase()} · Score: {s.overall_score || s.review_result?.scorecard?.overall_score || s.results?.scorecard?.overall_score || '?'}
            </option>
          ))}
      </Form.Select>
    </Form.Group>
  );

  const reviewCard = (review, label, side) => {
    if (!review) return null;
    const score = scoreOf(review, 'overall_score');
    const color = score >= 80 ? 'var(--success)' : score >= 60 ? 'var(--warning)' : 'var(--danger)';
    const isWinner = winnerSide === side;
    return (
      <Card className="h-100" style={isWinner ? {
        border: '2px solid var(--success)',
        boxShadow: '0 0 0 4px color-mix(in srgb, var(--success) 15%, transparent)',
      } : {}}>
        <Card.Header className="d-flex justify-content-between align-items-center">
          <span className="fw-bold">
            {label}
            {isWinner && <Badge bg="success" className="ms-2" style={{ fontSize: '0.7rem' }}>Winner</Badge>}
          </span>
          <Badge style={{ background: color, color: '#0c1230', fontSize: '1rem', padding: '6px 12px' }}>{score}/100</Badge>
        </Card.Header>
        <Card.Body>
          <p className="text-muted small mb-2"><strong>{review.title || review.filename || 'Untitled'}</strong></p>
          <p className="text-muted small mb-0">
            {review.language?.toUpperCase()} · {review.review_type} ·{' '}
            {review.created_at ? new Date(review.created_at).toLocaleDateString() : ''}
          </p>
          {SCORE_DIMS.map(dim => (
            <div key={dim} className="mt-3">
              <div className="d-flex justify-content-between mb-1">
                <small className="text-muted">{DIM_LABELS[dim]}</small>
              </div>
              <ScoreBar score={scoreOf(review, dim)} />
            </div>
          ))}
        </Card.Body>
      </Card>
    );
  };

  return (
    <Layout>
      <div className="mb-4">
        <h2><FaBalanceScale className="me-2 text-primary" />Compare Reviews</h2>
        <p className="text-muted mb-0">Select two completed reviews to compare their quality scores side by side.</p>
      </div>

      {fetchErr && <Alert variant="danger">{fetchErr}</Alert>}
      {loading && <div className="text-center p-4 text-muted">Loading your reviews…</div>}

      {!loading && submissions.length < 2 && (
        <Alert variant="info">You need at least 2 completed reviews to use the comparison tool.</Alert>
      )}

      {!loading && submissions.length >= 2 && (
        <>
          <Row className="mb-4 g-3">
            <Col md={6}>{renderSelect('Review A (Baseline)', idA, setIdA, idB)}</Col>
            <Col md={6}>{renderSelect('Review B (Comparison)', idB, setIdB, idA)}</Col>
          </Row>

          {reviewA && reviewB && (
            <>
              <Row className="mb-4 g-3">
                <Col md={6}>{reviewCard(reviewA, 'Review A — Baseline', 'A')}</Col>
                <Col md={6}>{reviewCard(reviewB, 'Review B — Comparison', 'B')}</Col>
              </Row>

              {/* Delta table */}
              <Card>
                <Card.Header><h6 className="mb-0">Score Differences (B vs A)</h6></Card.Header>
                <Card.Body className="p-0">
                  <table className="table table-hover mb-0">
                    <thead>
                      <tr>
                        <th>Dimension</th>
                        <th className="text-center">A</th>
                        <th className="text-center">B</th>
                        <th className="text-center">Change</th>
                      </tr>
                    </thead>
                    <tbody>
                      {comparison.map(({ dim, label, a, b }) => (
                        <tr key={dim}>
                          <td className="fw-semibold">{label}</td>
                          <td className="text-center">{a}</td>
                          <td className="text-center">{b}</td>
                          <td className="text-center"><Delta a={a} b={b} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </Card.Body>
              </Card>
            </>
          )}
        </>
      )}
    </Layout>
  );
};

export default CompareReviews;
