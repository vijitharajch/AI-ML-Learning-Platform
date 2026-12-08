import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Mic, MicOff, Pause, Play, Send, Square, Volume2, AlertCircle } from 'lucide-react';
import { api } from '../api';
import AiStatusBadge from './AiStatusBadge';

export default function VoiceLearning({ topics, topic, setTopic, level, adaptive, notify }) {
  const [script, setScript] = useState('');
  const [scriptMeta, setScriptMeta] = useState(null);
  const [loading, setLoading] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [paused, setPaused] = useState(false);
  const [ttsError, setTtsError] = useState('');
  const [rate, setRate] = useState(1.0);

  const [listening, setListening] = useState(false);
  const [voiceInput, setVoiceInput] = useState('');
  const [tutorReply, setTutorReply] = useState('');
  const [replyMeta, setReplyMeta] = useState(null);
  const [asking, setAsking] = useState(false);
  const recognitionRef = useRef(null);

  const SpeechRecognitionAPI =
    typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
  const ttsSupported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  useEffect(() => {
    return () => {
      if (ttsSupported) window.speechSynthesis.cancel();
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore
        }
      }
    };
  }, [ttsSupported]);

  const generateAudioLesson = async () => {
    setLoading(true);
    setTtsError('');
    try {
      const res = await api.audioScript({ topic, level, adaptive });
      setScript(res.script || '');
      setScriptMeta(res);
    } catch (err) {
      notify(err.message);
    } finally {
      setLoading(false);
    }
  };

  const playText = (rawText) => {
    setTtsError('');
    if (!ttsSupported) {
      const msg = 'Text-to-speech is not supported in this browser.';
      setTtsError(msg);
      return notify(msg);
    }
    const cleaned = (rawText || '').replace(/```[\s\S]*?```/g, ' ').replace(/[#*_`]/g, ' ');
    if (!cleaned.trim()) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(cleaned);
    utter.rate = rate;
    utter.onend = () => {
      setSpeaking(false);
      setPaused(false);
    };
    utter.onerror = (ev) => {
      setSpeaking(false);
      setPaused(false);
      setTtsError(`Audio playback error: ${ev?.error || 'speech synthesis failed'}`);
    };
    setSpeaking(true);
    setPaused(false);
    window.speechSynthesis.speak(utter);
  };

  const pauseOrResume = () => {
    if (!ttsSupported) return;
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
      setPaused(false);
    } else if (window.speechSynthesis.speaking) {
      window.speechSynthesis.pause();
      setPaused(true);
    }
  };

  const stopAudio = () => {
    if (!ttsSupported) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
    setPaused(false);
  };

  const toggleVoiceInput = () => {
    if (!SpeechRecognitionAPI) {
      notify('Speech recognition is unavailable in this browser; use the text box below.');
      return;
    }
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }
    const recognition = new SpeechRecognitionAPI();
    recognition.lang = 'en-US';
    recognition.interimResults = true;
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((r) => r[0].transcript)
        .join(' ');
      setVoiceInput(transcript);
    };
    recognition.onerror = () => {
      setListening(false);
      notify('Voice recognition stopped or permission denied.');
    };
    recognition.onend = () => {
      setListening(false);
    };
    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  };

  const askVoiceQuestion = async (e) => {
    e.preventDefault();
    if (!voiceInput.trim() || asking) return;
    setAsking(true);
    try {
      const res = await api.chat({
        message: voiceInput,
        level,
        preference: 'audio',
        history: [],
        adaptive,
      });
      setTutorReply(res.answer || '');
      setReplyMeta(res);
      if (ttsSupported && res.answer) {
        playText(res.answer);
      }
    } catch (err) {
      notify(err.message);
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="two">
      <div className="panel">
        <small>AUDIO LESSON GENERATOR</small>
        <h3>Listen to Topic Explanations</h3>
        <div className="quiz-config" style={{ marginTop: 12 }}>
          <div>
            <label>Topic</label>
            <select value={topic} onChange={(e) => setTopic(e.target.value)}>
              {topics.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <button type="button" className="primary" onClick={generateAudioLesson} disabled={loading}>
            <Volume2 size={14} /> {loading ? 'Generating…' : 'Generate Audio Script'}
          </button>
        </div>

        <label className="muted" style={{ display: 'block', marginBottom: 8 }}>
          Playback Speed: {rate}x
          <input
            type="range"
            min="0.7"
            max="1.5"
            step="0.1"
            value={rate}
            onChange={(e) => setRate(Number(e.target.value))}
            style={{ width: '100%', marginTop: 4 }}
          />
        </label>

        <div className="msg-actions" style={{ marginBottom: 12 }}>
          <button type="button" className="primary" disabled={!script} onClick={() => playText(script)}>
            <Play size={14} /> Play
          </button>
          <button type="button" className="secondary" disabled={!speaking} onClick={pauseOrResume}>
            <Pause size={14} /> {paused ? 'Resume' : 'Pause'}
          </button>
          <button type="button" className="secondary" onClick={stopAudio}>
            <Square size={14} /> Stop
          </button>
          {speaking && (
            <span className="badge badge-live">{paused ? 'Paused' : 'Playing Audio'}</span>
          )}
          <AiStatusBadge meta={scriptMeta} />
        </div>
        {ttsError && (
          <div className="error-banner" style={{ marginBottom: 10 }}>
            <AlertCircle size={14} /> <span>{ttsError}</span>
          </div>
        )}

        <div className="bubble">
          <ReactMarkdown>
            {script || 'Select a topic and click "Generate Audio Script" to create a spoken explanation.'}
          </ReactMarkdown>
        </div>
      </div>

      <div className="panel">
        <small>VOICE Q&A (WITH TEXT FALLBACK)</small>
        <h3>Ask by Voice or Text</h3>
        <p className="muted">
          {SpeechRecognitionAPI
            ? 'Click the microphone to dictate a Machine Learning question, then send to hear the AI Tutor reply.'
            : 'Speech-to-text is not supported in this browser. Type your question below to receive a spoken AI Tutor response.'}
        </p>

        <form onSubmit={askVoiceQuestion} className="auth-form">
          <div style={{ display: 'flex', gap: 8 }}>
            <button
              type="button"
              className={'secondary ' + (listening ? 'active-tab' : '')}
              onClick={toggleVoiceInput}
              style={{ marginTop: 0 }}
            >
              {listening ? <MicOff size={15} /> : <Mic size={15} />}
              {listening ? 'Stop Mic' : 'Speak'}
            </button>
            <input
              type="text"
              value={voiceInput}
              onChange={(e) => setVoiceInput(e.target.value)}
              placeholder="Ask a question aloud or type here…"
            />
            <button type="submit" className="primary" disabled={asking} style={{ marginTop: 0 }}>
              <Send size={14} />
            </button>
          </div>
        </form>

        {tutorReply && (
          <div style={{ marginTop: 14 }}>
            <div className="msg-actions" style={{ marginBottom: 8 }}>
              <button type="button" className="secondary" onClick={() => playText(tutorReply)}>
                <Volume2 size={14} /> Replay Answer
              </button>
              <button type="button" className="secondary" onClick={stopAudio}>
                <Square size={14} /> Stop
              </button>
              <AiStatusBadge meta={replyMeta} />
            </div>
            <div className="bubble">
              <ReactMarkdown>{tutorReply}</ReactMarkdown>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
