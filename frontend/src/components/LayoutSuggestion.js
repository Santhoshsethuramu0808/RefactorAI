import React, { useState } from 'react';
import { Container, Row, Col, Card, Form, Button, ListGroup, Badge } from 'react-bootstrap';
import { api } from '../services/api';
import { FaThLarge, FaWandMagicSparkles, FaCopy, FaCode, FaDesktop, FaTablet, FaMobileAlt } from 'react-icons/fa';

const LayoutSuggestion = () => {
    const [useCase, setUseCase] = useState('dashboard');
    const [layout, setLayout] = useState(null);
    const [isSuggesting, setIsSuggesting] = useState(false);
    const [error, setError] = useState(null);
    const [copied, setCopied] = useState(false);

    const useCases = [
        { id: 'dashboard', label: 'Dashboard', icon: <FaDesktop />, description: 'Admin panels, analytics, management tools' },
        { id: 'e-commerce', label: 'E-commerce', icon: <FaShoppingBag />, description: 'Online stores, marketplaces, product catalogs' },
        { id: 'blog', label: 'Blog', icon: <FaNewspaper />, description: 'Content sites, articles, documentation' },
        { id: 'portfolio', label: 'Portfolio', icon: <FaImage />, description: 'Personal sites, showcases, galleries' },
        { id: 'admin', label: 'Admin Panel', icon: <FaCog />, description: 'Management interfaces, settings, configuration' }
    ];

    const handleSuggest = async () => {
        setIsSuggesting(true);
        setError(null);

        try {
            const response = await api.post('/ui-generator/layouts/suggest', { use_case: useCase });
            setLayout(response.data.layout);
        } catch (err) {
            setError(err.response?.data?.error || 'Failed to get layout suggestion. Please try again.');
        } finally {
            setIsSuggesting(false);
        }
    };

    const handleCopyCSS = () => {
        if (layout?.css_grid) {
            navigator.clipboard.writeText(layout.css_grid);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        }
    };

    const handleAlternativeClick = (altLayout) => {
        setLayout(altLayout);
        setError(null);
    };

    return (
        <Container fluid>
            <Row className="g-4">
                {/* Configuration Panel */}
                <Col lg={4}>
                    <Card className="mb-3">
                        <Card.Header>
                            <h5 className="mb-0">
                                <FaThLarge className="me-2" />
                                Layout Suggestions
                            </h5>
                        </Card.Header>
                        <Card.Body>
                            <Form.Group className="mb-3">
                                <Form.Label>Select Use Case</Form.Label>
                                <div className="d-flex flex-column gap-2">
                                    {useCases.map(uc => (
                                        <Card
                                            key={uc.id}
                                            className={`cursor-pointer layout-select-card ${useCase === uc.id ? 'border-primary' : ''}`}
                                            style={{
                                                border: '2px solid',
                                                borderColor: useCase === uc.id ? '#2563eb' : '#e5e7eb',
                                                borderRadius: '8px',
                                                transition: 'all 0.2s'
                                            }}
                                            onClick={() => setUseCase(uc.id)}
                                        >
                                            <Card.Body className="py-2">
                                                <div className="d-flex align-items-center">
                                                    <span className="me-2" style={{ fontSize: '1.2rem' }}>{uc.icon}</span>
                                                    <div>
                                                        <strong>{uc.label}</strong>
                                                        <small className="d-block text-muted">{uc.description}</small>
                                                    </div>
                                                </div>
                                            </Card.Body>
                                        </Card>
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
                                onClick={handleSuggest}
                                disabled={isSuggesting}
                                className="w-100"
                                size="lg"
                            >
                                {isSuggesting ? (
                                    <>
                                        <span className="spinner-border spinner-border-sm me-2" />
                                        Getting Suggestion...
                                    </>
                                ) : (
                                    <>
                                        <FaWandMagicSparkles className="me-2" />
                                        Get Layout Suggestion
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
                                Layout Design
                                {layout && (
                                    <Button
                                        variant="outline-secondary"
                                        size="sm"
                                        className="float-end"
                                        onClick={handleCopyCSS}
                                    >
                                        {copied ? <>&#10003; Copied!</> : <><FaCopy /> Copy CSS</>}
                                    </Button>
                                )}
                            </h5>
                        </Card.Header>
                        <Card.Body>
                            {isSuggesting && (
                                <div className="text-center py-5">
                                    <div className="spinner-border mb-3" style={{ width: '3rem', height: '3rem' }}></div>
                                    <h5>Analyzing use case...</h5>
                                </div>
                            )}

                            {!isSuggesting && !layout && !error && (
                                <div className="text-center py-5">
                                    <FaThLarge size={64} className="text-muted mb-3" />
                                    <h5>Ready to Suggest</h5>
                                    <p className="text-muted">Select a use case and click Get Layout Suggestion</p>
                                </div>
                            )}

                            {!isSuggesting && layout && (
                                <>
                                    <div className="mb-4">
                                        <h4 className="mb-2">{layout.name}</h4>
                                        <p className="text-muted">{layout.description}</p>
                                    </div>

                                    <Card className="bg-light mb-4">
                                        <Card.Header>
                                            <small>Components</small>
                                        </Card.Header>
                                        <Card.Body>
                                            <ListGroup>
                                                {layout.components.map((comp, idx) => (
                                                    <ListGroup.Item key={idx} className="d-flex justify-content-between align-items-center">
                                                        <div>
                                                            <strong>{comp.name}</strong>
                                                            <small className="d-block text-muted ms-2">
                                                                Position: {comp.position}
                                                                {comp.width && ` • Width: ${comp.width}`}
                                                                {comp.height && ` • Height: ${comp.height}`}
                                                                {comp.flex && ` • Flex: ${comp.flex}`}
                                                                {comp.collapsible && ` • Collapsible`}
                                                            </small>
                                                        </div>
                                                        <Badge bg="secondary">{comp.collapsible ? 'Responsive' : 'Fixed'}</Badge>
                                                    </ListGroup.Item>
                                                ))}
                                            </ListGroup>
                                        </Card.Body>
                                    </Card>

                                    <Card className="mb-4">
                                        <Card.Header>
                                            <small>Responsive Breakpoints</small>
                                        </Card.Header>
                                        <Card.Body>
                                            {layout.responsive_breakpoints && (
                                                <Row className="g-3">
                                                    <Col>
                                                        <div className="text-center">
                                                            <FaDesktop className="mb-2" style={{ fontSize: '1.5rem' }} />
                                                            <strong>Desktop</strong>
                                                            <small className="d-block text-muted">{layout.responsive_breakpoints.desktop}</small>
                                                        </div>
                                                    </Col>
                                                    <Col>
                                                        <div className="text-center">
                                                            <FaTablet className="mb-2" style={{ fontSize: '1.5rem' }} />
                                                            <strong>Tablet</strong>
                                                            <small className="d-block text-muted">{layout.responsive_breakpoints.tablet}</small>
                                                        </div>
                                                    </Col>
                                                    <Col>
                                                        <div className="text-center">
                                                            <FaMobileAlt className="mb-2" style={{ fontSize: '1.5rem' }} />
                                                            <strong>Mobile</strong>
                                                            <small className="d-block text-muted">{layout.responsive_breakpoints.mobile}</small>
                                                        </div>
                                                    </Col>
                                                </Row>
                                            )}
                                        </Card.Body>
                                    </Card>

                                    <Card>
                                        <Card.Header>
                                            <small>
                                                <FaCode className="me-1" />
                                                CSS Grid Code
                                            </small>
                                        </Card.Header>
                                        <Card.Body>
                                            <pre
                                                style={{
                                                    margin: 0,
                                                    fontSize: '0.85rem',
                                                    maxHeight: '400px',
                                                    overflow: 'auto',
                                                    backgroundColor: '#1e1e1e',
                                                    color: '#d4d4d4',
                                                    padding: '1rem',
                                                    borderRadius: '4px'
                                                }}
                                            >
                                                {layout.css_grid}
                                            </pre>
                                        </Card.Body>
                                    </Card>
                                </>
                            )}
                        </Card.Body>
                    </Card>
                </Col>
            </Row>
        </Container>
    );
};

export default LayoutSuggestion;
