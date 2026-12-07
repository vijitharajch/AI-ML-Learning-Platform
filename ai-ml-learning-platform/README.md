# LearnML — AI-Powered Personalized Machine Learning Learning Platform

## Features
- OpenAI-powered AI tutor with beginner/intermediate/advanced explanations
- Python code generation through tutor prompts
- Browser text-to-speech audio
- Mermaid concept diagrams
- AI-generated quizzes with demo fallback
- SQLite quiz history and performance dashboard
- Preference settings and performance-based topic recommendations
- Optional ChromaDB + Hugging Face embeddings RAG

## Requirements
Python 3.10+, Node.js 18+, and an OpenAI API key for live AI responses.

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Copy .env.example to .env and add OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```
API docs: http://127.0.0.1:8000/docs

### Frontend (new terminal)
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

If no API key is configured, demo responses and sample quizzes are returned.

## RAG
Set RAG_ENABLED=true. The backend optionally indexes `backend/data/ml_knowledge.txt`
using ChromaDB and `sentence-transformers/all-MiniLM-L6-v2`. First run can download
the embedding model. If the optional libraries or model are unavailable, the API
continues without RAG. Set RAG_ENABLED=false to disable retrieval.

## Deployment
- Vercel: set project root to `frontend`, build command `npm run build`, output `dist`.
  Set `VITE_API_URL` to your deployed backend URL.
- Backend: deploy `backend` to a Python host with persistent storage. Start:
  `gunicorn app.main:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT`
- Set `FRONTEND_ORIGINS` to the exact deployed frontend origin.
- SQLite requires persistent disk. For multiple backend instances, migrate to PostgreSQL.

## Security / project notes
Keep OPENAI_API_KEY only in backend environment variables. Do not commit `.env`.
Generated code is displayed, never executed on the server. Add authentication,
rate limits, migrations, logging, and privacy controls before public production use.
