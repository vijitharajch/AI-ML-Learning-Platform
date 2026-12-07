import os, json
# pyrefly: ignore[missing-import]
from openai import OpenAI

def client():
    key = os.getenv("OPENAI_API_KEY", "").strip()
    return OpenAI(api_key=key) if key else None

def tutor(message, level, preference, context, history):
    c = client()
    if not c:
        return (f"## Demo explanation: {message}\n\nThis is a local demonstration at **{level}** level. "
                "Add OPENAI_API_KEY to backend/.env and restart the backend for live AI answers. "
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
    result = c.chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4.1-mini"), messages=msgs, temperature=.4)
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

def quiz(topic, level, count):
    c = client()
    if not c:
        return sample_quiz(topic,count)
    prompt = f'Create {count} {level} multiple-choice questions about {topic}. Return JSON only: {{"questions":[{{"question":"...","options":["A","B","C","D"],"answer":0,"explanation":"..."}}]}}. Exactly four options; answer is index 0-3.'
    result = c.chat.completions.create(
        model=os.getenv("OPENAI_MODEL","gpt-4.1-mini"),
        messages=[{"role":"system","content":"Create accurate educational quizzes. Return strict JSON."},{"role":"user","content":prompt}],
        response_format={"type":"json_object"}, temperature=.3)
    try:
        raw=json.loads(result.choices[0].message.content)
        valid=[]
        for q in raw.get("questions",[])[:count]:
            if len(q.get("options",[]))==4 and q.get("answer") in [0,1,2,3]:
                valid.append({"question":str(q["question"]),"options":[str(x) for x in q["options"]],"answer":q["answer"],"explanation":str(q.get("explanation",""))})
        return {"questions":valid or sample_quiz(topic,count)["questions"]}
    except Exception:
        return sample_quiz(topic,count)
