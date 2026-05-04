"""
Scheme Vector Store for Government Schemes.
Hybrid approach: fast in-memory structured filter + optional ChromaDB semantic search.
For 3400+ schemes, the structured filter provides instant results while ChromaDB
indexes in background on first semantic query.
"""

import json
import logging
import os
import re
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)

# ── Optional ChromaDB import ────────────────────────────────────────
try:
    import chromadb
    from chromadb.config import Settings
    HAS_CHROMADB = True
except ImportError:
    HAS_CHROMADB = False
    logger.warning("ChromaDB not available; using keyword search only.")


def _build_document(scheme: dict) -> str:
    """Flatten a scheme into a searchable document string (truncated for speed)."""
    parts = [
        scheme.get("name", ""),
        scheme.get("description", "")[:300],
        scheme.get("benefits", "")[:200],
        scheme.get("category_tag", ""),
    ]
    eligibility = scheme.get("eligibility", {})
    if isinstance(eligibility, dict):
        for k in ["gender", "occupation", "category", "area"]:
            v = eligibility.get(k)
            if isinstance(v, list):
                parts.append(" ".join(str(x) for x in v))
            elif v is not None:
                parts.append(str(v))
        raw = eligibility.get("raw_text", "")
        if raw:
            parts.append(raw[:200])
    doc = "\n".join(p for p in parts if p)
    return doc[:500]


