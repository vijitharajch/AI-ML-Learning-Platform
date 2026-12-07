import os
import re
from pathlib import Path


class Retriever:
    """Course retrieval with a lightweight local fallback.

    ChromaDB and sentence-transformers are optional. The local text corpus
    remains available when RAG_ENABLED=false or optional dependencies fail.
    """

    def __init__(self):
        self.collection = None
        self.model = None
        self.documents = self._load_documents()

        if os.getenv("RAG_ENABLED", "true").lower() != "true":
            return

        try:
            import chromadb
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer(
                "sentence-transformers/all-MiniLM-L6-v2"
            )
            client = chromadb.PersistentClient(
                path=os.getenv("CHROMA_PATH", "./chroma_db")
            )
            self.collection = client.get_or_create_collection("ml_course")

            if self.documents and self.collection.count() == 0:
                vectors = self.model.encode(self.documents).tolist()
                self.collection.add(
                    ids=[f"course-{i}" for i in range(len(self.documents))],
                    documents=self.documents,
                    embeddings=vectors,
                )
        except Exception as exc:
            print(f"Optional vector RAG unavailable; using local search: {exc}")
            self.collection = None
            self.model = None

    @staticmethod
    def _load_documents():
        source = Path(__file__).resolve().parent.parent / "data" / "ml_knowledge.txt"
        if source.exists():
            content = source.read_text(encoding="utf-8")
            chunks = [part.strip() for part in content.split("\n\n") if part.strip()]
            if chunks:
                return chunks

        return [
            (
                "Overfitting occurs when a machine learning model learns the "
                "training data too closely, including noise, and performs poorly "
                "on unseen data. It can be reduced using cross-validation, "
                "more training data, simpler models, pruning, and regularization."
            ),
            (
                "Regularization reduces overfitting by adding a penalty to the "
                "model loss function. L1 regularization can drive some weights "
                "to zero, while L2 regularization penalizes large weights."
            ),
            (
                "Gradient descent is an optimization algorithm that updates "
                "model parameters in the direction that reduces the loss. "
                "The learning rate controls the size of each update."
            ),
            (
                "Linear regression predicts a continuous value using a weighted "
                "combination of input features. It commonly minimizes mean "
                "squared error."
            ),
            (
                "Logistic regression is a classification algorithm that estimates "
                "class probabilities, commonly using the sigmoid function for "
                "binary classification."
            ),
        ]

    @staticmethod
    def _tokens(text):
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    def _local_search(self, query, limit=3):
        query_tokens = self._tokens(query)
        if not query_tokens:
            return ""

        scored = []
        for index, document in enumerate(self.documents):
            document_tokens = self._tokens(document)
            score = len(query_tokens & document_tokens)
            if score:
                scored.append((score, index, document))

        scored.sort(key=lambda item: (-item[0], item[1]))
        return "\n\n".join(item[2] for item in scored[:limit])

    def search(self, query):
        if not query or not str(query).strip():
            return ""

        if self.collection is not None and self.model is not None:
            try:
                result = self.collection.query(
                    query_embeddings=self.model.encode([query]).tolist(),
                    n_results=min(3, max(1, self.collection.count())),
                )
                documents = result.get("documents", [[]])[0]
                if documents:
                    return "\n\n".join(documents)
            except Exception as exc:
                print(f"Vector retrieval failed; using local search: {exc}")

        return self._local_search(str(query))
