import {
  AlertCircle,
  BarChart3,
  BookOpen,
  Code2,
  Compass,
  Lock,
  LogOut,
  Mail,
  Network,
  RefreshCw,
  RotateCcw,
  Star,
  Trophy,
  User,
  Volume2
} from 'lucide-react';
import { MODE_META, STYLE_QUESTIONS, getInitials, topics } from '../data/learningData';
import { PageHeading, QuizPerformanceChart } from './SharedUI';

export function StyleAssessmentView({
  styleStep,
  setStyleStep,
  styleAnswers,
  setStyleAnswers,
  styleResult,
  setStyleResult,
  onComputeResult,
  onApplyMode,
  onOpenMultiMode
}) {
  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="SMART PRESENTATION HELPER"
        title="Learning Style Check"
        subtitle="Answer 5 quick questions to tailor how LearnML presents explanations across Text, Code, Visual, and Audio."
        right={<span className="demo-tag">DEMO HEURISTIC · NOT SCIENTIFICALLY VALIDATED</span>}
      />

      <div className="callout-note" style={{ marginBottom: 16 }}>
        This short interactive questionnaire is a convenience preference helper to pick a starting presentation format.
        It is <b>not</b> a scientifically validated psychological diagnostic, and you can change modes anytime.
      </div>

      <div className="asym-row">
        <div className="panel-editorial">
          <div className="panel-top">
            <span className="eyebrow">
              QUESTION {styleStep + 1} OF {STYLE_QUESTIONS.length}
            </span>
            <span className="muted">{Object.keys(styleAnswers).length}/5 answered</span>
          </div>
          <div className="track" style={{ margin: '8px 0 18px' }}>
            <i style={{ width: `${((styleStep + 1) / STYLE_QUESTIONS.length) * 100}%` }} />
          </div>

          <h3>{STYLE_QUESTIONS[styleStep].question}</h3>
          <div className="style-options-list">
            {STYLE_QUESTIONS[styleStep].options.map((opt, idx) => {
              const Icon = MODE_META[opt.mode].Icon;
              const isSel = styleAnswers[styleStep] === opt.mode;
              return (
                <button
                  key={idx}
                  className={'style-opt-card ' + (isSel ? 'selected' : '')}
                  onClick={() => {
                    const updated = { ...styleAnswers, [styleStep]: opt.mode };
                    setStyleAnswers(updated);
                    if (styleStep < STYLE_QUESTIONS.length - 1) {
                      setStyleStep(styleStep + 1);
                    } else {
                      onComputeResult(updated);
                    }
                  }}
                >
                  <div className="style-opt-icon">
                    <Icon size={16} />
                  </div>
                  <div>
                    <b>{opt.label}</b>
                    <small>Leans toward {MODE_META[opt.mode].label} mode</small>
                  </div>
                </button>
              );
            })}
          </div>

          <div className="btn-row" style={{ marginTop: 14 }}>
            <button
              className="btn-soft"
              disabled={styleStep === 0}
              onClick={() => setStyleStep((s) => Math.max(0, s - 1))}
            >
              Previous
            </button>
            {styleStep < STYLE_QUESTIONS.length - 1 ? (
              <button
                className="btn-soft"
                onClick={() => setStyleStep((s) => Math.min(STYLE_QUESTIONS.length - 1, s + 1))}
              >
                Next
              </button>
            ) : (
              <button
                className="btn-primary"
                disabled={Object.keys(styleAnswers).length < STYLE_QUESTIONS.length}
                onClick={() => onComputeResult(styleAnswers)}
              >
                Calculate Preference
              </button>
            )}
            <button
              className="btn-soft"
              onClick={() => {
                setStyleAnswers({});
                setStyleStep(0);
                setStyleResult(null);
              }}
            >
              <RotateCcw size={13} /> Reset
            </button>
          </div>
        </div>

        <div className="panel-editorial">
          <span className="eyebrow">PREFERENCE SUMMARY</span>
          {styleResult ? (
            <>
              <h3>
                Suggested Primary Mode: <em>{MODE_META[styleResult.primary].label}</em>
              </h3>
              <p className="muted">
                Secondary preference: <b>{MODE_META[styleResult.secondary].label}</b>.{' '}
                {MODE_META[styleResult.primary].desc}.
              </p>

              <div className="style-bars">
                {Object.entries(MODE_META).map(([k, meta]) => (
                  <div className="style-bar-item" key={k}>
                    <div className="slider-label">
                      <span>{meta.label}</span>
                      <b>{styleResult.breakdown[k] || 0}%</b>
                    </div>
                    <div className="track" style={{ margin: '4px 0 0' }}>
                      <i style={{ width: `${styleResult.breakdown[k] || 0}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              <div className="btn-row" style={{ marginTop: 16 }}>
                <button className="btn-primary" onClick={() => onApplyMode(styleResult.primary)}>
                  Apply {MODE_META[styleResult.primary].label} Mode
                </button>
                <button className="btn-soft" onClick={() => onOpenMultiMode(styleResult.primary)}>
                  Open Multi-Mode Studio
                </button>
              </div>
            </>
          ) : (
            <div className="empty-box" style={{ padding: '28px 12px' }}>
              <Compass size={32} />
              <h3>Complete all 5 questions</h3>
              <p className="muted">
                Your presentation preference breakdown across Text, Code, Visual, and Audio will appear here.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function ProgressView({ progress, onRefresh, onStartQuiz }) {
  const topicsCount = new Set(progress.attempts.map((x) => x.topic)).size;
  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="LEARNING ANALYTICS"
        title="Progress & Performance"
        subtitle="Review your personal quiz history, track accuracy trends, and spot topics ready for revision."
        right={
          <button className="btn-soft" onClick={onRefresh}>
            <RefreshCw size={14} /> Refresh
          </button>
        }
      />

      <div className="stats-trio">
        <div className="kpi-card tone-lavender">
          <span className="eyebrow">QUIZ ATTEMPTS</span>
          <b>{progress.total_attempts}</b>
          <small>Saved to your profile</small>
        </div>
        <div className="kpi-card tone-sage">
          <span className="eyebrow">AVERAGE SCORE</span>
          <b>{progress.average_score}%</b>
          <small>Across all quizzes</small>
        </div>
        <div className="kpi-card tone-blue">
          <span className="eyebrow">TOPICS PRACTISED</span>
          <b>
            {topicsCount} / {topics.length}
          </b>
          <small>Curriculum coverage</small>
        </div>
      </div>

      <div className="asym-row" style={{ marginTop: 14 }}>
        <div className="panel-editorial">
          <div className="panel-top">
            <div>
              <span className="eyebrow">HISTORY</span>
              <h3>Recent Quiz Attempts</h3>
            </div>
            <Trophy size={16} />
          </div>

          {progress.attempts.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>TOPIC</th>
                    <th>SCORE</th>
                    <th>RESULT</th>
                    <th>DATE</th>
                  </tr>
                </thead>
                <tbody>
                  {progress.attempts.map((a, idx) => (
                    <tr key={a.id || idx}>
                      <td>{a.topic}</td>
                      <td>
                        {a.score}/{a.total}
                      </td>
                      <td>
                        <span className={'pill-badge ' + (a.percentage >= 70 ? 'sage' : 'peach')}>
                          {a.percentage}%
                        </span>
                      </td>
                      <td>{a.created_at ? new Date(a.created_at).toLocaleDateString() : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-box">
              <BarChart3 size={28} />
              <h3>Your progress will appear here</h3>
              <p className="muted">Complete your first quiz to start tracking performance.</p>
              <button className="btn-primary" onClick={onStartQuiz}>
                Take a quiz
              </button>
            </div>
          )}
        </div>

        <div className="panel-editorial">
          <span className="eyebrow">TREND</span>
          <h3>Score Breakdown</h3>
          <QuizPerformanceChart attempts={progress.attempts} />
        </div>
      </div>
    </div>
  );
}

export function PreferencesView({
  level,
  pref,
  rating,
  setRating,
  styleResult,
  onChangeLevel,
  onChangePref,
  onOpenStyleCheck,
  onSaveFeedback
}) {
  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="PERSONALIZATION"
        title="Learning Preferences"
        subtitle="Customize explanation depth and default modality. Settings sync directly to your user account."
      />

      <div className="asym-row">
        <div className="panel-editorial">
          <span className="eyebrow">COMPLEXITY</span>
          <h3>Explanation difficulty</h3>
          {['beginner', 'intermediate', 'advanced'].map((x) => (
            <button
              key={x}
              className={'style-opt-card ' + (level === x ? 'selected' : '')}
              onClick={() => onChangeLevel(x)}
            >
              <div>
                <b>{x[0].toUpperCase() + x.slice(1)}</b>
                <small>
                  {x === 'beginner'
                    ? 'Simple language, intuition, and real-world analogies'
                    : x === 'intermediate'
                    ? 'Technical details, equations, and practical Python examples'
                    : 'Mathematical rigor, optimization trade-offs, and edge cases'}
                </small>
              </div>
            </button>
          ))}
        </div>

        <div className="panel-editorial">
          <span className="eyebrow">MODALITY</span>
          <h3>Preferred format</h3>
          <div className="format-grid">
            {[
              ['text', BookOpen],
              ['code', Code2],
              ['visual', Network],
              ['audio', Volume2]
            ].map(([x, Icon]) => (
              <button
                key={x}
                className={'format-tile ' + (pref === x ? 'selected' : '')}
                onClick={() => onChangePref(x)}
              >
                <Icon size={18} />
                <b>{x}</b>
              </button>
            ))}
          </div>

          <button className="btn-soft" onClick={onOpenStyleCheck} style={{ marginBottom: 18 }}>
            <Compass size={14} />{' '}
            {styleResult
              ? `Retake Style Check (Last: ${MODE_META[styleResult.primary]?.label})`
              : 'Take 5-Question Style Check'}
          </button>

          <h3>Rate your learning experience</h3>
          <div className="stars">
            {[1, 2, 3, 4, 5].map((n) => (
              <button
                key={n}
                className={n <= rating ? 'on' : ''}
                onClick={() => setRating(n)}
                aria-label={`Rate ${n} stars`}
              >
                <Star fill="currentColor" />
              </button>
            ))}
          </div>
          <button className="btn-primary" onClick={onSaveFeedback}>
            Save feedback
          </button>
        </div>
      </div>

      <div className="callout-note" style={{ marginTop: 14 }}>
        Personalization preferences control presentation choices, not fixed learning-style diagnoses. Performance-based
        recommendations are driven by your quiz scores.
      </div>
    </div>
  );
}

export function ProfileView({
  user,
  completedTopics,
  pref,
  level,
  profileName,
  setProfileName,
  profileEmail,
  setProfileEmail,
  profileSaving,
  profileError,
  onSaveProfile,
  currentPassword,
  setCurrentPassword,
  newPassword,
  setNewPassword,
  confirmNewPassword,
  setConfirmNewPassword,
  pwdSaving,
  pwdError,
  onChangePassword,
  onLogout
}) {
  const initials = getInitials(user.full_name);

  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="ACCOUNT & SECURITY"
        title="Your Profile"
        subtitle="Manage your personal account details, learning defaults, and session security."
      />

      <div className="panel-editorial profile-banner">
        <div className="profile-identity">
          <div className="avatar-initials lg">{initials}</div>
          <div>
            <h2>{user.full_name}</h2>
            <p>{user.email}</p>
            <div className="badge-row">
              <span className="pill-badge lavender">
                Member since {user.created_at ? new Date(user.created_at).toLocaleDateString() : 'Today'}
              </span>
              <span className="pill-badge sage">
                {completedTopics.length}/{topics.length} Modules Done
              </span>
              <span className="pill-badge blue">
                {MODE_META[pref]?.label || 'Text'} · {level}
              </span>
            </div>
          </div>
        </div>
        <button type="button" className="btn-soft" onClick={onLogout}>
          <LogOut size={15} /> Log out
        </button>
      </div>

      <div className="asym-row" style={{ marginTop: 14 }}>
        <div className="panel-editorial">
          <span className="eyebrow">ACCOUNT INFORMATION</span>
          <h3>Edit profile details</h3>
          {profileError && (
            <div className="auth-banner error" role="alert">
              <AlertCircle size={15} />
              <span>{profileError}</span>
            </div>
          )}
          <form onSubmit={onSaveProfile} className="auth-form">
            <div className="field">
              <label htmlFor="prof-name">Full name</label>
              <div className="input-wrap">
                <User size={16} />
                <input
                  id="prof-name"
                  type="text"
                  value={profileName}
                  onChange={(e) => setProfileName(e.target.value)}
                  required
                />
              </div>
            </div>
            <div className="field">
              <label htmlFor="prof-email">Email address</label>
              <div className="input-wrap">
                <Mail size={16} />
                <input
                  id="prof-email"
                  type="email"
                  value={profileEmail}
                  onChange={(e) => setProfileEmail(e.target.value)}
                  required
                />
              </div>
            </div>
            <button type="submit" className="btn-primary" disabled={profileSaving}>
              {profileSaving ? 'Saving…' : 'Save profile changes'}
            </button>
          </form>
        </div>

        <div className="panel-editorial">
          <span className="eyebrow">PASSWORD &amp; SESSION</span>
          <h3>Change password</h3>
          {pwdError && (
            <div className="auth-banner error" role="alert">
              <AlertCircle size={15} />
              <span>{pwdError}</span>
            </div>
          )}
          <form onSubmit={onChangePassword} className="auth-form">
            <div className="field">
              <label htmlFor="cur-pwd">Current password</label>
              <div className="input-wrap">
                <Lock size={16} />
                <input
                  id="cur-pwd"
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="Enter current password"
                />
              </div>
            </div>
            <div className="field">
              <label htmlFor="new-pwd">New password</label>
              <div className="input-wrap">
                <Lock size={16} />
                <input
                  id="new-pwd"
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Min 8 chars, letter + number"
                />
              </div>
            </div>
            <div className="field">
              <label htmlFor="conf-new-pwd">Confirm new password</label>
              <div className="input-wrap">
                <Lock size={16} />
                <input
                  id="conf-new-pwd"
                  type="password"
                  value={confirmNewPassword}
                  onChange={(e) => setConfirmNewPassword(e.target.value)}
                  placeholder="Confirm new password"
                />
              </div>
            </div>
            <button type="submit" className="btn-soft" disabled={pwdSaving}>
              {pwdSaving ? 'Updating…' : 'Update password'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
