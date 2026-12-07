import { CheckCircle2, GraduationCap, Map, RotateCcw, Sparkles, Trophy, XCircle } from 'lucide-react';
import { topics } from '../data/learningData';
import { PageHeading, ProgressRing } from './SharedUI';

export default function QuizView({
  topic,
  setTopic,
  level,
  onChangeLevel,
  busy,
  quiz,
  answers,
  setAnswers,
  done,
  score,
  onStartQuiz,
  onSubmit,
  onOpenRoadmap
}) {
  const answeredCount = Object.keys(answers).length;
  const totalCount = quiz?.questions?.length || 0;
  const pct = totalCount ? Math.round((score / totalCount) * 100) : 0;

  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="KNOWLEDGE CHECK"
        title="Practice Quiz"
        subtitle="Generate tailored multiple-choice checks, track accuracy per topic, and feed results directly into your adaptive roadmap."
      />

      <div className="quiz-setup-bar">
        <div>
          <label htmlFor="quiz-topic">Topic</label>
          <select id="quiz-topic" value={topic} onChange={(e) => setTopic(e.target.value)}>
            {topics.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="quiz-level">Difficulty</label>
          <select id="quiz-level" value={level} onChange={(e) => onChangeLevel(e.target.value)}>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
        </div>
        <button className="btn-primary" onClick={onStartQuiz} disabled={busy}>
          <Sparkles size={15} /> {busy ? 'Generating…' : 'Generate quiz'}
        </button>
      </div>

      {busy && !quiz && (
        <div className="panel-editorial empty-box">
          <div className="skeleton-line lg" />
          <div className="skeleton-line md" />
          <h3>Preparing your {topic} quiz…</h3>
          <p className="muted">Generating {level}-level questions and explanations.</p>
        </div>
      )}

      {!busy && !quiz && (
        <div className="panel-editorial empty-box">
          <GraduationCap size={30} />
          <h3>Ready to test your understanding?</h3>
          <p className="muted">
            Choose a module and difficulty above, then click <b>Generate quiz</b>. Scores are saved to your account.
          </p>
        </div>
      )}

      {quiz && (
        <div className="quiz-workspace">
          {/* Progress header */}
          <div className="quiz-progress-bar panel-editorial">
            <div className="quiz-prog-meta">
              <span>
                <b>{topic}</b> · {level}
              </span>
              <span>
                {answeredCount} of {totalCount} answered
              </span>
            </div>
            <div className="track" style={{ margin: '8px 0 0' }}>
              <i style={{ width: `${totalCount ? (answeredCount / totalCount) * 100 : 0}%` }} />
            </div>
          </div>

          {/* Completion Summary */}
          {done && (
            <div className="quiz-complete-card">
              <div className="qc-left">
                <ProgressRing
                  value={pct}
                  size={84}
                  color={pct >= 70 ? '#4A7A5B' : '#B36572'}
                  label={`Quiz score ${pct}%`}
                />
                <div>
                  <span className="eyebrow">QUIZ COMPLETED</span>
                  <h2>
                    {pct >= 75
                      ? 'Strong mastery!'
                      : pct >= 50
                      ? 'Solid progress — review missed items'
                      : 'Keep building — try Multi-Mode review'}
                  </h2>
                  <p>
                    You answered <b>{score}</b> out of <b>{totalCount}</b> questions correctly ({pct}%). Your
                    attempt has been saved to your profile.
                  </p>
                </div>
              </div>
              <div className="btn-row">
                <button className="btn-primary" onClick={onOpenRoadmap}>
                  <Map size={14} /> View Adaptive Roadmap
                </button>
                <button className="btn-soft" onClick={onStartQuiz}>
                  <RotateCcw size={14} /> Try another quiz
                </button>
              </div>
            </div>
          )}

          {/* Question Cards */}
          <div className="quiz-questions-stack">
            {quiz.questions.map((q, i) => {
              const userChoice = answers[i];
              const isCorrect = done && userChoice === q.answer;
              return (
                <div className="panel-editorial quiz-q-card" key={i}>
                  <div className="quiz-q-head">
                    <span className="eyebrow">QUESTION {String(i + 1).padStart(2, '0')}</span>
                    {done && (
                      <span className={'pill-badge ' + (isCorrect ? 'sage' : 'peach')}>
                        {isCorrect ? (
                          <>
                            <CheckCircle2 size={12} /> Correct
                          </>
                        ) : (
                          <>
                            <XCircle size={12} /> Review
                          </>
                        )}
                      </span>
                    )}
                  </div>
                  <h3>{q.question}</h3>
                  <div className="quiz-options-grid">
                    {q.options.map((opt, j) => {
                      const selected = userChoice === j;
                      const correctOpt = done && q.answer === j;
                      const wrongSel = done && selected && q.answer !== j;
                      return (
                        <button
                          key={j}
                          disabled={done}
                          className={
                            'quiz-opt ' +
                            (selected ? 'selected ' : '') +
                            (correctOpt ? 'correct ' : '') +
                            (wrongSel ? 'wrong ' : '')
                          }
                          onClick={() => setAnswers((a) => ({ ...a, [i]: j }))}
                        >
                          <span className="opt-letter">{String.fromCharCode(65 + j)}</span>
                          <span>{opt}</span>
                        </button>
                      );
                    })}
                  </div>
                  {done && (
                    <div className="quiz-explanation">
                      <b>Explanation:</b> {q.explanation}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {!done && (
            <div className="quiz-submit-row">
              <button className="btn-primary btn-lg" onClick={onSubmit}>
                <Trophy size={16} /> Submit answers ({answeredCount}/{totalCount})
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
