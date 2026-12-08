
import { useEffect, useId, useState } from 'react';
import mermaid from 'mermaid';

mermaid.initialize({
  startOnLoad: false,
  theme: 'base',
  securityLevel: 'strict',
  themeVariables: {
    background: '#101A24',
    primaryColor: '#223746',
    primaryTextColor: '#F0F6F8',
    primaryBorderColor: '#65B8C2',
    lineColor: '#8BCBD3',
    secondaryColor: '#1B2C3A',
    tertiaryColor: '#304653',
    textColor: '#F0F6F8',
    edgeLabelBackground: '#223746',
    nodeTextColor: '#F0F6F8',
    fontFamily: 'DM Sans',
  },
  flowchart: {
    curve: 'basis',
    htmlLabels: true,
  },
});

export default function MermaidDiagram({
  chart,
  className = 'diagram',
}) {
  const rawId = useId();
  const safeId =
    'mermaid-' + rawId.replace(/[^a-zA-Z0-9_-]/g, '');

  const [svg, setSvg] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function renderDiagram() {
      if (!chart || !chart.trim()) {
        setSvg('');
        setError('');
        return;
      }

      setSvg('');
      setError('');

      try {
        const result = await mermaid.render(
          safeId,
          chart.trim()
        );

        if (active) {
          setSvg(result.svg);
        }
      } catch (err) {
        console.error('Mermaid rendering error:', err);

        if (active) {
          setSvg('');
          setError(
            err?.message || 'Unable to render Mermaid diagram.'
          );
        }
      }
    }

    renderDiagram();

    return () => {
      active = false;
    };
  }, [chart, safeId]);

  if (error) {
    return (
      <div className={className}>
        <p>Diagram rendering failed.</p>
        <pre style={{ whiteSpace: 'pre-wrap' }}>
          {error}
        </pre>
      </div>
    );
  }

  return (
    <div
      className={className}
      dangerouslySetInnerHTML={{
        __html: svg || '<p>Rendering diagram...</p>',
      }}
    />
  );
}
