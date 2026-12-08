import { useState } from 'react';
import { BookOpen, CheckCircle2, Code2, Compass, Network, Sparkles, Volume2 } from 'lucide-react';
import { api } from '../api';
import AiStatusBadge from './AiStatusBadge';

const QUESTIONS = [
  {
    id: 'grasp',
    prompt: 'When learning a brand-new Machine Learning concept, what helps it click fastest for you?',
    options: [
      { label: 'A clear written analogy and step-by-step summary', mode: 'text', points: 2 },
      { label: 'A runnable Python example I can read and tweak', mode: 'code', points: 2 },
      { label: 'A flowchart or diagram showing how data flows', mode: 'visual', points: 2 },
      { label: 'Hearing someone talk through the intuition out loud', mode: 'audio', points: 2 },
    ],
  },
  {
    id: 'debug',
    prompt: 'When you get stuck on a model evaluation metric (like precision vs. recall), what do you look for?',
    options: [
      { label: 'A structured breakdown comparing definitions and trade-offs', mode: 'text', points: 2 },
      { label: 'A scikit-learn snippet printing the confusion matrix', mode: 'code', points: 2 },
      { label: 'A visual decision diagram or boundary chart', mode: 'visual', points: 2 },
      { label: 'A concise spoken walkthrough I can listen to', mode: 'audio', points: 2 },
    ],
  },
  {
    id: 'depth',
    prompt: 'What is your current comfort level with Python and Machine Learning?',
    options: [
      { label: 'New to ML — start with everyday analogies and simple code', level: 'beginner' },
      { label: 'Comfortable with Python & basics — include formulas and scikit-learn', level: 'intermediate' },
      { label: 'Experienced — focus on math derivations, complexity, and edge cases', level: 'advanced' },
    ],
  },
  {
    id: 'secondary',
    prompt: 'Which secondary format makes a great follow-up after the main explanation?',
    options: [
      { label: 'Key takeaways checklist in Markdown', mode: 'text', points: 1 },
      { label: 'Python implementation exercise', mode: 'code', points: 1 },
      { label: 'Mermaid architecture/workflow diagram', mode: 'visual', points: 1 },
      { label: 'Audio recap for hands-free review', mode: 'audio', points: 1 },
    ],
  },
];

const MODE_META = {
  text: { label: 'Text Explanations', Icon: BookOpen, desc: 'Structured notes, analogies, and key takeaways.' },
  code: { label: 'Code-First Practice', Icon: Code2, desc: 'Runnable Python snippets and scikit-learn workflows.' },
  visual: { label: 'Visual Diagrams', Icon: Network, desc: 'Mermaid flowcharts and interactive ML visualizations.' },
  audio: { label: 'Voice & Audio', Icon: Volume2, desc: 'Spoken walkthroughs with text-to-speech playback.' },
};

