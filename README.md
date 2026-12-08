# LearnML — AI-Powered Personalized Machine Learning Learning Platform

An end-to-end, full-stack personalized Machine Learning education platform powered by **FastAPI**, **React + Vite**, **Groq (`llama-3.3-70b-versatile`)**, **ChromaDB / Sentence-Transformers RAG**, **SQLAlchemy (SQLite / PostgreSQL)**, **scikit-learn**, **MLflow**, **Docker**, **Prometheus + Grafana**, and **GitHub Actions CI/CD**.

---

## Architecture Overview

```
React + Vite Frontend (Vercel / Nginx)
        │  HTTP + HTTP-only Cookie Sessions (CORS + credentials: include)
        ▼
FastAPI Backend (Render / Docker / Cloud Run)
  ├── Auth & Sessions      (Argon2id + SHA-256 opaque DB sessions)
  ├── AI Tutor & Diagrams  (Groq API + OpenAI fallback + deterministic demo fallback)
  ├── RAG Retriever        (ChromaDB + all-MiniLM-L6-v2 + local token-overlap fallback)
  ├── Personalization      (Server-side quiz evaluation, adaptive difficulty, recommendations)
  ├── Base ML Model        (scikit-learn RandomForestClassifier + /api/ml/* endpoints)
  ├── Persistence          (SQLite dev / PostgreSQL production via SQLAlchemy)
  └── Observability        (/metrics Prometheus exposition + Grafana dashboard)
```

---

## Key Features
- **Authentication & User Isolation**: Register, login, logout, and `/api/auth/me` with Argon2id password hashing and HTTP-only session cookies.
- **AI Tutor & Multi-Modal Learning**: Text explanations, runnable Python code generation, sanitized Mermaid concept diagrams (`/api/diagram`), and browser Web Speech API audio scripts (`/api/audio-script`).
- **RAG Course Grounding**: Indexes `ai-ml-learning-platform/backend/data/ml_knowledge.txt` using ChromaDB + `all-MiniLM-L6-v2` with automatic local search fallback.
- **Secure Server-Side Quizzes & Adaptive Learning**: `/api/quiz` omits answer keys; `/api/quiz/evaluate` grades server-side, updates progress, computes weak/average/strong topics (`/api/analysis`), and adapts difficulty (`/api/recommendations`).
- **AI/ML & MLOps**:
  - **Base ML Model**: `RandomForestClassifier` (`backend/app/ml_model.py`, `backend/ml/train_base_model.py`) achieving **96.46% test accuracy** and **0.9647 weighted F1** on the learner mastery dataset, exposed via `/api/ml/metrics` and `/api/ml/predict`.
  - **Fine-Tuning Demo**: `backend/ml/fine_tune_demo.py` demonstrates task-specific `partial_fit` fine-tuning on a local trainable `TF-IDF + SGDClassifier` model. *(Note: Groq-hosted LLMs are used strictly for inference and are not claimed to be fine-tuned.)*
  - **Experiment Tracking**: `backend/ml/mlflow_tracking.py` logs runs to MLflow when installed, with local JSON tracking fallback (`ml/mlruns_local/experiments.json`).
  - **Monitoring**: `/metrics` Prometheus endpoint + `monitoring/prometheus/prometheus.yml` + `monitoring/grafana/dashboards/learnml-dashboard.json`.

---

## API Reference (Summary)
- `GET /api/health` — Service, AI provider (`groq` / `openai` / `demo`), and RAG status
- `GET /api/topics` — Curriculum topic list
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout`
- `POST /api/chat` — Adaptive AI tutor with RAG retrieval
- `POST /api/diagram` — Sanitized Mermaid flowchart generation with fallback
- `POST /api/audio-script` — Spoken-style explanation script for TTS
- `POST /api/quiz` — Generate quiz (answers stripped)
- `POST /api/quiz/evaluate` — Server-side grading, feedback, and progress persistence
- `GET /api/progress`, `POST /api/progress` — User quiz history
- `GET /api/analysis` — Weak/average/strong topic breakdown and coaching
- `GET /api/recommendations` — Personalized next-topic recommendations
- `POST /api/feedback` — Save topic/format ratings
- `GET /api/ml/metrics`, `POST /api/ml/predict` — Base ML model metrics & live inference
- `GET /metrics` — Prometheus metrics exposition

---

## Local Setup

### 1. Backend
```bash
cd ai-ml-learning-platform/backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Add GROQ_API_KEY if using live Groq inference
python ml/train_base_model.py
uvicorn app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend
```bash
cd ai-ml-learning-platform/frontend
npm install
cp .env.example .env
npm run dev
```
App URL: `http://localhost:5173`

### 3. Docker Compose (Full Stack + Prometheus + Grafana)
```bash
cd ai-ml-learning-platform
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001` (`admin` / `admin`)

---

## Deployment Instructions

### Backend on Render (Primary Target)
1. Connect this GitHub repository to Render using the root `render.yaml` Blueprint.
2. Render provisions `learnml-backend` (Python) and `learnml-db` (PostgreSQL).
3. Set secrets in Render Dashboard:
   - `GROQ_API_KEY`: your Groq API key
   - `FRONTEND_ORIGINS`: your deployed Vercel frontend URL (e.g. `https://learnml.vercel.app`)

### Frontend on Vercel
1. Import `ai-ml-learning-platform/frontend` in Vercel (Framework: Vite, Build: `npm run build`, Output: `dist`).
2. Set `VITE_API_URL` to your deployed Render backend URL (e.g. `https://learnml-backend.onrender.com`).

### Future Google Cloud Run Deployment
A Cloud Run manifest is ready at `ai-ml-learning-platform/deploy/cloudrun/service.yaml`. Once a GCP billing-enabled project is available, build and push the backend image and run `gcloud run services replace ai-ml-learning-platform/deploy/cloudrun/service.yaml`.

---

## Testing Report
- **Backend (`pytest tests -v`)**: **96 passed, 0 failed** (covering auth, sessions, DB constraints, Groq success/fallback, RAG, server-side quiz evaluation, personalization, Mermaid sanitization, audio script, ML model endpoints, and Prometheus `/metrics`).
- **Frontend (`npm run build`)**: **Passed** (`vite build` completed with 0 errors).

---

## Hackathon Demo Flow
1. Open the app -> click **Sign In / Create Account** and register a learner.
2. Go to **Learn Topics** -> click **Linear Regression** -> switch across **Text**, **Python Code**, **Diagram** (Mermaid), and **Audio** (Web Speech API).
3. Go to **Practice Quiz** -> generate a quiz with **Adaptive** enabled -> submit answers to see server-side grading and personalized learning feedback.
4. Go to **Progress** -> inspect Weak/Average/Strong topic analysis and updated recommendations.
5. Go to **ML Lab** -> view the `RandomForestClassifier` evaluation metrics (96.46% accuracy) and run live difficulty predictions.
