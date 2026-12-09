# 🧠 AI-Powered Personalized Machine Learning Learning Platform


**Learn Machine Learning Smarter with Your Personal AI Tutor**

An intelligent, interactive learning platform that makes Machine Learning easier through personalized explanations, AI-generated Python code, visual learning, quizzes, and progress tracking.

[🌐 Live Demo](https://ai-ml-learning-platform-seven.vercel.app/)

## 📌 About the Project

Machine Learning can be challenging for beginners because of complex mathematical concepts, theoretical explanations, and the difficulty of understanding practical implementations.

To address this problem, we developed an **AI-Powered Personalized Machine Learning Learning Platform** that acts as a personal AI tutor.

The platform provides an interactive learning experience by adapting explanations to individual learning needs and offering multiple ways to understand Machine Learning concepts.

Instead of following a one-size-fits-all learning approach, learners can explore concepts through text, Python code, audio explanations, visual representations, and interactive assessments.

## 🎯 Objectives

- Make Machine Learning accessible to beginners.
- Provide personalized learning experiences using AI.
- Simplify complex ML concepts through multiple learning formats.
- Encourage practical learning through Python code generation.
- Evaluate understanding through interactive quizzes.
- Track learning progress and improve learning recommendations.

## ✨ Key Features

### 1. 🤖 AI-Powered Learning Assistant
- Interactive AI chatbot for Machine Learning doubts.
- Context-aware explanations of ML concepts.
- Beginner-friendly responses.
- Personalized assistance based on learning needs.

### 2. 📚 Personalized Text Explanations
- Simplifies complex Machine Learning topics.
- Provides explanations based on the learner's understanding.
- Supports structured and easy-to-follow learning.

### 3. 💻 Python Code Generation
- Generates Python implementations of ML concepts.
- Provides practical coding examples.
- Helps learners understand algorithms through implementation.

### 4. 🔊 Audio-Based Learning
- Provides audio explanations for learning topics.
- Supports learning through listening.

### 5. 📊 Visual Learning
- Uses diagrams and visual representations to explain concepts.
- Makes complex ML workflows easier to understand.

### 6. 📝 Interactive Quizzes
- Topic-based assessments.
- Tests conceptual understanding.
- Helps learners identify knowledge gaps.

### 7. 📈 Learning Progress Tracking
- Tracks learning activities and performance.
- Displays learning progress.
- Helps learners monitor their development.

### 8. 🧩 AI-Based Personalization
- Adapts learning recommendations.
- Supports individualized learning paths.
- Aims to improve learning efficiency through personalization.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React.js, JavaScript, HTML5, CSS3 |
| Frontend Tooling | Vite |
| UI Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI Integration | Groq API |
| AI Models | Large Language Models (LLMs) |
| Machine Learning | Python, Scikit-learn |
| Embeddings | Hugging Face |
| Vector Search | FAISS, ChromaDB |
| API Communication | REST APIs |
| Version Control | Git, GitHub |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |

## 🏗️ System Architecture

The platform follows a frontend-backend architecture.

```text
             USER
               |
               v
       REACT FRONTEND
         (Vercel)
               |
               v
         REST API
               |
               v
       PYTHON BACKEND
          (FastAPI)
               |
       +-------+-------+
       |       |       |
       v       v       v
     GROQ   SQLITE   ML MODULES
      API   DATABASE
       |
       v
  AI-GENERATED
   RESPONSES
       |
       v
   PERSONALIZED
    LEARNING
       |
       v
    USER INTERFACE
```

### How It Works

1. The learner interacts with the React-based frontend.
2. Requests are sent to the FastAPI backend through REST APIs.
3. The backend processes requests and communicates with the relevant AI or ML components.
4. Groq API supports AI-powered responses.
5. SQLite manages application data.
6. The platform presents personalized learning content and progress information to the learner.

## 📂 Project Structure

```text
AI-ML-Learning-Platform/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── assets/
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── ai.py
│   │   ├── auth.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── personalization.py
│   │   ├── rag.py
│   │   ├── ml_model.py
│   │   └── schemas.py
│   │
│   ├── ml/
│   │   └── train_base_model.py
│   │
│   └── requirements.txt
│
└── README.md
```

*Note: The structure above is a simplified overview. Refer to the repository for the complete implementation.*

## ⚙️ Installation and Setup

Follow these steps to run the project locally.

### Prerequisites

Make sure you have installed:

- Python 3.11
- Node.js and npm
- Git
- Groq API key

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd AI-ML-Learning-Platform
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate the environment on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure your environment variables using a `.env` file and provide the required API credentials.

Example:

```env
GROQ_API_KEY=your_groq_api_key
ENVIRONMENT=development
```

Run the backend:

```bash
uvicorn app.main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Configure the backend API URL using the environment variable expected by your frontend configuration.

Example:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the development server:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## 🌐 Deployment

The application is deployed using cloud hosting services.

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend | Render |
| Database | SQLite |

**Live Application:**  
https://ai-ml-learning-platform-seven.vercel.app/

## 🔐 Security Considerations

- API credentials are maintained through environment variables.
- Sensitive configuration files should not be committed to GitHub.
- Backend endpoints handle application requests.
- Authentication and session management are implemented in the backend.

**Important:** Never expose your Groq API key or other secrets in frontend code or public repositories.

## 🚀 Future Enhancements

- Advanced adaptive learning algorithms.
- More Machine Learning learning paths.
- Support for additional programming languages.
- Advanced performance analytics.
- Expanded visual simulations for ML algorithms.
- More interactive coding exercises.
- Improved personalized recommendations.

## 👩‍💻 Team

**Project:** AI-Powered Personalized Machine Learning Learning Platform

**Project Category:** Artificial Intelligence | Machine Learning | Generative AI | EdTech

**Development Team:** Team of 4 Members

**Team Lead:** Vijitha Raj

## 🎓 Learning Outcomes

Through this project, we explored and implemented concepts related to:

- Full-stack web application development.
- Generative AI and Large Language Models.
- REST API development and integration.
- Database management.
- Machine Learning integration.
- AI-powered personalization.
- Cloud deployment and application integration.
- Collaborative software development using Git and GitHub.

## 📄 License

This project is developed for educational and demonstration purposes.

---

**Built with ❤️ to make Machine Learning easier, smarter, and more accessible.**

⭐ If you find this project interesting, consider giving this repository a star!
