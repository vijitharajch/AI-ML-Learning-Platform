import ReactMarkdown from 'react-markdown';
import {
  AlertCircle,
  BrainCircuit,
  ChevronRight,
  Mic,
  MicOff,
  Send,
  Sparkles,
  Square,
  Trash2,
  Volume2
} from 'lucide-react';
import { MODE_META, VOICE_FALLBACK_PROMPTS } from '../data/learningData';
import { PageHeading } from './SharedUI';

export default function TutorView({
  msgs,
  prompt,
  setPrompt,
  busy,
  level,
  pref,
  speaking,
  voiceSupported,
  listening,
  voiceStatus,
  voiceFallbackOpen,
  onDismissVoice,
  onToggleVoice,
  onSend,
  onClearChat,
  onSpeak,
  onStopSpeaking,
  onChangeLevel,
  onChangePref
}) {
  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="AI PERSONAL TUTOR"
        title="Conversational ML Studio"
        subtitle="Ask questions by typing or voice, inspect code examples, and tailor explanation depth in real time."
        right={
          <button type="button" className="btn-soft" onClick={onClearChat} title="Reset chat messages">
            <Trash2 size={14} /> Clear conversation
          </button>
        }
      />

      <div className="tutor-workspace">
        <div className="chat-shell">
          <div className="chat-topbar">
            <div className="chat-persona">
              <div className="chat-avatar">
                <BrainCircuit size={18} />
              </div>
              <div>
                <b>LearnML Personal Mentor</b>
                <small>
                  Active profile: {level} · {MODE_META[pref]?.label || 'Text'} first
                </small>
              </div>
            </div>
            <span className="pill-badge lavender">AI TUTOR</span>
          </div>

          <div className="chat-stream">
            {msgs.map((m, i) => (
              <div className={'chat-msg ' + m.role} key={i}>
                <div className="chat-bubble">
                  <ReactMarkdown>{m.content}</ReactMarkdown>
                  {m.role === 'assistant' && (
                    <div className="bubble-actions">
                      <button type="button" className="listen-pill" onClick={() => onSpeak(m.content)}>
                        <Volume2 size={13} /> Listen
                      </button>
                      {speaking && (
                        <button type="button" className="listen-pill" onClick={onStopSpeaking}>
                          <Square size={11} /> Stop
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {busy && (
              <div className="typing-bubble" aria-live="polite">
                <span className="typing-dots">
                  <i />
                  <i />
                  <i />
                </span>
                <span>LearnML is thinking…</span>
              </div>
            )}
          </div>

          {(voiceStatus || voiceFallbackOpen) && (
            <div className="voice-drawer">
              <div className="voice-drawer-head">
                <span className={listening ? 'voice-live' : ''}>
                  {listening ? <Mic size={13} /> : <AlertCircle size={13} />}
                  {voiceStatus || 'Voice input fallback prompts'}
                </span>
                <button type="button" className="mini-link" onClick={onDismissVoice}>
                  Dismiss
                </button>
              </div>
              {voiceFallbackOpen && (
                <div className="voice-fallback-list">
                  <span className="demo-tag">DEMO VOICE FALLBACK</span>
                  {VOICE_FALLBACK_PROMPTS.map((vp) => (
                    <button
                      key={vp}
                      type="button"
                      className="prompt-chip"
                      onClick={() => {
                        setPrompt(vp);
                        onDismissVoice();
                      }}
                    >
                      “{vp}”
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          <form
            className="chat-composer"
            onSubmit={(e) => {
              e.preventDefault();
              onSend();
            }}
          >
            <input
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Ask about gradient descent, overfitting, Python implementations…"
            />
            <button
              type="button"
              className={'icon-btn ' + (listening ? 'listening' : '')}
              onClick={onToggleVoice}
              title={
                voiceSupported
                  ? listening
                    ? 'Stop voice input'
                    : 'Speak your question'
                  : 'Speech Recognition unsupported — click for fallback'
              }
              aria-label="Voice input"
            >
              {voiceSupported ? (listening ? <MicOff size={16} /> : <Mic size={16} />) : <MicOff size={16} />}
            </button>
            <button type="submit" className="send-btn" disabled={busy || !prompt.trim()} aria-label="Send message">
              <Send size={16} />
            </button>
          </form>
        </div>

        <aside className="tutor-rail">
          <div className="panel-editorial">
            <span className="eyebrow">RESPONSE CONTROLS</span>
            <h3>Tune your mentor</h3>

            <label className="field-label" htmlFor="tutor-level">
              Explanation depth
            </label>
            <select id="tutor-level" value={level} onChange={(e) => onChangeLevel(e.target.value)}>
              <option value="beginner">Beginner · Intuition &amp; analogies</option>
              <option value="intermediate">Intermediate · Formulas &amp; code</option>
              <option value="advanced">Advanced · Theory &amp; trade-offs</option>
            </select>

            <label className="field-label" htmlFor="tutor-pref">
              Preferred format
            </label>
            <select id="tutor-pref" value={pref} onChange={(e) => onChangePref(e.target.value)}>
              <option value="text">Text first</option>
              <option value="code">Code first</option>
              <option value="visual">Visual first</option>
              <option value="audio">Audio first</option>
            </select>

            <p className="muted" style={{ marginTop: 10 }}>
              {voiceSupported
                ? 'Microphone ready: click the mic icon to dictate questions.'
                : 'Speech Recognition unavailable in this browser; mic opens fallback prompts.'}
            </p>
          </div>

          <div className="panel-editorial">
            <span className="eyebrow">SUGGESTED PROMPTS</span>
            <h3>Try asking</h3>
            <div className="suggested-list">
              {[
                'Explain gradient descent with an intuitive analogy',
                'Write clean Python code for linear regression',
                'How do we diagnose overfitting vs underfitting?',
                'Compare Precision, Recall, and F1-score'
              ].map((q) => (
                <button key={q} className="suggested-btn" onClick={() => onSend(q)}>
                  <Sparkles size={13} />
                  <span>{q}</span>
                  <ChevronRight size={14} />
                </button>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
