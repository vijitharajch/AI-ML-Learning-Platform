import { useEffect, useState } from 'react';
import { BookOpen, CheckCircle2, Circle, Compass, GraduationCap, RefreshCw, Sparkles } from 'lucide-react';
import { api } from '../api';
import AiStatusBadge from './AiStatusBadge';

export default function LearningRoadmap({
  topics,
  user,
  level = 'beginner',
  adaptive = true,
  analysis,
  recMeta,
  onStudyTopic,
  onQuizTopic,
  onOpenAuth,
}) {
  const [aiRoadmap, setAiRoadmap] = useState(null);
  const [loading, setLoading] = useState(false);

  const loadAiRoadmap = async () => {
    setLoading(true);
    try {
      const res = await api.roadmap({ level, adaptive });
      setAiRoadmap(res);
    } catch {
      setAiRoadmap(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAiRoadmap();
  }, [user?.id, level, adaptive]);

  const classifications = analysis?.classifications || {};
  const recommendedTopic = recMeta?.recommended_topic || analysis?.next_recommended_topic || topics[0];
  const orderedItems =
    aiRoadmap?.sequence?.length
      ? aiRoadmap.sequence
      : topics.map((t) => ({ topic: t, priority: 'core', reason: '' }));

  const completedCount = topics.filter((t) => {
    const cls = classifications[t];
    return cls && cls.score >= 80;
  }).length;
  const practicedCount = topics.filter((t) => Boolean(classifications[t])).length;
  const pctComplete = topics.length ? Math.round((completedCount / topics.length) * 100) : 0;

  return (
    <div className="roadmap-wrap">
      <div className="panel" style={{ marginBottom: 16 }}>
        <div className="row-title" style={{ marginTop: 0 }}>
          <div>
            <small>ADAPTIVE LEARNING ROADMAP</small>
            <h3>Your Personalized ML Curriculum</h3>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <AiStatusBadge meta={aiRoadmap} />
            <span className="badge">
              {completedCount}/{topics.length} Mastered · {practicedCount} Practised
            </span>
            <button type="button" className="secondary" onClick={loadAiRoadmap} disabled={loading}>
              <RefreshCw size={13} /> {loading ? 'Personalizing…' : 'Refresh AI Path'}
            </button>
          </div>
        </div>
        <div className="track" style={{ height: 8, margin: '10px 0' }}>
          <i style={{ width: `${pctComplete}%` }} />
        </div>
        {aiRoadmap?.summary && (
          <p style={{ marginBottom: 6 }}>{aiRoadmap.summary}</p>
        )}
        <p className="muted">
          {user
            ? recMeta?.reason ||
              `Recommended next focus: ${recommendedTopic} (${recMeta?.recommended_difficulty || 'beginner'} level).`
            : 'Guest preview mode: sign in to persist quiz mastery and unlock adaptive topic sequencing.'}
        </p>
        {!user && (
          <button type="button" className="primary" onClick={onOpenAuth}>
            Sign in to save roadmap progress
          </button>
        )}
      </div>

      <div className="roadmap-list">
        {orderedItems.map((item, idx) => {
          const topicName = item.topic;
          const info = classifications[topicName];
          const isCompleted = Boolean(info && info.score >= 80);
          const isCurrent = topicName === recommendedTopic || item.priority === 'focus';
          const status = isCompleted ? 'Completed' : isCurrent ? 'Current Focus' : info ? 'In Progress' : 'Upcoming';

          return (
            <div
              key={topicName}
              className={'panel roadmap-step ' + (isCurrent ? 'current-step' : isCompleted ? 'done-step' : '')}
            >
              <div className="roadmap-step-head">
                <div className="roadmap-icon">
                  {isCompleted ? (
                    <CheckCircle2 size={18} color="#4ed5a2" />
                  ) : isCurrent ? (
                    <Compass size={18} color="#a99aff" />
                  ) : (
                    <Circle size={18} color="#64748b" />
                  )}
                </div>
                <div style={{ flex: 1 }}>
                  <small>
                    STEP {String(idx + 1).padStart(2, '0')} · {status.toUpperCase()}
                    {info ? ` · ${info.score}% (${info.classification})` : ''}
                  </small>
                  <h3>{topicName}</h3>
                </div>
                <div className="roadmap-actions">
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => onStudyTopic(topicName)}
                  >
                    <BookOpen size={13} /> Study
                  </button>
                  <button
                    type="button"
                    className="primary"
                    onClick={() => onQuizTopic(topicName)}
                  >
                    <GraduationCap size={13} /> Quiz
                  </button>
                </div>
              </div>
              {(item.reason || isCurrent) && (
                <p className="muted" style={{ marginTop: 8, marginBottom: 0 }}>
                  <Sparkles size={12} style={{ display: 'inline', verticalAlign: 'middle' }} />{' '}
                  {item.reason || 'Recommended next based on your quiz history and curriculum progression.'}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
