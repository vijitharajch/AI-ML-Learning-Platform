import { useMemo, useState } from 'react';
import { RefreshCw, Play, StepForward, Sparkles } from 'lucide-react';
import { api } from '../api';
import MermaidDiagram from './MermaidDiagram';
import AiStatusBadge from './AiStatusBadge';

const W = 460;
const H = 300;
const PAD = 32;

function toSvgX(x) {
  return PAD + (x / 10) * (W - 2 * PAD);
}
function toSvgY(y) {
  return H - PAD - (y / 10) * (H - 2 * PAD);
}
function fromSvg(evt) {
  const rect = evt.currentTarget.getBoundingClientRect();
  const px = ((evt.clientX - rect.left) / rect.width) * W;
  const py = ((evt.clientY - rect.top) / rect.height) * H;
  const x = Math.max(0.2, Math.min(9.8, ((px - PAD) / (W - 2 * PAD)) * 10));
  const y = Math.max(0.2, Math.min(9.8, ((H - PAD - py) / (H - 2 * PAD)) * 10));
  return { x: Number(x.toFixed(2)), y: Number(y.toFixed(2)) };
}

function makeLinearData(noise, count = 14) {
  const pts = [];
  for (let i = 0; i < count; i++) {
    const x = 0.8 + (i / (count - 1)) * 8.4;
    const jitter = (Math.sin(i * 12.9898) * 43758.5453) % 1;
    const offset = (jitter - 0.5) * 2 * noise;
    const y = Math.max(0.4, Math.min(9.6, 1.4 + 0.78 * x + offset));
    pts.push({ x: Number(x.toFixed(2)), y: Number(y.toFixed(2)) });
  }
  return pts;
}

function makeBinaryData(spread = 1.4) {
  const pts = [];
  for (let i = 0; i < 12; i++) {
    const angle = (i / 12) * Math.PI * 2;
    pts.push({
      x: Number((3.0 + Math.cos(angle) * spread).toFixed(2)),
      y: Number((3.4 + Math.sin(angle) * spread).toFixed(2)),
      label: 0,
    });
    pts.push({
      x: Number((7.0 + Math.cos(angle + 0.4) * spread).toFixed(2)),
      y: Number((6.6 + Math.sin(angle + 0.4) * spread).toFixed(2)),
      label: 1,
    });
  }
  return pts;
}

function makeClusterData(seed = 1) {
  const centers = [
    [2.3, 2.6],
    [7.5, 2.8],
    [5.0, 7.6],
  ];
  const pts = [];
  centers.forEach(([cx, cy], cIdx) => {
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + seed;
      const r = 0.6 + ((i * 7 + seed) % 4) * 0.35;
      pts.push({
        x: Number(Math.max(0.5, Math.min(9.5, cx + Math.cos(a) * r)).toFixed(2)),
        y: Number(Math.max(0.5, Math.min(9.5, cy + Math.sin(a) * r)).toFixed(2)),
        cluster: cIdx,
      });
    }
  });
  return pts;
}

function gini(items) {
  if (!items.length) return 0;
  const p1 = items.filter((p) => p.label === 1).length / items.length;
  const p0 = 1 - p1;
  return 1 - (p0 * p0 + p1 * p1);
}

