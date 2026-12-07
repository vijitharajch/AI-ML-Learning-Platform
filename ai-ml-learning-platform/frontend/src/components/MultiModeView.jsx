import { CheckCircle2, Code2, Eye, Headphones, Mic, Play, Sparkles, Square, TrendingUp } from 'lucide-react';
import { MODE_META, TOPIC_CONTENT, topics } from '../data/learningData';
import { Diagram, PageHeading, PythonHighlightedCode } from './SharedUI';

export default function MultiModeView({
  topic,
  setTopic,
  studyMode,
  setStudyMode,
  pref,
  level,
  speaking,
  audioRate,
  setAudioRate,
  completedTopics,
  onToggleComplete,
  onSetDefaultPref,
  onOpenCodeInPlayground,
  onOpenVisualizer,
  onSendTutor,
  onSpeak,
  onStopSpeaking
}) {
  const active = TOPIC_CONTENT[topic] || TOPIC_CONTENT[topics[0]];

  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="MULTI-MODE LEARNING"
        title="Study in Four Modalities"
        subtitle="Switch effortlessly between Text, Code, Visual, and Audio views tailored to each Machine Learning topic."
      />

      <div className="mm-bar">
        <div className="mm-select-wrap">
          <label htmlFor="mm-topic-select">Active topic</label>
          <select id="mm-topic-select" value={topic} onChange={(e) => setTopic(e.target.value)}>
            {topics.map((x) => (
              <option key={x} value={x}>
                {x}
              </option>
            ))}
          </select>
        </div>

        <div className="mm-tabs" role="tablist" aria-label="Study modalities">
          {Object.entries(MODE_META).map(([key, meta]) => {
            const Icon = meta.Icon;
            return (
              <button
                key={key}
                role="tab"
                aria-selected={studyMode === key}
                className={'mm-tab ' + (studyMode === key ? 'active' : '')}
                onClick={() => setStudyMode(key)}
              >
                <Icon size={15} />
                <span>{meta.label}</span>
                {pref === key && <span className="pref-dot" title="Default mode" />}
              </button>
            );
          })}
        </div>

        <button
          className={'pill-toggle ' + (completedTopics.includes(topic) ? 'done' : '')}
          onClick={() => onToggleComplete(topic)}
        >
          <CheckCircle2 size={14} />
          {completedTopics.includes(topic) ? 'Completed' : 'Mark Completed'}
        </button>
      </div>

      <div className="panel-editorial mm-canvas" key={`${topic}-${studyMode}`}>
        <div className="mm-canvas-head">
          <div>
            <span className="eyebrow">
              {active.stage} · {active.difficulty} · {active.duration}
            </span>
            <h2>{topic}</h2>
          </div>
          <div className="btn-row" style={{ marginTop: 0 }}>
            {topic === 'Linear Regression' && (
              <button className="btn-soft" onClick={onOpenVisualizer}>
                <TrendingUp size={14} /> Open Interactive Visualizer
              </button>
            )}
            <button className="btn-soft" onClick={() => onSetDefaultPref(studyMode)}>
              Set {MODE_META[studyMode].label} as Default
            </button>
          </div>
        </div>

        {studyMode === 'text' && (
          <div className="mm-two-col">
            <div className="mm-subpanel">
              <span className="eyebrow">CONCEPTUAL OVERVIEW</span>
              <p className="lead-copy">{active.text.overview}</p>
              <div className="callout-lavender">
                <b>Intuition &amp; Analogy</b>
                <p>{active.text.analogy}</p>
              </div>
              <div className="formula-card">
                <span className="eyebrow">KEY EQUATION</span>
                <code>{active.text.formula}</code>
              </div>
            </div>

            <div className="mm-subpanel">
              <span className="eyebrow">ESSENTIAL TAKEAWAYS</span>
              <ul className="mm-points">
                {active.text.keyPoints.map((pt, idx) => (
                  <li key={idx}>
                    <CheckCircle2 size={15} />
                    <span>{pt}</span>
                  </li>
                ))}
              </ul>
              <div className="callout-note" style={{ marginTop: 14 }}>
                <b>Watch out:</b> {active.text.pitfalls}
              </div>
              <button
                className="btn-primary"
                onClick={() =>
                  onSendTutor(
                    `Explain ${topic} in clear text with an intuition-first breakdown and practice question.`,
                    'text'
                  )
                }
              >
                <Sparkles size={14} /> Deep Dive with AI Tutor
              </button>
            </div>
          </div>
        )}

        {studyMode === 'code' && (
          <div className="mm-code-panel">
            <div className="mm-code-bar">
              <div>
                <span className="eyebrow">PYTHON IMPLEMENTATION</span>
                <h3>{active.code.title}</h3>
              </div>
              <div className="btn-row" style={{ marginTop: 0 }}>
                <button
                  className="btn-soft"
                  onClick={() => onOpenCodeInPlayground(active.code.snippet, topic)}
                >
                  <Code2 size={14} /> Open in IDE Playground
                </button>
                <button
                  className="btn-primary"
                  onClick={() =>
                    onSendTutor(
                      `Walk me through Python implementation details for ${topic} at ${level} level.`,
                      'code'
                    )
                  }
                >
                  <Sparkles size={14} /> Explain Code with AI
                </button>
              </div>
            </div>

            <div className="ide-preview-box">
              <PythonHighlightedCode code={active.code.snippet} />
            </div>

            <div className="console-box">
              <div className="console-head">
                <span>Sample Expected Console Output</span>
                <span className="demo-tag">DEMO OUTPUT</span>
              </div>
              <pre>{active.code.demoOutput}</pre>
            </div>
          </div>
        )}

        {studyMode === 'visual' && (
          <div className="mm-two-col">
            <div className="mm-subpanel">
              <span className="eyebrow">CONCEPT ARCHITECTURE</span>
              <p className="muted" style={{ marginBottom: 10 }}>
                {active.visual.caption}
              </p>
              <Diagram
                id={'mm-' + topic.toLowerCase().replace(/[^a-z0-9]/g, '')}
                code={active.visual.diagram}
              />
            </div>

            <div className="mm-subpanel">
              <span className="eyebrow">MENTAL MODEL STEPS</span>
              <ul className="mm-points">
                {active.visual.mentalModel.map((step, i) => (
                  <li key={i}>
                    <span className="num-pill">{i + 1}</span>
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
              <div className="btn-row" style={{ marginTop: 16 }}>
                <button
                  className="btn-primary"
                  onClick={() =>
                    onSendTutor(
                      `Give me a visual ASCII diagram or step-by-step mental picture of ${topic}.`,
                      'visual'
                    )
                  }
                >
                  <Eye size={14} /> Visual Walkthrough in AI Tutor
                </button>
                {topic === 'Linear Regression' && (
                  <button className="btn-soft" onClick={onOpenVisualizer}>
                    Launch Interactive Graph
                  </button>
                )}
              </div>
            </div>
          </div>
        )}

        {studyMode === 'audio' && (
          <div>
            <div className="audio-studio-card">
              <div className="audio-studio-left">
                <div className="audio-badge-icon">
                  <Headphones size={22} />
                </div>
                <div>
                  <b>Narrated Concept Brief · {topic}</b>
                  <small>{active.audio.durationLabel} · Browser Speech Synthesis</small>
                </div>
              </div>
              <div className="audio-studio-controls">
                <label className="rate-label">
                  Speed
                  <select value={audioRate} onChange={(e) => setAudioRate(Number(e.target.value))}>
                    <option value={0.85}>0.85x</option>
                    <option value={1}>1.0x</option>
                    <option value={1.25}>1.25x</option>
                  </select>
                </label>
                {!speaking ? (
                  <button className="btn-primary" onClick={() => onSpeak(active.audio.script, audioRate)}>
                    <Play size={14} /> Play Audio Brief
                  </button>
                ) : (
                  <button className="btn-soft" onClick={onStopSpeaking}>
                    <Square size={14} /> Stop Audio
                  </button>
                )}
              </div>
            </div>

            <div className="mm-subpanel" style={{ marginTop: 14 }}>
              <span className="eyebrow">NARRATED TRANSCRIPT</span>
              <p className="audio-transcript">{active.audio.script}</p>
              <button
                className="btn-soft"
                onClick={() =>
                  onSendTutor(`Teach me ${topic} in a conversational spoken style suitable for listening.`, 'audio')
                }
              >
                <Mic size={14} /> Open Voice Q&amp;A in AI Tutor
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
