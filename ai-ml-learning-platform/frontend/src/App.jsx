import { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  BarChart3,
  BookOpen,
  BrainCircuit,
  CheckCircle2,
  ChevronRight,
  Code2,
  Cpu,
  Eye,
  EyeOff,
  GraduationCap,
  LayoutDashboard,
  LogIn,
  LogOut,
  Map,
  Menu,
  MessageCircle,
  Mic,
  Network,
  RefreshCw,
  Send,
  Settings,
  Sliders,
  Sparkles,
  Square,
  Star,
  Terminal,
  Trophy,
  UserPlus,
  Volume2,
  X,
  AlertCircle,
} from 'lucide-react';
import { api } from './api';
import MermaidDiagram from './components/MermaidDiagram';
import LearningStyleOnboarding from './components/LearningStyleOnboarding';
import CodePlayground from './components/CodePlayground';
import MLVisualizer from './components/MLVisualizer';
import VoiceLearning from './components/VoiceLearning';
import LearningRoadmap from './components/LearningRoadmap';
import AiStatusBadge from './components/AiStatusBadge';

const DEFAULT_TOPICS = [
  'Introduction to Machine Learning',
  'Linear Regression',
  'Logistic Regression',
  'Decision Trees',
  'Random Forest',
  'K-Nearest Neighbors',
  'Support Vector Machines',
  'K-Means Clustering',
  'Neural Networks',
  'Model Evaluation',
  'Overfitting and Regularization',
  'Gradient Descent'
];

const FALLBACK_FLOW =
  'flowchart TD\nA[Collect Data]-->B[Preprocess on Train Split]\nB-->C[Train ML Model]\nC-->D[Evaluate on Validation]\nD-->E{Good Performance?}\nE-->|Yes|F[Deploy & Monitor]\nE-->|No|G[Tune Hyperparameters]\nG-->C';

function extractMermaidBlocks(markdownText) {
  const blocks = [];
  const regex = /```mermaid\s*([\s\S]*?)```/gi;
  let match;
  while ((match = regex.exec(markdownText || '')) !== null) {
    if (match[1] && match[1].trim()) {
      blocks.push(match[1].trim());
    }
  }
  return blocks;
}

function AuthCard({ onAuthSuccess, notify, onExploreAsGuest }) {
  const [mode, setMode] = useState('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const validate = () => {
    const trimmedEmail = email.trim();
    if (mode === 'register' && fullName.trim().length < 2) {
      return 'Please enter your full name (at least 2 characters).';
    }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(trimmedEmail)) {
      return 'Please enter a valid email address.';
    }
    if (mode === 'register' && password.length < 8) {
      return 'Password must be at least 8 characters long.';
    }
    if (mode === 'login' && !password) {
      return 'Please enter your password.';
    }
    return '';
  };

  const submit = async (e) => {
    e.preventDefault();
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }
    setError('');
    setLoading(true);
    try {
      const cleanEmail = email.trim().toLowerCase();
      if (mode === 'register') {
        await api.register({ full_name: fullName.trim(), email: cleanEmail, password });
        const loggedIn = await api.login({ email: cleanEmail, password });
        notify('Account created and signed in!');
        onAuthSuccess(loggedIn.user);
      } else {
        const loggedIn = await api.login({ email: cleanEmail, password });
        notify(`Welcome back, ${loggedIn.user.full_name}!`);
        onAuthSuccess(loggedIn.user);
      }
    } catch (err) {
      setError(err.message || 'Authentication failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="panel auth-card">
      <div className="auth-tabs">
        <button
          type="button"
          className={mode === 'login' ? 'active' : ''}
          onClick={() => {
            setMode('login');
            setError('');
          }}
        >
          <LogIn size={14} /> Sign In
        </button>
        <button
          type="button"
          className={mode === 'register' ? 'active' : ''}
          onClick={() => {
            setMode('register');
            setError('');
          }}
        >
          <UserPlus size={14} /> Create Account
        </button>
      </div>
      <h3>{mode === 'login' ? 'Sign in to your workspace' : 'Create your LearnML account'}</h3>
      <p className="muted">
        Sign in to save quiz scores, unlock adaptive difficulty, and view personalized ML recommendations.
      </p>
      {error && (
        <div className="error-banner" role="alert">
          <AlertCircle size={14} /> <span>{error}</span>
        </div>
      )}
      <form onSubmit={submit} className="auth-form" noValidate>
        {mode === 'register' && (
          <div>
            <label htmlFor="auth-fullname">Full Name</label>
            <input
              id="auth-fullname"
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Ada Lovelace"
              autoComplete="name"
            />
          </div>
        )}
        <div>
          <label htmlFor="auth-email">Email</label>
          <input
            id="auth-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="learner@example.com"
            autoComplete="email"
          />
        </div>
        <div>
          <label htmlFor="auth-password">Password</label>
          <div className="password-field">
            <input
              id="auth-password"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === 'register' ? 'At least 8 characters' : 'Your password'}
              autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
            />
            <button
              type="button"
              className="password-toggle"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              onClick={() => setShowPassword((prev) => !prev)}
            >
              {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
            </button>
          </div>
        </div>
        <button className="primary auth-submit" type="submit" disabled={loading}>
          {loading ? 'Please wait…' : mode === 'login' ? 'Sign In' : 'Create Account'}
        </button>
      </form>
      {onExploreAsGuest && (
        <div className="auth-guest-wrap">
          <div className="auth-divider">
            <span>or</span>
          </div>
          <button type="button" className="secondary auth-guest-btn" onClick={onExploreAsGuest}>
            Explore as Guest <ChevronRight size={14} />
          </button>
          <p className="muted" style={{ marginTop: 8, marginBottom: 0, textAlign: 'center' }}>
            Try the AI Tutor, Code Playground, Visualizer, and Voice Studio without an account.
          </p>
        </div>
      )}
    </div>
  );
}

