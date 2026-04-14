import React, { useState } from 'react';
import { Container, Row, Col, Card, Form, Button, Alert, InputGroup } from 'react-bootstrap';
import { api } from '../services/api';
import { FaPalette, FaWandMagicSparkles, FaCopy } from 'react-icons/fa';

const ColorPaletteGenerator = () => {
    const [description, setDescription] = useState('');
    const [palette, setPalette] = useState(null);
    const [isGenerating, setIsGenerating] = useState(false);
    const [error, setError] = useState(null);
    const [copiedColor, setCopiedColor] = useState(null);

    const paletteExamples = [
        'Professional blue color scheme for a finance/banking application',
        'Warm and inviting colors for a restaurant/cafe website',
        'Clean and minimal colors for a productivity app',
        'Vibrant and energetic colors for a sports/gaming website',
        'Nature-inspired green tones for an eco-friendly brand',
        'Modern purple gradient for a tech/SaaS startup',
        'Dark mode compatible palette with high contrast',
        'Pastel colors for a children\'s educational app',
        'Luxurious gold and black theme for a luxury brand'
    ];

    const handleGenerate = async () => {
        if (!description.trim()) {
            setError('Please describe the color palette you want');
            return;
        }

        setIsGenerating(true);
        setError(null);
        setPalette(null);

        try {
            const response = await api.post('/ui-generator/palette/generate', { description });
            setPalette(response.data.palette);
        } catch (err) {
            setError(err.response?.data?.error || 'Failed to generate palette. Please try again.');
        } finally {
            setIsGenerating(false);
        }
    };

    const handleCopyColor = (color, name) => {
        navigator.clipboard.writeText(color);
        setCopiedColor(name);
        setTimeout(() => setCopiedColor(null), 2000);
    };

    const handleCopyCSS = () => {
        const cssVars = generateCSSVariables(palette);
        navigator.clipboard.writeText(cssVars);
        setCopiedColor('css');
        setTimeout(() => setCopiedColor(null), 2000);
    };

    const generateCSSVariables = (palette) => {
        return `:root {\n${Object.entries(palette)
            .map(([key, value]) => `  --${key}: ${value};`)
            .join('\n')}\n}`;
    };

    const getContrastColor = (hexcolor) => {
        const r = parseInt(hexcolor.substr(1, 2), 16);
        const g = parseInt(hexcolor.substr(3, 2), 16);
        const b = parseInt(hexcolor.substr(5, 2), 16);
        const yiq = ((r * 299) + (g * 587) + (b * 114)) / 1000;
        return (yiq >= 128) ? '#000000' : '#ffffff';
    };

    return (
        <Container fluid>
            <Row className="g-4">
                {/* Configuration Panel */}
                <Col lg={4}>
                    <Card className="mb-3">
                        <Card.Header>
                            <h5 className="mb-0">
                                <FaPalette className="me-2" />
                                Color Palette Generator
                            </h5>
                        </Card.Header>
                        <Card.Body>
                            <Form.Group className="mb-3">
                                <Form.Label>Describe your palette</Form.Label>
                                <Form.Control
                                    as="textarea"
                                    rows={4}
                                    value={description}
                                    onChange={(e) => setDescription(e.target.value)}
                                    placeholder="A professional blue color scheme for a banking app..."
                                    disabled={isGenerating}
                                />
                            </Form.Group>

                            <div className="text-muted small mb-3">
                                <strong>Quick examples:</strong>
                                <div className="mt-2">
                                    {paletteExamples.map((ex, idx) => (
                                        <div
                                            key={idx}
                                            className="cursor-pointer text-primary text-truncate"
                                            style={{ cursor: 'pointer' }}
                                            onClick={() => setDescription(ex)}
                                            title={ex}
                                        >
                                            {idx + 1}. {ex}
                                        </div>
                                    ))}
                                </div>
                            </div>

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
                                        Generating Palette...
                                    </>
                                ) : (
                                    <>
                                        <FaWandMagicSparkles className="me-2" />
                                        Generate Palette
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
                                Generated Palette
                                {palette && (
                                    <Button
                                        variant="outline-secondary"
                                        size="sm"
                                        className="float-end"
                                        onClick={handleCopyCSS}
                                    >
                                        {copiedColor === 'css' ? <>&#10003; Copied!</> : <><FaCopy /> Copy CSS</>}
                                    </Button>
                                )}
                            </h5>
                        </Card.Header>
                        <Card.Body>
                            {isGenerating && (
                                <div className="text-center py-5">
                                    <div className="spinner-border mb-3" style={{ width: '3rem', height: '3rem' }}></div>
                                    <h5>Generating your palette...</h5>
                                </div>
                            )}

                            {!isGenerating && !palette && !error && (
                                <div className="text-center py-5">
                                    <FaPalette size={64} className="text-muted mb-3" />
                                    <h5>Ready to Generate</h5>
                                    <p className="text-muted">Describe your color scheme and click Generate</p>
                                </div>
                            )}

                            {!isGenerating && palette && (
                                <>
                                    <Row className="g-3 mb-4">
                                        {Object.entries(palette).map(([key, value]) => (
                                            <Col key={key} md={4} sm={6}>
                                                <div
                                                    className="position-relative"
                                                    style={{
                                                        backgroundColor: value,
                                                        padding: '24px 16px',
                                                        borderRadius: '12px',
                                                        minHeight: '120px',
                                                        display: 'flex',
                                                        flexDirection: 'column',
                                                        justifyContent: 'center',
                                                        alignItems: 'center',
                                                        boxShadow: '0 4px 6px rgba(0,0,0,0.1)',
                                                        transition: 'transform 0.2s',
                                                        cursor: 'pointer'
                                                    }}
                                                    onClick={() => handleCopyColor(value, key)}
                                                    onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-4px)'}
                                                    onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}
                                                    title={`Click to copy ${value}`}
                                                >
                                                    <div
                                                        style={{
                                                            color: getContrastColor(value),
                                                            textAlign: 'center'
                                                        }}
                                                    >
                                                        <strong style={{ fontSize: '1.2rem' }}>{key}</strong>
                                                        <div className="mt-1" style={{ fontSize: '0.85rem', opacity: 0.9 }}>
                                                            {value}
                                                        </div>
                                                        {copiedColor === key && (
                                                            <div className="mt-2">
                                                                <small>&#10003; Copied!</small>
                                                            </div>
                                                        )}
                                                    </div>
                                                </div>
                                            </Col>
                                        ))}
                                    </Row>

                                    <Card className="bg-light">
                                        <Card.Header>
                                            <small>CSS Variables</small>
                                        </Card.Header>
                                        <Card.Body>
                                            <pre
                                                style={{
                                                    margin: 0,
                                                    fontSize: '0.9rem',
                                                    maxHeight: '200px',
                                                    overflow: 'auto'
                                                }}
                                            >
{generateCSSVariables(palette)}
                                            </pre>
                                        </Card.Body>
                                    </Card>

                                    <Card className="bg-light mt-3">
                                        <Card.Header>
                                            <small>Tailwind Config</small>
                                        </Card.Header>
                                        <Card.Body>
                                            <pre
                                                style={{
                                                    margin: 0,
                                                    fontSize: '0.9rem',
                                                    maxHeight: '200px',
                                                    overflow: 'auto'
                                                }}
                                            >
{`{
  theme: {
    extend: {
      colors: {
${Object.entries(palette).map(([key, value]) => `        ${key}: '${value}',`).join('\n')}
      }
    }
  }
}`}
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

export default ColorPaletteGenerator;
