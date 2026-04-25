"""
ChromaDB Vector Store for Government Schemes.
Stores scheme embeddings for semantic search / RAG retrieval.
"""

import os
from typing import Optional

import chromadb
from chromadb.config import Settings
try:
    from datasets import load_dataset
except ImportError:
    pass

class SchemeVectorStore:
    """Manages ChromaDB collection for government scheme semantic search."""

    def __init__(self, data_path: str = None):
        # Use persistent storage in the data directory
        persist_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "data", "chroma_db"
        )
        self.client = chromadb.Client(Settings(
            anonymized_telemetry=False,
            is_persistent=True,
            persist_directory=persist_dir
        ))
        self.collection = None
        self.schemes_data = []
        
        # Always load the structured JSON data into memory
        json_path = data_path or os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "data", "schemes.json"
        )
        if os.path.exists(json_path):
            import json
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    self.schemes_data = json.load(f)
            except Exception as e:
                print(f"Error loading schemes.json: {e}")

    def initialize(self, max_schemes: int = 50):
        """Load schemes from HuggingFace and create/update ChromaDB collection."""
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="government_schemes",
            metadata={"hnsw:space": "cosine"}
        )

        try:
            print("Downloading HuggingFace dataset 'shrijayan/gov_myscheme'...")
            ds = load_dataset("shrijayan/gov_myscheme", split="train")
        except Exception as e:
            print(f"Failed to load dataset: {e}")
            return

        # Check if already populated
        if self.collection.count() >= max_schemes:
            print(f"✅ ChromaDB already has {self.collection.count()} schemes loaded.")
            return

        documents = []
        metadatas = []
        ids = []

        print(f"Processing up to {max_schemes} schemes from dataset...")
        count = 0
        for i, row in enumerate(ds):
            if count >= max_schemes:
                break
                
            if 'pdf' not in row:
                continue
                
            pdf_obj = row['pdf']
            try:
                # Extract text
                text = "".join(page.extract_text() or "" for page in pdf_obj.pages)
                if not text.strip():
                    continue
                
                # First line is typically the scheme name
                lines = [line.strip() for line in text.split('\n') if line.strip()]
                scheme_name = lines[0] if lines else f"Scheme {i}"
                
                # Cleanup common junk from scraping
                junk = ["Are you sure you want to sign out?", "CancelSign", "OutEngEnglish", "Sign In", "Something went wrong"]
                clean_text = text
                for j in junk:
                    clean_text = clean_text.replace(j, "")
                
                # Construct metadata
                # The official URL is the main myscheme portal search/details logic
                # As we don't have exact slug, we link to the portal search
                official_url = f"https://www.myscheme.gov.in/search?q={scheme_name.replace(' ', '+')}"

                documents.append(clean_text[:3000]) # Avoid huge texts
                metadatas.append({
                    "id": f"hf_scheme_{i}",
                    "name": scheme_name[:100],
                    "official_url": official_url,
                    "source": "shrijayan/gov_myscheme"
                })
                ids.append(f"hf_scheme_{i}")
                
                # Also store in local cache
                self.schemes_data.append({
                    "id": f"hf_scheme_{i}",
                    "name": scheme_name[:100],
                    "description": clean_text[:300] + "...",
                    "official_url": official_url
                })
                count += 1
            except Exception as e:
                print(f"Error processing row {i}: {e}")
                continue

        if documents:
            self.collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            print(f"✅ Loaded {len(documents)} schemes into ChromaDB.")

    def search(self, query: str, n_results: int = 10) -> list:
        if not self.collection:
            self.initialize()

        if self.collection.count() == 0:
            return []

        results = self.collection.query(
            query_texts=[query],
            n_results=min(n_results, self.collection.count()),
            include=["metadatas", "distances"]
        )

        matches = []
        if results and results["ids"] and results["ids"][0]:
            for i, scheme_id in enumerate(results["ids"][0]):
                distance = results["distances"][0][i] if results["distances"] else 1.0
                similarity = max(0, 1 - distance)
                matches.append({
                    "scheme_id": scheme_id,
                    "similarity": round(similarity, 4),
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {}
                })

        return matches

    def search_by_profile(self, profile: dict, n_results: int = 15) -> list:
        query_parts = []
        if profile.get("occupation"): query_parts.append(f"{profile['occupation']}")
        if profile.get("age"): query_parts.append(f"age {profile['age']}")
        if profile.get("gender"): query_parts.append(f"{profile['gender']}")
        if profile.get("income"): query_parts.append(f"income {profile['income']}")
        if profile.get("category"): query_parts.append(f"{profile['category']}")
        if profile.get("state"): query_parts.append(f"state {profile['state']}")
        
        query = " ".join(query_parts) if query_parts else "government scheme benefits"
        return self.search(query, n_results)

    def get_scheme_by_id(self, scheme_id: str) -> Optional[dict]:
        for scheme in self.schemes_data:
            if scheme["id"] == scheme_id:
                return scheme
        return None

    def get_all_schemes(self) -> list:
        return self.schemes_data