function App() {
  const [page, setPage] = useState('Overview');
  const [mobile, setMobile] = useState(false);
  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [guestMode, setGuestMode] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);

  const [topics, setTopics] = useState(DEFAULT_TOPICS);
  const [level, setLevel] = useState('beginner');
  const [pref, setPref] = useState('text');
  const [adaptive, setAdaptive] = useState(true);
  const [topic, setTopic] = useState(DEFAULT_TOPICS[0]);

  const [health, setHealth] = useState(null);
  const [overviewDiagram, setOverviewDiagram] = useState(FALLBACK_FLOW);

  const [msgs, setMsgs] = useState([
    {
      role: 'assistant',
      content:
        'Welcome to **LearnML**! Ask me about any Machine Learning concept. I can explain theory, generate Python examples, render Mermaid diagrams, and adapt to your quiz performance.',
    },
  ]);
  const [prompt, setPrompt] = useState('');
  const [busy, setBusy] = useState(false);

  // Topic Studio state
  const [studioTab, setStudioTab] = useState('text');
  const [studioContent, setStudioContent] = useState('');
  const [studioDiagram, setStudioDiagram] = useState('');
  const [studioAudio, setStudioAudio] = useState('');
  const [studioMeta, setStudioMeta] = useState(null);
  const [studioBusy, setStudioBusy] = useState(false);

  // Quiz state
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [quizResult, setQuizResult] = useState(null);

  // Progress & Analysis state
  const [progress, setProgress] = useState({ attempts: [], average_score: 0, total_attempts: 0 });
  const [analysis, setAnalysis] = useState(null);
  const [recs, setRecs] = useState([]);
  const [recMeta, setRecMeta] = useState(null);

  // ML Lab state
  const [mlMetrics, setMlMetrics] = useState(null);
  const [mlInput, setMlInput] = useState({
    avg_score: 72,
    attempts_count: 4,
    study_hours: 5.5,
    quiz_accuracy: 0.75,
  });
  const [mlPrediction, setMlPrediction] = useState(null);

  const [toast, setToast] = useState('');
  const [rating, setRating] = useState(5);
  const [learningStyleProfile, setLearningStyleProfile] = useState(() => {
    try {
      const raw = localStorage.getItem('learnml_style_profile');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });

  const applyLearningStyleProfile = async (profile) => {
    setLearningStyleProfile(profile);
    setPref(profile.primaryMode);
    setLevel(profile.detectedLevel);
    try {
      localStorage.setItem('learnml_style_profile', JSON.stringify(profile));
    } catch {
      // ignore storage errors
    }
    if (user) {
      try {
        await api.feedback({ topic, rating: 5, preference: profile.primaryMode });
      } catch {
        // non-blocking
      }
    }
    notify(`Learning style set to ${profile.primaryMode} (${profile.detectedLevel})`);
  };

  const notify = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3200);
  };

  const loadUserData = async () => {
    try {
      const [p, r, a] = await Promise.all([api.progress(), api.recommend(), api.analysis()]);
      setProgress(p);
      setRecs(r.recommendations || []);
      setRecMeta(r);
      setAnalysis(a);
      if (!learningStyleProfile && a?.preferred_format) {
        setPref(a.preferred_format);
      }
    } catch {
      setProgress({ attempts: [], average_score: 0, total_attempts: 0 });
      setRecs([]);
      setRecMeta(null);
      setAnalysis(null);
    }
  };

  const refresh = async () => {
    try {
      const me = await api.me();
      setUser(me);
      await loadUserData();
    } catch {
      setUser(null);
    } finally {
      setAuthChecking(false);
    }

    try {
      const [h, t] = await Promise.all([api.health(), api.topics().catch(() => ({ topics: DEFAULT_TOPICS }))]);
      setHealth(h);
      if (Array.isArray(t.topics) && t.topics.length) {
        setTopics(t.topics);
      }
    } catch {
      setHealth({ status: 'offline' });
    }

    try {
      const d = await api.diagram({ topic: 'Model Evaluation', level: 'beginner', adaptive: false });
      if (d?.mermaid) setOverviewDiagram(d.mermaid);
    } catch {
      // Keep fallback flow
    }

    try {
      const m = await api.mlMetrics();
      setMlMetrics(m);
    } catch {
      // Optional ML endpoint
    }
  };

  useEffect(() => {
    refresh();
  }, []);

  const handleAuthSuccess = async (authenticatedUser) => {
    setUser(authenticatedUser);
    setGuestMode(false);
    setShowAuthModal(false);
    setPage('Overview');
    await loadUserData();
  };

  const handleLogout = async () => {
    try {
      await api.logout();
    } catch {
      // Ignore network errors on logout
    }
    setUser(null);
    setGuestMode(false);
    setPage('Overview');
    setProgress({ attempts: [], average_score: 0, total_attempts: 0 });
    setRecs([]);
    setRecMeta(null);
    setAnalysis(null);
    notify('Signed out');
  };

  const send = async (text = prompt) => {
    if (!text.trim() || busy) return;
    const next = [...msgs, { role: 'user', content: text }];
    setMsgs(next);
    setPrompt('');
    setPage('AI Tutor');
    setBusy(true);
    try {
      const d = await api.chat({
        message: text,
        level,
        preference: pref,
        history: msgs.slice(-8).map(({ role, content }) => ({ role, content })),
        adaptive,
      });
      setMsgs([
        ...next,
        {
          role: 'assistant',
          content: d.answer,
          usedRetrieval: d.used_retrieval,
          level: d.level,
          adaptiveApplied: d.adaptive_applied,
          source: d.source,
          provider: d.provider,
          mode: d.mode,
          model: d.model,
          isDemo: Boolean(d.is_demo),
          fallbackReason: d.fallback_reason || null,
        },
      ]);
    } catch (e) {
      setMsgs([...next, { role: 'assistant', content: `API error: ${e.message}. Ensure the backend is running.` }]);
    } finally {
      setBusy(false);
    }
  };

  const openTopicStudio = async (selectedTopic, targetTab = studioTab) => {
    setTopic(selectedTopic);
    setStudioTab(targetTab);
    setStudioBusy(true);
    try {
      if (targetTab === 'visual') {
        const res = await api.diagram({ topic: selectedTopic, level, adaptive });
        setStudioDiagram(res.mermaid || '');
        setStudioMeta(res);
      } else if (targetTab === 'audio') {
        const res = await api.audioScript({ topic: selectedTopic, level, adaptive });
        setStudioAudio(res.script || '');
        setStudioMeta(res);
      } else {
        const promptText =
          targetTab === 'code'
            ? `Write a clean, runnable Python implementation for ${selectedTopic} with inline comments and evaluation.`
            : `Explain ${selectedTopic} clearly with intuition, key concepts, and a practical example.`;
        const res = await api.chat({
          message: promptText,
          level,
          preference: targetTab,
          history: [],
          adaptive,
        });
        setStudioContent(res.answer || '');
        setStudioMeta(res);
      }
    } catch (e) {
      notify(e.message);
    } finally {
      setStudioBusy(false);
    }
  };

  const startQuiz = async () => {
    setBusy(true);
    setQuiz(null);
    setAnswers({});
    setQuizResult(null);
    try {
      const generated = await api.quiz({ topic, level, count: 5, adaptive });
      setQuiz(generated);
    } catch (e) {
      notify(e.message);
    } finally {
      setBusy(false);
    }
  };

  const submitQuiz = async () => {
    if (!quiz) return;
    if (!user) {
      setShowAuthModal(true);
      return notify('Please sign in to evaluate and save your quiz.');
    }
    if (Object.keys(answers).length !== quiz.questions.length) {
      return notify('Answer every question first.');
    }
    setBusy(true);
    try {
      const orderedAnswers = quiz.questions.map((_, idx) => answers[idx]);
      const result = await api.evaluateQuiz({
        quiz_id: quiz.quiz_id,
        answers: orderedAnswers,
        save_progress: true,
        preference: pref,
      });
      setQuizResult(result);
      await loadUserData();
      notify(`Quiz evaluated: ${result.score}/${result.total_questions} (${result.percentage}%)`);
    } catch (e) {
      notify(e.message);
    } finally {
      setBusy(false);
    }
  };

  const speak = (text) => {
    if (!window.speechSynthesis) return notify('Speech synthesis is not available in this browser.');
    window.speechSynthesis.cancel();
    const cleaned = (text || '').replace(/```[\s\S]*?```/g, ' ').replace(/[#*_`]/g, ' ');
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(cleaned));
  };

  const stopSpeaking = () => {
    if (window.speechSynthesis) window.speechSynthesis.cancel();
  };

  const runMlPredict = async (e) => {
    e.preventDefault();
    try {
      const res = await api.mlPredict(mlInput);
      setMlPrediction(res);
    } catch (err) {
      notify(err.message);
    }
  };

  const nav = [
    ['Overview', LayoutDashboard],
    ['AI Tutor', MessageCircle],
    ['Learn Topics', BookOpen],
    ['Learning Style', Sliders],
    ['Code Playground', Terminal],
    ['ML Visualizer', Network],
    ['Practice Quiz', GraduationCap],
    ['Voice Learning', Mic],
    ['Roadmap', Map],
    ['Progress', BarChart3],
    ['ML Lab', Cpu],
    ['Preferences', Settings],
  ];

  const heading = (eyebrow, title, sub) => (
    <div className="heading">
      <small>{eyebrow}</small>
      <h1>{title}</h1>
      <p>{sub}</p>
    </div>
  );

  const stat = (Icon, label, value) => (
    <div className="stat">
      <div>
        <Icon size={19} />
      </div>
      <span>{label}</span>
      <b>{value}</b>
    </div>
  );

  if (authChecking) {
    return (
      <div className="auth-landing">
        <div className="panel auth-loading">
          <div className="logo" style={{ margin: '0 auto 14px' }}>
            <BrainCircuit size={22} />
          </div>
          <h3>Checking your session…</h3>
          <p className="muted">Connecting to LearnML workspace</p>
        </div>
      </div>
    );
  }

  if (!user && !guestMode) {
    return (
      <div className="auth-landing">
        <div className="auth-landing-inner">
          <div className="auth-landing-hero">
            <div className="brand" style={{ paddingBottom: 20 }}>
              <div className="logo">
                <BrainCircuit size={22} />
              </div>
              <div>
                <b>LearnML</b>
                <small>AI-POWERED ML STUDIO</small>
              </div>
            </div>
            <label className="auth-pill">
              <Sparkles size={12} /> PERSONALIZED MACHINE LEARNING PLATFORM
            </label>
            <h1>
              Master Machine Learning with <em>Your Personal AI Tutor</em>
            </h1>
            <p className="auth-lead">
              Learn concepts in text, Python code, Mermaid diagrams, and voice—backed by adaptive
              quizzes, a browser Python sandbox, interactive ML visualizers, and a personalized
              mastery roadmap.
            </p>
            <div className="auth-highlights">
              <div className="auth-highlight">
                <MessageCircle size={16} />
                <div>
                  <b>AI Tutor &amp; Multi-Mode Studio</b>
                  <small>Beginner to advanced explanations, code, diagrams &amp; audio</small>
                </div>
              </div>
              <div className="auth-highlight">
                <Terminal size={16} />
                <div>
                  <b>Code Playground &amp; ML Visualizer</b>
                  <small>Run Python in-browser and explore 5 live ML algorithms</small>
                </div>
              </div>
              <div className="auth-highlight">
                <Map size={16} />
                <div>
                  <b>Adaptive Quizzes &amp; Roadmap</b>
                  <small>Track mastery, detect learning preferences, and level up</small>
                </div>
              </div>
            </div>
          </div>

          <div className="auth-landing-card">
            <AuthCard
              onAuthSuccess={handleAuthSuccess}
              notify={notify}
              onExploreAsGuest={() => {
                setGuestMode(true);
                setPage('Overview');
                notify('Exploring in guest mode — sign in anytime to save progress.');
              }}
            />
          </div>
        </div>
        {toast && <div className="toast">{toast}</div>}
      </div>
    );
  }

  return (
    <div className="shell">
      <aside className={'sidebar ' + (mobile ? 'show' : '')}>
        <div className="brand">
          <div className="logo">
            <BrainCircuit />
          </div>
          <div>
            <b>LearnML</b>
            <small>AI LEARNING STUDIO</small>
          </div>
          <button className="close" onClick={() => setMobile(false)}>
            <X />
          </button>
        </div>
        <small className="section-label">WORKSPACE</small>
        {nav.map(([n, I]) => (
          <button
            key={n}
            className={'nav ' + (page === n ? 'active' : '')}
            onClick={() => {
              setPage(n);
              setMobile(false);
            }}
          >
            <I size={18} />
            {n}
            {page === n && <ChevronRight size={15} />}
          </button>
        ))}
        <div className="side-bottom">
          <div className="side-card">
            <Sparkles size={18} />
            <b>Your learning journey</b>
            <p>Small steps. Strong foundations. Real ML skills.</p>
            <div className="track">
              <i style={{ width: (progress.average_score || 0) + '%' }} />
            </div>
            <small>{progress.average_score || 0}% average quiz score</small>
          </div>
          <div className="student">
            <span>{user ? user.full_name[0].toUpperCase() : 'G'}</span>
            <div>
              <b>{user ? user.full_name : 'Guest Learner'}</b>
              <small>{user ? user.email : 'Sign in to save progress'}</small>
            </div>
          </div>
        </div>
      </aside>
      {mobile && <div className="scrim" onClick={() => setMobile(false)} />}

      <main>
        <header>
          <button className="hamb" onClick={() => setMobile(true)}>
            <Menu />
          </button>
          <span>
            Workspace / <b>{page}</b>
          </span>
          <div className="header-right">
            {user ? (
              <button className="secondary header-btn" onClick={handleLogout}>
                <LogOut size={13} /> Sign out
              </button>
            ) : (
              <button className="secondary header-btn" onClick={() => setShowAuthModal(true)}>
                <LogIn size={13} /> Sign in
              </button>
            )}
          </div>
        </header>

        <div className="content">

          {page === 'Overview' && (
            <>
              <div className="hero">
                <div>
                  <label>
                    <Sparkles size={13} /> PERSONALIZED AI LEARNING
                  </label>
                  <h1>
                    Understand ML.
                    <br />
                    <em>Build what matters.</em>
                  </h1>
                  <p>
                    Your AI-powered learning companion for mastering Machine Learning through clear explanations,
                    Python practice, Mermaid diagrams, and adaptive quizzes.
                  </p>
                  <button className="primary" onClick={() => setPage('AI Tutor')}>
                    Start learning <ChevronRight size={16} />
                  </button>
                  <button className="link" onClick={() => setPage('Learn Topics')}>
                    Explore topics
                  </button>
                  {!learningStyleProfile && (
                    <button className="link" onClick={() => setPage('Learning Style')}>
                      Detect learning style →
                    </button>
                  )}
                </div>

                <div className="hero-art">
                  <div className="visual-orbit visual-orbit-one" />
                  <div className="visual-orbit visual-orbit-two" />

                  <div className="visual-core">
                    <BrainCircuit size={58} strokeWidth={1.5} />
                  </div>

                  <div className="visual-node visual-node-one">
                    <Network size={19} />
                    <span>Neural networks</span>
                  </div>

                  <div className="visual-node visual-node-two">
                    <Code2 size={19} />
                    <span>Python</span>
                  </div>

                  <div className="visual-node visual-node-three">
                    <Cpu size={19} />
                    <span>Machine learning</span>
                  </div>

                  <div className="visual-node visual-node-four">
                    <Sparkles size={18} />
                    <span>AI insights</span>
                  </div>
                </div>
              </div>

              <div className="row-title">
                <div>
                  <small>YOUR WORKSPACE</small>
                  <h2>Learning at a glance</h2>
                </div>
                <small>
                  ● {user ? `Adaptive level: ${recMeta?.recommended_difficulty || level}` : 'Sign in for adaptive tracking'}
                </small>
              </div>

              <div className="stats">
                {stat(Trophy, 'Quiz attempts', progress.total_attempts)}
                {stat(BarChart3, 'Average score', progress.average_score + '%')}
                {stat(BookOpen, 'Topics practised', new Set(progress.attempts.map((x) => x.topic)).size)}
              </div>

              <div className="two">
                <div className="panel">
                  <small>RECOMMENDED NEXT</small>
                  <h3>Focus areas</h3>
                  {!user ? (
                    <div className="rec">
                      <LogIn size={17} />
                      <span>Sign in to receive personalized recommendations based on your quiz history.</span>
                    </div>
                  ) : (
                    (recs.length ? recs : ['Take a quiz to receive personalized revision recommendations.']).map(
                      (x, i) => (
                        <div className="rec" key={i}>
                          <BookOpen size={17} />
                          <span>{x}</span>
                        </div>
                      )
                    )
                  )}
                  {recMeta?.reason && <p className="muted" style={{ marginTop: 10 }}>{recMeta.reason}</p>}
                </div>

                <div className="panel">
                  <small>QUICK START</small>
                  <h3>What do you want to learn?</h3>
                  {topics.slice(0, 3).map((x) => (
                    <button
                      className="quick"
                      key={x}
                      onClick={() => {
                        setTopic(x);
                        setPage('Learn Topics');
                        openTopicStudio(x, 'text');
                      }}
                    >
                      {x}
                      <ChevronRight size={14} />
                    </button>
                  ))}
                  <button className="secondary" onClick={() => setPage('Practice Quiz')}>
                    Practise with a quiz
                  </button>
                </div>
              </div>

              <div className="panel workflow">
                <small>THE ML WORKFLOW</small>
                <h3>From data to useful predictions</h3>
                <MermaidDiagram chart={overviewDiagram} />
              </div>
            </>
          )}


          {page === 'AI Tutor' && (
            <>
              {heading(
                'YOUR PERSONAL AI MENTOR',
                'AI Learning Assistant',
                'Ask questions, explore concepts, and turn theory into practical understanding.'
              )}
              <div className="tutor">
                <div className="chat">
                  <div className="chat-head">
                    <BrainCircuit />
                    <div>
                      <b>LearnML Assistant</b>
                      <small>Your personal ML learning assistant</small>
                    </div>
                    <label>{adaptive ? 'ADAPTIVE ON' : 'MANUAL LEVEL'}</label>
                  </div>
                  <div className="messages">
                    {msgs.map((m, i) => {
                      const mermaidBlocks = m.role === 'assistant' ? extractMermaidBlocks(m.content) : [];
                      return (
                        <div className={'msg ' + m.role} key={i}>
                          <div className="bubble">
                            <ReactMarkdown>{m.content}</ReactMarkdown>
                            {mermaidBlocks.map((block, bIdx) => (
                              <MermaidDiagram key={bIdx} chart={block} />
                            ))}
                            {m.role === 'assistant' && (
                              <div className="msg-actions">
                                <button className="listen" onClick={() => speak(m.content)}>
                                  <Volume2 size={14} /> Listen
                                </button>
                                <button className="listen" onClick={stopSpeaking}>
                                  <Square size={12} /> Stop
                                </button>
                                {(m.source || m.mode) && <AiStatusBadge meta={m} />}
                                {m.usedRetrieval && <span className="badge">RAG Context</span>}
                                {m.adaptiveApplied && <span className="badge">Adapted: {m.level}</span>}
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                    {busy && <p className="muted">LearnML is thinking…</p>}
                  </div>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      send();
                    }}
                  >
                    <input
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                      placeholder="Ask about regression, neural networks, Python..."
                    />
                    <button disabled={busy} type="submit">
                      <Send size={17} />
                    </button>
                  </form>
                </div>

                <div className="panel settings">
                  <h3>Learning settings</h3>
                  <label>Explanation level</label>
                  <select value={level} onChange={(e) => setLevel(e.target.value)}>
                    <option value="beginner">Beginner</option>
                    <option value="intermediate">Intermediate</option>
                    <option value="advanced">Advanced</option>
                  </select>
                  <label>Preferred format</label>
                  <select value={pref} onChange={(e) => setPref(e.target.value)}>
                    <option value="text">Text first</option>
                    <option value="code">Code first</option>
                    <option value="visual">Visual first</option>
                    <option value="audio">Audio first</option>
                  </select>
                  <label className="checkbox-row">
                    <input
                      type="checkbox"
                      checked={adaptive}
                      onChange={(e) => setAdaptive(e.target.checked)}
                    />
                    <span>Adaptive difficulty (uses quiz history)</span>
                  </label>
                  <h3>Try asking</h3>
                  {[
                    'Explain gradient descent with an analogy',
                    'Write Python code for linear regression',
                    'What is overfitting?',
                    'Explain precision and recall',
                  ].map((x) => (
                    <button className="quick" key={x} onClick={() => send(x)}>
                      {x}
                      <ChevronRight size={14} />
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          {page === 'Learn Topics' && (
            <>
              {heading(
                'BUILD YOUR FOUNDATION',
                'Explore Machine Learning',
                'Select any concept to inspect text explanations, runnable Python code, Mermaid diagrams, and audio scripts.'
              )}
              <div className="panel studio-panel" style={{ marginBottom: 18 }}>
                <div className="row-title" style={{ marginTop: 0 }}>
                  <div>
                    <small>INTERACTIVE TOPIC STUDIO</small>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                      <h3 style={{ margin: 0 }}>{topic}</h3>
                      <AiStatusBadge meta={studioMeta} />
                    </div>
                  </div>
                  <div className="studio-tabs">
                    {[
                      ['text', 'Text', BookOpen],
                      ['code', 'Python Code', Code2],
                      ['visual', 'Diagram', Network],
                      ['audio', 'Audio', Volume2],
                    ].map(([id, label, Icon]) => (
                      <button
                        key={id}
                        className={'secondary ' + (studioTab === id ? 'active-tab' : '')}
                        onClick={() => openTopicStudio(topic, id)}
                      >
                        <Icon size={13} /> {label}
                      </button>
                    ))}
                  </div>
                </div>
                {studioBusy ? (
                  <p className="muted">Generating {studioTab} content for {topic}…</p>
                ) : studioTab === 'visual' ? (
                  studioDiagram ? (
                    <MermaidDiagram chart={studioDiagram} />
                  ) : (
                    <p className="muted">Click "Diagram" or select a topic card below to generate a Mermaid diagram.</p>
                  )
                ) : studioTab === 'audio' ? (
                  <div>
                    <div className="bubble" style={{ marginBottom: 10 }}>
                      <ReactMarkdown>
                        {studioAudio || 'Click "Audio" or select a topic card to generate a spoken explanation.'}
                      </ReactMarkdown>
                    </div>
                    {studioAudio && (
                      <div className="msg-actions">
                        <button className="primary" onClick={() => speak(studioAudio)}>
                          <Volume2 size={14} /> Play Audio
                        </button>
                        <button className="secondary" onClick={stopSpeaking}>
                          <Square size={14} /> Stop
                        </button>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="bubble">
                    <ReactMarkdown>
                      {studioContent || 'Select any topic card below to load an explanation or Python code.'}
                    </ReactMarkdown>
                  </div>
                )}
              </div>

              <div className="topic-grid">
                {topics.map((x, i) => (
                  <button
                    className="topic"
                    key={x}
                    onClick={() => openTopicStudio(x, studioTab)}
                  >
                    <BookOpen />
                    <small>MODULE {String(i + 1).padStart(2, '0')}</small>
                    <h3>{x}</h3>
                    <p>Learn core ideas, Python implementation, and visual workflow.</p>
                    <b>
                      Open in studio <ChevronRight size={14} />
                    </b>
                  </button>
                ))}
              </div>
            </>
          )}

          {page === 'Learning Style' && (
            <>
              {heading(
                'PERSONALIZED ONBOARDING',
                'Smart Learning Style Detection',
                'Take a short questionnaire to tailor explanations, code, diagrams, and audio to your preferences.'
              )}
              <LearningStyleOnboarding
                currentLevel={level}
                currentPref={pref}
                savedProfile={learningStyleProfile}
                onApplyProfile={applyLearningStyleProfile}
              />
            </>
          )}

          {page === 'Code Playground' && (
            <>
              {heading(
                'HANDS-ON PYTHON SANDBOX',
                'AI Code Playground',
                'Edit, run, and debug beginner-friendly Machine Learning Python code directly in your browser sandbox.'
              )}
              <CodePlayground topics={topics} topic={topic} level={level} adaptive={adaptive} notify={notify} />
            </>
          )}

          {page === 'ML Visualizer' && (
            <>
              {heading(
                'INTERACTIVE INTUITION',
                'Interactive ML Visualizer',
                'Experiment with parameters, datasets, and decision boundaries in real time.'
              )}
              <MLVisualizer topics={topics} topic={topic} level={level} adaptive={adaptive} notify={notify} />
            </>
          )}

          {page === 'Voice Learning' && (
            <>
              {heading(
                'AUDIO & SPEECH STUDIO',
                'Voice-Based Learning',
                'Listen to spoken ML lessons with playback controls or ask questions using speech-to-text.'
              )}
              <VoiceLearning
                topics={topics}
                topic={topic}
                setTopic={setTopic}
                level={level}
                adaptive={adaptive}
                notify={notify}
              />
            </>
          )}

          {page === 'Roadmap' && (
            <>
              {heading(
                'STRUCTURED MASTERY PATH',
                'Adaptive Learning Roadmap',
                'Follow a personalized sequence of ML topics with progress milestones and next-topic recommendations.'
              )}
              <LearningRoadmap
                topics={topics}
                user={user}
                level={level}
                adaptive={adaptive}
                analysis={analysis}
                recMeta={recMeta}
                onStudyTopic={(t) => {
                  setTopic(t);
                  setPage('Learn Topics');
                  openTopicStudio(t, pref === 'audio' ? 'audio' : pref === 'visual' ? 'visual' : pref === 'code' ? 'code' : 'text');
                }}
                onQuizTopic={(t) => {
                  setTopic(t);
                  setPage('Practice Quiz');
                }}
                onOpenAuth={() => setShowAuthModal(true)}
              />
            </>
          )}

          {page === 'Practice Quiz' && (
            <>
              {heading(
                'CHECK YOUR UNDERSTANDING',
                'Knowledge Check',
                'Generate a topic-specific quiz, evaluate answers securely on the server, and track mastery.'
              )}
              <div className="quiz-config">
                <div>
                  <label>Topic</label>
                  <select value={topic} onChange={(e) => setTopic(e.target.value)}>
                    {topics.map((x) => (
                      <option key={x} value={x}>
                        {x}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label>Difficulty</label>
                  <select value={level} onChange={(e) => setLevel(e.target.value)}>
                    <option value="beginner">Beginner</option>
                    <option value="intermediate">Intermediate</option>
                    <option value="advanced">Advanced</option>
                  </select>
                </div>
                <div className="adaptive-box">
                  <label className="checkbox-row">
                    <input
                      type="checkbox"
                      checked={adaptive}
                      onChange={(e) => setAdaptive(e.target.checked)}
                    />
                    <span>Adaptive</span>
                  </label>
                </div>
                <button className="primary" onClick={startQuiz} disabled={busy}>
                  <Sparkles size={15} /> Generate quiz
                </button>
              </div>

              {!user && (
                <div style={{ marginBottom: 16 }}>
                  <AuthCard onAuthSuccess={handleAuthSuccess} notify={notify} />
                </div>
              )}

              {quiz && (
                <div className="quiz-list">
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 8 }}>
                    <p className="muted" style={{ margin: 0 }}>
                      Topic: <b>{quiz.topic}</b> · Level: <b>{quiz.level}</b>
                      {quiz.adaptive_applied ? ' (Adaptive)' : ''}
                    </p>
                    <AiStatusBadge meta={quiz} />
                  </div>
                  {quiz.questions.map((q, i) => {
                    const fb = quizResult?.question_feedback?.[i];
                    return (
                      <div className="panel question" key={i}>
                        <small>QUESTION {i + 1}</small>
                        <h3>{q.question}</h3>
                        <div className="options">
                          {q.options.map((o, j) => {
                            const isSelected = answers[i] === j;
                            const isCorrect = fb && fb.correct_answer === j;
                            const isWrong = fb && isSelected && !fb.is_correct;
                            return (
                              <button
                                key={j}
                                disabled={Boolean(quizResult)}
                                className={
                                  (isSelected ? 'selected ' : '') +
                                  (isCorrect ? 'correct ' : '') +
                                  (isWrong ? 'wrong ' : '')
                                }
                                onClick={() => setAnswers((a) => ({ ...a, [i]: j }))}
                              >
                                {String.fromCharCode(65 + j)} {o}
                              </button>
                            );
                          })}
                        </div>
                        {fb && (
                          <p className="muted" style={{ marginTop: 10 }}>
                            <b>{fb.is_correct ? 'Correct: ' : 'Explanation: '}</b>
                            {fb.explanation || fb.feedback}
                          </p>
                        )}
                      </div>
                    );
                  })}

                  {!quizResult ? (
                    <button className="primary" onClick={submitQuiz} disabled={busy}>
                      <CheckCircle2 size={15} /> Submit answers
                    </button>
                  ) : (
                    <div className="panel">
                      <div className="result">
                        <Trophy />
                        <b>
                          You scored {quizResult.score}/{quizResult.total_questions} ({quizResult.percentage}%) —
                          Recommended next: {quizResult.recommended_difficulty}
                        </b>
                        <button className="secondary" onClick={startQuiz}>
                          Try again
                        </button>
                      </div>
                      {quizResult.learning_feedback && (
                        <div style={{ marginTop: 14 }}>
                          <p className="muted">{quizResult.learning_feedback.summary}</p>
                          <p className="muted">
                            <b>Next steps:</b> {quizResult.learning_feedback.next_learning_steps.join(' · ')}
                          </p>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </>
          )}

          {page === 'Progress' && (
            <>
              {heading(
                'YOUR LEARNING ANALYTICS',
                'Progress & Performance',
                'Review quiz history, weak/strong topic classifications, and personalized improvement steps.'
              )}
              {!user ? (
                <AuthCard onAuthSuccess={handleAuthSuccess} notify={notify} />
              ) : (
                <>
                  <div className="stats">
                    {stat(Trophy, 'Quiz attempts', progress.total_attempts)}
                    {stat(BarChart3, 'Average score', progress.average_score + '%')}
                    {stat(BookOpen, 'Topics practised', new Set(progress.attempts.map((x) => x.topic)).size)}
                  </div>

                  {analysis && (
                    <div className="two" style={{ marginBottom: 16 }}>
                      <div className="panel">
                        <small>TOPIC MASTERY ANALYSIS</small>
                        <h3>Strengths & Gaps ({analysis.overall_performance})</h3>
                        <p className="muted">
                          <b>Weak (&lt;60%):</b>{' '}
                          {analysis.weak_topics.length ? analysis.weak_topics.join(', ') : 'None'}
                        </p>
                        <p className="muted">
                          <b>Average (60-79%):</b>{' '}
                          {analysis.average_topics.length ? analysis.average_topics.join(', ') : 'None'}
                        </p>
                        <p className="muted">
                          <b>Strong (&gt;=80%):</b>{' '}
                          {analysis.strong_topics.length ? analysis.strong_topics.join(', ') : 'None'}
                        </p>
                      </div>
                      <div className="panel">
                        <small>PERSONALIZED COACHING</small>
                        <h3>Next focus: {analysis.next_recommended_topic}</h3>
                        <p className="muted">{analysis.learning_feedback?.summary}</p>
                        {(analysis.improvement_suggestions || []).map((s, idx) => (
                          <div className="rec" key={idx}>
                            <CheckCircle2 size={15} />
                            <span>{s}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="panel">
                    <div className="row-title">
                      <h3>Recent quiz attempts</h3>
                      <button className="secondary" onClick={loadUserData}>
                        <RefreshCw size={14} />
                      </button>
                    </div>
                    {progress.attempts.length ? (
                      <div className="table-scroll">
                        <table>
                          <thead>
                            <tr>
                              <th>TOPIC</th>
                              <th>SCORE</th>
                              <th>RESULT</th>
                              <th>PREFERENCE</th>
                              <th>DATE</th>
                            </tr>
                          </thead>
                          <tbody>
                            {progress.attempts.map((a) => (
                              <tr key={a.id}>
                                <td>{a.topic}</td>
                                <td>
                                  {a.score}/{a.total}
                                </td>
                                <td>{a.percentage}%</td>
                                <td>{a.preference || 'text'}</td>
                                <td>{a.created_at ? new Date(a.created_at).toLocaleDateString() : '—'}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <div className="empty">
                        <BarChart3 />
                        <h3>Your progress will appear here</h3>
                        <p>Complete your first quiz to start tracking performance.</p>
                        <button className="primary" onClick={() => setPage('Practice Quiz')}>
                          Take a quiz
                        </button>
                      </div>
                    )}
                  </div>
                </>
              )}
            </>
          )}

          {page === 'ML Lab' && (
            <>
              {heading(
                'BASE ML MODEL & MLOPS',
                'Learner Mastery Predictor',
                'Live scikit-learn classification model trained on learner study signals with MLflow & Prometheus tracking.'
              )}
              <div className="two">
                <div className="panel">
                  <small>MODEL EVALUATION METRICS</small>
                  <h3>{mlMetrics?.model_name || 'Learner Readiness Classifier'}</h3>
                  {mlMetrics ? (
                    <>
                      <p className="muted">Algorithm: {mlMetrics.algorithm}</p>
                      <p className="muted">Accuracy: {(mlMetrics.accuracy * 100).toFixed(1)}%</p>
                      <p className="muted">F1 Score (weighted): {(mlMetrics.f1_weighted * 100).toFixed(1)}%</p>
                      <p className="muted">Classes: {(mlMetrics.classes || []).join(', ')}</p>
                    </>
                  ) : (
                    <p className="muted">Model metrics will appear once the backend ML service is loaded.</p>
                  )}
                </div>
                <div className="panel">
                  <small>LIVE INFERENCE</small>
                  <h3>Predict recommended difficulty</h3>
                  <form onSubmit={runMlPredict} className="auth-form">
                    <div>
                      <label>Average Score (%)</label>
                      <input
                        type="number"
                        step="1"
                        min="0"
                        max="100"
                        value={mlInput.avg_score}
                        onChange={(e) => setMlInput({ ...mlInput, avg_score: Number(e.target.value) })}
                      />
                    </div>
                    <div>
                      <label>Quiz Attempts</label>
                      <input
                        type="number"
                        min="0"
                        max="100"
                        value={mlInput.attempts_count}
                        onChange={(e) => setMlInput({ ...mlInput, attempts_count: Number(e.target.value) })}
                      />
                    </div>
                    <div>
                      <label>Weekly Study Hours</label>
                      <input
                        type="number"
                        step="0.5"
                        min="0"
                        max="80"
                        value={mlInput.study_hours}
                        onChange={(e) => setMlInput({ ...mlInput, study_hours: Number(e.target.value) })}
                      />
                    </div>
                    <button className="primary" type="submit">
                      <Cpu size={14} /> Predict Difficulty
                    </button>
                  </form>
                  {mlPrediction && (
                    <div className="result" style={{ marginTop: 12 }}>
                      <Sparkles size={16} />
                      <b>
                        Predicted level: {mlPrediction.predicted_level} (confidence:{' '}
                        {(mlPrediction.confidence * 100).toFixed(1)}%)
                      </b>
                    </div>
                  )}
                </div>
              </div>
            </>
          )}

          {page === 'Preferences' && (
            <>
              {heading(
                'MAKE LEARNING YOURS',
                'Learning Preferences',
                'Choose how you prefer to explore concepts. These settings shape AI explanations.'
              )}
              <div className="two">
                <div className="panel">
                  <h3>Explanation difficulty</h3>
                  {['beginner', 'intermediate', 'advanced'].map((x) => (
                    <button
                      key={x}
                      className={'pref ' + (level === x ? 'selected' : '')}
                      onClick={() => setLevel(x)}
                    >
                      <b>{x[0].toUpperCase() + x.slice(1)}</b>
                      <small>
                        {x === 'beginner'
                          ? 'Simple language and analogies'
                          : x === 'intermediate'
                            ? 'Technical details, formulas and examples'
                            : 'Mathematical intuition and trade-offs'}
                      </small>
                    </button>
                  ))}
                  <label className="checkbox-row" style={{ marginTop: 12 }}>
                    <input
                      type="checkbox"
                      checked={adaptive}
                      onChange={(e) => setAdaptive(e.target.checked)}
                    />
                    <span>Enable adaptive difficulty from quiz performance</span>
                  </label>
                </div>

                <div className="panel">
                  <h3>Preferred format</h3>
                  <div className="format-grid">
                    {[
                      ['text', BookOpen],
                      ['code', Code2],
                      ['visual', Network],
                      ['audio', Volume2],
                    ].map(([x, I]) => (
                      <button
                        key={x}
                        className={'format ' + (pref === x ? 'selected' : '')}
                        onClick={() => setPref(x)}
                      >
                        <I />
                        <b>{x}</b>
                      </button>
                    ))}
                  </div>
                  <h3>Rate your learning experience</h3>
                  <div className="stars">
                    {[1, 2, 3, 4, 5].map((n) => (
                      <button key={n} className={n <= rating ? 'on' : ''} onClick={() => setRating(n)}>
                        <Star fill="currentColor" />
                      </button>
                    ))}
                  </div>
                  <button
                    className="primary"
                    onClick={async () => {
                      if (!user) {
                        setShowAuthModal(true);
                        return notify('Please sign in to save feedback.');
                      }
                      try {
                        await api.feedback({ topic, rating, preference: pref });
                        notify('Feedback saved');
                      } catch (e) {
                        notify(e.message);
                      }
                    }}
                  >
                    Save feedback
                  </button>
                </div>
              </div>
              <p className="note">
                Personalization preferences are presentation choices, not fixed learning-style diagnoses.
                Performance-based recommendations use quiz results.
              </p>
            </>
          )}

          <footer>LearnML · Personalized Machine Learning Education · Built with AI</footer>
        </div>
      </main>

      {showAuthModal && (
        <div className="modal-backdrop" onClick={() => setShowAuthModal(false)}>
          <div className="modal-inner" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setShowAuthModal(false)}>
              <X size={16} />
            </button>
            <AuthCard onAuthSuccess={handleAuthSuccess} notify={notify} />
          </div>
        </div>
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}

export default App;
