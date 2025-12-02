import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import Editor from '@monaco-editor/react';
import axios from 'axios';
import { Row, Col, Form, Button, Card, Alert, ProgressBar, Badge } from 'react-bootstrap';
import { useAuth } from '../contexts/AuthContext';
import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { useOffline } from '../hooks/useOffline';
import { FaCode, FaUpload, FaSave, FaPaperPlane, FaCloud, FaCloudDownloadAlt } from 'react-icons/fa';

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
  const { user } = useAuth(); // Removed unused user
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
        const formData = new FormData();
        formData.append('title', title);
        formData.append('code', code);
        formData.append('language', language);
        formData.append('review_type', reviewType);
        formData.append('is_draft', isDraft.toString());

        if (file) {
          formData.append('file', file);
        }

        setProgress(30);
        const submitRes = await axios.post('/api/reviews/submit', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });

        setProgress(70);
        const submissionId = submitRes.data.submission.id;

        // Perform AI review
        await axios.post(`/api/reviews/review/${submissionId}`);

        setProgress(100);
        addNotification('Code submitted successfully!', 'success');
        navigate(`/review/${submissionId}`);
      } catch (error) {
        const errorMessage = error.response?.data?.message || 'Submission failed';
        setError(errorMessage);
        addNotification(errorMessage, 'danger');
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
      <div className="mb-4 d-flex justify-content-between align-items-center">
        <div>
          <h2><FaCode className="me-2" />Code Editor</h2>
          <p className="text-muted">Write or paste your code for AI-powered review</p>
        </div>
        <div>
          <Badge bg={isOnline ? "success" : "warning"}>
            <FaCloud className={`me-1 ${!isOnline ? 'opacity-50' : ''}`} />
            {isOnline ? 'Online' : 'Offline'}
          </Badge>
        </div>
      </div>

      <Row>
        <Col lg={4}>
          <Card className="mb-4">
            <Card.Header>
              <h5>Submission Details</h5>
            </Card.Header>
            <Card.Body>
              {error && <Alert variant="danger">{error}</Alert>}

              <Form.Group className="mb-3">
                <Form.Label>Submission Title</Form.Label>
                <Form.Control
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Enter submission title"
                  disabled={loading}
                />
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label>Language</Form.Label>
                <Form.Select value={language} onChange={(e) => setLanguage(e.target.value)} disabled={loading}>
                  {languages.map(lang => (
                    <option key={lang.value} value={lang.value}>{lang.label}</option>
                  ))}
                </Form.Select>
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label>Review Type</Form.Label>
                <Form.Select value={reviewType} onChange={(e) => setReviewType(e.target.value)} disabled={loading}>
                  {reviewTypes.map(type => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </Form.Select>
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label><FaUpload className="me-1" /> Upload File (optional)</Form.Label>
                <Form.Control
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileUpload}
                  accept=".py,.java,.cpp,.js,.html,.css,.sql"
                  disabled={loading}
                />
              </Form.Group>

              <div className="d-grid gap-2">
                <Button
                  variant="primary"
                  onClick={handleSubmit}
                  disabled={loading}
                  className="d-flex align-items-center justify-content-center"
                >
                  <FaPaperPlane className="me-2" />
                  {loading ? 'Submitting...' : 'Submit for Review'}
                </Button>
                <Button
                  variant="outline-secondary"
                  onClick={handleSaveDraft}
                  disabled={loading}
                  className="d-flex align-items-center justify-content-center"
                >
                  <FaSave className="me-2" />
                  Save as Draft
                </Button>
              </div>

              {loading && (
                <div className="mt-3">
                  <div className="d-flex justify-content-between mb-1">
                    <small>Processing...</small>
                    <small>{progress}%</small>
                  </div>
                  <ProgressBar now={progress} />
                </div>
              )}
            </Card.Body>
          </Card>

          <Card>
            <Card.Header>
              <h5>Guidelines</h5>
            </Card.Header>
            <Card.Body>
              <ul className="mb-0">
                <li>Keep your code clean and well-structured</li>
                <li>Use proper indentation and naming conventions</li>
                <li>Include comments for complex logic</li>
                <li>Choose the appropriate review type</li>
              </ul>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={8}>
          <Card>
            <Card.Header className="d-flex justify-content-between align-items-center">
              <h5>Code Editor</h5>
              <small>Language: {language.toUpperCase()}</small>
            </Card.Header>
            <Card.Body className="p-0 editor-container">
              <Editor
                height="600px"
                language={language}
                value={code}
                onChange={setCode}
                theme="vs-dark"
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