import React, { useState } from 'react';
import { Modal, Button, Form, Alert, Spinner, Badge } from 'react-bootstrap';
import { subscriptionAPI } from '../services/api';

const PLANS = {
  pro: {
    label: 'Pro',
    price: '₹2,499',
    period: '/month',
    color: 'primary',
    features: ['100 reviews / month', 'Deep & Security reviews', 'PDF reports', 'Priority support'],
  },
  premium: {
    label: 'Premium',
    price: '₹8,499',
    period: '/month',
    color: 'warning',
    features: ['1000 reviews / month', 'All review types', 'API access', 'Dedicated support'],
  },
};

const PaymentModal = ({ show, onHide, tier, onSuccess }) => {
  const [step, setStep] = useState('form'); // 'form' | 'processing' | 'done'
  const [cardNumber, setCardNumber] = useState('');
  const [expiry, setExpiry] = useState('');
  const [cvc, setCvc] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');

  const plan = PLANS[tier] || PLANS.pro;

  const formatCard = (v) => v.replace(/\D/g, '').slice(0, 16).replace(/(.{4})/g, '$1 ').trim();
  const formatExpiry = (v) => {
    const d = v.replace(/\D/g, '').slice(0, 4);
    return d.length >= 3 ? `${d.slice(0, 2)}/${d.slice(2)}` : d;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    // Basic client-side validation
    const rawCard = cardNumber.replace(/\s/g, '');
    if (rawCard.length !== 16) { setError('Card number must be 16 digits.'); return; }
    if (expiry.length < 4) { setError('Enter a valid expiry date (MM/YY).'); return; }
    if (cvc.length < 3) { setError('Enter a valid CVC.'); return; }
    if (!name.trim()) { setError('Name on card is required.'); return; }

    setStep('processing');
    try {
      const res = await subscriptionAPI.mockCheckout(tier);
      if (res.data.success) {
        setStep('done');
        setTimeout(() => {
          onSuccess && onSuccess(res.data);
          handleClose();
        }, 2000);
      }
    } catch (err) {
      setError(err.response?.data?.error || 'Payment failed. Please try again.');
      setStep('form');
    }
  };

  const handleClose = () => {
    setStep('form');
    setCardNumber('');
    setExpiry('');
    setCvc('');
    setName('');
    setError('');
    onHide();
  };

  return (
    <Modal show={show} onHide={handleClose} centered size="md">
      <Modal.Header closeButton style={{ borderBottom: '1px solid var(--border-color, #e2e8f0)' }}>
        <Modal.Title>
          Upgrade to <Badge bg={plan.color}>{plan.label}</Badge>
        </Modal.Title>
      </Modal.Header>

      <Modal.Body>
        {step === 'done' ? (
          <div className="text-center py-4">
            <div style={{ fontSize: '3rem' }}>✅</div>
            <h5 className="mt-3">Payment Successful!</h5>
            <p className="text-muted">Your plan has been upgraded to <strong>{plan.label}</strong>.</p>
          </div>
        ) : step === 'processing' ? (
          <div className="text-center py-4">
            <Spinner animation="border" variant="primary" />
            <p className="mt-3 text-muted">Processing payment…</p>
          </div>
        ) : (
          <>
            {/* Plan summary */}
            <div className="p-3 mb-4 rounded" style={{ background: 'var(--surface-light, #f8f9fa)', border: '1px solid var(--border-color, #e2e8f0)' }}>
              <div className="d-flex justify-content-between align-items-center">
                <div>
                  <strong>{plan.label} Plan</strong>
                  <ul className="mb-0 mt-1 small text-muted ps-3">
                    {plan.features.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                </div>
                <div className="text-end">
                  <span style={{ fontSize: '1.5rem', fontWeight: 700 }}>{plan.price}</span>
                  <small className="text-muted">{plan.period}</small>
                </div>
              </div>
            </div>

            <Alert variant="info" className="small py-2">
              This is a <strong>demo environment</strong>. No real payment is processed. Use any card details.
            </Alert>

            {error && <Alert variant="danger" className="small py-2">{error}</Alert>}

            <Form onSubmit={handleSubmit}>
              <Form.Group className="mb-3">
                <Form.Label>Name on card</Form.Label>
                <Form.Control
                  placeholder="John Smith"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label>Card number</Form.Label>
                <Form.Control
                  placeholder="1234 5678 9012 3456"
                  value={cardNumber}
                  onChange={(e) => setCardNumber(formatCard(e.target.value))}
                  inputMode="numeric"
                />
              </Form.Group>

              <div className="d-flex gap-3">
                <Form.Group className="mb-3 flex-fill">
                  <Form.Label>Expiry</Form.Label>
                  <Form.Control
                    placeholder="MM/YY"
                    value={expiry}
                    onChange={(e) => setExpiry(formatExpiry(e.target.value))}
                    maxLength={5}
                    inputMode="numeric"
                  />
                </Form.Group>

                <Form.Group className="mb-3 flex-fill">
                  <Form.Label>CVC</Form.Label>
                  <Form.Control
                    placeholder="123"
                    value={cvc}
                    onChange={(e) => setCvc(e.target.value.replace(/\D/g, '').slice(0, 4))}
                    inputMode="numeric"
                  />
                </Form.Group>
              </div>

              <Button type="submit" variant={plan.color} className="w-100 mt-2">
                Pay {plan.price} — Upgrade to {plan.label}
              </Button>
            </Form>
          </>
        )}
      </Modal.Body>
    </Modal>
  );
};

export default PaymentModal;
