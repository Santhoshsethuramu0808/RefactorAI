import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import Editor from '@monaco-editor/react';
import { Row, Col, Form, Button, Card, Alert, ProgressBar } from 'react-bootstrap';

import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { useOffline } from '../hooks/useOffline';
import { FaCode, FaUpload, FaSave, FaPaperPlane, FaCloud } from 'react-icons/fa';
import { reviewAPI } from '../services/api';

const CodeEditor = () => {
  const [code, setCode] = useState('// Write your code here');
  const [title, setTitle] = useState('');
  const [language, setLanguage] = useState('javascript');
  const [reviewType, setReviewType] = useState('quick');
  const [isDraft, setIsDraft] = useState(false);
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [progress, setProgress] = useState(0);
  const fileInputRef = useRef();
  const navigate = useNavigate();
  const { addNotification } = useNotifications();
  const { isOnline, saveCodeSubmission } = useOffline();

  const languages = [
    { value: 'javascript', label: 'JavaScript' },
    { value: 'python', label: 'Python' },
    { value: 'java', label: 'Java' },
    { value: 'cpp', label: 'C/C++' },
    { value: 'php', label: 'PHP' },
    { value: 'html', label: 'HTML' },
    { value: 'css', label: 'CSS' },
    { value: 'sql', label: 'SQL' }
  ];

  const reviewTypes = [
    { value: 'quick', label: 'Quick Review' },
    { value: 'deep', label: 'Deep Review' },
    { value: 'security', label: 'Security Review' },
    { value: 'performance', label: 'Performance Review' },
    { value: 'bugfix', label: 'Bug Fix Review' }
  ];

  const handleFileUpload = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      const reader = new FileReader();
      reader.onload = (e) => setCode(e.target.result);
      reader.readAsText(selectedFile);
    }
  };

  const handleSubmit = async () => {
    if (!title.trim()) {
      setError('Please enter a title');
      addNotification('Please enter a title', 'danger');
      return;
    }

    setLoading(true);
    setError('');
    setProgress(10);

    if (isOnline) {
      // Online mode - submit to server
      try {
        // Prepare data for submission - note that we're using the format expected by backend
        const codeData = {
          code: code,
          language: language,
          review_type: reviewType,
          filename: file ? file.name : `${title.replace(/\s+/g, '_').toLowerCase()}.${language.substring(0, 3)}`
        };

        setProgress(30);

        // Submit code for review
        const submitRes = await reviewAPI.submitCode(codeData);
        const submissionId = submitRes.data.submission_id;

        if (!submissionId) {
          throw new Error('Failed to get submission ID');
        }

        setProgress(70);

        // Trigger AI review
        await reviewAPI.triggerReview(submissionId);

        setProgress(100);
        addNotification('Code submitted successfully!', 'success');
        navigate(`/review/${submissionId}`);
      } catch (error) {
        const errorMessage = error.response?.data?.message || error.response?.data?.error || 'Submission failed';
        setError(errorMessage);
        addNotification(errorMessage, 'danger');
        console.error('Submission error:', error);
      }
    } else {
      // Offline mode - save to local storage
      try {
        const offlineSubmission = saveCodeSubmission({
          title,
          code,
          language,
          reviewType,
          isDraft,
          file: file ? { name: file.name, type: file.type } : null
        });

        if (offlineSubmission) {
          addNotification('Code saved for offline review. Will sync when online.', 'info');
          // Reset form
          setTitle('');
          setCode('// Write your code here');
          setFile(null);
          if (fileInputRef.current) fileInputRef.current.value = '';
        } else {
          addNotification('Failed to save code offline', 'danger');
        }
      } catch (error) {
        addNotification('Error saving code offline', 'danger');
      }
    }

    setLoading(false);
    setProgress(0);
  };

  const handleSaveDraft = async () => {
    setIsDraft(true);
    await handleSubmit();
  };

  return (
    <Layout>
      <div className="mb-4">
        <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center mb-3">
          <div>
            <h2 className="display-6 fw-bold mb-2">
              <FaCode className="me-2 text-primary" />
              Advanced Code Editor
            </h2>
            <p className="text-muted mb-0">Write or paste your code for AI-powered review and analysis</p>
          </div>
          <div className="d-flex align-items-center gap-3 mt-2 mt-md-0">
            <div className="d-flex align-items-center bg-light rounded-pill px-3 py-2">
              <FaCloud className={`me-2 ${isOnline ? 'text-success' : 'text-warning'}`} />
              <span className={`fw-semibold ${isOnline ? 'text-success' : 'text-warning'}`}>
                {isOnline ? 'Online' : 'Offline'}
              </span>
            </div>
            <div className="d-flex align-items-center">
              <div className="bg-primary bg-opacity-10 rounded-circle p-2 me-2">
                <FaCode className="text-primary" />
              </div>
              <span className="text-muted">{language ? language.toUpperCase() : 'N/A'}</span>
            </div>
          </div>
        </div>
      </div>

      <Row className="g-4">
        <Col lg={4}>
          {/* Submission Details Card */}
          <Card className="border-0 shadow-sm mb-4 h-100">
            <Card.Header className="border-bottom-0 bg-transparent pb-0">
              <div className="d-flex align-items-center">
                <div className="bg-primary bg-opacity-10 rounded-circle p-2 me-3">
                  <FaPaperPlane className="text-primary" />
                </div>
                <h5 className="mb-0">Submission Details</h5>
              </div>
            </Card.Header>
            <Card.Body>
              {error && (
                <Alert variant="danger" className="rounded-3">
                  <div className="d-flex align-items-center">
                    <div className="bg-danger bg-opacity-10 rounded-circle p-2 me-2">
                      <span className="text-danger">!</span>
                    </div>
                    {error}
                  </div>
                </Alert>
              )}

              <Form.Group className="mb-4">
                <Form.Label className="fw-semibold">Submission Title</Form.Label>
                <Form.Control
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Enter a descriptive title for your code"
                  disabled={loading}
                  className="rounded-3"
                />
              </Form.Group>

              <Form.Group className="mb-4">
                <Form.Label className="fw-semibold">Language</Form.Label>
                <Form.Select value={language} onChange={(e) => setLanguage(e.target.value)} disabled={loading} className="rounded-3">
                  {languages.map(lang => (
                    <option key={lang.value} value={lang.value}>{lang.label}</option>
                  ))}
                </Form.Select>
              </Form.Group>

              <Form.Group className="mb-4">
                <Form.Label className="fw-semibold">Review Type</Form.Label>
                <Form.Select value={reviewType} onChange={(e) => setReviewType(e.target.value)} disabled={loading} className="rounded-3">
                  {reviewTypes.map(type => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </Form.Select>
              </Form.Group>

              <Form.Group className="mb-4">
                <Form.Label className="fw-semibold">
                  <FaUpload className="me-2" />
                  Upload File (optional)
                </Form.Label>
                <Form.Control
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileUpload}
                  accept=".py,.java,.cpp,.js,.html,.css,.sql,.ts,.tsx,.jsx"
                  disabled={loading}
                  className="rounded-3"
                />
              </Form.Group>

              <div className="d-grid gap-3">
                <Button
                  variant="primary"
                  onClick={handleSubmit}
                  disabled={loading}
                  className="rounded-pill py-3 d-flex align-items-center justify-content-center"
                >
                  <FaPaperPlane className="me-2" />
                  {loading ? (
                    <>
                      <span className="spinner-border spinner-border-sm me-2" role="status"></span>
                      Submitting...
                    </>
                  ) : (
                    'Submit for AI Review'
                  )}
                </Button>
                <Button
                  variant="outline-secondary"
                  onClick={handleSaveDraft}
                  disabled={loading}
                  className="rounded-pill py-3 d-flex align-items-center justify-content-center"
                >
                  <FaSave className="me-2" />
                  Save as Draft
                </Button>
              </div>

              {loading && (
                <div className="mt-4">
                  <div className="d-flex justify-content-between mb-2">
                    <small className="text-muted">Processing your code...</small>
                    <small className="text-muted">{progress}%</small>
                  </div>
                  <ProgressBar now={progress} className="rounded-pill" style={{ height: '8px' }} />
                </div>
              )}
            </Card.Body>
          </Card>

          {/* Guidelines Card */}
          <Card className="border-0 shadow-sm">
            <Card.Header className="border-bottom-0 bg-transparent pb-0">
              <div className="d-flex align-items-center">
                <div className="bg-info bg-opacity-10 rounded-circle p-2 me-3">
                  <FaCode className="text-info" />
                </div>
                <h5 className="mb-0">Best Practices</h5>
              </div>
            </Card.Header>
            <Card.Body>
              <ul className="list-group list-group-flush mb-0">
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Keep your code clean and well-structured</div>
                  </div>
                </li>
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Use proper indentation and naming conventions</div>
                  </div>
                </li>
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Include comments for complex logic</div>
                  </div>
                </li>
                <li className="list-group-item border-0 px-0">
                  <div className="d-flex">
                    <div className="bg-success bg-opacity-10 rounded-circle p-1 me-3">
                      <span className="text-success">✓</span>
                    </div>
                    <div>Choose the appropriate review type</div>
                  </div>
                </li>
              </ul>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={8}>
          <Card className="border-0 shadow-sm h-100">
            <Card.Header className="border-bottom-0 bg-transparent pb-0 d-flex justify-content-between align-items-center">
              <div className="d-flex align-items-center">
                <div className="bg-warning bg-opacity-10 rounded-circle p-2 me-3">
                  <FaCode className="text-warning" />
                </div>
                <h5 className="mb-0">Advanced Code Editor</h5>
              </div>
              <div className="d-flex align-items-center">
                <span className="badge bg-primary bg-opacity-10 text-primary">
                  {language ? language.toUpperCase() : 'N/A'}
                </span>
              </div>
            </Card.Header>
            <Card.Body className="p-0" style={{ height: '650px' }}>
              <Editor
                height="100%"
                language={language}
                value={code}
                onChange={(value) => setCode(value || '')}
                theme={document.documentElement.getAttribute('data-theme') === 'light' ? 'vs' : 'vs-dark'}
                options={{
                  minimap: { enabled: true },
                  fontSize: 14,
                  wordWrap: 'on',
                  automaticLayout: true,
                  scrollBeyondLastLine: false,
                  smoothScrolling: true,
                  autoIndent: 'full',
                  formatOnPaste: true,
                  formatOnType: true,
                  tabSize: 2,
                  insertSpaces: true,
                  autoClosingBrackets: 'always',
                  autoClosingQuotes: 'always',
                  colorDecorators: true,
                  folding: true,
                  renderLineHighlight: 'all',
                  suggestOnTriggerCharacters: true,
                  quickSuggestions: true,
                  fontFamily: 'Fira Code, Consolas, monospace',
                  fontLigatures: true,
                  lineNumbers: 'on',
                  glyphMargin: true,
                  roundedSelection: true,
                  readOnly: false,
                }}
              />
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default CodeEditor;
