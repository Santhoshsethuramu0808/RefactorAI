import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

const LandingPage = () => {
  const navigate = useNavigate();
  const [billingYearly, setBillingYearly] = useState(false);

  const features = [
    {
      icon: '🔍',
      title: 'AI-Powered Code Review',
      desc: 'Instantly catch bugs, security vulnerabilities, and code smells in 8 languages powered by Groq LLM.',
    },
    {
      icon: '🔒',
      title: 'Security Scanning',
      desc: 'Detect SQL injection, XSS, CSRF, and OWASP Top-10 vulnerabilities before they reach production.',
    },
    {
      icon: '⚡',
      title: 'Performance Analysis',
      desc: 'Identify algorithmic inefficiencies, memory leaks, and N+1 queries with actionable fixes.',
    },
    {
      icon: '📊',
      title: 'Quality Scorecard',
      desc: 'Every review scores your code on readability, maintainability, security, and performance.',
    },
    {
      icon: '🔄',
      title: 'GitHub PR Integration',
      desc: 'Connect your GitHub repo — every pull request is automatically reviewed by our AI.',
    },
    {
      icon: '📅',
      title: 'Scheduled Reviews',
      desc: 'Set up automatic daily, weekly, or monthly reviews to track code quality over time.',
    },
  ];

  const steps = [
    { num: '01', title: 'Paste or Upload Code', desc: 'Paste your code directly, upload a file, or connect a GitHub repository.' },
    { num: '02', title: 'AI Reviews Instantly', desc: 'Our AI analyses structure, security, bugs, and performance in seconds.' },
    { num: '03', title: 'Get Actionable Feedback', desc: 'Receive a scored report with specific fixes, improved code, and explanations.' },
  ];

  const plans = [
    {
      name: 'Free',
      price: '₹0',
      period: 'forever',
      features: ['10 reviews / month', 'Quick analysis', 'Basic scorecard', '7-day history', 'Community support'],
      cta: 'Get Started Free',
      highlight: false,
    },
    {
      name: 'Pro',
      price: billingYearly ? '₹1,999' : '₹2,499',
      period: billingYearly ? '/mo billed yearly' : '/month',
      features: ['100 reviews / month', 'Deep + Security review', 'Custom review rules', '90-day history', 'PDF export', 'Priority support'],
      cta: 'Start Pro Trial',
      highlight: true,
    },
    {
      name: 'Premium',
      price: billingYearly ? '₹6,799' : '₹8,499',
      period: billingYearly ? '/mo billed yearly' : '/month',
      features: ['1,000 reviews / month', 'Everything in Pro', 'Team collaboration', 'API access', 'Scheduled reviews', 'Unlimited history', 'Dedicated support'],
      cta: 'Start Premium Trial',
      highlight: false,
    },
  ];

  const testimonials = [
    { name: 'Arjun Mehta', role: 'Senior Engineer, Fintech Startup', text: 'ReFactorAI caught a critical SQL injection I missed in a PR. This tool pays for itself in one catch.', avatar: 'AM' },
    { name: 'Priya Nair', role: 'Full Stack Dev, SaaS Company', text: 'I use it before every code review with my team. My average score went from 61 to 84 in 3 months.', avatar: 'PN' },
    { name: 'Rohit Shah', role: 'Lead Developer, E-Commerce', text: 'The GitHub webhook integration is seamless. Every PR is auto-reviewed — no manual steps.', avatar: 'RS' },
  ];

  const s = {
    page: { fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif', color: '#1e293b', overflowX: 'hidden' },
    nav: { position: 'sticky', top: 0, background: 'rgba(255,255,255,0.95)', backdropFilter: 'blur(10px)', borderBottom: '1px solid #e2e8f0', zIndex: 100, padding: '0 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', height: '64px' },
    logo: { fontSize: '1.35rem', fontWeight: 700, background: 'linear-gradient(135deg,#6366f1,#8b5cf6)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' },
    navLinks: { display: 'flex', gap: '28px', listStyle: 'none', margin: 0, padding: 0 },
    navLink: { color: '#475569', textDecoration: 'none', fontSize: '0.9rem', fontWeight: 500, cursor: 'pointer' },
    btnPrimary: { background: 'linear-gradient(135deg,#6366f1,#8b5cf6)', color: '#fff', border: 'none', borderRadius: '8px', padding: '10px 22px', fontWeight: 600, fontSize: '0.9rem', cursor: 'pointer', transition: 'opacity .2s' },
    btnOutline: { background: 'transparent', color: '#6366f1', border: '2px solid #6366f1', borderRadius: '8px', padding: '9px 20px', fontWeight: 600, fontSize: '0.9rem', cursor: 'pointer' },
    hero: { background: 'linear-gradient(160deg,#f8f9ff 0%,#eef2ff 50%,#f5f3ff 100%)', padding: '96px 24px 80px', textAlign: 'center' },
    heroTitle: { fontSize: 'clamp(2rem,5vw,3.5rem)', fontWeight: 800, lineHeight: 1.15, margin: '0 auto 20px', maxWidth: '800px' },
    heroGrad: { background: 'linear-gradient(135deg,#6366f1,#8b5cf6)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' },
    heroSub: { fontSize: '1.15rem', color: '#64748b', maxWidth: '600px', margin: '0 auto 40px', lineHeight: 1.6 },
    heroCtas: { display: 'flex', gap: '16px', justifyContent: 'center', flexWrap: 'wrap' },
    btnLarge: { padding: '14px 32px', fontSize: '1rem', borderRadius: '10px', fontWeight: 700 },
    badge: { display: 'inline-block', background: '#eef2ff', color: '#6366f1', borderRadius: '20px', padding: '6px 16px', fontSize: '0.8rem', fontWeight: 600, marginBottom: '20px' },
    section: { padding: '80px 24px', maxWidth: '1200px', margin: '0 auto' },
    sectionTitle: { fontSize: '2rem', fontWeight: 700, textAlign: 'center', marginBottom: '12px' },
    sectionSub: { textAlign: 'center', color: '#64748b', marginBottom: '56px', fontSize: '1.05rem' },
    grid3: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(280px,1fr))', gap: '28px' },
    featureCard: { background: '#fff', borderRadius: '16px', padding: '28px', boxShadow: '0 1px 3px rgba(0,0,0,.08), 0 4px 16px rgba(99,102,241,.06)', border: '1px solid #e2e8f0' },
    featureIcon: { fontSize: '2rem', marginBottom: '14px' },
    featureTitle: { fontWeight: 700, marginBottom: '8px', fontSize: '1.05rem' },
    featureDesc: { color: '#64748b', lineHeight: 1.6, fontSize: '0.9rem', margin: 0 },
    stepsRow: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(240px,1fr))', gap: '32px', position: 'relative' },
    stepCard: { textAlign: 'center', padding: '24px' },
    stepNum: { fontSize: '3rem', fontWeight: 800, background: 'linear-gradient(135deg,#6366f1,#8b5cf6)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', lineHeight: 1 },
    pricingSection: { background: 'linear-gradient(160deg,#f8f9ff,#eef2ff)', padding: '80px 24px' },
    pricingInner: { maxWidth: '1100px', margin: '0 auto' },
    pricingToggle: { display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '12px', marginBottom: '48px' },
    planCards: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(280px,1fr))', gap: '24px' },
    planCard: (highlight) => ({
      background: highlight ? 'linear-gradient(135deg,#6366f1,#8b5cf6)' : '#fff',
      color: highlight ? '#fff' : '#1e293b',
      borderRadius: '20px',
      padding: '36px 28px',
      boxShadow: highlight ? '0 8px 40px rgba(99,102,241,.4)' : '0 1px 3px rgba(0,0,0,.08)',
      border: highlight ? 'none' : '1px solid #e2e8f0',
      transform: highlight ? 'scale(1.04)' : 'none',
      position: 'relative',
    }),
    planName: { fontWeight: 700, fontSize: '1.1rem', marginBottom: '8px' },
    planPrice: { fontSize: '2.5rem', fontWeight: 800, lineHeight: 1 },
    planPeriod: { fontSize: '0.85rem', opacity: 0.7, marginBottom: '28px', display: 'block' },
    planFeatures: { listStyle: 'none', padding: 0, margin: '0 0 32px', lineHeight: 2 },
    planCta: (highlight) => ({
      width: '100%', padding: '13px', borderRadius: '10px', fontWeight: 700, fontSize: '0.95rem', cursor: 'pointer', border: 'none',
      background: highlight ? '#fff' : 'linear-gradient(135deg,#6366f1,#8b5cf6)',
      color: highlight ? '#6366f1' : '#fff',
    }),
    testimonialSection: { padding: '80px 24px', maxWidth: '1200px', margin: '0 auto' },
    testimonialGrid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(280px,1fr))', gap: '24px' },
    testimonialCard: { background: '#fff', borderRadius: '16px', padding: '28px', boxShadow: '0 1px 3px rgba(0,0,0,.08)', border: '1px solid #e2e8f0' },
    avatar: { width: '44px', height: '44px', borderRadius: '50%', background: 'linear-gradient(135deg,#6366f1,#8b5cf6)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontWeight: 700, fontSize: '0.85rem' },
    ctaSection: { background: 'linear-gradient(135deg,#6366f1,#8b5cf6)', padding: '80px 24px', textAlign: 'center', color: '#fff' },
    footer: { background: '#0f172a', color: '#94a3b8', padding: '48px 24px', textAlign: 'center' },
  };

  return (
    <div style={s.page}>
      {/* ── Navbar ── */}
      <nav style={s.nav}>
        <span style={s.logo}>ReFactorAI</span>
        <ul style={s.navLinks}>
          <li><span style={s.navLink} onClick={() => document.getElementById('features')?.scrollIntoView({ behavior: 'smooth' })}>Features</span></li>
          <li><span style={s.navLink} onClick={() => document.getElementById('pricing')?.scrollIntoView({ behavior: 'smooth' })}>Pricing</span></li>
          <li><span style={s.navLink} onClick={() => navigate('/register')}>Docs</span></li>
        </ul>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button style={s.btnOutline} onClick={() => navigate('/login')}>Log In</button>
          <button style={s.btnPrimary} onClick={() => navigate('/register')}>Get Started Free</button>
        </div>
      </nav>

      {/* ── Hero ── */}
      <section style={s.hero}>
        <span style={s.badge}>✨ Powered by Groq LLM — results in seconds</span>
        <h1 style={s.heroTitle}>
          Write Better Code with{' '}
          <span style={s.heroGrad}>AI Code Review</span>
        </h1>
        <p style={s.heroSub}>
          ReFactorAI catches bugs, security vulnerabilities, and performance issues instantly —
          before they reach production. Used by developers to ship with confidence.
        </p>
        <div style={s.heroCtas}>
          <button style={{ ...s.btnPrimary, ...s.btnLarge }} onClick={() => navigate('/register')}>
            Start Free — No Credit Card
          </button>
          <button style={{ ...s.btnOutline, ...s.btnLarge }} onClick={() => navigate('/login')}>
            View Demo
          </button>
        </div>
        <p style={{ marginTop: '20px', color: '#94a3b8', fontSize: '0.85rem' }}>
          10 free reviews/month &nbsp;·&nbsp; No setup required &nbsp;·&nbsp; Cancel anytime
        </p>
      </section>

      {/* ── Stats Bar ── */}
      <div style={{ background: '#fff', borderBottom: '1px solid #e2e8f0', padding: '24px' }}>
        <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', justifyContent: 'space-around', flexWrap: 'wrap', gap: '16px', textAlign: 'center' }}>
          {[['10,000+', 'Reviews Run'], ['8', 'Languages Supported'], ['94%', 'Bugs Caught Rate'], ['< 10s', 'Avg Review Time']].map(([val, label]) => (
            <div key={label}>
              <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#6366f1' }}>{val}</div>
              <div style={{ fontSize: '0.85rem', color: '#64748b' }}>{label}</div>
            </div>
          ))}
        </div>
      </div>

      {/* ── Features ── */}
      <section id="features" style={s.section}>
        <h2 style={s.sectionTitle}>Everything you need to ship quality code</h2>
        <p style={s.sectionSub}>One tool. Six powerful review modes. Zero compromises.</p>
        <div style={s.grid3}>
          {features.map((f) => (
            <div key={f.title} style={s.featureCard}>
              <div style={s.featureIcon}>{f.icon}</div>
              <div style={s.featureTitle}>{f.title}</div>
              <p style={s.featureDesc}>{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── How It Works ── */}
      <div style={{ background: '#f8fafc', padding: '80px 24px' }}>
        <div style={{ maxWidth: '1100px', margin: '0 auto' }}>
          <h2 style={s.sectionTitle}>How it works</h2>
          <p style={s.sectionSub}>From code to feedback in three simple steps</p>
          <div style={s.stepsRow}>
            {steps.map((step) => (
              <div key={step.num} style={s.stepCard}>
                <div style={s.stepNum}>{step.num}</div>
                <h3 style={{ fontWeight: 700, margin: '12px 0 8px' }}>{step.title}</h3>
                <p style={{ color: '#64748b', lineHeight: 1.6, margin: 0 }}>{step.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Pricing ── */}
      <div id="pricing" style={s.pricingSection}>
        <div style={s.pricingInner}>
          <h2 style={{ ...s.sectionTitle, marginBottom: '12px' }}>Simple, transparent pricing</h2>
          <p style={{ ...s.sectionSub, marginBottom: '24px' }}>Start free. Scale when you're ready.</p>
          <div style={s.pricingToggle}>
            <span style={{ fontWeight: billingYearly ? 400 : 600 }}>Monthly</span>
            <button
              onClick={() => setBillingYearly(!billingYearly)}
              style={{ width: '48px', height: '26px', borderRadius: '13px', background: billingYearly ? '#6366f1' : '#cbd5e1', border: 'none', cursor: 'pointer', position: 'relative', transition: 'background .2s' }}
            >
              <span style={{ position: 'absolute', top: '3px', left: billingYearly ? '25px' : '3px', width: '20px', height: '20px', borderRadius: '50%', background: '#fff', transition: 'left .2s' }} />
            </button>
            <span style={{ fontWeight: billingYearly ? 600 : 400 }}>Yearly <span style={{ background: '#dcfce7', color: '#16a34a', borderRadius: '12px', padding: '2px 8px', fontSize: '0.78rem', marginLeft: '4px' }}>Save 20%</span></span>
          </div>
          <div style={s.planCards}>
            {plans.map((plan) => (
              <div key={plan.name} style={s.planCard(plan.highlight)}>
                {plan.highlight && (
                  <div style={{ position: 'absolute', top: '-12px', left: '50%', transform: 'translateX(-50%)', background: '#fbbf24', color: '#92400e', borderRadius: '12px', padding: '4px 14px', fontSize: '0.78rem', fontWeight: 700, whiteSpace: 'nowrap' }}>
                    Most Popular
                  </div>
                )}
                <div style={s.planName}>{plan.name}</div>
                <div style={s.planPrice}>{plan.price}</div>
                <span style={s.planPeriod}>{plan.period}</span>
                <ul style={s.planFeatures}>
                  {plan.features.map((f) => (
                    <li key={f} style={{ opacity: plan.highlight ? 0.9 : 1 }}>
                      <span style={{ marginRight: '8px' }}>✓</span>{f}
                    </li>
                  ))}
                </ul>
                <button style={s.planCta(plan.highlight)} onClick={() => navigate('/register')}>
                  {plan.cta}
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Testimonials ── */}
      <section style={s.testimonialSection}>
        <h2 style={s.sectionTitle}>Loved by developers</h2>
        <p style={s.sectionSub}>Join thousands of developers shipping better code</p>
        <div style={s.testimonialGrid}>
          {testimonials.map((t) => (
            <div key={t.name} style={s.testimonialCard}>
              <p style={{ color: '#475569', lineHeight: 1.7, marginBottom: '20px', fontStyle: 'italic' }}>"{t.text}"</p>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div style={s.avatar}>{t.avatar}</div>
                <div>
                  <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>{t.name}</div>
                  <div style={{ color: '#94a3b8', fontSize: '0.8rem' }}>{t.role}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ── CTA ── */}
      <div style={s.ctaSection}>
        <h2 style={{ fontSize: '2rem', fontWeight: 800, margin: '0 0 16px', color: '#fff' }}>Ready to write better code?</h2>
        <p style={{ color: 'rgba(255,255,255,.8)', marginBottom: '36px', fontSize: '1.05rem' }}>
          Start for free today. No credit card required.
        </p>
        <button
          style={{ background: '#fff', color: '#6366f1', border: 'none', borderRadius: '10px', padding: '15px 36px', fontWeight: 700, fontSize: '1rem', cursor: 'pointer' }}
          onClick={() => navigate('/register')}
        >
          Create Free Account
        </button>
      </div>

      {/* ── Footer ── */}
      <footer style={s.footer}>
        <div style={{ marginBottom: '20px', fontSize: '1.2rem', fontWeight: 700, color: '#e2e8f0' }}>ReFactorAI</div>
        <div style={{ display: 'flex', justifyContent: 'center', gap: '24px', marginBottom: '20px', flexWrap: 'wrap' }}>
          {['Features', 'Pricing', 'Privacy', 'Terms'].map((item) => (
            <span key={item} style={{ cursor: 'pointer', color: '#94a3b8', fontSize: '0.875rem' }}>{item}</span>
          ))}
        </div>
        <p style={{ margin: 0, fontSize: '0.8rem' }}>© {new Date().getFullYear()} ReFactorAI. All rights reserved.</p>
      </footer>
    </div>
  );
};

export default LandingPage;
