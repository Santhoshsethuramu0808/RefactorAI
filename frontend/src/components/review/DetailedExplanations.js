/**
 * DetailedExplanations Component
 * Shows detailed code analysis explanations
 */
import React, { useState } from 'react';
import { FaShieldAlt, FaBolt, FaStar, FaBook, FaCode, FaChevronDown, FaChevronUp } from 'react-icons/fa';

const SECTIONS = [
  { key: 'code_structure',          title: 'Code Structure',  Icon: FaCode,      color: 'var(--primary)'  },
  { key: 'security_considerations', title: 'Security',         Icon: FaShieldAlt, color: 'var(--danger)'   },
  { key: 'performance_notes',       title: 'Performance',      Icon: FaBolt,      color: 'var(--warning)'  },
  { key: 'best_practices',          title: 'Best Practices',   Icon: FaStar,      color: 'var(--success)'  },
  { key: 'readability_assessment',  title: 'Readability',      Icon: FaBook,      color: 'var(--info)'     },
];

const SectionRow = ({ title, Icon, color, section }) => {
  const [open, setOpen] = useState(false);
  const count = section?.issues_count ?? 0;
  const text  = section?.explanation || 'No analysis available.';

  return (
    <div style={{ borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.06))' }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: '100%', background: 'none', border: 'none', cursor: 'pointer',
          padding: '10px 0', display: 'flex', alignItems: 'center', gap: '10px',
        }}
      >
        <div className="rounded-circle d-flex align-items-center justify-content-center tone-surface-high"
          style={{ width: 28, height: 28, flexShrink: 0 }}>
          <Icon style={{ color, fontSize: '0.75rem' }} />
        </div>
        <span style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: '0.88rem', textAlign: 'left', flex: 1 }}>
          {title}
        </span>
        {count > 0 && (
          <span className={`paas-badge ${count === 0 ? 'paas-badge-success' : 'paas-badge-warning'}`}
            style={{ fontSize: '0.7rem' }}>
            {count}
          </span>
        )}
        {open ? <FaChevronUp style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }} />
               : <FaChevronDown style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }} />}
      </button>
      {open && (
        <div style={{ padding: '0 0 12px 38px' }}>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.83rem', margin: 0, lineHeight: 1.6 }}>{text}</p>
        </div>
      )}
    </div>
  );
};

const DetailedExplanations = ({ detailed_explanations = {} }) => {
  if (!detailed_explanations || Object.keys(detailed_explanations).length === 0) return null;

  const available = SECTIONS.filter(s => detailed_explanations[s.key]);
  if (available.length === 0) return null;

  return (
    <div className="paas-card mb-3">
      <h6 className="fw-semibold mb-3" style={{ color: 'var(--text-primary)' }}>Detailed Explanations</h6>
      {available.map(s => (
        <SectionRow
          key={s.key}
          title={s.title}
          Icon={s.Icon}
          color={s.color}
          section={detailed_explanations[s.key]}
        />
      ))}
    </div>
  );
};

export default React.memo(DetailedExplanations);
