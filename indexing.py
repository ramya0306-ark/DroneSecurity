
"""Persistent, queryable frame-by-frame index for the simulated drone feed."""

from pathlib import Path
import chromadb
import hashlib
import math
import re

DB_PATH = Path(__file__).resolve().parents[1] / "chroma_db"
VECTOR_SIZE = 384


def create_embedding(text):
    """
    Create a lightweight local text embedding.
    Does not download any external model.
    """
    words = re.findall(r"\b[a-zA-Z0-9]+\b", str(text).lower())

    # Include individual words and adjacent word pairs.
    features = words + [
        f"{words[i]}_{words[i + 1]}"
        for i in range(len(words) - 1)
    ]

    vector = [0.0] * VECTOR_SIZE

    for feature in features:
        hashed = int(
            hashlib.sha256(feature.encode()).hexdigest(), 16
        ) % VECTOR_SIZE

        vector[hashed] += 1.0

    # Normalize the vector.
    magnitude = math.sqrt(sum(value * value for value in vector))

    if magnitude:
        vector = [value / magnitude for value in vector]

    return vector


class FrameIndexer:
    def __init__(self, path=None):
        self.client = chromadb.PersistentClient(
            path=str(path or DB_PATH)
        )

        # We provide embeddings ourselves, so no model download is needed.
        self.collection = self.client.get_or_create_collection(
            name="drone_frames",
            embedding_function=None
        )

    def index_frame(self, frame_id, description, metadata):
        """Store a frame and its locally generated embedding."""

        clean = {
            str(k): (
                v if isinstance(v, (str, int, float, bool))
                else str(v)
            )
            for k, v in metadata.items()
            if v is not None
        }

        text = str(description)

        self.collection.upsert(
            ids=[str(frame_id)],
            documents=[text],
            metadatas=[clean],
            embeddings=[create_embedding(text)]
        )

    def search_frames(self, query, n_results=5):
        """Search indexed frames using local text embeddings."""

        count = self.collection.count()

        if count == 0:
            return {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]]
            }

        return self.collection.query(
            query_embeddings=[create_embedding(query)],
            n_results=min(max(1, n_results), count)
        )

    def get_recent_frames(self, limit=50):
        data = self.collection.get(
            limit=max(1, min(limit, 500)),
            include=["documents", "metadatas"]
        )

        rows = []

        for i, frame_id in enumerate(data.get("ids", [])):
            rows.append({
                "frame_id": frame_id,
                "description": data["documents"][i],
                "metadata": data["metadatas"][i] or {}
            })

        return rows
