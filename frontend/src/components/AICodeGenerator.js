import React, { useState, useEffect, useCallback } from 'react';
import { Container, Card, Button, Form, Badge, Alert, Row, Col } from 'react-bootstrap';
import { FaGithub, FaMagic, FaCheck, FaCopy, FaCog } from 'react-icons/fa';
import { useNotifications } from './NotificationSystem';
import Layout from './Layout';
import api from '../services/api';

const AICodeGenerator = () => {
  const { addNotification } = useNotifications();

  // Configuration
  const [groqApiKey, setGroqApiKey] = useState('');
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState('llama-3.3-70b-versatile');

  // Generation
  const [prompt, setPrompt] = useState('');
  const [language, setLanguage] = useState('python');
  const [context, setContext] = useState('');
  const [generatedCode, setGeneratedCode] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [tokensUsed, setTokensUsed] = useState(0);

  // GitHub
  const [repos, setRepos] = useState([]);
  const [selectedRepo, setSelectedRepo] = useState('');
  const [filePath, setFilePath] = useState('ai_generated_code.py');
  const [branch, setBranch] = useState('main');
  const [commitMessage, setCommitMessage] = useState('Add AI generated code');
  const [isPushing, setIsPushing] = useState(false);
  const [pushResult, setPushResult] = useState(null);

  const fetchModels = useCallback(async () => {
    try {
      const res = await api.get('/ai-generator/models');
      setModels(res.data.models || []);
    } catch (error) {
      console.error('Failed to fetch models:', error);
      addNotification('Failed to fetch models', 'danger');
    }
  }, [addNotification]);

  const fetchRepos = useCallback(async () => {
    try {
      const res = await api.get('/github/repositories');
      setRepos(res.data.repositories || []);
    } catch (error) {
      console.error('Failed to fetch repos:', error);
    }
  }, []);

  // Fetch data on mount
  useEffect(() => {
    fetchModels();
    fetchRepos();
  }, [fetchModels, fetchRepos]);

  const handleGenerate = async () => {
    if (!groqApiKey || !groqApiKey.trim()) {
      addNotification('Please enter your Groq API key', 'danger');
      return;
    }

    if (!prompt || !prompt.trim()) {
      addNotification('Please enter a prompt', 'danger');
      return;
    }

    setIsGenerating(true);

    try {
      const res = await api.post('/ai-generator/generate', {
        groq_api_key: groqApiKey,
        model: selectedModel,
        prompt,
        language,
        context
      });

      setGeneratedCode(res.data.code);
      setTokensUsed(res.data.tokens_used);
      addNotification('Code generated successfully!', 'success');
    } catch (error) {
      console.error('Failed to generate code:', error);
      const errorMessage = error.response?.data?.error || 'Failed to generate code';
      addNotification(errorMessage, 'danger');
    } finally {
      setIsGenerating(false);
    }
  };

  const handlePushToGithub = async () => {
    if (!generatedCode || !generatedCode.trim()) {
      addNotification('No code to push', 'warning');
      return;
    }

    if (!selectedRepo || !selectedRepo.trim()) {
      addNotification('Please select a repository', 'danger');
      return;
    }

    if (!filePath || !filePath.trim()) {
      addNotification('Please enter a file path', 'danger');
      return;
    }

    // Reject absolute paths (backend expects repo-relative paths like "src/utils/helper.py")
    if (filePath.trim().startsWith('/') || filePath.trim().startsWith('\\')) {
      addNotification('File path must be relative (e.g. src/utils/helper.py), not starting with /', 'danger');
      return;
    }

    setIsPushing(true);

    try {
      const res = await api.post('/ai-generator/push-to-github', {
        code: generatedCode,
        repo_name: selectedRepo,
        file_path: filePath,
        commit_message: commitMessage,
        branch
      });

      setPushResult(res.data);
      addNotification('Code pushed to GitHub successfully!', 'success');
    } catch (error) {
      console.error('Failed to push to GitHub:', error);
      const errorMessage = error.response?.data?.error || 'Failed to push to GitHub';
      addNotification(errorMessage, 'danger');
    } finally {
      setIsPushing(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(generatedCode);
    addNotification('Code copied to clipboard!', 'success');
  };

  const getModelBadgeColor = (quality) => {
    switch (quality) {
      case 'Very High': return 'success';
      case 'High': return 'primary';
      case 'Good': return 'info';
      default: return 'secondary';
    }
  };

  // Update file path based on language
  useEffect(() => {
    const extensions = {
      'python': 'ai_generated_code.py',
      'javascript': 'ai_generated_code.js',
      'typescript': 'ai_generated_code.ts',
      'java': 'AIGeneratedCode.java',
      'go': 'ai_generated_code.go',
      'rust': 'ai_generated_code.rs',
      'cpp': 'ai_generated_code.cpp'
    };
    setFilePath(extensions[language] || 'ai_generated_code.txt');
  }, [language]);

  return (
    <Layout>
      <Container fluid>
        <div className="mb-4">
          <h2><FaMagic className="me-2" />AI Code Generator</h2>
          <p className="text-muted">Generate code with AI and push directly to GitHub</p>
        </div>

        <Alert variant="info">
          <FaCog className="me-2" />
          <strong>100% FREE!</strong> All Groq AI models are completely free to use with unlimited requests.
          Get your API key from <a href="https://console.groq.com" target="_blank" rel="noopener noreferrer">console.groq.com</a>
        </Alert>

        <Row>
          {/* Configuration Column */}
          <Col lg={4}>
            <Card className="mb-3">
              <Card.Header>
                <h5><FaCog className="me-2" />Configuration</h5>
              </Card.Header>
              <Card.Body>
                <Form.Group className="mb-3">
                  <Form.Label>Groq API Key</Form.Label>
                  <Form.Control
                    type="password"
                    placeholder="gsk_..."
                    value={groqApiKey}
                    onChange={(e) => setGroqApiKey(e.target.value)}
                  />
                  <Form.Text className="text-muted">
                    Get your free API key from <a href="https://console.groq.com/keys" target="_blank" rel="noopener noreferrer">console.groq.com</a>
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Select AI Model</Form.Label>
                  <Form.Select value={selectedModel} onChange={(e) => setSelectedModel(e.target.value)}>
                    {models.map((model) => (
                      <option key={model.id} value={model.id}>
                        {model.name} ({model.speed})
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Programming Language</Form.Label>
                  <Form.Select value={language} onChange={(e) => setLanguage(e.target.value)}>
                    <option value="python">Python</option>
                    <option value="javascript">JavaScript</option>
                    <option value="typescript">TypeScript</option>
                    <option value="java">Java</option>
                    <option value="go">Go</option>
                    <option value="rust">Rust</option>
                    <option value="cpp">C++</option>
                  </Form.Select>
                </Form.Group>
              </Card.Body>
            </Card>

            {/* Model Info Card */}
            {models.length > 0 && (
              <Card>
                <Card.Header>
                  <h6>Selected Model Info</h6>
                </Card.Header>
                <Card.Body>
                  {models.filter(m => m.id === selectedModel).map((model) => (
                    <div key={model.id}>
                      <h6>{model.name}</h6>
                      <p className="text-muted small mb-2">{model.description}</p>
                      <div className="d-flex gap-2 flex-wrap">
                        <Badge bg={getModelBadgeColor(model.quality)}>{model.quality}</Badge>
                        <Badge bg="secondary">{model.speed}</Badge>
                        <Badge bg="info">{(model.context_length / 1024).toFixed(0)}K context</Badge>
                      </div>
                    </div>
                  ))}
                </Card.Body>
              </Card>
            )}
          </Col>

          {/* Main Generation Column */}
          <Col lg={8}>
            <Card className="mb-3">
              <Card.Header>
                <h5><FaMagic className="me-2" />Generate Code</h5>
              </Card.Header>
              <Card.Body>
                <Form.Group className="mb-3">
                  <Form.Label>What code do you need?</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={3}
                    placeholder="e.g., Create a REST API for user management with CRUD operations, authentication, and database integration..."
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Additional Context (Optional)</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={2}
                    placeholder="Any additional requirements, existing code snippets, or constraints..."
                    value={context}
                    onChange={(e) => setContext(e.target.value)}
                  />
                </Form.Group>

                <Button
                  variant="primary"
                  onClick={handleGenerate}
                  disabled={isGenerating}
                  className="w-100"
                  size="lg"
                >
                  {isGenerating ? (
                    <>
                      <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                      Generating...
                    </>
                  ) : (
                    <><FaMagic className="me-2" />Generate Code</>
                  )}
                </Button>
              </Card.Body>
            </Card>

            {/* Generated Code */}
            {generatedCode && (
              <Card className="mb-3">
                <Card.Header className="d-flex justify-content-between align-items-center">
                  <h5><FaCheck className="me-2 text-success" />Generated Code</h5>
                  <div>
                    <Badge bg="info">{tokensUsed} tokens</Badge>
                    <Button
                      variant="outline-secondary"
                      size="sm"
                      className="ms-2"
                      onClick={copyToClipboard}
                    >
                      <FaCopy className="me-1" />Copy
                    </Button>
                  </div>
                </Card.Header>
                <Card.Body>
                  <pre style={{
                    background: 'var(--surface-light)',
                    padding: '1rem',
                    borderRadius: '8px',
                    maxHeight: '500px',
                    overflow: 'auto',
                    fontSize: '0.875rem'
                  }}>
                    <code>{generatedCode}</code>
                  </pre>
                </Card.Body>
              </Card>
            )}

            {/* Push to GitHub */}
            {generatedCode && (
              <Card className="mb-3" style={{ border: '2px solid var(--primary)' }}>
                <Card.Header>
                  <h5><FaGithub className="me-2" />Push to GitHub</h5>
                </Card.Header>
                <Card.Body>
                  {repos.length === 0 ? (
                    <Alert variant="warning">
                      No GitHub repositories found. Please connect your GitHub account in Settings first.
                    </Alert>
                  ) : (
                    <>
                      <Form.Group className="mb-3">
                        <Form.Label>Select Repository</Form.Label>
                        <Form.Select value={selectedRepo} onChange={(e) => setSelectedRepo(e.target.value)}>
                          <option value="">Choose a repository...</option>
                          {repos.map((repo) => (
                            <option key={repo.id} value={repo.full_name}>
                              {repo.full_name}
                            </option>
                          ))}
                        </Form.Select>
                      </Form.Group>

                      <Row className="mb-3">
                        <Col>
                          <Form.Group>
                            <Form.Label>File Path</Form.Label>
                            <Form.Control
                              type="text"
                              value={filePath}
                              onChange={(e) => setFilePath(e.target.value)}
                              placeholder="src/generated_code.py"
                            />
                          </Form.Group>
                        </Col>
                        <Col>
                          <Form.Group>
                            <Form.Label>Branch</Form.Label>
                            <Form.Control
                              type="text"
                              value={branch}
                              onChange={(e) => setBranch(e.target.value)}
                              placeholder="main"
                            />
                          </Form.Group>
                        </Col>
                      </Row>

                      <Form.Group className="mb-3">
                        <Form.Label>Commit Message</Form.Label>
                        <Form.Control
                          type="text"
                          value={commitMessage}
                          onChange={(e) => setCommitMessage(e.target.value)}
                          placeholder="Add AI generated code"
                        />
                      </Form.Group>

                      <Button
                        variant="success"
                        onClick={handlePushToGithub}
                        disabled={isPushing || !selectedRepo}
                        className="w-100"
                        size="lg"
                      >
                        {isPushing ? (
                          <>
                            <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                            Pushing...
                          </>
                        ) : (
                          <><FaGithub className="me-2" />Push to GitHub</>
                        )}
                      </Button>

                      {pushResult && (
                        <Alert variant="success" className="mt-3">
                          <strong>Success!</strong> Code pushed to GitHub!
                          <br />
                          <a href={pushResult.commit_url} target="_blank" rel="noopener noreferrer">View Commit →</a>
                        </Alert>
                      )}
                    </>
                  )}
                </Card.Body>
              </Card>
            )}
          </Col>
        </Row>
      </Container>
    </Layout>
  );
};

export default AICodeGenerator;