function buildTreeRegions(pts, depth, maxDepth, bounds) {
  if (depth >= maxDepth || pts.length < 4 || gini(pts) === 0) {
    const c1 = pts.filter((p) => p.label === 1).length;
    const pred = c1 >= pts.length - c1 ? 1 : 0;
    return { regions: [{ ...bounds, pred }], splits: [] };
  }
  let best = null;
  const parentGini = gini(pts);
  for (const axis of ['x', 'y']) {
    const vals = [...new Set(pts.map((p) => p[axis]))].sort((a, b) => a - b);
    for (let i = 0; i < vals.length - 1; i++) {
      const thresh = (vals[i] + vals[i + 1]) / 2;
      const left = pts.filter((p) => p[axis] <= thresh);
      const right = pts.filter((p) => p[axis] > thresh);
      if (!left.length || !right.length) continue;
      const weightedGini = (left.length * gini(left) + right.length * gini(right)) / pts.length;
      const gain = parentGini - weightedGini;
      if (!best || gain > best.gain) {
        best = { axis, thresh, left, right, gain };
      }
    }
  }
  if (!best || best.gain <= 0.001) {
    const c1 = pts.filter((p) => p.label === 1).length;
    return { regions: [{ ...bounds, pred: c1 >= pts.length - c1 ? 1 : 0 }], splits: [] };
  }
  const leftBounds =
    best.axis === 'x' ? { ...bounds, xMax: best.thresh } : { ...bounds, yMax: best.thresh };
  const rightBounds =
    best.axis === 'x' ? { ...bounds, xMin: best.thresh } : { ...bounds, yMin: best.thresh };
  const L = buildTreeRegions(best.left, depth + 1, maxDepth, leftBounds);
  const R = buildTreeRegions(best.right, depth + 1, maxDepth, rightBounds);
  const splitLine =
    best.axis === 'x'
      ? { x1: best.thresh, y1: bounds.yMin, x2: best.thresh, y2: bounds.yMax }
      : { x1: bounds.xMin, y1: best.thresh, x2: bounds.xMax, y2: best.thresh };
  return {
    regions: [...L.regions, ...R.regions],
    splits: [splitLine, ...L.splits, ...R.splits],
  };
}

const COLORS = ['#8b79f5', '#4ed5a2', '#f59e0b', '#ec4899', '#38bdf8'];

