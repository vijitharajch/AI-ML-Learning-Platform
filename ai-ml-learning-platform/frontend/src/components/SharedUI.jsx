import { useEffect, useMemo, useState } from 'react';
import mermaid from 'mermaid';
import { flow } from '../data/learningData';

mermaid.initialize({
  startOnLoad: false,
  theme: 'base',
  securityLevel: 'strict',
  themeVariables: {
    background: '#FFFFFF',
    primaryColor: '#DCD2EE',
    primaryTextColor: '#303344',
    primaryBorderColor: '#BEB0DC',
    secondaryColor: '#DCE8F5',
    tertiaryColor: '#DCE9DF',
    lineColor: '#777985',
    textColor: '#303344',
    fontFamily: 'Plus Jakarta Sans, Inter, sans-serif'
  }
});

export function PageHeading({ eyebrow, title, subtitle, right }) {
  return (
    <div className="page-head">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {right && <div className="page-head-right">{right}</div>}
    </div>
  );
}

export function ProgressRing({ value = 0, size = 72, stroke = 6.5, color = '#6D5B97', label }) {
  const clamped = Math.max(0, Math.min(100, Number(value) || 0));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="ring-wrap" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-label={label || `${clamped}%`}>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#ECEAE4" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
          style={{ transition: 'stroke-dashoffset 0.55s cubic-bezier(0.22, 1, 0.36, 1)' }}
        />
      </svg>
      <span className="ring-val">{clamped}%</span>
    </div>
  );
}

export function Diagram({ id = 'learnml-flow', code = flow }) {
  const [svg, setSvg] = useState('');
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    setFailed(false);
    mermaid
      .render(id + '-' + Math.random().toString(36).slice(2, 7), code)
      .then((res) => {
        if (active) setSvg(res.svg);
      })
      .catch(() => {
        if (active) {
          setSvg('');
          setFailed(true);
        }
      });
    return () => {
      active = false;
    };
  }, [id, code]);

  if (failed) {
    return (
      <div className="diagram">
        <pre className="muted" style={{ margin: 0 }}>
          {code}
        </pre>
      </div>
    );
  }
  return <div className="diagram" dangerouslySetInnerHTML={{ __html: svg }} />;
}

export function HeroIllustration() {
  return (
    <svg viewBox="0 0 360 240" className="hero-svg" aria-hidden="true">
      <defs>
        <linearGradient id="heroCardGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.95" />
          <stop offset="100%" stopColor="#F5F3EE" stopOpacity="0.92" />
        </linearGradient>
        <linearGradient id="curveGrad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#7C6AA8" />
          <stop offset="100%" stopColor="#4F7EA8" />
        </linearGradient>
      </defs>
      {/* Soft organic backdrop blobs */}
      <circle cx="255" cy="92" r="82" fill="#DCE8F5" opacity="0.6" />
      <circle cx="115" cy="158" r="68" fill="#DCD2EE" opacity="0.55" />
      <circle cx="275" cy="176" r="46" fill="#DCE9DF" opacity="0.7" />

      {/* Main layered studio card */}
      <rect x="44" y="28" width="268" height="170" rx="18" fill="url(#heroCardGrad)" stroke="#E4E1DA" strokeWidth="1.2" />
      <line x1="68" y1="62" x2="288" y2="62" stroke="#ECE9E2" strokeWidth="1" />
      <circle cx="72" cy="45" r="4.5" fill="#F6E3D8" stroke="#D9B7A2" />
      <circle cx="87" cy="45" r="4.5" fill="#DCE9DF" stroke="#AFC7B5" />
      <circle cx="102" cy="45" r="4.5" fill="#DCE8F5" stroke="#B1C7DF" />
      <rect x="196" y="38" width="88" height="14" rx="7" fill="#DCD2EE" />

      {/* Smooth regression curve & data nodes */}
      <path d="M 76 164 Q 146 150, 186 118 T 288 78" fill="none" stroke="url(#curveGrad)" strokeWidth="2.8" strokeLinecap="round" />
      <line x1="96" y1="156" x2="96" y2="140" stroke="#B8707C" strokeDasharray="3 3" strokeWidth="1.3" />
      <line x1="158" y1="136" x2="158" y2="152" stroke="#B8707C" strokeDasharray="3 3" strokeWidth="1.3" />
      <line x1="226" y1="98" x2="226" y2="82" stroke="#B8707C" strokeDasharray="3 3" strokeWidth="1.3" />

      <circle cx="96" cy="140" r="5" fill="#4F7EA8" stroke="#FFFFFF" strokeWidth="1.8" />
      <circle cx="128" cy="144" r="4.5" fill="#4F7EA8" stroke="#FFFFFF" strokeWidth="1.8" />
      <circle cx="158" cy="152" r="5" fill="#4F7EA8" stroke="#FFFFFF" strokeWidth="1.8" />
      <circle cx="192" cy="113" r="5" fill="#6D5B97" stroke="#FFFFFF" strokeWidth="1.8" />
      <circle cx="226" cy="82" r="5" fill="#4F7EA8" stroke="#FFFFFF" strokeWidth="1.8" />
      <circle cx="264" cy="92" r="4.5" fill="#4F7EA8" stroke="#FFFFFF" strokeWidth="1.8" />

      {/* Floating pill badges */}
      <g transform="translate(18, 128)">
        <rect width="108" height="36" rx="11" fill="#FFFFFF" stroke="#E4E1DA" />
        <rect x="10" y="10" width="16" height="16" rx="5" fill="#DCE9DF" />
        <path d="M14 18 L17 21 L22 15" fill="none" stroke="#325C41" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        <text x="34" y="22" fontSize="10.5" fontWeight="700" fill="#303344">R² 0.94</text>
      </g>

      <g transform="translate(228, 166)">
        <rect width="114" height="36" rx="11" fill="#FFFFFF" stroke="#E4E1DA" />
        <circle cx="20" cy="18" r="8" fill="#DCD2EE" />
        <text x="34" y="22" fontSize="10" fontWeight="700" fill="#303344">Live Studio</text>
      </g>
    </svg>
  );
}

