import json
import os
# pyrefly: ignore[missing-import]
from openai import OpenAI

DEFAULT_GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"


def ai_provider() -> str:
    """Return the active AI provider identifier based on configured environment variables."""
    if os.getenv("GROQ_API_KEY", "").strip():
        return "groq"
    if os.getenv("OPENAI_API_KEY", "").strip():
        return "openai"
    return "demo"


def is_ai_configured() -> bool:
    """Return True when either a Groq or OpenAI API key is configured."""
    return ai_provider() != "demo"


def get_model() -> str:
    """Return the configured model name for the active AI provider."""
    if os.getenv("GROQ_API_KEY", "").strip():
        return os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
    return os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip() or DEFAULT_OPENAI_MODEL


def client():
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if groq_key:
        base_url = os.getenv("GROQ_BASE_URL", DEFAULT_GROQ_BASE_URL).strip() or DEFAULT_GROQ_BASE_URL
        return OpenAI(api_key=groq_key, base_url=base_url)

    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    if openai_key:
        return OpenAI(api_key=openai_key)

    return None


def tutor(message, level, preference, context, history):
    c = client()
    if not c:
        return (f"## Demo explanation: {message}\n\nThis is a local demonstration at **{level}** level. "
                "Add GROQ_API_KEY to backend/.env and restart the backend for live AI answers. "
                f"Your preferred presentation format is **{preference}**.")
    msgs = [{"role":"system","content":
        f"You are LearnML, an accurate Machine Learning tutor. Explain at {level} level and prioritize {preference} presentation. "
        "Use clear headings, examples and step-by-step reasoning. For code requests, provide runnable Python with comments. "
        "Never claim code was executed. Use supplied course context when relevant."}]
    if context:
        msgs.append({"role":"system","content":"Retrieved course material:\n"+context})
    for item in history[-8:]:
        if item.get("role") in ("user","assistant") and isinstance(item.get("content"),str):
            msgs.append({"role":item["role"],"content":item["content"][:3000]})
    msgs.append({"role":"user","content":message})
    result = c.chat.completions.create(model=get_model(), messages=msgs, temperature=.4)
    return result.choices[0].message.content or "No response generated."

def sample_quiz(topic, count):
    questions = [
      {"question":f"What is a good first step when learning {topic}?","options":["Understand its purpose and assumptions","Ignore the data","Always maximize model complexity","Skip evaluation"],"answer":0,"explanation":"Understand the problem, assumptions and intended use."},
      {"question":"Why should a model be evaluated on unseen data?","options":["To estimate generalization","To guarantee 100% accuracy","To avoid preprocessing","To increase training rows"],"answer":0,"explanation":"Unseen data gives a better estimate of performance on new examples."},
      {"question":"What is data leakage?","options":["Using information unavailable at prediction time","Saving a data backup","Plotting a chart","Scaling training features"],"answer":0,"explanation":"Leakage makes evaluation results misleadingly optimistic."},
      {"question":"Why establish a baseline model?","options":["To create a comparison point","To avoid testing","To guarantee success","To remove labels"],"answer":0,"explanation":"A baseline helps determine whether a complex model adds value."},
      {"question":"What should you do when validation performance is poor?","options":["Inspect data, features and assumptions","Hide the result","Delete the test set","Always add more layers"],"answer":0,"explanation":"Diagnose the workflow before changing model complexity."}
    ]
    return {"questions":questions[:max(3,min(count,5))]}

MAX_QUIZ_ATTEMPTS = 4


def _validate_quiz_question(item):
    if not isinstance(item, dict):
        return None

    question = str(item.get("question", "")).strip()
    raw_options = item.get("options")
    answer = item.get("answer")
    explanation = str(item.get("explanation", "")).strip()

    if not question or not explanation:
        return None
    if not isinstance(raw_options, list) or len(raw_options) != 4:
        return None
    options = [str(opt).strip() for opt in raw_options]
    if any(not opt for opt in options):
        return None
    if isinstance(answer, bool) or not isinstance(answer, int) or not (0 <= answer <= 3):
        return None

    return {
        "question": question,
        "options": options,
        "answer": answer,
        "explanation": explanation,
    }


def _normalize_question_key(question: str) -> str:
    return " ".join(question.lower().split())


def quiz(topic, level, count):
    c = client()
    if not c:
        return sample_quiz(topic, count)

    collected = []
    seen = set()

    for _attempt in range(MAX_QUIZ_ATTEMPTS):
        remaining = count - len(collected)
        if remaining <= 0:
            break

        prompt = (
            f'Create {remaining} {level} multiple-choice questions about {topic}. '
            'Return JSON only: {"questions":[{"question":"...","options":["A","B","C","D"],"answer":0,"explanation":"..."}]}. '
            'Exactly four options; answer is index 0-3.'
        )
        if collected:
            existing = "; ".join(q["question"] for q in collected)
            prompt += f" Do not repeat any of these existing questions: {existing[:1500]}"

        result = c.chat.completions.create(
            model=get_model(),
            messages=[
                {"role": "system", "content": "Create accurate educational quizzes. Return strict JSON."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )

        content = result.choices[0].message.content or ""
        try:
            raw = json.loads(content)
        except Exception:
            continue

        candidates = raw.get("questions", []) if isinstance(raw, dict) else []
        if not isinstance(candidates, list):
            continue

        for item in candidates:
            validated = _validate_quiz_question(item)
            if not validated:
                continue
            key = _normalize_question_key(validated["question"])
            if key in seen:
                continue
            seen.add(key)
            collected.append(validated)
            if len(collected) == count:
                break

    if len(collected) < count:
        raise ValueError(
            f"Could not generate {count} valid unique quiz questions for '{topic}' "
            f"after {MAX_QUIZ_ATTEMPTS} attempts (received {len(collected)})."
        )

    return {"questions": collected}