export default function MLVisualizer({ topics = [], topic, level = 'beginner', adaptive = true, notify }) {
  const [algo, setAlgo] = useState('linear');
  const [diagramTopic, setDiagramTopic] = useState(topic || topics[0] || 'Linear Regression');
  const [aiDiagram, setAiDiagram] = useState('');
  const [diagramMeta, setDiagramMeta] = useState(null);
  const [diagramBusy, setDiagramBusy] = useState(false);

  const generateAiDiagram = async () => {
    setDiagramBusy(true);
    try {
      const res = await api.diagram({ topic: diagramTopic, level, adaptive });
      setAiDiagram(res.mermaid || '');
      setDiagramMeta(res);
    } catch (err) {
      if (notify) notify(err.message);
    } finally {
      setDiagramBusy(false);
    }
  };

  // Linear Regression state
  const [noise, setNoise] = useState(1.2);
  const [linPts, setLinPts] = useState(() => makeLinearData(1.2));

  // Logistic Regression state
  const [logWeight, setLogWeight] = useState(1.4);
  const [logThreshold, setLogThreshold] = useState(0.5);
  const [logSpread, setLogSpread] = useState(1.6);
  const logPts = useMemo(() => makeBinaryData(logSpread), [logSpread]);

  // Decision Tree state
  const [maxDepth, setMaxDepth] = useState(2);
  const [treeSpread, setTreeSpread] = useState(2.2);
  const treePts = useMemo(() => makeBinaryData(treeSpread), [treeSpread]);

  // KNN state
  const [kVal, setKVal] = useState(3);
  const [queryPt, setQueryPt] = useState({ x: 4.8, y: 5.0 });
  const knnPts = useMemo(() => makeBinaryData(2.1), []);

  // K-Means state
  const [kmK, setKmK] = useState(3);
  const [kmSeed, setKmSeed] = useState(1);
  const [kmPts, setKmPts] = useState(() => makeClusterData(1));
  const [centroids, setCentroids] = useState([
    { x: 2.0, y: 8.0 },
    { x: 8.0, y: 8.0 },
    { x: 5.0, y: 2.0 },
    { x: 2.0, y: 2.0 },
    { x: 8.0, y: 5.0 },
  ]);

  // Linear Regression computations
  const linFit = useMemo(() => {
    const n = linPts.length || 1;
    const xm = linPts.reduce((s, p) => s + p.x, 0) / n;
    const ym = linPts.reduce((s, p) => s + p.y, 0) / n;
    const num = linPts.reduce((s, p) => s + (p.x - xm) * (p.y - ym), 0);
    const den = linPts.reduce((s, p) => s + (p.x - xm) ** 2, 0) || 1;
    const slope = num / den;
    const intercept = ym - slope * xm;
    const mse = linPts.reduce((s, p) => s + (p.y - (slope * p.x + intercept)) ** 2, 0) / n;
    const sst = linPts.reduce((s, p) => s + (p.y - ym) ** 2, 0) || 1;
    const r2 = 1 - (mse * n) / sst;
    return { slope, intercept, mse, r2 };
  }, [linPts]);

  // Logistic Regression computations
  const logStats = useMemo(() => {
    const boundarySum = 10 - Math.log(1 / logThreshold - 1) / Math.max(0.2, logWeight);
    let correct = 0;
    logPts.forEach((p) => {
      const z = logWeight * (p.x + p.y - 10);
      const prob = 1 / (1 + Math.exp(-z));
      const pred = prob >= logThreshold ? 1 : 0;
      if (pred === p.label) correct++;
    });
    return {
      boundarySum,
      accuracy: ((correct / logPts.length) * 100).toFixed(1),
    };
  }, [logPts, logWeight, logThreshold]);

  // Decision Tree computations
  const treeResult = useMemo(() => {
    const built = buildTreeRegions(treePts, 0, maxDepth, { xMin: 0, xMax: 10, yMin: 0, yMax: 10 });
    let correct = 0;
    treePts.forEach((p) => {
      const reg = built.regions.find(
        (r) => p.x >= r.xMin && p.x <= r.xMax && p.y >= r.yMin && p.y <= r.yMax
      );
      if (reg && reg.pred === p.label) correct++;
    });
    return {
      ...built,
      accuracy: ((correct / treePts.length) * 100).toFixed(1),
    };
  }, [treePts, maxDepth]);

  // KNN computations
  const knnResult = useMemo(() => {
    const withDist = knnPts
      .map((p) => ({
        ...p,
        d: Math.hypot(p.x - queryPt.x, p.y - queryPt.y),
      }))
      .sort((a, b) => a.d - b.d);
    const neighbors = withDist.slice(0, kVal);
    const votes1 = neighbors.filter((n) => n.label === 1).length;
    const pred = votes1 >= neighbors.length - votes1 ? 1 : 0;
    const maxD = neighbors[neighbors.length - 1]?.d || 1;
    return { neighbors, pred, maxD };
  }, [knnPts, queryPt, kVal]);

  // K-Means step
  const activeCentroids = centroids.slice(0, kmK);
  const kmAssignments = useMemo(() => {
    let inertia = 0;
    const assigned = kmPts.map((p) => {
      let bestIdx = 0;
      let bestDist = Infinity;
      activeCentroids.forEach((c, idx) => {
        const d2 = (p.x - c.x) ** 2 + (p.y - c.y) ** 2;
        if (d2 < bestDist) {
          bestDist = d2;
          bestIdx = idx;
        }
      });
      inertia += bestDist;
      return { ...p, cluster: bestIdx };
    });
    return { assigned, inertia: inertia.toFixed(2) };
  }, [kmPts, activeCentroids]);

  const stepCentroidsOnce = (currentCentroids) => {
    const slice = currentCentroids.slice(0, kmK);
    const assigned = kmPts.map((p) => {
      let bestIdx = 0;
      let bestDist = Infinity;
      slice.forEach((c, idx) => {
        const d2 = (p.x - c.x) ** 2 + (p.y - c.y) ** 2;
        if (d2 < bestDist) {
          bestDist = d2;
          bestIdx = idx;
        }
      });
      return { ...p, cluster: bestIdx };
    });
    const next = slice.map((c, idx) => {
      const members = assigned.filter((p) => p.cluster === idx);
      if (!members.length) return c;
      return {
        x: members.reduce((s, p) => s + p.x, 0) / members.length,
        y: members.reduce((s, p) => s + p.y, 0) / members.length,
      };
    });
    return [...next, ...currentCentroids.slice(kmK)];
  };

  const stepKMeans = (steps = 1) => {
    setCentroids((prev) => {
      let curr = prev;
      for (let i = 0; i < steps; i++) {
        curr = stepCentroidsOnce(curr);
      }
      return curr;
    });
  };

  const resetKMeans = (newSeed = kmSeed + 1) => {
    setKmSeed(newSeed);
    setKmPts(makeClusterData(newSeed));
    setCentroids([
      { x: 2.0, y: 8.0 },
      { x: 8.0, y: 8.0 },
      { x: 5.0, y: 2.0 },
      { x: 2.0, y: 2.0 },
      { x: 8.0, y: 5.0 },
    ]);
  };

  return (
    <div>
      <div className="studio-tabs" style={{ marginBottom: 16 }}>
        {[
          ['linear', 'Linear Regression'],
          ['logistic', 'Logistic Regression'],
          ['tree', 'Decision Trees'],
          ['knn', 'K-Nearest Neighbors'],
          ['kmeans', 'K-Means Clustering'],
        ].map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={'secondary ' + (algo === id ? 'active-tab' : '')}
            onClick={() => setAlgo(id)}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="two">
        <div className="panel">
          <small>INTERACTIVE CANVAS</small>
          <h3>
            {algo === 'linear' && 'Click anywhere on the plot to add data points'}
            {algo === 'logistic' && 'Binary Classification Decision Boundary'}
            {algo === 'tree' && 'Axis-Aligned Gini Impurity Splits'}
            {algo === 'knn' && 'Click anywhere to move the Query Point (★)'}
            {algo === 'kmeans' && 'Iterative Centroid Assignment & Updates'}
          </h3>

          <svg
            viewBox={`0 0 ${W} ${H}`}
            className="viz-svg"
            onClick={(e) => {
              const pt = fromSvg(e);
              if (algo === 'linear') setLinPts((prev) => [...prev, pt]);
              if (algo === 'knn') setQueryPt(pt);
            }}
          >
            <rect x={PAD} y={PAD} width={W - 2 * PAD} height={H - 2 * PAD} fill="#0b1220" stroke="#26344c" />

            {algo === 'linear' && (
              <>
                <line
                  x1={toSvgX(0)}
                  y1={toSvgY(linFit.intercept)}
                  x2={toSvgX(10)}
                  y2={toSvgY(linFit.slope * 10 + linFit.intercept)}
                  stroke="#a99aff"
                  strokeWidth="2.5"
                />
                {linPts.map((p, i) => {
                  const predY = linFit.slope * p.x + linFit.intercept;
                  return (
                    <g key={i}>
                      <line
                        x1={toSvgX(p.x)}
                        y1={toSvgY(p.y)}
                        x2={toSvgX(p.x)}
                        y2={toSvgY(predY)}
                        stroke="#f59e0b66"
                        strokeDasharray="3 3"
                      />
                      <circle cx={toSvgX(p.x)} cy={toSvgY(p.y)} r="4.5" fill="#4ed5a2" />
                    </g>
                  );
                })}
              </>
            )}

            {algo === 'logistic' && (
              <>
                <line
                  x1={toSvgX(0)}
                  y1={toSvgY(Math.max(0, Math.min(10, logStats.boundarySum)))}
                  x2={toSvgX(Math.max(0, Math.min(10, logStats.boundarySum)))}
                  y2={toSvgY(0)}
                  stroke="#a99aff"
                  strokeWidth="2.5"
                  strokeDasharray="6 4"
                />
                {logPts.map((p, i) => (
                  <circle
                    key={i}
                    cx={toSvgX(p.x)}
                    cy={toSvgY(p.y)}
                    r="5"
                    fill={p.label === 1 ? '#4ed5a2' : '#f472b6'}
                  />
                ))}
              </>
            )}

            {algo === 'tree' && (
              <>
                {treeResult.regions.map((r, i) => (
                  <rect
                    key={i}
                    x={toSvgX(r.xMin)}
                    y={toSvgY(r.yMax)}
                    width={toSvgX(r.xMax) - toSvgX(r.xMin)}
                    height={toSvgY(r.yMin) - toSvgY(r.yMax)}
                    fill={r.pred === 1 ? '#4ed5a21a' : '#f472b61a'}
                  />
                ))}
                {treeResult.splits.map((s, i) => (
                  <line
                    key={i}
                    x1={toSvgX(s.x1)}
                    y1={toSvgY(s.y1)}
                    x2={toSvgX(s.x2)}
                    y2={toSvgY(s.y2)}
                    stroke="#a99aff"
                    strokeWidth="2"
                  />
                ))}
                {treePts.map((p, i) => (
                  <circle
                    key={i}
                    cx={toSvgX(p.x)}
                    cy={toSvgY(p.y)}
                    r="4.5"
                    fill={p.label === 1 ? '#4ed5a2' : '#f472b6'}
                  />
                ))}
              </>
            )}

            {algo === 'knn' && (
              <>
                <circle
                  cx={toSvgX(queryPt.x)}
                  cy={toSvgY(queryPt.y)}
                  r={(knnResult.maxD / 10) * (W - 2 * PAD)}
                  fill="#8b79f514"
                  stroke="#8b79f588"
                  strokeDasharray="4 4"
                />
                {knnResult.neighbors.map((n, i) => (
                  <line
                    key={i}
                    x1={toSvgX(queryPt.x)}
                    y1={toSvgY(queryPt.y)}
                    x2={toSvgX(n.x)}
                    y2={toSvgY(n.y)}
                    stroke="#cbd5e166"
                    strokeWidth="1.5"
                  />
                ))}
                {knnPts.map((p, i) => (
                  <circle
                    key={i}
                    cx={toSvgX(p.x)}
                    cy={toSvgY(p.y)}
                    r="4.5"
                    fill={p.label === 1 ? '#4ed5a2' : '#f472b6'}
                  />
                ))}
                <circle
                  cx={toSvgX(queryPt.x)}
                  cy={toSvgY(queryPt.y)}
                  r="7"
                  fill={knnResult.pred === 1 ? '#4ed5a2' : '#f472b6'}
                  stroke="#ffffff"
                  strokeWidth="2"
                />
              </>
            )}

            {algo === 'kmeans' && (
              <>
                {kmAssignments.assigned.map((p, i) => (
                  <circle
                    key={i}
                    cx={toSvgX(p.x)}
                    cy={toSvgY(p.y)}
                    r="4.5"
                    fill={COLORS[p.cluster % COLORS.length]}
                  />
                ))}
                {activeCentroids.map((c, idx) => (
                  <rect
                    key={idx}
                    x={toSvgX(c.x) - 6}
                    y={toSvgY(c.y) - 6}
                    width="12"
                    height="12"
                    fill={COLORS[idx % COLORS.length]}
                    stroke="#ffffff"
                    strokeWidth="2"
                  />
                ))}
              </>
            )}
          </svg>
        </div>

        <div className="panel settings">
          <h3>Parameters & Live Metrics</h3>

          {algo === 'linear' && (
            <>
              <label>Dataset Noise: {noise}</label>
              <input
                type="range"
                min="0.1"
                max="3.0"
                step="0.1"
                value={noise}
                onChange={(e) => {
                  const val = Number(e.target.value);
                  setNoise(val);
                  setLinPts(makeLinearData(val));
                }}
              />
              <p className="muted">Equation: y = {linFit.slope.toFixed(2)}x + {linFit.intercept.toFixed(2)}</p>
              <p className="muted">MSE: {linFit.mse.toFixed(3)} · R²: {linFit.r2.toFixed(3)}</p>
              <button
                type="button"
                className="secondary"
                onClick={() => setLinPts(makeLinearData(noise))}
              >
                <RefreshCw size={13} /> Reset Points
              </button>
            </>
          )}

          {algo === 'logistic' && (
            <>
              <label>Decision Threshold: {logThreshold}</label>
              <input
                type="range"
                min="0.1"
                max="0.9"
                step="0.05"
                value={logThreshold}
                onChange={(e) => setLogThreshold(Number(e.target.value))}
              />
              <label>Slope Steepness (w): {logWeight}</label>
              <input
                type="range"
                min="0.4"
                max="3.0"
                step="0.2"
                value={logWeight}
                onChange={(e) => setLogWeight(Number(e.target.value))}
              />
              <label>Class Spread: {logSpread}</label>
              <input
                type="range"
                min="0.8"
                max="3.0"
                step="0.2"
                value={logSpread}
                onChange={(e) => setLogSpread(Number(e.target.value))}
              />
              <p className="muted">Classification Accuracy: <b>{logStats.accuracy}%</b></p>
            </>
          )}

          {algo === 'tree' && (
            <>
              <label>max_depth: {maxDepth}</label>
              <input
                type="range"
                min="1"
                max="3"
                step="1"
                value={maxDepth}
                onChange={(e) => setMaxDepth(Number(e.target.value))}
              />
              <label>Class Overlap Spread: {treeSpread}</label>
              <input
                type="range"
                min="1.0"
                max="3.2"
                step="0.2"
                value={treeSpread}
                onChange={(e) => setTreeSpread(Number(e.target.value))}
              />
              <p className="muted">Leaf Regions: {treeResult.regions.length}</p>
              <p className="muted">Training Accuracy: <b>{treeResult.accuracy}%</b></p>
            </>
          )}

          {algo === 'knn' && (
            <>
              <label>k (Neighbors): {kVal}</label>
              <input
                type="range"
                min="1"
                max="9"
                step="2"
                value={kVal}
                onChange={(e) => setKVal(Number(e.target.value))}
              />
              <p className="muted">
                Query Point: ({queryPt.x}, {queryPt.y})
              </p>
              <p className="muted">
                Predicted Class:{' '}
                <b>{knnResult.pred === 1 ? 'Class 1 (Teal)' : 'Class 0 (Pink)'}</b>
              </p>
            </>
          )}

          {algo === 'kmeans' && (
            <>
              <label>Number of Clusters (k): {kmK}</label>
              <input
                type="range"
                min="2"
                max="5"
                step="1"
                value={kmK}
                onChange={(e) => setKmK(Number(e.target.value))}
              />
              <p className="muted">Within-Cluster Inertia (SSE): <b>{kmAssignments.inertia}</b></p>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 10 }}>
                <button type="button" className="primary" onClick={() => stepKMeans(1)}>
                  <StepForward size={14} /> Step Centroids
                </button>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => stepKMeans(4)}
                >
                  <Play size={14} /> Update (4×)
                </button>
                <button type="button" className="secondary" onClick={() => resetKMeans()}>
                  <RefreshCw size={14} /> New Data
                </button>
              </div>
            </>
          )}
        </div>
      </div>

      <div className="panel" style={{ marginTop: 16 }}>
        <div className="row-title" style={{ marginTop: 0 }}>
          <div>
            <small>AI CONCEPT FLOWCHART GENERATOR</small>
            <h3>Generate Topic Diagram</h3>
          </div>
          <AiStatusBadge meta={diagramMeta} />
        </div>
        <div className="quiz-config" style={{ marginTop: 10 }}>
          <div>
            <label>ML Topic</label>
            <select value={diagramTopic} onChange={(e) => setDiagramTopic(e.target.value)}>
              {(topics.length
                ? topics
                : ['Linear Regression', 'Logistic Regression', 'Decision Trees', 'Random Forest', 'K-Means Clustering', 'Neural Networks']
              ).map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <button type="button" className="primary" onClick={generateAiDiagram} disabled={diagramBusy}>
            <Sparkles size={14} /> {diagramBusy ? 'Generating Diagram…' : 'Generate AI Diagram'}
          </button>
        </div>
        {aiDiagram ? (
          <MermaidDiagram chart={aiDiagram} />
        ) : (
          <p className="muted">Select a topic and click "Generate AI Diagram" to render a live Mermaid flowchart.</p>
        )}
      </div>
    </div>
  );
}
