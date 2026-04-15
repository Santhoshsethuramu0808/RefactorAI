import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import api from '../services/api';

const STEPS = ['Welcome', 'Your Role', 'First Review'];

const ROLE_OPTIONS = [
  { value: 'developer', label: 'Developer', icon: '💻', desc: 'I write code and want AI feedback on my work' },
  { value: 'lead', label: 'Tech Lead', icon: '🏗️', desc: 'I review PRs and want to ensure code quality across my team' },
  { value: 'student', label: 'Student', icon: '🎓', desc: "I'm learning to code and want guidance on best practices" },
  { value: 'other', label: 'Other', icon: '👤', desc: 'Something else' },
];

const Onboarding = ({ onComplete }) => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [role, setRole] = useState('');
  const [loading, setLoading] = useState(false);

  const firstName = user?.first_name || user?.firstName || user?.email?.split('@')[0] || 'there';

  const handleFinish = async (dest = '/dashboard') => {
    setLoading(true);
    try {
      // Mark onboarding complete on backend (best-effort)
      await api.put('/auth/profile', { onboarding_completed: true });
    } catch (_) {
      // Non-fatal
    }
    setLoading(false);
    if (onComplete) onComplete();
    navigate(dest);
  };

  const s = {
    overlay: { position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.7)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '20px' },
    card: { background: '#fff', borderRadius: '20px', padding: '48px 40px', maxWidth: '540px', width: '100%', boxShadow: '0 20px 60px rgba(0,0,0,.25)' },
    steps: { display: 'flex', gap: '8px', marginBottom: '40px' },
    stepDot: (active, done) => ({ flex: 1, height: '4px', borderRadius: '2px', background: done || active ? 'linear-gradient(90deg,#6366f1,#8b5cf6)' : '#e2e8f0', transition: 'background .3s' }),
    title: { fontSize: '1.6rem', fontWeight: 800, color: '#0f172a', marginBottom: '8px' },
    sub: { color: '#64748b', marginBottom: '32px', lineHeight: 1.6 },
    roleGrid: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '32px' },
    roleCard: (selected) => ({
      border: `2px solid ${selected ? '#6366f1' : '#e2e8f0'}`,
      borderRadius: '12px', padding: '16px', cursor: 'pointer',
      background: selected ? '#eef2ff' : '#fff',
      transition: 'all .2s',
    }),
    roleIcon: { fontSize: '1.6rem', marginBottom: '6px' },
    roleLabel: { fontWeight: 700, fontSize: '0.9rem', color: '#1e293b' },
    roleDesc: { fontSize: '0.78rem', color: '#64748b', marginTop: '4px' },
    btnPrimary: { width: '100%', background: 'linear-gradient(135deg,#6366f1,#8b5cf6)', color: '#fff', border: 'none', borderRadius: '10px', padding: '14px', fontWeight: 700, fontSize: '1rem', cursor: 'pointer', marginTop: '4px' },
    btnSecondary: { background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '0.875rem', marginTop: '12px', display: 'block', margin: '12px auto 0' },
  };

  return (
    <div style={s.overlay}>
      <div style={s.card}>
        {/* Progress dots */}
        <div style={s.steps}>
          {STEPS.map((_, i) => (
            <div key={i} style={s.stepDot(i === step, i < step)} />
          ))}
        </div>

        {step === 0 && (
          <>
            <div style={{ fontSize: '3rem', marginBottom: '16px' }}>👋</div>
            <h2 style={s.title}>Welcome, {firstName}!</h2>
            <p style={s.sub}>
              You're all set up. ReFactorAI will review your code for bugs, security issues,
              and performance problems — powered by AI.<br /><br />
              Let's take 30 seconds to personalise your experience.
            </p>
            <button style={s.btnPrimary} onClick={() => setStep(1)}>Let's Go →</button>
            <button style={s.btnSecondary} onClick={() => handleFinish('/dashboard')}>Skip for now</button>
          </>
        )}

        {step === 1 && (
          <>
            <h2 style={s.title}>What describes you best?</h2>
            <p style={s.sub}>We'll tailor tips and suggestions to your role.</p>
            <div style={s.roleGrid}>
              {ROLE_OPTIONS.map((r) => (
                <div key={r.value} style={s.roleCard(role === r.value)} onClick={() => setRole(r.value)}>
                  <div style={s.roleIcon}>{r.icon}</div>
                  <div style={s.roleLabel}>{r.label}</div>
                  <div style={s.roleDesc}>{r.desc}</div>
                </div>
              ))}
            </div>
            <button style={{ ...s.btnPrimary, opacity: role ? 1 : 0.5 }} disabled={!role} onClick={() => setStep(2)}>
              Continue →
            </button>
          </>
        )}

        {step === 2 && (
          <>
            <div style={{ fontSize: '3rem', marginBottom: '16px' }}>🚀</div>
            <h2 style={s.title}>Submit your first review</h2>
            <p style={s.sub}>
              Paste any code snippet — even a few lines — and see ReFactorAI in action.
              Your first 10 reviews are completely free.
            </p>
            <div style={{ background: '#f8fafc', borderRadius: '12px', padding: '20px', marginBottom: '24px', border: '1px solid #e2e8f0' }}>
              {[['🔍', 'Instant AI analysis — results in under 10 seconds'],
                ['📊', 'Scored report with specific, actionable fixes'],
                ['🔒', 'Detects security vulnerabilities automatically'],
              ].map(([icon, text]) => (
                <div key={text} style={{ display: 'flex', gap: '12px', alignItems: 'center', marginBottom: '12px', lastChild: { marginBottom: 0 } }}>
                  <span style={{ fontSize: '1.2rem' }}>{icon}</span>
                  <span style={{ fontSize: '0.9rem', color: '#475569' }}>{text}</span>
                </div>
              ))}
            </div>
            <button style={s.btnPrimary} onClick={() => handleFinish('/editor')} disabled={loading}>
              {loading ? 'Setting up...' : 'Submit My First Review →'}
            </button>
            <button style={s.btnSecondary} onClick={() => handleFinish('/dashboard')}>Go to dashboard instead</button>
          </>
        )}
      </div>
    </div>
  );
};

export default Onboarding;
