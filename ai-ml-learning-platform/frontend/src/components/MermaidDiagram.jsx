import { useEffect, useId, useState } from 'react';
import mermaid from 'mermaid';

mermaid.initialize({ startOnLoad: false, theme: 'dark', securityLevel: 'strict' });

export default function MermaidDiagram({ chart, className = 'diagram' }) {
  const rawId = useId();
  const safeId = 'mermaid-' + rawId.replace(/[^a-zA-Z0-9_-]/g, '');
  const [svg, setSvg] = useState('');
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    if (!chart || !chart.trim()) {
      setSvg('');
      setError(false);
      return;
    }
    setError(false);
    mermaid
      .render(safeId, chart.trim())
      .then((res) => {
        if (active) {
          setSvg(res.svg);
          setError(false);
        }
      })
      .catch(() => {
        if (active) {
          setSvg('');
          setError(true);
        }
      });
    return () => {
      active = false;
    };
  }, [chart, safeId]);

  if (error) {
    return (
      <div className={className}>
        <pre className="muted" style={{ whiteSpace: 'pre-wrap' }}>{chart}</pre>
      </div>
    );
  }

  return (
    <div
      className={className}
      dangerouslySetInnerHTML={{ __html: svg || '<p class="muted">Rendering diagram…</p>' }}
    />
  );
}
