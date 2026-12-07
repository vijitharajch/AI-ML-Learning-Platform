import { useEffect, useMemo, useRef, useState } from 'react';
import {
  BarChart3,
  BookOpen,
  BrainCircuit,
  ChevronRight,
  Code2,
  Compass,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  MessageCircle,
  Settings,
  Sparkles,
  TrendingUp,
  User,
  X
} from 'lucide-react';
import { api, setUnauthorizedHandler } from './api';
import {
  INITIAL_WELCOME_MSG,
  MODE_META,
  PLAYGROUND_SAMPLES,
  STYLE_QUESTIONS,
  TOPIC_CONTENT,
  generateLinearDataset,
  getInitials,
  isValidEmail,
  safeSimulatePythonPrint,
  topics
} from './data/learningData';
import AuthPortal from './components/AuthPortal';
import DashboardView from './components/DashboardView';
import TutorView from './components/TutorView';
import LibraryView from './components/LibraryView';
import MultiModeView from './components/MultiModeView';
import PlaygroundView from './components/PlaygroundView';
import VisualizerView from './components/VisualizerView';
import QuizView from './components/QuizView';
import RoadmapView from './components/RoadmapView';
import {
  PreferencesView,
  ProfileView,
  ProgressView,
  StyleAssessmentView
} from './components/AccountAndInsightsViews';

