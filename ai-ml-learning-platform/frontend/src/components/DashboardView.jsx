import { useMemo } from 'react';
import {
  ArrowRight,
  BookOpen,
  ChevronRight,
  Clock,
  Flame,
  GraduationCap,
  Map,
  Sparkles,
  TrendingUp,
  Trophy
} from 'lucide-react';
import { MODE_META, topics } from '../data/learningData';
import {
  Diagram,
  HeroIllustration,
  ProgressRing,
  QuizPerformanceChart,
  WeeklyActivityChart
} from './SharedUI';

function computeStreakDays(attempts = []) {
  if (!attempts.length) return 0;
  const uniqueDates = new Set(
    attempts.filter((a) => a.created_at).map((a) => a.created_at.slice(0, 10))
  );
  if (!uniqueDates.size) return 0;
  let streak = 0;
  const cursor = new Date();
  for (let i = 0; i < 60; i++) {
    const key = cursor.toISOString().slice(0, 10);
    if (uniqueDates.has(key)) {
      streak += 1;
    } else if (i > 0) {
      break;
    }
    cursor.setDate(cursor.getDate() - 1);
  }
  return streak;
}

export default function DashboardView({
  user,
  health,
  progress,
  recs,
  pref,
  roadmapSummary,
  completedTopics,
  onNavigate,
  onSelectTopic,
  onContinueLearning
}) {
  const firstName = (user?.full_name || 'Learner').split(/\s+/)[0];
  const streak = useMemo(() => computeStreakDays(progress.attempts), [progress.attempts]);
  const nextTopic = roadmapSummary.nextItem?.name || topics[0];

  return (
    <div className="view-fade">
      {/* Asymmetric Editorial Hero */}
      <section className="hero-bento">
        <div className="hero-copy">
          <span className="eyebrow-pill">
            <Sparkles size={13} /> GOOD TO SEE YOU, {firstName.toUpperCase()}
          </span>
          <h1>
            Turn Machine Learning curiosity into <em>confident mastery.</em>
          </h1>
          <p>
            Pick up right where you left off in <b>{nextTopic}</b>, experiment in the live regression studio, or
            test yourself with adaptive quizzes.
          </p>
          <div className="btn-row">
            <button
              className="btn-primary btn-lg"
              onClick={() => onContinueLearning(nextTopic)}
            >
              Continue Learning: {nextTopic} <ArrowRight size={16} />
            </button>
            <button className="btn-soft" onClick={() => onNavigate('ML Visualizer')}>
              <TrendingUp size={15} /> Open ML Visualizer
            </button>
          </div>
        </div>

        <div className="hero-visual">
          <HeroIllustration />
        </div>
      </section>

      {/* Asymmetric Bento Metrics + Weekly Activity */}
      <section className="bento-grid">
        <div className="bento-panel bento-progress">
          <div className="panel-top">
            <div>
              <span className="eyebrow">LEARNING PROGRESS</span>
              <h3>Curriculum &amp; Mastery</h3>
            </div>
            <span className="pill-subtle">{MODE_META[pref]?.label || 'Text'} mode</span>
          </div>

          <div className="rings-pair">
            <div className="ring-tile">
              <ProgressRing value={roadmapSummary.pct} size={74} color="#6D5B97" label="Curriculum mastery" />
              <div>
                <b>{roadmapSummary.completedCount} / {topics.length}</b>
                <span>Topics Completed</span>
              </div>
            </div>
            <div className="ring-tile">
              <ProgressRing value={progress.average_score || 0} size={74} color="#4A7A5B" label="Quiz average" />
              <div>
                <b>{progress.total_attempts} Quizzes</b>
                <span>Avg Performance</span>
              </div>
            </div>
          </div>

          <div className="streak-strip">
            <div className="streak-badge">
              <Flame size={17} />
              <div>
                <b>{streak} {streak === 1 ? 'day' : 'days'}</b>
                <span>Active quiz streak</span>
              </div>
            </div>
            <button className="mini-link" onClick={() => onNavigate('Learning Roadmap')}>
              View Roadmap <ChevronRight size={13} />
            </button>
          </div>
        </div>

        <div className="bento-panel bento-weekly">
          <div className="panel-top">
            <div>
              <span className="eyebrow">7-DAY PULSE</span>
              <h3>Weekly Activity</h3>
            </div>
            <span className="status-dot">
              <i className={health?.status === 'ok' ? 'ok' : ''} />
              {health?.status === 'ok' ? 'Live sync' : 'Offline'}
            </span>
          </div>
          <WeeklyActivityChart attempts={progress.attempts} />
          <div className="bento-foot-note">
            <span>Daily quiz completions over the past 7 days</span>
            <button className="mini-link" onClick={() => onNavigate('Practice Quiz')}>
              Take quiz
            </button>
          </div>
        </div>

        <div className="bento-panel bento-perf">
          <div className="panel-top">
            <div>
              <span className="eyebrow">SCORE TREND</span>
              <h3>Quiz Performance</h3>
            </div>
            <Trophy size={16} className="muted-icon" />
          </div>
          <QuizPerformanceChart attempts={progress.attempts} />
        </div>
      </section>

      {/* Recommended Path + Recent Activity */}
      <section className="asym-row">
        <div className="panel-editorial accent-lavender">
          <div className="panel-top">
            <div>
              <span className="eyebrow">RECOMMENDED LEARNING PATH</span>
              <h3>
                {roadmapSummary.nextItem
                  ? roadmapSummary.nextItem.needsRevision
                    ? `Priority Revision · ${roadmapSummary.nextItem.name}`
                    : `Up Next · ${roadmapSummary.nextItem.name}`
                  : 'All Modules Completed'}
              </h3>
            </div>
            <Map size={18} />
          </div>
          <p className="muted">
            {roadmapSummary.nextItem
              ? roadmapSummary.nextItem.needsRevision
                ? `Recent quiz average is ${roadmapSummary.nextItem.avg}%. Review concepts in Multi-Mode Studio before retaking.`
                : roadmapSummary.nextItem.summary
              : 'Challenge yourself with advanced quizzes or explore custom code in the Playground.'}
          </p>

          <div className="rec-chips">
            {(recs.length ? recs : ['Take your first quiz to unlock tailored revision advice.']).map((r, i) => (
              <div className="rec-row" key={i}>
                <BookOpen size={15} />
                <span>{r}</span>
              </div>
            ))}
          </div>

          <div className="btn-row">
            <button className="btn-primary" onClick={() => onContinueLearning(nextTopic)}>
              Open {nextTopic} <ChevronRight size={15} />
            </button>
            <button className="btn-soft" onClick={() => onNavigate('Style Assessment')}>
              Learning Style Check
            </button>
          </div>
        </div>

        <div className="panel-editorial">
          <div className="panel-top">
            <div>
              <span className="eyebrow">RECENT ACTIVITY</span>
              <h3>Latest Sessions &amp; Quick Jump</h3>
            </div>
            <button className="mini-link" onClick={() => onNavigate('Progress')}>
              Full history
            </button>
          </div>

          {progress.attempts.length ? (
            <div className="activity-stack">
              {progress.attempts.slice(0, 4).map((a, idx) => (
                <div className="activity-item" key={a.id || idx}>
                  <div className="act-icon">
                    <Clock size={14} />
                  </div>
                  <div className="act-main">
                    <b>{a.topic}</b>
                    <small>
                      {a.score}/{a.total} correct ·{' '}
                      {a.created_at ? new Date(a.created_at).toLocaleDateString() : 'Recent'}
                    </small>
                  </div>
                  <span className={'pill-badge ' + (a.percentage >= 70 ? 'sage' : 'peach')}>
                    {a.percentage}%
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-inline">
              <GraduationCap size={22} />
              <div>
                <b>No quiz attempts recorded yet</b>
                <p>Explore a module or take a 5-question check to start tracking your progress.</p>
              </div>
            </div>
          )}

          <div className="quick-links-strip">
            {topics.slice(0, 3).map((t) => (
              <button
                key={t}
                className="quick-chip"
                onClick={() => {
                  onSelectTopic(t);
                  onNavigate('Learn Topics');
                }}
              >
                {t}
                {completedTopics.includes(t) && <span className="dot-sage" />}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Workflow Overview */}
      <section className="panel-editorial workflow-section">
        <div className="panel-top">
          <div>
            <span className="eyebrow">END-TO-END ARCHITECTURE</span>
            <h3>The Machine Learning Workflow</h3>
          </div>
          <button className="btn-soft" onClick={() => onNavigate('Code Playground')}>
            Try in Code Playground
          </button>
        </div>
        <Diagram />
      </section>
    </div>
  );
}
