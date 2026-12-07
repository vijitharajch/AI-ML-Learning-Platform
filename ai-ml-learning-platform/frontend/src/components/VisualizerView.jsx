import { useState } from 'react';
import { RotateCcw, Sliders, Sparkles } from 'lucide-react';
import { PageHeading } from './SharedUI';

export default function VisualizerView({
  visPreset,
  visNoise,
  visCount,
  visPoints,
  customPoints,
  allVisPoints,
  visW,
  visB,
  visLr,
  showResiduals,
  showOptimal,
  gdSteps,
  lossHistory,
  visStats,
  onSelectPreset,
  onChangeW,
  onChangeB,
  onChangeLr,
  onChangeNoise,
  onChangeCount,
  onToggleResiduals,
  onToggleOptimal,
  onSvgClick,
  onStepGD,
  onSnapOptimal,
  onResetFit,
  onAskTutor
}) {
  const [hoveredPt, setHoveredPt] = useState(null);

  const toSvgX = (x) => 54 + (x / 10) * (620 - 54 - 28);
  const toSvgY = (y) => 24 + ((15 - y) / 17) * (370 - 24 - 40);
  const lineY0 = visW * 0 + visB;
  const lineY10 = visW * 10 + visB;
  const optY0 = visStats.optW * 0 + visStats.optB;
  const optY10 = visStats.optW * 10 + visStats.optB;

  return (
    <div className="view-fade">
      <PageHeading
        eyebrow="INTERACTIVE ML LAB"
        title="Linear Regression Studio"
        subtitle="Drag parameters, click the canvas to add points, and watch Gradient Descent converge toward the optimal Ordinary Least Squares fit."
        right={
          <div className="vis-presets">
            {[
              ['study', 'Study Hours'],
              ['housing', 'Housing Price'],
              ['synthetic', 'Synthetic']
            ].map(([k, lbl]) => (
              <button
                key={k}
                className={'filter-pill ' + (visPreset === k ? 'active' : '')}
                onClick={() => onSelectPreset(k)}
              >
                {lbl}
              </button>
            ))}
          </div>
        }
      />

      <div className="vis-studio-grid">
        <div className="panel-editorial vis-canvas-panel">
          <div className="vis-header">
            <div>
              <span className="eyebrow">MODEL EQUATION</span>
              <h3 className="equation-display">
                ŷ = <span>{visW.toFixed(2)}</span>x + <span>{visB.toFixed(2)}</span>
              </h3>
            </div>
            {hoveredPt ? (
              <span className="pill-badge blue">
                Point (x={hoveredPt.x}, y={hoveredPt.y})
              </span>
            ) : (
              <span className="pill-badge">Click plot to add custom points</span>
            )}
          </div>

          <div className="vis-svg-frame">
            <svg
              viewBox="0 0 620 370"
              className="vis-svg"
              onClick={onSvgClick}
              role="img"
              aria-label="Interactive Linear Regression plot"
            >
              {[0, 2, 4, 6, 8, 10].map((gx) => (
                <g key={'gx-' + gx}>
                  <line x1={toSvgX(gx)} y1={24} x2={toSvgX(gx)} y2={330} stroke="#ECEAE4" strokeWidth="1" />
                  <text x={toSvgX(gx)} y={350} fill="#777985" fontSize="11" textAnchor="middle">
                    {gx}
                  </text>
                </g>
              ))}
              {[0, 3, 6, 9, 12, 15].map((gy) => (
                <g key={'gy-' + gy}>
                  <line x1={54} y1={toSvgY(gy)} x2={592} y2={toSvgY(gy)} stroke="#ECEAE4" strokeWidth="1" />
                  <text x={42} y={toSvgY(gy) + 4} fill="#777985" fontSize="11" textAnchor="end">
                    {gy}
                  </text>
                </g>
              ))}

              <line x1={54} y1={330} x2={592} y2={330} stroke="#C7C3BA" strokeWidth="1.5" />
              <line x1={54} y1={24} x2={54} y2={330} stroke="#C7C3BA" strokeWidth="1.5" />

              {showOptimal && (
                <line
                  x1={toSvgX(0)}
                  y1={toSvgY(optY0)}
                  x2={toSvgX(10)}
                  y2={toSvgY(optY10)}
                  stroke="#4A7A5B"
                  strokeWidth="2"
                  strokeDasharray="7 5"
                  className="svg-animated-line"
                />
              )}

              {showResiduals &&
                allVisPoints.map((pt, idx) => {
                  const pred = visW * pt.x + visB;
                  return (
                    <line
                      key={'res-' + idx}
                      x1={toSvgX(pt.x)}
                      y1={toSvgY(pt.y)}
                      x2={toSvgX(pt.x)}
                      y2={toSvgY(pred)}
                      stroke="#BA6B77"
                      strokeWidth="1.5"
                      strokeDasharray="3 3"
                      opacity="0.78"
                      className="svg-animated-line"
                    />
                  );
                })}

              <line
                x1={toSvgX(0)}
                y1={toSvgY(lineY0)}
                x2={toSvgX(10)}
                y2={toSvgY(lineY10)}
                stroke="#6D5B97"
                strokeWidth="3.2"
                strokeLinecap="round"
                className="svg-animated-line"
              />

              {allVisPoints.map((pt, idx) => (
                <circle
                  key={'pt-' + idx}
                  cx={toSvgX(pt.x)}
                  cy={toSvgY(pt.y)}
                  r={pt.custom ? 6.5 : 5.5}
                  fill={pt.custom ? '#C97B5D' : '#4A7BA6'}
                  stroke="#FFFFFF"
                  strokeWidth="2"
                  onMouseEnter={() => setHoveredPt(pt)}
                  onMouseLeave={() => setHoveredPt(null)}
                />
              ))}
            </svg>
          </div>

          <div className="vis-legend">
            <span>
              <i style={{ background: '#4A7BA6' }} /> Dataset ({visPoints.length})
            </span>
            {customPoints.length > 0 && (
              <span>
                <i style={{ background: '#C97B5D' }} /> Custom ({customPoints.length})
              </span>
            )}
            <span>
              <i style={{ background: '#6D5B97' }} /> Current Line
            </span>
            {showOptimal && (
              <span>
                <i style={{ background: '#4A7A5B' }} /> Optimal OLS (w={visStats.optW.toFixed(2)}, b=
                {visStats.optB.toFixed(2)})
              </span>
            )}
          </div>

          <div className="vis-kpi-strip">
            <div className="kpi-card tone-peach">
              <span className="eyebrow">MSE LOSS</span>
              <b>{visStats.mse.toFixed(3)}</b>
              <small>Mean squared error</small>
            </div>
            <div className="kpi-card tone-blue">
              <span className="eyebrow">RMSE</span>
              <b>{visStats.rmse.toFixed(3)}</b>
              <small>Error in y units</small>
            </div>
            <div className="kpi-card tone-sage">
              <span className="eyebrow">R² FIT</span>
              <b>{visStats.r2.toFixed(3)}</b>
              <small>Variance explained</small>
            </div>
            <div className="kpi-card tone-lavender">
              <span className="eyebrow">GD STEPS</span>
              <b>{gdSteps}</b>
              <small>Optimizer updates</small>
            </div>
          </div>
        </div>

        <aside className="vis-controls-stack">
          <div className="panel-editorial">
            <div className="panel-top">
              <div>
                <span className="eyebrow">PARAMETERS</span>
                <h3>
                  <Sliders size={15} /> Tune Fit &amp; Data
                </h3>
              </div>
            </div>

            <div className="slider-row">
              <div className="slider-label">
                <span>Slope (w)</span>
                <b>{visW.toFixed(2)}</b>
              </div>
              <input
                type="range"
                min="-3"
                max="5"
                step="0.05"
                value={visW}
                onChange={(e) => onChangeW(Number(e.target.value))}
              />
            </div>

            <div className="slider-row">
              <div className="slider-label">
                <span>Intercept (b)</span>
                <b>{visB.toFixed(2)}</b>
              </div>
              <input
                type="range"
                min="-5"
                max="10"
                step="0.1"
                value={visB}
                onChange={(e) => onChangeB(Number(e.target.value))}
              />
            </div>

            <div className="slider-row">
              <div className="slider-label">
                <span>Learning Rate (α)</span>
                <b>{visLr.toFixed(3)}</b>
              </div>
              <input
                type="range"
                min="0.005"
                max="0.06"
                step="0.005"
                value={visLr}
                onChange={(e) => onChangeLr(Number(e.target.value))}
              />
            </div>

            <div className="slider-row">
              <div className="slider-label">
                <span>Dataset Noise (σ)</span>
                <b>{visNoise.toFixed(1)}</b>
              </div>
              <input
                type="range"
                min="0"
                max="2.5"
                step="0.1"
                value={visNoise}
                onChange={(e) => onChangeNoise(Number(e.target.value))}
              />
            </div>

            <div className="slider-row">
              <div className="slider-label">
                <span>Sample Points (n)</span>
                <b>{visCount}</b>
              </div>
              <input
                type="range"
                min="6"
                max="24"
                step="1"
                value={visCount}
                onChange={(e) => onChangeCount(Number(e.target.value))}
              />
            </div>

            <div className="check-row">
              <label>
                <input type="checkbox" checked={showResiduals} onChange={(e) => onToggleResiduals(e.target.checked)} />{' '}
                Residuals
              </label>
              <label>
                <input type="checkbox" checked={showOptimal} onChange={(e) => onToggleOptimal(e.target.checked)} />{' '}
                Optimal OLS
              </label>
            </div>

            <div className="vis-action-grid">
              <button className="btn-primary" onClick={() => onStepGD(1)}>
                Step GD (+1)
              </button>
              <button className="btn-primary" onClick={() => onStepGD(10)}>
                Run 10 Steps
              </button>
              <button className="btn-soft" onClick={onSnapOptimal}>
                Snap Optimal (OLS)
              </button>
              <button className="btn-soft" onClick={onResetFit}>
                <RotateCcw size={13} /> Reset
              </button>
            </div>

            {lossHistory.length > 1 && (
              <div className="loss-box">
                <span className="eyebrow">MSE TRAJECTORY</span>
                <div className="loss-bars">
                  {lossHistory.map((val, idx) => {
                    const maxLoss = Math.max(...lossHistory, 1);
                    const hPct = Math.max(10, Math.round((val / maxLoss) * 100));
                    return <i key={idx} style={{ height: `${hPct}%` }} title={`Step ${idx + 1}: MSE ${val}`} />;
                  })}
                </div>
              </div>
            )}
          </div>

          <div className="panel-editorial accent-blue">
            <span className="eyebrow">HOW TO INTERPRET</span>
            <p className="muted" style={{ margin: '6px 0 12px' }}>
              Lower <b>MSE</b> and dashed residual lines mean tighter predictions. An <b>R²</b> near{' '}
              <code>1.0</code> means your line explains most variance in <code>y</code>.
            </p>
            <button className="btn-primary" style={{ width: '100%', justifyContent: 'center' }} onClick={onAskTutor}>
              <Sparkles size={14} /> Ask AI Tutor to interpret this fit
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}
