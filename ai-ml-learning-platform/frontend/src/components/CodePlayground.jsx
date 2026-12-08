import { useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Code2, Play, RotateCcw, Sparkles, Trash2, AlertCircle } from 'lucide-react';
import { api } from '../api';
import AiStatusBadge from './AiStatusBadge';

const EXAMPLES = [
  {
    id: 'linear_reg',
    title: 'Linear Regression (Pure Python)',
    code: `# Simple Ordinary Least Squares (1D Linear Regression)
x = [1, 2, 3, 4, 5]
y = [2.1, 4.0, 5.9, 8.2, 9.8]

x_mean = sum(x) / len(x)
y_mean = sum(y) / len(y)

num = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, y))
den = sum((xi - x_mean) ** 2 for xi in x)

slope = num / den
intercept = y_mean - slope * x_mean

print(f"Fitted line: y = {slope:.3f}x + {intercept:.3f}")
for test_x in [6, 7]:
    print(f"Prediction for x={test_x}: {slope * test_x + intercept:.3f}")
`,
  },
  {
    id: 'metrics',
    title: 'Classification Metrics (Precision, Recall, F1)',
    code: `# Compute Accuracy, Precision, Recall, and F1 from predictions
y_true = [1, 0, 1, 1, 0, 1, 0, 0, 1, 0]
y_pred = [1, 0, 1, 0, 0, 1, 1, 0, 1, 0]

tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)

accuracy = (tp + tn) / len(y_true)
precision = tp / (tp + fp) if (tp + fp) else 0.0
recall = tp / (tp + fn) if (tp + fn) else 0.0
f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

print(f"Confusion Matrix: TP={tp}, FP={fp}, FN={fn}, TN={tn}")
print(f"Accuracy={accuracy:.2f}, Precision={precision:.2f}, Recall={recall:.2f}, F1={f1:.2f}")
`,
  },
  {
    id: 'knn',
    title: 'K-Nearest Neighbors Classifier',
    code: `# 1D/2D K-Nearest Neighbors from scratch
import math

train_data = [
    ([1.0, 1.2], "Class A"),
    ([1.5, 1.8], "Class A"),
    ([5.0, 5.2], "Class B"),
    ([6.0, 5.8], "Class B"),
]

query = [2.0, 2.1]
k = 3

distances = []
for features, label in train_data:
    d = math.sqrt(sum((a - b) ** 2 for a, b in zip(features, query)))
    distances.append((d, label))

distances.sort(key=lambda item: item[0])
neighbors = distances[:k]
votes = {}
for _, label in neighbors:
    votes[label] = votes.get(label, 0) + 1

prediction = max(votes, key=votes.get)
print("Nearest neighbors:", [(round(d, 3), lbl) for d, lbl in neighbors])
print("Predicted class:", prediction)
`,
  },
  {
    id: 'gradient_descent',
    title: 'Gradient Descent Optimization',
    code: `# Minimize f(w) = (w - 3)^2 using Gradient Descent
w = 0.0
learning_rate = 0.2

for step in range(1, 11):
    loss = (w - 3.0) ** 2
    grad = 2.0 * (w - 3.0)
    w = w - learning_rate * grad
    print(f"Step {step:2d}: w = {w:.4f}, loss = {loss:.4f}")
`,
  },
];

let pyodideLoaderPromise = null;

async function getPyodideInstance() {
  if (window.__learnmlPyodide) {
    return window.__learnmlPyodide;
  }
  if (!pyodideLoaderPromise) {
    pyodideLoaderPromise = new Promise((resolve, reject) => {
      const existing = document.querySelector('script[data-pyodide="true"]');
      const initRuntime = async () => {
        try {
          if (typeof window.loadPyodide !== 'function') {
            throw new Error('Pyodide loader not available.');
          }
          const py = await window.loadPyodide({
            indexURL: 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/',
          });
          window.__learnmlPyodide = py;
          resolve(py);
        } catch (err) {
          pyodideLoaderPromise = null;
          reject(err);
        }
      };

      if (existing && typeof window.loadPyodide === 'function') {
        initRuntime();
        return;
      }

      const script = document.createElement('script');
      script.src = 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js';
      script.async = true;
      script.dataset.pyodide = 'true';
      script.onload = initRuntime;
      script.onerror = () => {
        pyodideLoaderPromise = null;
        reject(new Error('Could not load browser Python sandbox (Pyodide CDN unreachable).'));
      };
      document.head.appendChild(script);
    });
  }
  return pyodideLoaderPromise;
}