export function TopicIllustration({ topic }) {
  const variant = topic;
  return (
    <svg viewBox="0 0 220 92" className="topic-thumb" aria-hidden="true">
      {variant === 'Linear Regression' && (
        <>
          <rect width="220" height="92" rx="12" fill="#F4EFFA" />
          <line x1="22" y1="74" x2="196" y2="20" stroke="#6D5B97" strokeWidth="2.5" strokeLinecap="round" />
          {[[36, 64], [64, 66], [92, 48], [122, 46], [152, 30], [180, 28]].map(([cx, cy], i) => (
            <circle key={i} cx={cx} cy={cy} r="4.5" fill="#4F7EA8" stroke="#FFFFFF" strokeWidth="1.5" />
          ))}
        </>
      )}
      {variant === 'Logistic Regression' && (
        <>
          <rect width="220" height="92" rx="12" fill="#EEF4FA" />
          <line x1="20" y1="46" x2="200" y2="46" stroke="#C5D5E6" strokeDasharray="4 4" strokeWidth="1.2" />
          <path d="M 24 72 C 88 72, 92 20, 196 20" fill="none" stroke="#4F7EA8" strokeWidth="2.6" strokeLinecap="round" />
          <circle cx="48" cy="70" r="4.5" fill="#B8707C" stroke="#FFFFFF" strokeWidth="1.5" />
          <circle cx="72" cy="68" r="4.5" fill="#B8707C" stroke="#FFFFFF" strokeWidth="1.5" />
          <circle cx="148" cy="22" r="4.5" fill="#4E7D5E" stroke="#FFFFFF" strokeWidth="1.5" />
          <circle cx="174" cy="20" r="4.5" fill="#4E7D5E" stroke="#FFFFFF" strokeWidth="1.5" />
        </>
      )}
      {variant === 'Decision Trees' && (
        <>
          <rect width="220" height="92" rx="12" fill="#EFF6F1" />
          <line x1="110" y1="24" x2="64" y2="52" stroke="#85A790" strokeWidth="1.8" />
          <line x1="110" y1="24" x2="156" y2="52" stroke="#85A790" strokeWidth="1.8" />
          <line x1="64" y1="52" x2="40" y2="74" stroke="#85A790" strokeWidth="1.5" />
          <line x1="64" y1="52" x2="88" y2="74" stroke="#85A790" strokeWidth="1.5" />
          <rect x="92" y="12" width="36" height="18" rx="6" fill="#FFFFFF" stroke="#B7CEBE" />
          <rect x="46" y="44" width="36" height="16" rx="6" fill="#DCE9DF" stroke="#9EBDA7" />
          <rect x="138" y="44" width="36" height="16" rx="6" fill="#DCD2EE" stroke="#BEB0DC" />
          <circle cx="40" cy="74" r="6" fill="#4E7D5E" />
          <circle cx="88" cy="74" r="6" fill="#6D5B97" />
        </>
      )}
      {variant === 'Random Forest' && (
        <>
          <rect width="220" height="92" rx="12" fill="#FBF2EC" />
          {[48, 110, 172].map((cx, idx) => (
            <g key={idx}>
              <line x1={cx} y1="24" x2={cx - 18} y2="54" stroke="#C8A794" strokeWidth="1.5" />
              <line x1={cx} y1="24" x2={cx + 18} y2="54" stroke="#C8A794" strokeWidth="1.5" />
              <circle cx={cx} cy="22" r="7" fill="#FFFFFF" stroke="#D8BBA9" />
              <circle cx={cx - 18} cy="56" r="6" fill="#DCE9DF" stroke="#A6C1AE" />
              <circle cx={cx + 18} cy="56" r="6" fill="#DCD2EE" stroke="#BEB0DC" />
            </g>
          ))}
          <rect x="76" y="69" width="68" height="14" rx="7" fill="#FFFFFF" stroke="#E0C8B9" />
          <text x="110" y="79" fontSize="8" fontWeight="700" textAnchor="middle" fill="#6B4D3E">ENSEMBLE VOTE</text>
        </>
      )}
      {variant === 'K-Means Clustering' && (
        <>
          <rect width="220" height="92" rx="12" fill="#EEF4FA" />
          <circle cx="62" cy="36" r="24" fill="#DCD2EE" opacity="0.55" />
          <circle cx="154" cy="56" r="26" fill="#DCE9DF" opacity="0.65" />
          {[[48, 30], [72, 26], [56, 46], [76, 44]].map(([x, y], i) => (
            <circle key={'a' + i} cx={x} cy={y} r="3.8" fill="#6D5B97" />
          ))}
          {[[138, 50], [164, 44], [148, 66], [170, 64]].map(([x, y], i) => (
            <circle key={'b' + i} cx={x} cy={y} r="3.8" fill="#4E7D5E" />
          ))}
          <path d="M58 32 L66 40 M66 32 L58 40" stroke="#303344" strokeWidth="2" strokeLinecap="round" />
          <path d="M150 52 L158 60 M158 52 L150 60" stroke="#303344" strokeWidth="2" strokeLinecap="round" />
        </>
      )}
      {variant === 'Neural Networks' && (
        <>
          <rect width="220" height="92" rx="12" fill="#F4EFFA" />
          {[28, 64].map((y1) =>
            [20, 46, 72].map((y2) => (
              <line key={`l1-${y1}-${y2}`} x1="48" y1={y1} x2="110" y2={y2} stroke="#CFC5E4" strokeWidth="1.2" />
            ))
          )}
          {[20, 46, 72].map((y2) =>
            [34, 58].map((y3) => (
              <line key={`l2-${y2}-${y3}`} x1="110" y1={y2} x2="172" y2={y3} stroke="#C1D4E6" strokeWidth="1.2" />
            ))
          )}
          {[28, 64].map((y, i) => (
            <circle key={'i' + i} cx="48" cy={y} r="6.5" fill="#FFFFFF" stroke="#8F7DB8" strokeWidth="1.8" />
          ))}
          {[20, 46, 72].map((y, i) => (
            <circle key={'h' + i} cx="110" cy={y} r="6.5" fill="#DCD2EE" stroke="#6D5B97" strokeWidth="1.6" />
          ))}
          {[34, 58].map((y, i) => (
            <circle key={'o' + i} cx="172" cy={y} r="6.5" fill="#DCE9DF" stroke="#4E7D5E" strokeWidth="1.6" />
          ))}
        </>
      )}
      {variant === 'Model Evaluation' && (
        <>
          <rect width="220" height="92" rx="12" fill="#EFF6F1" />
          <rect x="30" y="18" width="54" height="56" rx="8" fill="#FFFFFF" stroke="#C5D8CA" />
          <rect x="36" y="24" width="19" height="19" rx="4" fill="#DCE9DF" />
          <rect x="59" y="24" width="19" height="19" rx="4" fill="#F6E3D8" />
          <rect x="36" y="47" width="19" height="19" rx="4" fill="#F6E3D8" />
          <rect x="59" y="47" width="19" height="19" rx="4" fill="#DCE9DF" />
          <path d="M 106 70 Q 124 22, 192 20" fill="none" stroke="#4E7D5E" strokeWidth="2.4" strokeLinecap="round" />
          <line x1="106" y1="70" x2="192" y2="20" stroke="#C7C4BC" strokeDasharray="3 3" strokeWidth="1.2" />
        </>
      )}
    </svg>
  );
}

