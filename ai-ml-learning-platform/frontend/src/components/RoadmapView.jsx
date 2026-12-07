import { AlertCircle, BookOpen, CheckCircle2, ChevronRight, GraduationCap, Layers, TrendingUp } from 'lucide-react';
import { MODE_META, topics } from '../data/learningData';
import { PageHeading, ProgressRing } from './SharedUI';

export default function RoadmapView({
  roadmapItems,
  roadmapSummary,
  recs,
  pref,
  onStudyTopic,
  onQuizTopic,
  onOpenVisualizer,
  onToggleComplete
}) {
  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="ADAPTIVE LEARNING JOURNEY"
        title="Your Personalized ML Roadmap"
        subtitle="Dynamically adapts to your quiz accuracy and completed topics so you always know the highest-impact next step."
      />

      <div className="roadmap-hero">
        <div className="roadmap-hero-main">
          <ProgressRing value={roadmapSummary.pct} size={82} color="#6D5B97" label="Curriculum readiness" />
          <div>
            <span className="eyebrow">RECOMMENDED NEXT STEP</span>
            <h2>
              {roadmapSummary.nextItem
                ? roadmapSummary.nextItem.needsRevision
                  ? `Priority Revision: ${roadmapSummary.nextItem.name}`
                  : `Continue to: ${roadmapSummary.nextItem.name}`
                : 'All Core Modules Completed!'}
            </h2>
            <p className="muted">
              {roadmapSummary.nextItem
                ? roadmapSummary.nextItem.needsRevision
                  ? `Quiz average is ${roadmapSummary.nextItem.avg}%. Review in ${MODE_META[pref]?.label || 'Text'} mode and retake the check.`
                  : `Prerequisites met. Study ${roadmapSummary.nextItem.name} in ${MODE_META[pref]?.label || 'Text'} mode, then validate with a quiz.`
                : 'You have completed every module. Revisit any topic or challenge yourself with Advanced quizzes.'}
            </p>
            {roadmapSummary.nextItem && (
              <div className="btn-row">
                <button className="btn-primary" onClick={() => onStudyTopic(roadmapSummary.nextItem.name)}>
                  Study {roadmapSummary.nextItem.name} <ChevronRight size={15} />
                </button>
                <button className="btn-soft" onClick={() => onQuizTopic(roadmapSummary.nextItem.name)}>
                  <GraduationCap size={14} /> Take Topic Quiz
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="roadmap-hero-side">
          <span className="eyebrow">BACKEND INSIGHTS</span>
          <div className="roadmap-kpi-row">
            <div>
              <b>{roadmapSummary.completedCount}/{topics.length}</b>
              <small>Completed</small>
            </div>
            <div>
              <b>{roadmapSummary.revisionCount}</b>
              <small>Needs revision</small>
            </div>
          </div>
          <div className="rec-mini-list">
            {(recs.length ? recs : ['Complete a quiz to generate revision tips.']).slice(0, 2).map((r, i) => (
              <div className="rec-mini" key={i}>
                <BookOpen size={13} />
                <span>{r}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Horizontal-on-desktop / Vertical-on-mobile Connected Journey */}
      <div className="journey-scroll">
        <div className="journey-track">
          {roadmapItems.map((item) => {
            const statusLabel =
              item.status === 'revision'
                ? 'Needs Revision'
                : item.status === 'completed'
                ? 'Completed'
                : item.status === 'next'
                ? 'Current Focus'
                : 'Upcoming';

            const badgeTone =
              item.status === 'revision'
                ? 'peach'
                : item.status === 'completed'
                ? 'sage'
                : item.status === 'next'
                ? 'lavender'
                : '';

            return (
              <article className={'journey-node status-' + item.status} key={item.name}>
                <div className="journey-connector" aria-hidden="true">
                  <span className="node-dot">
                    {item.status === 'completed' ? (
                      <CheckCircle2 size={14} />
                    ) : item.status === 'revision' ? (
                      <AlertCircle size={14} />
                    ) : (
                      String(item.index)
                    )}
                  </span>
                  <span className="node-line" />
                </div>

                <div className="journey-card">
                  <div className="journey-card-top">
                    <span className="eyebrow">{item.stage}</span>
                    <span className={'pill-badge ' + badgeTone}>{statusLabel}</span>
                  </div>
                  <h3>{item.name}</h3>
                  <p className="muted">{item.summary}</p>

                  <div className="journey-meta">
                    <span>
                      Difficulty: <b>{item.difficulty}</b>
                    </span>
                    <span>
                      Quiz Avg: <b>{item.avg !== null ? `${item.avg}%` : '—'}</b> ({item.attemptsCount})
                    </span>
                  </div>

                  {item.prereqs.length > 0 && (
                    <div className="journey-prereq">Builds on: {item.prereqs.join(', ')}</div>
                  )}

                  <div className="journey-actions">
                    <button className="btn-soft btn-xs" onClick={() => onStudyTopic(item.name)}>
                      <Layers size={12} /> Study
                    </button>
                    <button className="btn-soft btn-xs" onClick={() => onQuizTopic(item.name)}>
                      Quiz
                    </button>
                    {item.name === 'Linear Regression' && (
                      <button className="btn-soft btn-xs" onClick={onOpenVisualizer}>
                        <TrendingUp size={12} /> Lab
                      </button>
                    )}
                    <button
                      className={'pill-toggle ' + (item.isCompleted ? 'done' : '')}
                      onClick={() => onToggleComplete(item.name)}
                    >
                      <CheckCircle2 size={12} />
                      {item.isCompleted ? 'Done' : 'Complete'}
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </div>
  );
}