export default function App() {
  const [authLoading, setAuthLoading] = useState(true);
  const [user, setUser] = useState(null);
  const [authView, setAuthView] = useState('login');
  const [authNotice, setAuthNotice] = useState('');

  const [page, P] = useState('Overview');
  const [mobile, M] = useState(false);
  const [level, L] = useState('beginner');
  const [pref, F] = useState('text');
  const [topic, T] = useState(topics[0]);
  const [health, H] = useState(null);
  const [msgs, S] = useState([INITIAL_WELCOME_MSG]);
  const [prompt, Q] = useState('');
  const [busy, B] = useState(false);
  const [progress, G] = useState({ attempts: [], average_score: 0, total_attempts: 0 });
  const [recs, R] = useState([]);
  const [quiz, Z] = useState(null);
  const [answers, A] = useState({});
  const [done, D] = useState(false);
  const [toast, Toast] = useState('');
  const [rating, Rate] = useState(5);

  const [completedTopics, setCompletedTopics] = useState([]);
  const [styleAnswers, setStyleAnswers] = useState({});
  const [styleStep, setStyleStep] = useState(0);
  const [styleResult, setStyleResult] = useState(null);

  const [studyMode, setStudyMode] = useState('text');
  const [audioRate, setAudioRate] = useState(1);
  const [speaking, setSpeaking] = useState(false);

  const [sampleId, setSampleId] = useState(PLAYGROUND_SAMPLES[0].id);
  const [codeText, setCodeText] = useState(PLAYGROUND_SAMPLES[0].code);
  const [simOutput, setSimOutput] = useState(null);
  const [copied, setCopied] = useState(false);
  const [codeAiReply, setCodeAiReply] = useState('');
  const [codeAiBusy, setCodeAiBusy] = useState(false);

  const [visPreset, setVisPreset] = useState('study');
  const [visNoise, setVisNoise] = useState(0.7);
  const [visCount, setVisCount] = useState(12);
  const [visPoints, setVisPoints] = useState(() => generateLinearDataset('study', 0.7, 12));
  const [customPoints, setCustomPoints] = useState([]);
  const [visW, setVisW] = useState(1.0);
  const [visB, setVisB] = useState(1.0);
  const [visLr, setVisLr] = useState(0.02);
  const [showResiduals, setShowResiduals] = useState(true);
  const [showOptimal, setShowOptimal] = useState(true);
  const [gdSteps, setGdSteps] = useState(0);
  const [lossHistory, setLossHistory] = useState([]);

  const [profileName, setProfileName] = useState('');
  const [profileEmail, setProfileEmail] = useState('');
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileError, setProfileError] = useState('');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [pwdSaving, setPwdSaving] = useState(false);
  const [pwdError, setPwdError] = useState('');

  const SpeechRecognitionCtor =
    typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
  const voiceSupported = Boolean(SpeechRecognitionCtor);
  const [listening, setListening] = useState(false);
  const [voiceFallbackOpen, setVoiceFallbackOpen] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState('');
  const recognitionRef = useRef(null);

  const notify = (x) => {
    Toast(x);
    setTimeout(() => Toast(''), 3200);
  };

  const applyUserSession = (u) => {
    setUser(u);
    L(u.preferred_level || 'beginner');
    F(u.preferred_format || 'text');
    setStudyMode(u.preferred_format || 'text');
    setCompletedTopics(Array.isArray(u.completed_topics) ? u.completed_topics : []);
    setStyleResult(u.style_result || null);
    setProfileName(u.full_name || '');
    setProfileEmail(u.email || '');
  };

  const resetSessionState = () => {
    setUser(null);
    G({ attempts: [], average_score: 0, total_attempts: 0 });
    R([]);
    Z(null);
    A({});
    D(false);
    S([INITIAL_WELCOME_MSG]);
    setCompletedTopics([]);
    setStyleResult(null);
    setStyleAnswers({});
    setStyleStep(0);
    setCodeAiReply('');
    setSimOutput(null);
  };

  const refresh = async () => {
    try {
      const h = await api.health();
      H(h);
    } catch {
      H({ status: 'offline' });
    }
    try {
      const [p, r] = await Promise.all([api.progress(), api.recommend()]);
      G(p);
      R(r.recommendations || []);
    } catch {
      // Handled by unauthorizedHandler if 401
    }
  };

  useEffect(() => {
    setUnauthorizedHandler((msg) => {
      resetSessionState();
      setAuthView('login');
      setAuthNotice(msg || 'Your session has expired. Please log in again.');
    });

    let active = true;
    (async () => {
      try {
        const h = await api.health();
        if (active) H(h);
      } catch {
        if (active) H({ status: 'offline' });
      }
      try {
        const data = await api.me();
        if (active && data?.user) {
          applyUserSession(data.user);
          await refresh();
        }
      } catch {
        if (active) resetSessionState();
      } finally {
        if (active) setAuthLoading(false);
      }
    })();

    return () => {
      active = false;
      setUnauthorizedHandler(null);
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // ignore
        }
      }
      if (typeof window !== 'undefined' && window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const syncUserPrefs = async (patch) => {
    if (!user) return;
    try {
      const res = await api.updateProfile(patch);
      if (res?.user) setUser(res.user);
    } catch (e) {
      if (e.status !== 401) notify(e.message);
    }
  };

  const handleAuthenticated = async (loggedInUser) => {
    setAuthNotice('');
    applyUserSession(loggedInUser);
    P('Overview');
    await refresh();
    notify(`Welcome, ${loggedInUser.full_name}!`);
  };

  const handleLogout = async () => {
    stopSpeaking();
    await api.logout();
    resetSessionState();
    setAuthView('login');
    setAuthNotice('You have been signed out securely.');
    M(false);
  };

  const send = async (text = prompt, overridePref = pref) => {
    if (!text.trim() || busy) return;
    const next = [...msgs, { role: 'user', content: text }];
    S(next);
    Q('');
    P('AI Tutor');
    B(true);
    try {
      const d = await api.chat({ message: text, level, preference: overridePref, history: msgs.slice(-8) });
      S([...next, { role: 'assistant', content: d.answer }]);
    } catch (e) {
      S([
        ...next,
        { role: 'assistant', content: 'API error: ' + e.message + '. Ensure the backend is running.' }
      ]);
    } finally {
      B(false);
    }
  };

  const startQuiz = async () => {
    B(true);
    Z(null);
    A({});
    D(false);
    try {
      Z(await api.quiz({ topic, level, count: 5 }));
    } catch (e) {
      notify(e.message);
    } finally {
      B(false);
    }
  };

  const score = useMemo(
    () => (quiz ? quiz.questions.reduce((s, q, i) => s + (answers[i] === q.answer ? 1 : 0), 0) : 0),
    [quiz, answers]
  );

  const toggleTopicComplete = (topicName) => {
    setCompletedTopics((prev) => {
      const next = prev.includes(topicName) ? prev.filter((x) => x !== topicName) : [...prev, topicName];
      syncUserPrefs({ completed_topics: next });
      return next;
    });
  };

  const updateLevel = (nextLevel) => {
    L(nextLevel);
    syncUserPrefs({ preferred_level: nextLevel });
  };

  const updatePref = (nextPref) => {
    F(nextPref);
    setStudyMode(nextPref);
    syncUserPrefs({ preferred_format: nextPref });
  };

  const submitQuiz = async () => {
    if (Object.keys(answers).length !== quiz.questions.length) return notify('Answer every question first.');
    try {
      await api.save({ topic, score, total: quiz.questions.length, preference: pref });
      D(true);
      const pct = Math.round((score / quiz.questions.length) * 100);
      if (pct >= 75 && !completedTopics.includes(topic)) {
        const nextCompleted = [...completedTopics, topic];
        setCompletedTopics(nextCompleted);
        await syncUserPrefs({ completed_topics: nextCompleted });
        notify(`Great job (${pct}%)! Marked ${topic} as completed.`);
      }
      refresh();
    } catch (e) {
      notify(e.message);
    }
  };

  const speak = (text, rate = 1) => {
    if (typeof window === 'undefined' || !window.speechSynthesis) {
      return notify('Speech synthesis is not available in this browser.');
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text.replace(/[#*_`]/g, ' '));
    utterance.rate = rate;
    utterance.onstart = () => setSpeaking(true);
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utterance);
  };

  const stopSpeaking = () => {
    if (typeof window !== 'undefined' && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setSpeaking(false);
  };

  const toggleVoiceInput = () => {
    if (!voiceSupported) {
      setVoiceFallbackOpen((prev) => !prev);
      setVoiceStatus('Browser Speech Recognition is not supported here. Use the fallback options below.');
      return;
    }
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      setVoiceStatus('Voice capture stopped.');
      return;
    }
    try {
      const rec = new SpeechRecognitionCtor();
      rec.continuous = false;
      rec.interimResults = true;
      rec.lang = 'en-US';
      recognitionRef.current = rec;
      setVoiceStatus('Listening… speak your Machine Learning question.');
      setListening(true);

      rec.onresult = (event) => {
        let transcript = '';
        for (let i = 0; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
        }
        Q(transcript.trimStart());
      };

      rec.onerror = (event) => {
        setListening(false);
        const msg =
          event.error === 'not-allowed'
            ? 'Microphone permission denied. Switched to fallback options.'
            : `Voice recognition issue (${event.error}). You can type or use a quick prompt.`;
        setVoiceStatus(msg);
        setVoiceFallbackOpen(true);
      };

      rec.onend = () => setListening(false);
      rec.start();
    } catch {
      setListening(false);
      setVoiceFallbackOpen(true);
      setVoiceStatus('Could not start Speech Recognition. Use the fallback prompts below.');
    }
  };

  const selectSample = (id) => {
    const found = PLAYGROUND_SAMPLES.find((s) => s.id === id);
    if (!found) return;
    setSampleId(id);
    setCodeText(found.code);
    setSimOutput(null);
    setCodeAiReply('');
  };

  const runDemoSimulation = () => {
    const activeSample = PLAYGROUND_SAMPLES.find((s) => s.id === sampleId);
    const matchesPreset = activeSample && codeText.trim() === activeSample.code.trim();
    if (matchesPreset) {
      setSimOutput({
        type: 'preset',
        title: `${activeSample.title} · Demo Output`,
        lines: activeSample.demoOutput
      });
      return;
    }
    const extractedPrints = safeSimulatePythonPrint(codeText);
    setSimOutput({
      type: 'custom',
      title: 'Static Demo Preview (No Python Runtime)',
      lines: extractedPrints.length
        ? extractedPrints.join('\n') +
          '\n\n[Demo note] Only static print() previews are shown locally. Python is not executed on the server.'
        : '[Demo note] Live Python execution is disabled in this frontend demo. Add print("...") statements for a static preview or click "Explain with AI Tutor" to review your code.'
    });
  };

  const explainPlaygroundCode = async () => {
    if (!codeText.trim() || codeAiBusy) return;
    setCodeAiBusy(true);
    setCodeAiReply('');
    try {
      const res = await api.chat({
        message: `Explain what this Python ML code does, point out any potential issues, and suggest one improvement:\n\n\`\`\`python\n${codeText.slice(0, 3500)}\n\`\`\``,
        level,
        preference: 'code',
        history: []
      });
      setCodeAiReply(res.answer);
    } catch (e) {
      setCodeAiReply(`API error: ${e.message}. Ensure the backend is running to get live AI code explanations.`);
    } finally {
      setCodeAiBusy(false);
    }
  };

  const copyCode = async () => {
    try {
      await navigator.clipboard.writeText(codeText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      notify('Clipboard copy unavailable.');
    }
  };

  const openCodeInPlayground = (snippet, relatedTopic) => {
    const matching = PLAYGROUND_SAMPLES.find((s) => s.topic === relatedTopic);
    if (matching && matching.code.trim() === snippet.trim()) {
      setSampleId(matching.id);
    }
    setCodeText(snippet);
    setSimOutput(null);
    setCodeAiReply('');
    P('Code Playground');
  };

  const allVisPoints = useMemo(() => [...visPoints, ...customPoints], [visPoints, customPoints]);

  const visStats = useMemo(() => {
    const n = allVisPoints.length || 1;
    let sumErrSq = 0;
    let meanY = 0;
    let meanX = 0;
    for (const pt of allVisPoints) {
      meanX += pt.x;
      meanY += pt.y;
    }
    meanX /= n;
    meanY /= n;

    let ssTot = 0;
    let covXY = 0;
    let varX = 0;
    for (const pt of allVisPoints) {
      const pred = visW * pt.x + visB;
      const err = pt.y - pred;
      sumErrSq += err * err;
      ssTot += (pt.y - meanY) * (pt.y - meanY);
      covXY += (pt.x - meanX) * (pt.y - meanY);
      varX += (pt.x - meanX) * (pt.x - meanX);
    }
    const mse = sumErrSq / n;
    const rmse = Math.sqrt(mse);
    const r2 = ssTot > 1e-9 ? 1 - sumErrSq / ssTot : 1;
    const optW = varX > 1e-9 ? covXY / varX : 0;
    const optB = meanY - optW * meanX;
    return { mse, rmse, r2, optW, optB };
  }, [allVisPoints, visW, visB]);

  const regenerateVisualizerData = (preset = visPreset, noise = visNoise, count = visCount) => {
    setVisPoints(generateLinearDataset(preset, noise, count));
    setCustomPoints([]);
    setGdSteps(0);
    setLossHistory([]);
  };

  const stepGradientDescent = (steps = 1) => {
    let w = visW;
    let b = visB;
    const n = allVisPoints.length || 1;
    const history = [...lossHistory];
    for (let s = 0; s < steps; s++) {
      let dw = 0;
      let db = 0;
      let mse = 0;
      for (const pt of allVisPoints) {
        const pred = w * pt.x + b;
        const diff = pred - pt.y;
        mse += diff * diff;
        dw += (2 / n) * diff * pt.x;
        db += (2 / n) * diff;
      }
      w -= visLr * dw;
      b -= visLr * db;
      history.push(Number((mse / n).toFixed(3)));
    }
    setVisW(Number(Math.max(-5, Math.min(8, w)).toFixed(3)));
    setVisB(Number(Math.max(-10, Math.min(15, b)).toFixed(3)));
    setGdSteps((c) => c + steps);
    setLossHistory(history.slice(-24));
  };

  const snapToOptimal = () => {
    setVisW(Number(visStats.optW.toFixed(2)));
    setVisB(Number(visStats.optB.toFixed(2)));
    setLossHistory((h) => [...h, Number(visStats.mse.toFixed(3))].slice(-24));
    notify('Fitted exact Ordinary Least Squares (OLS) line.');
  };

  const handleSvgClick = (e) => {
    if (customPoints.length >= 20) {
      return notify('Custom point limit (20) reached. Clear custom points to add more.');
    }
    const svg = e.currentTarget;
    const rect = svg.getBoundingClientRect();
    const viewX = ((e.clientX - rect.left) / rect.width) * 620;
    const viewY = ((e.clientY - rect.top) / rect.height) * 370;
    const padL = 54;
    const padR = 28;
    const padT = 24;
    const padB = 40;
    const plotW = 620 - padL - padR;
    const plotH = 370 - padT - padB;
    const xVal = ((viewX - padL) / plotW) * 10;
    const yVal = 15 - ((viewY - padT) / plotH) * 17;
    if (xVal < 0 || xVal > 10 || yVal < -2 || yVal > 15) return;
    setCustomPoints((prev) => [
      ...prev,
      { x: Number(xVal.toFixed(2)), y: Number(yVal.toFixed(2)), custom: true }
    ]);
  };

  const computeStyleResult = (answersMap) => {
    const counts = { text: 0, code: 0, visual: 0, audio: 0 };
    Object.values(answersMap).forEach((mode) => {
      if (counts[mode] !== undefined) counts[mode] += 1;
    });
    const sorted = Object.entries(counts).sort((a, b) => b[1] - a[1]);
    const primary = sorted[0][0];
    const secondary = sorted[1][0];
    const total = STYLE_QUESTIONS.length;
    const breakdown = Object.fromEntries(
      Object.entries(counts).map(([k, v]) => [k, Math.round((v / total) * 100)])
    );
    const result = { primary, secondary, breakdown, completedAt: new Date().toISOString() };
    setStyleResult(result);
    syncUserPrefs({ style_result: result });
    return result;
  };

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setProfileError('');
    if (profileName.trim().length < 2) {
      return setProfileError('Full name must be at least 2 characters.');
    }
    if (!isValidEmail(profileEmail)) {
      return setProfileError('Enter a valid email address.');
    }
    setProfileSaving(true);
    try {
      const res = await api.updateProfile({
        full_name: profileName.trim(),
        email: profileEmail.trim(),
        preferred_level: level,
        preferred_format: pref
      });
      if (res?.user) applyUserSession(res.user);
      notify('Profile updated.');
    } catch (err) {
      setProfileError(err.message || 'Could not update profile.');
    } finally {
      setProfileSaving(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwdError('');
    if (!currentPassword) return setPwdError('Enter your current password.');
    if (newPassword.length < 8 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) {
      return setPwdError('New password must be at least 8 characters with a letter and a number.');
    }
    if (newPassword !== confirmNewPassword) return setPwdError('New passwords do not match.');
    setPwdSaving(true);
    try {
      await api.updateProfile({ current_password: currentPassword, new_password: newPassword });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
      notify('Password updated.');
    } catch (err) {
      setPwdError(err.message || 'Could not update password.');
    } finally {
      setPwdSaving(false);
    }
  };

  const topicStatsMap = useMemo(() => {
    const byTopic = {};
    for (const att of progress.attempts || []) {
      if (!byTopic[att.topic]) byTopic[att.topic] = { scores: [], latest: att };
      byTopic[att.topic].scores.push(att.percentage);
    }
    return byTopic;
  }, [progress.attempts]);

  const roadmapItems = useMemo(() => {
    let assignedNext = false;
    return topics.map((name, idx) => {
      const meta = TOPIC_CONTENT[name];
      const stats = topicStatsMap[name];
      const avg = stats ? Math.round(stats.scores.reduce((a, b) => a + b, 0) / stats.scores.length) : null;
      const attemptsCount = stats ? stats.scores.length : 0;
      const isCompleted = completedTopics.includes(name);
      const needsRevision = avg !== null && avg < 70;
      const prereqsMet = meta.prereqs.every(
        (p) => completedTopics.includes(p) || (topicStatsMap[p] && Math.max(...topicStatsMap[p].scores) >= 70)
      );

      let status = 'upcoming';
      if (needsRevision) status = 'revision';
      else if (isCompleted) status = 'completed';
      else if (!assignedNext && prereqsMet) {
        status = 'next';
        assignedNext = true;
      }

      return {
        index: idx + 1,
        name,
        stage: meta.stage,
        difficulty: meta.difficulty,
        summary: meta.summary,
        prereqs: meta.prereqs,
        avg,
        attemptsCount,
        isCompleted,
        needsRevision,
        status
      };
    });
  }, [topicStatsMap, completedTopics]);

  const roadmapSummary = useMemo(() => {
    const completedCount = roadmapItems.filter((x) => x.isCompleted && !x.needsRevision).length;
    const revisionItems = roadmapItems.filter((x) => x.needsRevision);
    const nextItem =
      revisionItems[0] || roadmapItems.find((x) => x.status === 'next') || roadmapItems.find((x) => !x.isCompleted);
    const pct = Math.round((completedCount / topics.length) * 100);
    return { completedCount, revisionCount: revisionItems.length, nextItem, pct };
  }, [roadmapItems]);

  if (authLoading) {
    return (
      <div className="auth-loading">
        <div className="auth-loading-card">
          <div className="logo">
            <BrainCircuit size={22} />
          </div>
          <b>LearnML</b>
          <p className="muted">Checking your session…</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <AuthPortal
        authView={authView}
        setAuthView={setAuthView}
        authNotice={authNotice}
        setAuthNotice={setAuthNotice}
        onAuthenticated={handleAuthenticated}
        health={health}
      />
    );
  }

  const navWorkspace = [
    ['Overview', LayoutDashboard],
    ['AI Tutor', MessageCircle],
    ['Learn Topics', BookOpen],
    ['Multi-Mode', Layers],
    ['Code Playground', Code2],
    ['ML Visualizer', TrendingUp]
  ];

  const navPersonalization = [
    ['Learning Roadmap', Map],
    ['Practice Quiz', GraduationCap],
    ['Style Assessment', Compass],
    ['Progress', BarChart3],
    ['Preferences', Settings],
    ['Profile', User]
  ];

  const userInitials = getInitials(user.full_name);

  return (
    <div className="shell">
      <aside className={'sidebar ' + (mobile ? 'show' : '')}>
        <div className="brand">
          <div className="logo">
            <BrainCircuit size={20} strokeWidth={1.9} />
          </div>
          <div>
            <b>LearnML</b>
            <small>AI LEARNING STUDIO</small>
          </div>
          <button className="close" onClick={() => M(false)} aria-label="Close navigation">
            <X size={18} />
          </button>
        </div>

        <small className="section-label">WORKSPACE</small>
        {navWorkspace.map(([n, I]) => (
          <button
            key={n}
            className={'nav ' + (page === n ? 'active' : '')}
            onClick={() => {
              P(n);
              M(false);
            }}
          >
            <I size={17} strokeWidth={1.75} />
            <span>{n}</span>
            {page === n && <ChevronRight size={15} className="nav-chevron" />}
          </button>
        ))}

        <small className="section-label section-gap">ADAPTIVE &amp; ACCOUNT</small>
        {navPersonalization.map(([n, I]) => (
          <button
            key={n}
            className={'nav ' + (page === n ? 'active' : '')}
            onClick={() => {
              P(n);
              M(false);
            }}
          >
            <I size={17} strokeWidth={1.75} />
            <span>{n}</span>
            {page === n && <ChevronRight size={15} className="nav-chevron" />}
          </button>
        ))}

        <div className="side-bottom">
          <div className="side-card">
            <div className="side-card-head">
              <Sparkles size={15} />
              <span>{MODE_META[pref]?.label || 'Text'} Mode</span>
            </div>
            <b>Learning progress</b>
            <p>
              {completedTopics.length} of {topics.length} modules done
            </p>
            <div className="track">
              <i style={{ width: (progress.average_score || 0) + '%' }} />
            </div>
            <small>{progress.average_score || 0}% quiz average</small>
          </div>

          <div className="student">
            <button
              type="button"
              className="student-profile-btn"
              onClick={() => {
                P('Profile');
                M(false);
              }}
              title="Open Profile & Account"
            >
              <span className="avatar-initials">{userInitials}</span>
              <div>
                <b>{user.full_name}</b>
                <small>{user.email}</small>
              </div>
            </button>
            <button
              type="button"
              className="logout-icon-btn"
              onClick={handleLogout}
              title="Log out"
              aria-label="Log out"
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>
      {mobile && <div className="scrim" onClick={() => M(false)} />}

      <main>
        <header className="topbar">
          <div className="header-left">
            <button className="hamb" onClick={() => M(true)} aria-label="Open menu">
              <Menu size={20} />
            </button>
            <span className="breadcrumb">
              LearnML Studio / <b>{page}</b>
            </span>
          </div>
          <div className="header-right">
            <small className="api-pill">
              <i className={health?.status === 'ok' ? 'green' : ''} />
              {health?.status === 'ok' ? 'API connected' : 'API offline'}
            </small>
            <button type="button" className="user-pill" onClick={() => P('Profile')} title="Account Profile">
              <span className="avatar-initials sm">{userInitials}</span>
              <span>{user.full_name}</span>
            </button>
          </div>
        </header>

        <div className="content">
          {page === 'Overview' && (
            <DashboardView
              user={user}
              health={health}
              progress={progress}
              recs={recs}
              pref={pref}
              roadmapSummary={roadmapSummary}
              completedTopics={completedTopics}
              onNavigate={P}
              onSelectTopic={T}
              onContinueLearning={(t) => {
                T(t);
                setStudyMode(pref);
                P('Multi-Mode');
              }}
            />
          )}

          {page === 'AI Tutor' && (
            <TutorView
              msgs={msgs}
              prompt={prompt}
              setPrompt={Q}
              busy={busy}
              level={level}
              pref={pref}
              speaking={speaking}
              voiceSupported={voiceSupported}
              listening={listening}
              voiceStatus={voiceStatus}
              voiceFallbackOpen={voiceFallbackOpen}
              onDismissVoice={() => {
                setVoiceFallbackOpen(false);
                setVoiceStatus('');
              }}
              onToggleVoice={toggleVoiceInput}
              onSend={send}
              onClearChat={() => {
                S([INITIAL_WELCOME_MSG]);
                notify('Conversation cleared.');
              }}
              onSpeak={speak}
              onStopSpeaking={stopSpeaking}
              onChangeLevel={updateLevel}
              onChangePref={updatePref}
            />
          )}

          {page === 'Learn Topics' && (
            <LibraryView
              completedTopics={completedTopics}
              topicStatsMap={topicStatsMap}
              onAskTutor={(t, msg) => {
                T(t);
                send(msg);
              }}
              onOpenMultiMode={(t) => {
                T(t);
                setStudyMode(pref);
                P('Multi-Mode');
              }}
              onToggleComplete={toggleTopicComplete}
            />
          )}

          {page === 'Multi-Mode' && (
            <MultiModeView
              topic={topic}
              setTopic={T}
              studyMode={studyMode}
              setStudyMode={setStudyMode}
              pref={pref}
              level={level}
              speaking={speaking}
              audioRate={audioRate}
              setAudioRate={setAudioRate}
              completedTopics={completedTopics}
              onToggleComplete={toggleTopicComplete}
              onSetDefaultPref={(m) => {
                updatePref(m);
                notify(`Default format updated to ${MODE_META[m].label}.`);
              }}
              onOpenCodeInPlayground={openCodeInPlayground}
              onOpenVisualizer={() => P('ML Visualizer')}
              onSendTutor={send}
              onSpeak={speak}
              onStopSpeaking={stopSpeaking}
            />
          )}

          {page === 'Code Playground' && (
            <PlaygroundView
              sampleId={sampleId}
              codeText={codeText}
              setCodeText={setCodeText}
              simOutput={simOutput}
              copied={copied}
              codeAiReply={codeAiReply}
              codeAiBusy={codeAiBusy}
              health={health}
              onSelectSample={selectSample}
              onCopyCode={copyCode}
              onRunDemo={runDemoSimulation}
              onExplainCode={explainPlaygroundCode}
            />
          )}

          {page === 'ML Visualizer' && (
            <VisualizerView
              visPreset={visPreset}
              visNoise={visNoise}
              visCount={visCount}
              visPoints={visPoints}
              customPoints={customPoints}
              allVisPoints={allVisPoints}
              visW={visW}
              visB={visB}
              visLr={visLr}
              showResiduals={showResiduals}
              showOptimal={showOptimal}
              gdSteps={gdSteps}
              lossHistory={lossHistory}
              visStats={visStats}
              onSelectPreset={(k) => {
                setVisPreset(k);
                regenerateVisualizerData(k, visNoise, visCount);
              }}
              onChangeW={setVisW}
              onChangeB={setVisB}
              onChangeLr={setVisLr}
              onChangeNoise={(n) => {
                setVisNoise(n);
                regenerateVisualizerData(visPreset, n, visCount);
              }}
              onChangeCount={(c) => {
                setVisCount(c);
                regenerateVisualizerData(visPreset, visNoise, c);
              }}
              onToggleResiduals={setShowResiduals}
              onToggleOptimal={setShowOptimal}
              onSvgClick={handleSvgClick}
              onStepGD={stepGradientDescent}
              onSnapOptimal={snapToOptimal}
              onResetFit={() => {
                setVisW(0.5);
                setVisB(0.5);
                setCustomPoints([]);
                setGdSteps(0);
                setLossHistory([]);
              }}
              onAskTutor={() =>
                send(
                  `In the Linear Regression visualizer, my current line is y = ${visW.toFixed(
                    2
                  )}x + ${visB.toFixed(2)} with MSE = ${visStats.mse.toFixed(
                    2
                  )} and R2 = ${visStats.r2.toFixed(
                    2
                  )}, while optimal OLS is y = ${visStats.optW.toFixed(2)}x + ${visStats.optB.toFixed(
                    2
                  )}. How can I interpret this fit?`,
                  'visual'
                )
              }
            />
          )}

          {page === 'Learning Roadmap' && (
            <RoadmapView
              roadmapItems={roadmapItems}
              roadmapSummary={roadmapSummary}
              recs={recs}
              pref={pref}
              onStudyTopic={(t) => {
                T(t);
                setStudyMode(pref);
                P('Multi-Mode');
              }}
              onQuizTopic={(t) => {
                T(t);
                P('Practice Quiz');
              }}
              onOpenVisualizer={() => P('ML Visualizer')}
              onToggleComplete={toggleTopicComplete}
            />
          )}

          {page === 'Practice Quiz' && (
            <QuizView
              topic={topic}
              setTopic={T}
              level={level}
              onChangeLevel={updateLevel}
              busy={busy}
              quiz={quiz}
              answers={answers}
              setAnswers={A}
              done={done}
              score={score}
              onStartQuiz={startQuiz}
              onSubmit={submitQuiz}
              onOpenRoadmap={() => P('Learning Roadmap')}
            />
          )}

          {page === 'Style Assessment' && (
            <StyleAssessmentView
              styleStep={styleStep}
              setStyleStep={setStyleStep}
              styleAnswers={styleAnswers}
              setStyleAnswers={setStyleAnswers}
              styleResult={styleResult}
              setStyleResult={setStyleResult}
              onComputeResult={computeStyleResult}
              onApplyMode={(mode) => {
                updatePref(mode);
                notify(`Applied ${MODE_META[mode].label} as your preferred format.`);
              }}
              onOpenMultiMode={(mode) => {
                updatePref(mode);
                P('Multi-Mode');
              }}
            />
          )}

          {page === 'Progress' && (
            <ProgressView
              progress={progress}
              onRefresh={refresh}
              onStartQuiz={() => P('Practice Quiz')}
            />
          )}

          {page === 'Preferences' && (
            <PreferencesView
              level={level}
              pref={pref}
              rating={rating}
              setRating={Rate}
              styleResult={styleResult}
              onChangeLevel={updateLevel}
              onChangePref={updatePref}
              onOpenStyleCheck={() => P('Style Assessment')}
              onSaveFeedback={async () => {
                try {
                  await api.feedback({ topic, rating, preference: pref });
                  notify('Feedback saved');
                } catch (e) {
                  notify(e.message);
                }
              }}
            />
          )}

          {page === 'Profile' && (
            <ProfileView
              user={user}
              completedTopics={completedTopics}
              pref={pref}
              level={level}
              profileName={profileName}
              setProfileName={setProfileName}
              profileEmail={profileEmail}
              setProfileEmail={setProfileEmail}
              profileSaving={profileSaving}
              profileError={profileError}
              onSaveProfile={handleProfileSave}
              currentPassword={currentPassword}
              setCurrentPassword={setCurrentPassword}
              newPassword={newPassword}
              setNewPassword={setNewPassword}
              confirmNewPassword={confirmNewPassword}
              setConfirmNewPassword={setConfirmNewPassword}
              pwdSaving={pwdSaving}
              pwdError={pwdError}
              onChangePassword={handlePasswordChange}
              onLogout={handleLogout}
            />
          )}

          <footer>LearnML · Personalized Machine Learning Studio</footer>
        </div>
      </main>
      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
