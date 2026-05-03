"""
ChromaDB Vector Store for Government Schemes.
Stores scheme embeddings for semantic search / RAG retrieval.
"""

import json
import logging
import os
from typing import Optional

import chromadb
from chromadb.config import Settings

logger = logging.getLogger(__name__)


def _build_document(scheme: dict) -> str:
    """Flatten a scheme into a searchable document string."""
    parts = [
        scheme.get("name", ""),
        scheme.get("name_hi", ""),
        scheme.get("description", ""),
        scheme.get("description_hi", ""),
        scheme.get("benefits", ""),
        scheme.get("category_tag", ""),
        scheme.get("ministry", ""),
    ]
    eligibility = scheme.get("eligibility", {})
    if isinstance(eligibility, dict):
        for v in eligibility.values():
            if isinstance(v, list):
                parts.append(" ".join(str(x) for x in v))
            elif v is not None:
                parts.append(str(v))
    return "\n".join(p for p in parts if p)


class SchemeVectorStore:
    """Manages ChromaDB collection for government scheme semantic search."""

    COLLECTION_NAME = "government_schemes"

    def __init__(self, data_path: str = None):
        # Use persistent storage in the data directory
        persist_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "data", "chroma_db"
        )
        os.makedirs(persist_dir, exist_ok=True)
        try:
            self.client = chromadb.Client(Settings(
                anonymized_telemetry=False,
                is_persistent=True,
                persist_directory=persist_dir,
            ))
        except Exception as e:
            logger.warning("Falling back to ephemeral ChromaDB client: %s", e)
            self.client = chromadb.Client(Settings(anonymized_telemetry=False))
        self.collection = None
        self.schemes_data = []

        # Always load the structured JSON data into memory.
        json_path = data_path or os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "data", "schemes.json"
        )
        if os.path.exists(json_path):
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    self.schemes_data = json.load(f)
            except Exception as e:
                logger.error("Error loading schemes.json: %s", e)

    def initialize(self) -> None:
        """Create / refresh the ChromaDB collection from local schemes.json."""
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

        if not self.schemes_data:
            logger.warning("No schemes loaded from JSON; ChromaDB will be empty.")
            return

        # Re-index when collection is empty or scheme count changed.
        try:
            existing = self.collection.count()
        except Exception:
            existing = 0

        if existing == len(self.schemes_data):
            logger.info("ChromaDB already indexed with %d schemes.", existing)
            return

        documents, metadatas, ids = [], [], []
        for s in self.schemes_data:
            sid = s.get("id")
            if not sid:
                continue
            documents.append(_build_document(s))
            metadatas.append({
                "id": sid,
                "name": s.get("name", "")[:200],
                "category_tag": s.get("category_tag", ""),
                "ministry": s.get("ministry", ""),
                "application_url": s.get("application_url", ""),
            })
            ids.append(sid)

        if not documents:
            return

        # upsert handles re-indexing without duplicate IDs.
        self.collection.upsert(documents=documents, metadatas=metadatas, ids=ids)
        logger.info("Indexed %d schemes into ChromaDB.", len(documents))

    def search(self, query: str, n_results: int = 10) -> list:
        if not self.collection:
            self.initialize()
        if not self.collection or self.collection.count() == 0:
            return []

        results = self.collection.query(
            query_texts=[query],
            n_results=min(n_results, self.collection.count()),
            include=["metadatas", "distances"],
        )

        matches = []
        if results and results.get("ids") and results["ids"][0]:
            for i, scheme_id in enumerate(results["ids"][0]):
                distance = (
                    results["distances"][0][i]
                    if results.get("distances") else 1.0
                )
                similarity = max(0.0, 1.0 - distance)
                matches.append({
                    "scheme_id": scheme_id,
                    "similarity": round(similarity, 4),
                    "metadata": (
                        results["metadatas"][0][i]
                        if results.get("metadatas") else {}
                    ),
                })
        return matches

    def search_by_profile(self, profile: dict, n_results: int = 15) -> list:
        query_parts = []
        if profile.get("occupation"):
            query_parts.append(str(profile["occupation"]))
        if profile.get("category"):
            query_parts.append(str(profile["category"]))
        if profile.get("area"):
            query_parts.append(str(profile["area"]))
        if profile.get("state"):
            query_parts.append(str(profile["state"]))
        if profile.get("gender"):
            query_parts.append(str(profile["gender"]))
        if profile.get("special_conditions"):
            query_parts.extend(str(s) for s in profile["special_conditions"])
        query = " ".join(query_parts) if query_parts else "government scheme benefits"
        return self.search(query, n_results)

    def get_scheme_by_id(self, scheme_id: str) -> Optional[dict]:
        for scheme in self.schemes_data:
            if scheme.get("id") == scheme_id:
                return scheme
        return None

    def get_all_schemes(self) -> list:
        return self.schemes_data