export function WeeklyActivityChart({ attempts = [] }) {
  const days = useMemo(() => {
    const out = [];
    const now = new Date();
    for (let i = 6; i >= 0; i--) {
      const d = new Date(now);
      d.setDate(now.getDate() - i);
      const key = d.toISOString().slice(0, 10);
      const label = d.toLocaleDateString(undefined, { weekday: 'short' });
      const count = attempts.filter((a) => a.created_at && a.created_at.slice(0, 10) === key).length;
      out.push({ key, label, count });
    }
    return out;
  }, [attempts]);

  const maxCount = Math.max(...days.map((d) => d.count), 1);

  return (
    <div className="weekly-chart">
      <div className="weekly-bars">
        {days.map((d) => {
          const heightPct = d.count === 0 ? 10 : Math.max(22, Math.round((d.count / maxCount) * 100));
          return (
            <div className="weekly-col" key={d.key} title={`${d.label}: ${d.count} quiz ${d.count === 1 ? 'attempt' : 'attempts'}`}>
              <div className="weekly-bar-track">
                <div
                  className={'weekly-bar-fill ' + (d.count > 0 ? 'has-data' : '')}
                  style={{ height: `${heightPct}%` }}
                />
              </div>
              <span className="weekly-day">{d.label}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function QuizPerformanceChart({ attempts = [] }) {
  const recent = useMemo(() => attempts.slice(0, 7).reverse(), [attempts]);

  if (!recent.length) {
    return (
      <div className="mini-empty">
        <p className="muted">Complete quizzes to visualize your score trend.</p>
      </div>
    );
  }

  return (
    <div className="perf-trend">
      {recent.map((a, idx) => (
        <div className="perf-row" key={a.id || idx}>
          <span className="perf-topic">{a.topic}</span>
          <div className="perf-bar-bg">
            <div
              className={'perf-bar-fill ' + (a.percentage >= 70 ? 'good' : 'warn')}
              style={{ width: `${a.percentage}%` }}
            />
          </div>
          <b>{a.percentage}%</b>
        </div>
      ))}
    </div>
  );
}

const PY_KEYWORDS = new Set([
  'import',
  'from',
  'as',
  'def',
  'return',
  'if',
  'elif',
  'else',
  'for',
  'in',
  'while',
  'class',
  'True',
  'False',
  'None',
  'and',
  'or',
  'not',
  'with',
  'try',
  'except'
]);

const PY_BUILTINS = new Set(['print', 'len', 'round', 'range', 'float', 'int', 'str', 'list', 'dict', 'sum', 'max', 'min']);

export function PythonHighlightedCode({ code = '' }) {
  const lines = useMemo(() => code.split('\n'), [code]);

  const highlightLine = (line, lineIdx) => {
    const commentIdx = line.indexOf('#');
    const codePart = commentIdx >= 0 ? line.slice(0, commentIdx) : line;
    const commentPart = commentIdx >= 0 ? line.slice(commentIdx) : '';

    const tokens = [];
    const tokenRegex = /(f?"[^"]*"|f?'[^']*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b)/g;
    let lastIndex = 0;
    let match;
    let k = 0;

    while ((match = tokenRegex.exec(codePart)) !== null) {
      if (match.index > lastIndex) {
        tokens.push(codePart.slice(lastIndex, match.index));
      }
      const word = match[0];
      if (word.startsWith('"') || word.startsWith("'") || word.startsWith('f"') || word.startsWith("f'")) {
        tokens.push(
          <span key={`s-${lineIdx}-${k++}`} className="tok-str">
            {word}
          </span>
        );
      } else if (/^\d/.test(word)) {
        tokens.push(
          <span key={`n-${lineIdx}-${k++}`} className="tok-num">
            {word}
          </span>
        );
      } else if (PY_KEYWORDS.has(word)) {
        tokens.push(
          <span key={`kw-${lineIdx}-${k++}`} className="tok-kw">
            {word}
          </span>
        );
      } else if (PY_BUILTINS.has(word)) {
        tokens.push(
          <span key={`bi-${lineIdx}-${k++}`} className="tok-bi">
            {word}
          </span>
        );
      } else {
        tokens.push(word);
      }
      lastIndex = tokenRegex.lastIndex;
    }

    if (lastIndex < codePart.length) {
      tokens.push(codePart.slice(lastIndex));
    }
    if (commentPart) {
      tokens.push(
        <span key={`c-${lineIdx}`} className="tok-com">
          {commentPart}
        </span>
      );
    }
    return tokens.length ? tokens : ' ';
  };

  return (
    <>
      {lines.map((line, i) => (
        <div key={i} className="hl-line">
          {highlightLine(line, i)}
        </div>
      ))}
    </>
  );
}
