import { useMemo, useState } from 'react';
import { BookOpen, CheckCircle2, ChevronRight, Clock, Layers, Search, Sparkles } from 'lucide-react';
import { FEATURED_PATHS, TOPIC_CONTENT, topics } from '../data/learningData';
import { PageHeading, TopicIllustration } from './SharedUI';

export default function LibraryView({
  completedTopics,
  topicStatsMap,
  onAskTutor,
  onOpenMultiMode,
  onToggleComplete
}) {
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('All');

  const filteredTopics = useMemo(() => {
    return topics.filter((name) => {
      const meta = TOPIC_CONTENT[name];
      const matchesQuery =
        !query.trim() ||
        name.toLowerCase().includes(query.toLowerCase()) ||
        meta.summary.toLowerCase().includes(query.toLowerCase()) ||
        meta.category.toLowerCase().includes(query.toLowerCase());

      if (!matchesQuery) return false;
      if (filter === 'All') return true;
      if (filter === 'Completed') return completedTopics.includes(name);
      return meta.difficulty === filter;
    });
  }, [query, filter, completedTopics]);

  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="LEARNING LIBRARY"
        title="Explore Machine Learning Modules"
        subtitle="Browse curated paths, filter by difficulty, inspect module progress, and dive straight into interactive study."
      />

      {/* Featured Learning Paths */}
      <div className="featured-paths">
        {FEATURED_PATHS.map((path) => {
          const doneInPath = path.topics.filter((t) => completedTopics.includes(t)).length;
          const pct = Math.round((doneInPath / path.topics.length) * 100);
          return (
            <div className={`featured-path tone-${path.tone}`} key={path.id}>
              <div className="fp-meta">
                <span className="pill-badge white">FEATURED PATH · {path.duration}</span>
                <span className="fp-count">
                  {doneInPath}/{path.topics.length} completed
                </span>
              </div>
              <h3>{path.title}</h3>
              <p>{path.subtitle}</p>
              <div className="track" style={{ margin: '10px 0 12px' }}>
                <i style={{ width: `${pct}%` }} />
              </div>
              <div className="fp-topics">
                {path.topics.map((t) => (
                  <button key={t} className="chip-light" onClick={() => onOpenMultiMode(t)}>
                    {t}
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* Search & Filter Toolbar */}
      <div className="library-toolbar">
        <div className="search-box">
          <Search size={16} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search algorithms, concepts, or categories…"
            aria-label="Search learning topics"
          />
        </div>
        <div className="filter-pills" role="group" aria-label="Filter topics">
          {['All', 'Beginner', 'Intermediate', 'Advanced', 'Completed'].map((f) => (
            <button
              key={f}
              className={'filter-pill ' + (filter === f ? 'active' : '')}
              onClick={() => setFilter(f)}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {/* Topic Discovery Grid */}
      {filteredTopics.length ? (
        <div className="library-grid">
          {filteredTopics.map((name, idx) => {
            const meta = TOPIC_CONTENT[name];
            const isDone = completedTopics.includes(name);
            const stats = topicStatsMap[name];
            const avg = stats
              ? Math.round(stats.scores.reduce((a, b) => a + b, 0) / stats.scores.length)
              : 0;
            const pct = isDone ? 100 : avg;
            const diffTone =
              meta.difficulty === 'Beginner' ? 'sage' : meta.difficulty === 'Advanced' ? 'peach' : 'blue';

            return (
              <article className={'library-card ' + (isDone ? 'is-done' : '')} key={name}>
                <div className="lib-thumb-wrap" onClick={() => onOpenMultiMode(name)}>
                  <TopicIllustration topic={name} />
                  <span className={'pill-badge floating ' + diffTone}>{meta.difficulty}</span>
                </div>

                <div className="lib-body">
                  <div className="lib-top-meta">
                    <span className="eyebrow">
                      {meta.category} · {String(idx + 1).padStart(2, '0')}
                    </span>
                    <span className="lib-time">
                      <Clock size={12} /> {meta.duration}
                    </span>
                  </div>

                  <h3>{name}</h3>
                  <p>{meta.summary}</p>

                  <div className="lib-progress">
                    <div className="slider-label">
                      <span>Module progress</span>
                      <b>{pct}%</b>
                    </div>
                    <div className="track" style={{ margin: '5px 0 0' }}>
                      <i style={{ width: `${pct}%` }} />
                    </div>
                  </div>

                  <div className="lib-actions">
                    <button className="btn-primary btn-sm" onClick={() => onOpenMultiMode(name)}>
                      <Layers size={13} /> Continue <ChevronRight size={13} />
                    </button>
                    <button
                      className="btn-soft btn-sm"
                      onClick={() =>
                        onAskTutor(
                          name,
                          `Teach me ${name}. Include an intuitive explanation, key formulas, a practical example, and Python code.`
                        )
                      }
                    >
                      <Sparkles size={13} /> AI Tutor
                    </button>
                    <button
                      className={'pill-toggle ' + (isDone ? 'done' : '')}
                      onClick={() => onToggleComplete(name)}
                      title="Toggle completed"
                    >
                      <CheckCircle2 size={13} />
                      {isDone ? 'Done' : 'Mark'}
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="panel-editorial empty-box">
          <BookOpen size={28} />
          <h3>No matching topics found</h3>
          <p className="muted">Try clearing your search query or switching the difficulty filter.</p>
          <button
            className="btn-soft"
            onClick={() => {
              setQuery('');
              setFilter('All');
            }}
          >
            Reset filters
          </button>
        </div>
      )}
    </div>
  );
}