class SchemeVectorStore:
    """Manages scheme data with fast structured filters and optional ChromaDB."""

    COLLECTION_NAME = "government_schemes"

    def __init__(self, data_path: str = None):
        self.schemes_data = []
        self._index = {}           # id -> scheme
        self._category_index = defaultdict(list)   # category_tag -> [scheme_ids]
        self._keyword_index = defaultdict(set)     # keyword -> {scheme_ids}
        self._chromadb_ready = False
        self._chromadb_client = None
        self._collection = None

        # Load the structured JSON data into memory.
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
        """Build fast in-memory indices (instant, no embeddings needed)."""
        logger.info("Building in-memory index for %d schemes...", len(self.schemes_data))
        for s in self.schemes_data:
            sid = s.get("id")
            if not sid:
                continue
            self._index[sid] = s
            cat = s.get("category_tag", "general")
            self._category_index[cat].append(sid)

            # Build keyword index from name + description + raw_text
            text = " ".join([
                s.get("name", ""),
                s.get("description", "")[:300],
                s.get("eligibility", {}).get("raw_text", "")[:200],
                " ".join(s.get("tags", [])),
            ]).lower()
            # Extract meaningful keywords
            words = set(re.findall(r'[a-z]{3,}', text))
            for w in words:
                self._keyword_index[w].add(sid)

        logger.info("✅ In-memory index ready: %d schemes, %d keywords.",
                     len(self._index), len(self._keyword_index))

    def _init_chromadb_lazy(self) -> bool:
        """Initialize ChromaDB lazily on first semantic search request."""
        if self._chromadb_ready:
            return True
        if not HAS_CHROMADB or not self.schemes_data:
            return False

        try:
            persist_dir = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), "data", "chroma_db"
            )
            os.makedirs(persist_dir, exist_ok=True)
            self._chromadb_client = chromadb.Client(Settings(
                anonymized_telemetry=False,
                is_persistent=True,
                persist_directory=persist_dir,
            ))
            self._collection = self._chromadb_client.get_or_create_collection(
                name=self.COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )

            existing = self._collection.count()
            if existing >= len(self.schemes_data):
                logger.info("ChromaDB already has %d schemes.", existing)
                self._chromadb_ready = True
                return True

            # Index in batches
            BATCH = 500
            docs, metas, ids = [], [], []
            for s in self.schemes_data:
                sid = s.get("id")
                if not sid:
                    continue
                docs.append(_build_document(s))
                metas.append({
                    "id": sid,
                    "name": s.get("name", "")[:200],
                    "category_tag": s.get("category_tag", ""),
                })
                ids.append(sid)

            for start in range(0, len(docs), BATCH):
                end = min(start + BATCH, len(docs))
                self._collection.upsert(
                    documents=docs[start:end],
                    metadatas=metas[start:end],
                    ids=ids[start:end],
                )
                logger.info("ChromaDB batch %d-%d of %d indexed.", start + 1, end, len(docs))

            self._chromadb_ready = True
            logger.info("✅ ChromaDB ready with %d schemes.", len(docs))
            return True
        except Exception as e:
            logger.warning("ChromaDB init failed (will use keyword search): %s", e)
            return False

    # ── Fast structured search (instant) ─────────────────────────────

    def search_by_profile(self, profile: dict, n_results: int = 50) -> list:
        """Fast structured + keyword search based on user profile.
        Returns list of dicts with scheme_id and similarity score.
        """
        if not self._index:
            self.initialize()

        scored_ids = defaultdict(float)

        # 1. Category matching
        user_category = (profile.get("category") or "").lower()
        if user_category:
            for sid, scheme in self._index.items():
                elig = scheme.get("eligibility", {})
                cats = elig.get("category", [])
                if isinstance(cats, list) and user_category in [c.lower() for c in cats]:
                    scored_ids[sid] += 0.2

        # 2. Gender matching
        user_gender = (profile.get("gender") or "").lower()
        if user_gender:
            for sid, scheme in self._index.items():
                elig = scheme.get("eligibility", {})
                g = (elig.get("gender") or "all").lower()
                if g == "all" or g == user_gender:
                    scored_ids[sid] += 0.1

        # 3. Age matching
        user_age = profile.get("age", 0)
        if user_age:
            for sid, scheme in self._index.items():
                elig = scheme.get("eligibility", {})
                min_a = elig.get("min_age", 0)
                max_a = elig.get("max_age", 99)
                if min_a <= user_age <= max_a:
                    scored_ids[sid] += 0.15

        # 4. Occupation matching
        user_occ = (profile.get("occupation") or "").lower()
        if user_occ:
            for sid, scheme in self._index.items():
                elig = scheme.get("eligibility", {})
                occs = elig.get("occupation", [])
                if not occs:  # Open to all
                    scored_ids[sid] += 0.05
                elif isinstance(occs, list) and any(user_occ in o.lower() for o in occs):
                    scored_ids[sid] += 0.2

        # 5. Area matching
        user_area = (profile.get("area") or "").lower()
        if user_area:
            for sid, scheme in self._index.items():
                elig = scheme.get("eligibility", {})
                areas = elig.get("area", ["rural", "urban"])
                if isinstance(areas, list) and user_area in [a.lower() for a in areas]:
                    scored_ids[sid] += 0.1

        # 6. Keyword matching from profile fields
        query_parts = []
        for field in ["occupation", "state", "category", "special_conditions", "area"]:
            val = profile.get(field)
            if isinstance(val, list):
                query_parts.extend(str(v).lower() for v in val)
            elif val:
                query_parts.append(str(val).lower())

        keywords = set()
        for part in query_parts:
            keywords.update(re.findall(r'[a-z]{3,}', part))

        for kw in keywords:
            matching_ids = self._keyword_index.get(kw, set())
            for sid in matching_ids:
                scored_ids[sid] += 0.05  # Small boost per keyword match

        # Sort by score descending
        ranked = sorted(scored_ids.items(), key=lambda x: -x[1])[:n_results]

        results = []
        for sid, score in ranked:
            results.append({
                "scheme_id": sid,
                "similarity": round(min(score, 1.0), 4),
                "metadata": {
                    "id": sid,
                    "name": self._index[sid].get("name", ""),
                    "category_tag": self._index[sid].get("category_tag", ""),
                },
            })
        return results

    def search(self, query: str, n_results: int = 20) -> list:
        """Keyword search with optional ChromaDB semantic fallback."""
        if not self._index:
            self.initialize()

        # Fast keyword search
        query_kws = set(re.findall(r'[a-z]{3,}', query.lower()))
        scored = defaultdict(float)
        for kw in query_kws:
            for sid in self._keyword_index.get(kw, set()):
                scored[sid] += 1.0

        # Normalize scores
        max_score = max(scored.values()) if scored else 1.0
        ranked = sorted(scored.items(), key=lambda x: -x[1])[:n_results]

        results = []
        for sid, score in ranked:
            results.append({
                "scheme_id": sid,
                "similarity": round(score / max_score, 4),
                "metadata": {
                    "id": sid,
                    "name": self._index.get(sid, {}).get("name", ""),
                    "category_tag": self._index.get(sid, {}).get("category_tag", ""),
                },
            })
        return results

    def get_scheme_by_id(self, scheme_id: str) -> Optional[dict]:
        if self._index:
            return self._index.get(scheme_id)
        for scheme in self.schemes_data:
            if scheme.get("id") == scheme_id:
                return scheme
        return None

    def get_all_schemes(self) -> list:
        return self.schemes_data
