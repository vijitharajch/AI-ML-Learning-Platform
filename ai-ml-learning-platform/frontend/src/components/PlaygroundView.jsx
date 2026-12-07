import { useMemo, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { Check, Code2, Copy, FileCode2, Play, RotateCcw, Sparkles, Terminal } from 'lucide-react';
import { PLAYGROUND_SAMPLES } from '../data/learningData';
import { PageHeading, PythonHighlightedCode } from './SharedUI';

export default function PlaygroundView({
  sampleId,
  codeText,
  setCodeText,
  simOutput,
  copied,
  codeAiReply,
  codeAiBusy,
  health,
  onSelectSample,
  onCopyCode,
  onRunDemo,
  onExplainCode
}) {
  const preRef = useRef(null);
  const gutterRef = useRef(null);

  const lineCount = useMemo(() => codeText.split('\n').length, [codeText]);
  const activeSample = PLAYGROUND_SAMPLES.find((s) => s.id === sampleId);

  const syncScroll = (e) => {
    if (preRef.current) {
      preRef.current.scrollTop = e.target.scrollTop;
      preRef.current.scrollLeft = e.target.scrollLeft;
    }
    if (gutterRef.current) {
      gutterRef.current.scrollTop = e.target.scrollTop;
    }
  };

  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="PYTHON ML SANDBOX"
        title="IDE Code Playground"
        subtitle="Inspect and edit ML templates with syntax highlighting, preview static demo output, or review code with the AI Tutor."
        right={<span className="demo-tag">DEMO SANDBOX · NO SERVER EXECUTION</span>}
      />

      <div className="ide-shell">
        {/* Left File / Template Navigator */}
        <aside className="ide-explorer">
          <div className="ide-explorer-head">
            <span className="eyebrow">TEMPLATES</span>
          </div>
          <div className="ide-file-list">
            {PLAYGROUND_SAMPLES.map((s) => (
              <button
                key={s.id}
                className={'ide-file-btn ' + (sampleId === s.id ? 'active' : '')}
                onClick={() => onSelectSample(s.id)}
              >
                <FileCode2 size={15} />
                <div>
                  <b>{s.filename}</b>
                  <small>{s.topic}</small>
                </div>
              </button>
            ))}
          </div>
          <div className="ide-explorer-note">
            <b>Safe Demo Environment</b>
            <p>
              Python is not executed on the backend or via eval. Use <b>Demo Run</b> for static previews or{' '}
              <b>Explain with AI</b> via <code>/api/chat</code>.
            </p>
          </div>
        </aside>

        {/* Center Editor */}
        <section className="ide-editor-pane">
          <div className="ide-toolbar">
            <div className="ide-tab-active">
              <Code2 size={14} />
              <span>{activeSample?.filename || 'workspace.py'}</span>
            </div>
            <div className="ide-tool-actions">
              <button type="button" className="btn-soft btn-xs" onClick={onCopyCode}>
                {copied ? <Check size={13} /> : <Copy size={13} />}
                {copied ? 'Copied' : 'Copy'}
              </button>
              <button type="button" className="btn-soft btn-xs" onClick={() => onSelectSample(sampleId)}>
                <RotateCcw size={13} /> Reset
              </button>
              <button type="button" className="btn-primary btn-xs" onClick={onRunDemo}>
                <Play size={13} /> Demo Run
              </button>
            </div>
          </div>

          <div className="ide-code-stage">
            <div className="ide-gutter" ref={gutterRef} aria-hidden="true">
              {Array.from({ length: lineCount }, (_, i) => (
                <span key={i}>{i + 1}</span>
              ))}
            </div>
            <div className="ide-overlay-wrap">
              <pre className="ide-highlight-layer" ref={preRef} aria-hidden="true">
                <PythonHighlightedCode code={codeText} />
              </pre>
              <textarea
                className="ide-input-layer"
                value={codeText}
                spellCheck={false}
                aria-label="Python code editor"
                onScroll={syncScroll}
                onChange={(e) => setCodeText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Tab') {
                    e.preventDefault();
                    const start = e.target.selectionStart;
                    const end = e.target.selectionEnd;
                    const updated = codeText.substring(0, start) + '    ' + codeText.substring(end);
                    setCodeText(updated);
                    requestAnimationFrame(() => {
                      e.target.selectionStart = e.target.selectionEnd = start + 4;
                    });
                  }
                }}
              />
            </div>
          </div>

          <div className="ide-bottom-bar">
            <span>{activeSample?.description || 'Editable Python snippet'}</span>
            <button type="button" className="btn-soft btn-xs" onClick={onExplainCode} disabled={codeAiBusy}>
              <Sparkles size={13} /> {codeAiBusy ? 'Analyzing…' : 'Explain with AI Tutor'}
            </button>
          </div>
        </section>

        {/* Right Output Console & AI Mentor */}
        <aside className="ide-output-pane">
          <div className="ide-console-card">
            <div className="console-head">
              <span className="eyebrow">
                <Terminal size={12} /> CONSOLE OUTPUT
              </span>
              <span className="demo-tag">DEMO PREVIEW</span>
            </div>
            <div className="console-box">
              {simOutput ? (
                <>
                  <div className="console-title">{simOutput.title}</div>
                  <pre>{simOutput.lines}</pre>
                </>
              ) : (
                <p className="muted" style={{ margin: 0 }}>
                  Click <b>Demo Run</b> to preview expected output for the selected template or static{' '}
                  <code>print()</code> expressions.
                </p>
              )}
            </div>
          </div>

          <div className="ide-mentor-card">
            <div className="console-head">
              <span className="eyebrow">AI CODE MENTOR</span>
              <span className="pill-badge sage">{health?.status === 'ok' ? 'LIVE API' : 'OFFLINE'}</span>
            </div>
            {codeAiBusy ? (
              <div className="typing-bubble">
                <span className="typing-dots">
                  <i />
                  <i />
                  <i />
                </span>
                <span>Inspecting code…</span>
              </div>
            ) : codeAiReply ? (
              <div className="ai-code-md">
                <ReactMarkdown>{codeAiReply}</ReactMarkdown>
              </div>
            ) : (
              <p className="muted">
                Click <b>Explain with AI Tutor</b> to receive a line-by-line walkthrough and improvement tips via{' '}
                <code>/api/chat</code>.
              </p>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