export default function CodePlayground({ topics = [], topic, level, adaptive, notify }) {
  const [selectedId, setSelectedId] = useState(EXAMPLES[0].id);
  const [aiTopic, setAiTopic] = useState(topic || topics[0] || 'Linear Regression');
  const [code, setCode] = useState(EXAMPLES[0].code);
  const [output, setOutput] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [running, setRunning] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [explaining, setExplaining] = useState(false);
  const [explanation, setExplanation] = useState('');
  const [aiMeta, setAiMeta] = useState(null);
  const textareaRef = useRef(null);

  const generateAiCode = async () => {
    setGenerating(true);
    setErrorMsg('');
    try {
      const res = await api.code({ topic: aiTopic, level, adaptive });
      if (res.code) setCode(res.code);
      setExplanation(
        (res.explanation || '') +
          (res.example_output ? `\n\n**Expected Output:**\n\`\`\`\n${res.example_output}\n\`\`\`` : '')
      );
      setAiMeta(res);
      setOutput('');
    } catch (err) {
      setErrorMsg(err.message || 'Failed to generate AI code.');
      notify(err.message);
    } finally {
      setGenerating(false);
    }
  };

  const selectExample = (id) => {
    const found = EXAMPLES.find((e) => e.id === id);
    if (!found) return;
    setSelectedId(id);
    setCode(found.code);
    setOutput('');
    setErrorMsg('');
    setExplanation('');
  };

  const resetCode = () => {
    const found = EXAMPLES.find((e) => e.id === selectedId) || EXAMPLES[0];
    setCode(found.code);
    setOutput('');
    setErrorMsg('');
    notify('Editor reset to template');
  };

  const runCode = async () => {
    setRunning(true);
    setOutput('');
    setErrorMsg('');
    try {
      const py = await getPyodideInstance();
      const stdoutLines = [];
      const stderrLines = [];
      py.setStdout({ batched: (line) => stdoutLines.push(line) });
      py.setStderr({ batched: (line) => stderrLines.push(line) });
      await py.runPythonAsync(code);
      const combinedOut = stdoutLines.join('\n');
      const combinedErr = stderrLines.join('\n');
      setOutput(combinedOut || '(Program finished with no stdout output)');
      if (combinedErr) setErrorMsg(combinedErr);
    } catch (err) {
      setErrorMsg(
        err?.message ||
          'Sandboxed Python execution is unavailable in this environment (Pyodide could not be loaded).'
      );
    } finally {
      setRunning(false);
    }
  };

  const explainCode = async () => {
    if (!code.trim()) return;
    setExplaining(true);
    setExplanation('');
    try {
      const res = await api.chat({
        message: `Explain this Python Machine Learning code step by step, including inputs, outputs, and potential improvements:\n\n\`\`\`python\n${code}\n\`\`\``,
        level,
        preference: 'code',
        history: [],
        adaptive,
      });
      setExplanation(res.answer || '');
      setAiMeta(res);
    } catch (err) {
      notify(err.message);
    } finally {
      setExplaining(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Tab') {
      e.preventDefault();
      const el = textareaRef.current;
      const start = el.selectionStart;
      const end = el.selectionEnd;
      const next = code.substring(0, start) + '    ' + code.substring(end);
      setCode(next);
      requestAnimationFrame(() => {
        el.selectionStart = el.selectionEnd = start + 4;
      });
    }
  };

  return (
    <div className="playground-wrap">
      <div className="quiz-config">
        <div>
          <label>AI Topic Code Generator</label>
          <select value={aiTopic} onChange={(e) => setAiTopic(e.target.value)}>
            {(topics.length ? topics : ['Linear Regression', 'Logistic Regression', 'Decision Trees', 'K-Means Clustering', 'Neural Networks']).map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
        <button type="button" className="primary" onClick={generateAiCode} disabled={generating}>
          <Sparkles size={14} /> {generating ? 'Generating AI Code…' : 'Generate AI Code'}
        </button>
        <div>
          <label>Preloaded ML Example</label>
          <select value={selectedId} onChange={(e) => selectExample(e.target.value)}>
            {EXAMPLES.map((ex) => (
              <option key={ex.id} value={ex.id}>
                {ex.title}
              </option>
            ))}
          </select>
        </div>
        <button type="button" className="primary" onClick={runCode} disabled={running}>
          <Play size={14} /> {running ? 'Running in browser sandbox…' : 'Run Python'}
        </button>
        <button type="button" className="secondary" onClick={explainCode} disabled={explaining}>
          <Sparkles size={14} /> {explaining ? 'Explaining…' : 'Explain Code'}
        </button>
        <button type="button" className="secondary" onClick={resetCode}>
          <RotateCcw size={14} /> Reset
        </button>
        <button
          type="button"
          className="secondary"
          onClick={() => {
            setOutput('');
            setErrorMsg('');
          }}
        >
          <Trash2 size={14} /> Clear Output
        </button>
      </div>

      <p className="muted" style={{ marginBottom: 12 }}>
        <Code2 size={13} style={{ display: 'inline', verticalAlign: 'middle' }} /> Code executes strictly
        client-side inside a browser WebAssembly sandbox (Pyodide) — never on the FastAPI server.
      </p>

      <div className="two">
        <div className="panel">
          <small>PYTHON EDITOR</small>
          <h3>main.py</h3>
          <textarea
            ref={textareaRef}
            className="code-editor"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            onKeyDown={handleKeyDown}
            spellCheck={false}
          />
        </div>

        <div className="panel">
          <small>EXECUTION OUTPUT</small>
          <h3>Console</h3>
          {errorMsg && (
            <div className="error-banner" style={{ whiteSpace: 'pre-wrap' }}>
              <AlertCircle size={14} /> {errorMsg}
            </div>
          )}
          <pre className="code-output">{output || 'Click "Run Python" to execute in your browser sandbox.'}</pre>
        </div>
      </div>

      {explanation && (
        <div className="panel" style={{ marginTop: 14 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <div>
              <small>AI CODE EXPLANATION</small>
              <h3>Step-by-Step Walkthrough</h3>
            </div>
            <AiStatusBadge meta={aiMeta} />
          </div>
          <div className="bubble">
            <ReactMarkdown>{explanation}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
}