export default function LearningStyleOnboarding({
  currentLevel,
  currentPref,
  savedProfile,
  onApplyProfile,
}) {
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(savedProfile || null);
  const [saving, setSaving] = useState(false);

  const allAnswered = QUESTIONS.every((q) => answers[q.id] !== undefined);

  const computeAndSave = async () => {
    if (!allAnswered) return;
    const scores = { text: 0, code: 0, visual: 0, audio: 0 };
    let detectedLevel = currentLevel || 'beginner';

    for (const q of QUESTIONS) {
      const opt = q.options[answers[q.id]];
      if (opt.mode) {
        scores[opt.mode] += opt.points || 1;
      }
      if (opt.level) {
        detectedLevel = opt.level;
      }
    }

    const ranked = Object.entries(scores).sort((a, b) => b[1] - a[1]);
    const primaryMode = ranked[0][0];
    const secondaryMode = ranked[1][0];

    const profile = {
      primaryMode,
      secondaryMode,
      detectedLevel,
      scores,
      method: 'rule_based_questionnaire',
      updatedAt: new Date().toISOString(),
    };

    setSaving(true);
    try {
      let aiAnalysis = null;
      try {
        aiAnalysis = await api.learningStyleAnalyze({
          primary_mode: primaryMode,
          secondary_mode: secondaryMode,
          detected_level: detectedLevel,
          scores,
          save_preference: false,
        });
      } catch {
        aiAnalysis = null;
      }
      const enrichedProfile = {
        ...profile,
        aiSummary: aiAnalysis?.summary || null,
        aiRecommendations: aiAnalysis?.recommendations || [],
        aiMeta: aiAnalysis || null,
      };
      await onApplyProfile(enrichedProfile);
      setResult(enrichedProfile);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="roadmap-wrap">
      <div className="panel" style={{ marginBottom: 16 }}>
        <div className="row-title" style={{ marginTop: 0 }}>
          <div>
            <small>SMART LEARNING STYLE DETECTION</small>
            <h3>Preference Assessment (Rule-Based)</h3>
          </div>
          <span className="badge">
            Current: {currentPref} · {currentLevel}
          </span>
        </div>
        <p className="muted">
          Answer 4 short questions to set your preferred explanation format and starting difficulty.
          This uses transparent questionnaire scoring rules (not an ML classifier) to tailor your AI Tutor,
          Topic Studio, and Roadmap.
        </p>
      </div>

      <div className="quiz-list">
        {QUESTIONS.map((q, idx) => (
          <div className="panel question" key={q.id}>
            <small>QUESTION {idx + 1} OF {QUESTIONS.length}</small>
            <h3>{q.prompt}</h3>
            <div className="options">
              {q.options.map((opt, optIdx) => (
                <button
                  key={optIdx}
                  type="button"
                  className={answers[q.id] === optIdx ? 'selected' : ''}
                  onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                >
                  {String.fromCharCode(65 + optIdx)} {opt.label}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div style={{ marginTop: 14, display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
        <button
          type="button"
          className="primary"
          disabled={!allAnswered || saving}
          onClick={computeAndSave}
        >
          <Sparkles size={15} /> {saving ? 'Saving preferences…' : 'Detect & Save Learning Style'}
        </button>
        {!allAnswered && (
          <span className="muted">Select an option for all {QUESTIONS.length} questions to continue.</span>
        )}
      </div>

      {result && (
        <div className="panel" style={{ marginTop: 16 }}>
          <div className="result" style={{ marginBottom: 12 }}>
            <Compass size={18} />
            <b>
              Recommended Primary Mode: {MODE_META[result.primaryMode]?.label} · Secondary:{' '}
              {MODE_META[result.secondaryMode]?.label} · Starting Level: {result.detectedLevel}
            </b>
          </div>
          <div className="stats" style={{ marginBottom: 0 }}>
            {Object.entries(result.scores).map(([mode, pts]) => {
              const Meta = MODE_META[mode];
              const Icon = Meta.Icon;
              return (
                <div className="stat" key={mode}>
                  <div>
                    <Icon size={18} />
                  </div>
                  <span>{Meta.label}</span>
                  <b>{pts} pts</b>
                </div>
              );
            })}
          </div>
          <p className="muted" style={{ marginTop: 12 }}>
            <CheckCircle2 size={13} style={{ display: 'inline', verticalAlign: 'middle' }} /> Preferences saved.
            Your AI Tutor and Topic Studio now default to <b>{result.primaryMode}</b> at{' '}
            <b>{result.detectedLevel}</b> level.
          </p>
          {result.aiSummary && (
            <div className="bubble" style={{ marginTop: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 6 }}>
                <b>Personalized Learning Analysis</b>
                <AiStatusBadge meta={result.aiMeta} />
              </div>
              <p className="muted" style={{ marginTop: 0 }}>{result.aiSummary}</p>
              {Array.isArray(result.aiRecommendations) && result.aiRecommendations.length > 0 && (
                <ul style={{ margin: '8px 0 0 18px' }}>
                  {result.aiRecommendations.map((rec, rIdx) => (
                    <li key={rIdx}>{rec}</li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
