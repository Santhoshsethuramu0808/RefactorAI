import React, { useState } from 'react';
import { Container, Row, Col, Card, Form, Button, Tabs, Tab, Alert } from 'react-bootstrap';
import Editor from '@monaco-editor/react';
import { api } from '../services/api';
import { FaCube, FaWandMagicSparkles, FaCopy } from 'react-icons/fa';

const UICodeGenerator = () => {
    const [description, setDescription] = useState('');
    const [framework, setFramework] = useState('react');
    const [styleFramework, setStyleFramework] = useState('bootstrap');
    const [componentCode, setComponentCode] = useState('');
    const [previewHtml, setPreviewHtml] = useState('');
    const [isGenerating, setIsGenerating] = useState(false);
    const [activeTab, setActiveTab] = useState('code');
    const [copied, setCopied] = useState(false);
    const [error, setError] = useState(null);

    const frameworks = [
        { id: 'react', label: 'React', icon: '⚛️' },
        { id: 'vue', label: 'Vue', icon: '💚' },
        { id: 'html', label: 'HTML/CSS', icon: '🌐' }
    ];

    const styleFrameworks = [
        { id: 'bootstrap', label: 'Bootstrap', icon: '🅱️' },
        { id: 'tailwind', label: 'Tailwind CSS', icon: '🎨' },
        { id: 'css-modules', label: 'CSS Modules', icon: '📦' }
    ];

    const examples = [
        'A responsive card component with image, title, description, and action button',
        'A navigation bar with logo, links, and mobile menu toggle',
        'A modal dialog with form inputs, cancel and submit buttons',
        'A data table with sort, filter, and pagination',
        'A form with validation, error messages, and success state',
        'A loading spinner with optional message text',
        'A toast notification component with different types (success, error, info, warning)'
    ];

    const handleGenerate = async () => {
        if (!description.trim()) {
            setError('Please describe the component you want to generate');
            return;
        }

        setIsGenerating(true);
        setError(null);
        setComponentCode('');
        setPreviewHtml('');

        try {
            const response = await api.post('/ui-generator/generate-component', {
                description,
                framework,
                style_framework: styleFramework
            });
            setComponentCode(response.data.component_code);
            setPreviewHtml(response.data.preview_html);
        } catch (err) {
            setError(err.response?.data?.error || 'Failed to generate component. Please try again.');
        } finally {
            setIsGenerating(false);
        }
    };

    const handleCopyCode = () => {
        navigator.clipboard.writeText(componentCode);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    const handleExampleClick = (example) => {
        setDescription(example);
    };

    return (
        <Container fluid>
            <Row className="g-4">
                {/* Configuration Panel */}
                <Col lg={4}>
                    <Card className="mb-3">
                        <Card.Header>
                            <h5 className="mb-0">
                                <FaCube className="me-2" />
                                UI Generator Configuration
                            </h5>
                        </Card.Header>
                        <Card.Body>
                            <Form.Group className="mb-3">
                                <Form.Label>Describe your component</Form.Label>
                                <Form.Control
                                    as="textarea"
                                    rows={4}
                                    value={description}
                                    onChange={(e) => setDescription(e.target.value)}
                                    placeholder="A responsive card component with image, title, and button..."
                                    disabled={isGenerating}
                                />
                                <div className="text-muted small mt-2">
                                    <strong>Examples:</strong>
                                    {examples.map((ex, idx) => (
                                        <div
                                            key={idx}
                                            className="text-truncate cursor-pointer text-primary"
                                            style={{ cursor: 'pointer' }}
                                            onClick={() => handleExampleClick(ex)}
                                            title={ex}
                                        >
                                            {idx + 1}. {ex}
                                        </div>
                                    ))}
                                </div>
                            </Form.Group>

                            <Form.Group className="mb-3">
                                <Form.Label>Framework</Form.Label>
                                <div className="d-flex gap-2">
                                    {frameworks.map(fw => (
                                        <Form.Check
                                            key={fw.id}
                                            type="radio"
                                            id={`framework-${fw.id}`}
                                            name="framework"
                                            label={
                                                <span className="d-flex align-items-center">
                                                    <span className="me-1">{fw.icon}</span>
                                                    {fw.label}
                                                </span>
                                            }
                                            value={fw.id}
                                            checked={framework === fw.id}
                                            onChange={(e) => setFramework(e.target.value)}
                                            disabled={isGenerating}
                                            inline
                                        />
                                    ))}
                                </div>
                            </Form.Group>

                            <Form.Group className="mb-3">
                                <Form.Label>Style Framework</Form.Label>
                                <div className="d-flex gap-2 flex-wrap">
                                    {styleFrameworks.map(sf => (
                                        <Form.Check
                                            key={sf.id}
                                            type="radio"
                                            id={`style-${sf.id}`}
                                            name="style-framework"
                                            label={
                                                <span className="d-flex align-items-center">
                                                    <span className="me-1">{sf.icon}</span>
                                                    {sf.label}
                                                </span>
                                            }
                                            value={sf.id}
                                            checked={styleFramework === sf.id}
                                            onChange={(e) => setStyleFramework(e.target.value)}
                                            disabled={isGenerating}
                                            inline
                                        />
                                    ))}
                                </div>
                            </Form.Group>

                            {error && (
                                <Alert variant="danger" className="mb-3" dismissible onClose={() => setError(null)}>
                                    {error}
                                </Alert>
                            )}

                            <Button
                                variant="primary"
                                onClick={handleGenerate}
                                disabled={isGenerating || !description.trim()}
                                className="w-100"
                                size="lg"
                            >
                                {isGenerating ? (
                                    <>
                                        <span className="spinner-border spinner-border-sm me-2" />
                                        Generating Component...
                                    </>
                                ) : (
                                    <>
                                        <FaWandMagicSparkles className="me-2" />
                                        Generate Component
                                    </>
                                )}
                            </Button>
                        </Card.Body>
                    </Card>
                </Col>

                {/* Results Panel */}
                <Col lg={8}>
                    <Card>
                        <Card.Header>
                            <h5 className="mb-0">
                                Generated Component
                                {componentCode && (
                                    <Button
                                        variant="outline-secondary"
                                        size="sm"
                                        className="float-end"
                                        onClick={handleCopyCode}
                                    >
                                        {copied ? <>&#10003; Copied!</> : <><FaCopy /> Copy</>}
                                    </Button>
                                )}
                            </h5>
                        </Card.Header>
                        <Card.Body>
                            {isGenerating && (
                                <div className="text-center py-5">
                                    <div className="spinner-border mb-3" style={{ width: '3rem', height: '3rem' }}></div>
                                    <h5>Generating your component...</h5>
                                    <p className="text-muted">This may take a few seconds</p>
                                </div>
                            )}

                            {!isGenerating && !componentCode && !error && (
                                <div className="text-center py-5">
                                    <FaWandMagicSparkles size={64} className="text-muted mb-3" />
                                    <h5>Ready to Generate</h5>
                                    <p className="text-muted">Describe your component and click Generate</p>
                                </div>
                            )}

                            {!isGenerating && componentCode && (
                                <Tabs
                                    activeKey={activeTab}
                                    onSelect={(k) => setActiveTab(k)}
                                    className="mt-2"
                                >
                                    <Tab eventKey="code" title={
                                        <span>
                                            <i className="fas fa-code me-1"></i>
                                            Code
                                        </span>
                                    }>
                                        <Editor
                                            height="500px"
                                            language={framework === 'vue' ? 'javascript' : 'javascript'}
                                            value={componentCode}
                                            theme="vs-dark"
                                            options={{
                                                minimap: { enabled: false },
                                                automaticLayout: true,
                                                fontSize: 14,
                                                wordWrap: 'on',
                                                scrollBeyondLastLine: false
                                            }}
                                        />
                                    </Tab>
                                    <Tab eventKey="preview" title={
                                        <span>
                                            <i className="fas fa-eye me-1"></i>
                                            Preview
                                        </span>
                                    }>
                                        <div className="border rounded" style={{ height: '500px', overflow: 'hidden' }}>
                                            <iframe
                                                srcDoc={previewHtml}
                                                style={{ width: '100%', height: '100%', border: 'none' }}
                                                title="Component Preview"
                                                sandbox="allow-scripts allow-same-origin"
                                            />
                                        </div>
                                    </Tab>
                                </Tabs>
                            )}
                        </Card.Body>
                    </Card>
                </Col>
            </Row>
        </Container>
    );
};

export default UICodeGenerator;
