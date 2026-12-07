import os
from pathlib import Path

class Retriever:
    def __init__(self):
        self.collection = None
        if os.getenv("RAG_ENABLED", "true").lower() != "true":
            return
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            client = chromadb.PersistentClient(path=os.getenv("CHROMA_PATH", "./chroma_db"))
            self.collection = client.get_or_create_collection("ml_course")
            source = Path(__file__).resolve().parent.parent / "data" / "ml_knowledge.txt"
            if source.exists() and self.collection.count() == 0:
                chunks = [x.strip() for x in source.read_text(encoding="utf-8").split("\n\n") if x.strip()]
                vectors = self.model.encode(chunks).tolist()
                self.collection.add(ids=[f"course-{i}" for i in range(len(chunks))], documents=chunks, embeddings=vectors)
        except Exception as exc:
            print(f"Optional RAG disabled: {exc}")
            self.collection = None

    def search(self, query):
        if self.collection is None:
            return ""
        try:
            result = self.collection.query(query_embeddings=self.model.encode([query]).tolist(), n_results=3)
            return "\n\n".join(result.get("documents", [[]])[0])
        except Exception:
            return ""
