import React, { useState, useRef, useCallback } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import Editor from '@monaco-editor/react';
import { Row, Col, Form, Button, Alert } from 'react-bootstrap';

import { useNotifications } from '../components/NotificationSystem';
import Layout from './Layout';
import { useOffline } from '../hooks/useOffline';
import { useTheme } from '../contexts/ThemeContext';
import { FaCode, FaUpload, FaSave, FaPaperPlane, FaCloud, FaCheck } from 'react-icons/fa';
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
  const [langAutoDetected, setLangAutoDetected] = useState(false);
  const fileInputRef = useRef();
  const langDetectTimer = useRef(null);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const projectId = searchParams.get('projectId') || null;
  const { addNotification } = useNotifications();
  const { isOnline, saveCodeSubmission } = useOffline();
  const { theme } = useTheme();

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

  const EXT_TO_LANG = {
    py: 'python', js: 'javascript', jsx: 'javascript', ts: 'javascript',
    tsx: 'javascript', java: 'java', cpp: 'cpp', cc: 'cpp', cxx: 'cpp',
    c: 'cpp', h: 'cpp', cs: 'javascript', php: 'php', html: 'html',
    htm: 'html', css: 'css', sql: 'sql', rb: 'javascript', go: 'javascript',
  };

  const detectLanguage = (filename) => {
    const ext = filename.split('.').pop().toLowerCase();
    return EXT_TO_LANG[ext] || null;
  };

  const detectLanguageFromCode = useCallback((src) => {
    const s = src.trim();
    if (!s || s.length < 20) return null;

    // SQL — check before JS/Python since SELECT is unambiguous
    if (/^\s*(SELECT|INSERT|UPDATE|DELETE|CREATE\s+TABLE|DROP\s+TABLE|ALTER\s+TABLE)\b/im.test(s)) return 'sql';

    // HTML
    if (/<!DOCTYPE\s+html/i.test(s) || /<html[\s>]/i.test(s) || /<(div|body|head|span|p|h[1-6])\b/i.test(s)) return 'html';

    // CSS (has selectors + declarations, no function/class keywords)
    if (/[.#]?[\w-]+\s*\{[\s\S]*?:\s*[\w#"'(]/.test(s) && !/function|def |class |import /.test(s)) return 'css';

    // PHP
    if (/<\?php\b/i.test(s) || /\$[a-zA-Z_]\w*\s*=/.test(s)) return 'php';

    // Python
    const pyScore =
      (s.includes('def ') ? 2 : 0) +
      (/^import |^from .+ import /m.test(s) ? 2 : 0) +
      (s.includes('print(') ? 1 : 0) +
      (s.includes('elif ') || s.includes('elif:') ? 2 : 0) +
      (s.includes('__name__') ? 2 : 0) +
      (/:\s*$/.test(s) ? 1 : 0);

    // Java
    const javaScore =
      (s.includes('public class ') ? 3 : 0) +
      (s.includes('System.out.') ? 2 : 0) +
      (s.includes('public static void main') ? 3 : 0) +
      (/^\s*import\s+java\./m.test(s) ? 3 : 0);

    // C/C++
    const cppScore =
      (s.includes('#include') ? 3 : 0) +
      (s.includes('cout <<') || s.includes('cin >>') ? 2 : 0) +
      (s.includes('printf(') || s.includes('scanf(') ? 1 : 0) +
      (s.includes('int main(') ? 2 : 0);

    // JavaScript
    const jsScore =
      (s.includes('const ') || s.includes('let ') ? 1 : 0) +
      (s.includes('=>') ? 1 : 0) +
      (s.includes('console.log') ? 2 : 0) +
      (/\brequire\s*\(/.test(s) ? 2 : 0) +
      (/^import .+ from /m.test(s) ? 2 : 0) +
      (s.includes('document.') || s.includes('window.') ? 2 : 0) +
      (s.includes('===') || s.includes('!==') ? 1 : 0);

    const scores = { python: pyScore, java: javaScore, cpp: cppScore, javascript: jsScore };
    const best = Object.entries(scores).sort((a, b) => b[1] - a[1])[0];
    return best[1] >= 2 ? best[0] : null;
  }, []);

  const handleFileUpload = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      const detected = detectLanguage(selectedFile.name);
      if (detected) setLanguage(detected);
      const reader = new FileReader();
      reader.onload = (ev) => setCode(ev.target.result);
      reader.readAsText(selectedFile);
    }
  };

  const handleSubmit = async (isDraftOverride = false) => {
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
          title: title,
          code: code,
          language: language,
          review_type: reviewType,
          is_draft: isDraftOverride,
          filename: file ? file.name : `${title.replace(/\s+/g, '_').toLowerCase()}.${language.substring(0, 3)}`,
          ...(projectId ? { project_id: projectId } : {})
        };

        setProgress(30);

        // Submit code for review
        const submitRes = await reviewAPI.submitCode(codeData);
        const submissionId = submitRes.data.review_id || submitRes.data.submission_id;

        if (!submissionId) {
          throw new Error('Failed to get submission ID');
        }

        setProgress(70);

        // We no longer wait for the review to complete here.
        // We navigate immediately to the results page which will handle the streaming.
        setProgress(100);
        addNotification('Code submitted successfully! Starting review...', 'success');
        navigate(`/review/${submissionId}`);
      } catch (error) {
        const errorMessage = error.response?.data?.message || error.response?.data?.error || 'Submission failed';
        setError(errorMessage);
        addNotification(String(errorMessage), 'danger');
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
    await handleSubmit(true); // pass isDraft flag directly to avoid stale state
  };

  return (
    <Layout>
      {/* Page Header */}
      <div className="mb-5 paas-animate-fade-in">
        <div className="d-flex flex-column flex-md-row justify-content-between align-items-start align-items-md-center">
          <div>
            <h1 className="fw-bold mb-1 paas-text-gradient">
              <FaCode className="me-2" style={{ color: 'var(--primary)' }} />
              Code Editor
            </h1>
            <p className="mb-0" style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>Write or paste your code for AI-powered review</p>
          </div>
          <div className="d-flex align-items-center gap-3 mt-3 mt-md-0">
            {/* Online Status */}
            <div className="paas-card" style={{ padding: 'var(--space-2) var(--space-4)', display: 'flex', alignItems: 'center' }}>
              <FaCloud className={`me-2 ${isOnline ? 'text-success' : 'text-warning'}`} />
              <span className={`fw-semibold ${isOnline ? 'text-success' : 'text-warning'}`}>
                {isOnline ? 'Online' : 'Offline'}
              </span>
            </div>
            {/* Language Badge */}
            <span className="paas-badge paas-badge-info">
              {language ? language.toUpperCase() : 'N/A'}
            </span>
          </div>
        </div>
      </div>

      <Row className="g-4">
        <Col lg={4}>
          {/* Submission Details Card */}
          <div className="paas-card mb-4 paas-animate-slide-in">
            <div className="d-flex align-items-center mb-4">
              <div className="paas-stat-icon" style={{ width: '40px', height: '40px', marginBottom: 0 }}>
                <FaPaperPlane />
              </div>
              <h5 className="mb-0 ms-3 fw-bold" style={{ color: 'var(--text-primary)' }}>Submission Details</h5>
            </div>

            {error && (
              <Alert variant="danger" className="mb-4" style={{
                border: '1px solid var(--danger)',
                background: 'var(--danger-light)',
                color: 'var(--danger)',
                borderRadius: 'var(--radius-md)'
              }}>
                <div className="d-flex align-items-center">
                  <div className="rounded-circle p-2 me-2" style={{ background: 'var(--danger)', color: 'white' }}>
                    !
                  </div>
                  {error}
                </div>
              </Alert>
            )}

            <Form.Group className="mb-4">
              <Form.Label className="paas-label">Submission Title</Form.Label>
              <Form.Control
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Enter a descriptive title"
                disabled={loading}
                className="paas-input"
              />
            </Form.Group>

            <Form.Group className="mb-4">
              <div className="d-flex align-items-center justify-content-between mb-1">
                <Form.Label className="paas-label mb-0">Language</Form.Label>
                {langAutoDetected && (
                  <span style={{ fontSize: '0.7rem', color: 'var(--success)', fontWeight: 600 }}>
                    Auto-detected
                  </span>
                )}
              </div>
              <Form.Select
                value={language}
                onChange={(e) => { setLanguage(e.target.value); setLangAutoDetected(false); }}
                disabled={loading}
                className="paas-input"
              >
                {languages.map(lang => (
                  <option key={lang.value} value={lang.value}>{lang.label}</option>
                ))}
              </Form.Select>
            </Form.Group>

            <Form.Group className="mb-4">
              <Form.Label className="paas-label">Review Type</Form.Label>
              <Form.Select value={reviewType} onChange={(e) => setReviewType(e.target.value)} disabled={loading} className="paas-input">
                {reviewTypes.map(type => (
                  <option key={type.value} value={type.value}>{type.label}</option>
                ))}
              </Form.Select>
            </Form.Group>

            <Form.Group className="mb-4">
              <Form.Label className="paas-label">
                <FaUpload className="me-2" style={{ color: 'var(--primary)' }} />
                Upload File (optional)
              </Form.Label>
              <Form.Control
                type="file"
                ref={fileInputRef}
                onChange={handleFileUpload}
                accept=".py,.java,.cpp,.js,.html,.css,.sql,.ts,.tsx,.jsx"
                disabled={loading}
                className="paas-input"
              />
            </Form.Group>

            <div className="d-grid gap-3">
              <Button
                onClick={() => handleSubmit()}
                disabled={loading}
                className="paas-btn-primary"
                style={{ padding: 'var(--space-3)', justifyContent: 'center' }}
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
                onClick={handleSaveDraft}
                disabled={loading}
                className="paas-btn-secondary"
                style={{ padding: 'var(--space-3)', justifyContent: 'center' }}
              >
                <FaSave className="me-2" />
                Save as Draft
              </Button>
            </div>

            {loading && (
              <div className="mt-4">
                <div className="d-flex justify-content-between mb-2" style={{ fontSize: '0.875rem' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Processing your code...</span>
                  <span style={{ color: 'var(--text-secondary)' }}>{progress}%</span>
                </div>
                <div className="paas-progress">
                  <div className="paas-progress-bar" style={{ width: `${progress}%` }}></div>
                </div>
              </div>
            )}
          </div>

          {/* Guidelines Card */}
          <div className="paas-card paas-animate-slide-in" style={{ animationDelay: '100ms' }}>
            <div className="d-flex align-items-center mb-4">
              <div className="paas-stat-icon" style={{
                width: '40px',
                height: '40px',
                marginBottom: 0,
                background: 'var(--gradient-accent)'
              }}>
                <FaCode />
              </div>
              <h5 className="mb-0 ms-3 fw-bold" style={{ color: 'var(--text-primary)' }}>Best Practices</h5>
            </div>
            <div className="d-flex flex-column gap-3">
              <div className="d-flex align-items-start">
                <div className="rounded-circle p-1 me-3" style={{
                  width: '20px',
                  height: '20px',
                  background: 'var(--success-light)',
                  color: 'var(--success)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0
                }}>
                  <FaCheck size={10} />
                </div>
                <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Keep your code clean and well-structured</span>
              </div>
              <div className="d-flex align-items-start">
                <div className="rounded-circle p-1 me-3" style={{
                  width: '20px',
                  height: '20px',
                  background: 'var(--success-light)',
                  color: 'var(--success)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0
                }}>
                  <FaCheck size={10} />
                </div>
                <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Use proper indentation and naming</span>
              </div>
              <div className="d-flex align-items-start">
                <div className="rounded-circle p-1 me-3" style={{
                  width: '20px',
                  height: '20px',
                  background: 'var(--success-light)',
                  color: 'var(--success)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0
                }}>
                  <FaCheck size={10} />
                </div>
                <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Include comments for complex logic</span>
              </div>
              <div className="d-flex align-items-start">
                <div className="rounded-circle p-1 me-3" style={{
                  width: '20px',
                  height: '20px',
                  background: 'var(--success-light)',
                  color: 'var(--success)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0
                }}>
                  <FaCheck size={10} />
                </div>
                <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Choose the appropriate review type</span>
              </div>
            </div>
          </div>
        </Col>

        <Col lg={8}>
          <div className="paas-card h-100 paas-animate-fade-in" style={{ animationDelay: '200ms' }}>
            <div className="d-flex justify-content-between align-items-center mb-4">
              <div className="d-flex align-items-center">
                <div className="paas-stat-icon" style={{
                  width: '40px',
                  height: '40px',
                  marginBottom: 0,
                  background: 'var(--gradient-accent)'
                }}>
                  <FaCode />
                </div>
                <h5 className="mb-0 ms-3 fw-bold" style={{ color: 'var(--text-primary)' }}>Code Editor</h5>
              </div>
              <span className="paas-badge paas-badge-info">
                {language ? language.toUpperCase() : 'N/A'}
              </span>
            </div>
            <div className="editor-shell" style={{ height: '600px' }}>
              <Editor
                height="100%"
                language={language}
                value={code}
                onChange={(value) => {
                  const v = value || '';
                  setCode(v);
                  // Auto-detect language from code (debounced 800ms, only if user hasn't manually picked)
                  if (langDetectTimer.current) clearTimeout(langDetectTimer.current);
                  langDetectTimer.current = setTimeout(() => {
                    const detected = detectLanguageFromCode(v);
                    if (detected) {
                      setLanguage(detected);
                      setLangAutoDetected(true);
                    }
                  }, 800);
                }}
                theme={theme === 'light' ? 'vs' : 'vs-dark'}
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
                  fontFamily: 'var(--font-mono)',
                  lineNumbers: 'on',
                  glyphMargin: true,
                  roundedSelection: true,
                  readOnly: false,
                }}
              />
            </div>
          </div>
        </Col>
      </Row>
    </Layout>
  );
};

export default CodeEditor;

