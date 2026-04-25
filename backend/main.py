"""
Government Scheme Advisor — FastAPI Backend
Main server with all API endpoints.
"""

import os
import json
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

from engine.profiler import UserProfiler
from engine.matcher import EligibilityMatcher
from engine.chromadb_store import SchemeVectorStore
from engine.data_gov import DataGovAPI
from engine.negd_api import NeGDAPI
from engine.llm import LLMResponseGenerator
from engine.myscheme_live import MySchemeLiveAPI

# --- Global instances ---
profiler = UserProfiler()
matcher = EligibilityMatcher()
vector_store = SchemeVectorStore()
data_gov = DataGovAPI()
negd_api = NeGDAPI()
llm = LLMResponseGenerator()
myscheme_live = MySchemeLiveAPI()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    print("🚀 Starting Government Scheme Advisor...")
    try:
        vector_store.initialize()
        print("✅ ChromaDB initialized")
    except Exception as e:
        print(f"⚠️ ChromaDB init warning: {e}")
        # Load schemes data directly as fallback
        vector_store.schemes_data = vector_store.get_all_schemes()
        print("✅ Loaded schemes from JSON (ChromaDB fallback)")

    negd_api.check_availability()
    print(f"📡 NeGD API: {'Available' if negd_api.is_available else 'Unavailable (using fallback)'}")
    print(f"📊 data.gov.in: {'Configured' if data_gov.is_api_available else 'Using fallback data'}")
    print(f"🤖 LLM (Groq): {'Available' if llm.is_available else 'Using templates'}")
    print("✅ Server ready!")
    yield
    print("🛑 Shutting down...")


app = FastAPI(
    title="Government Scheme Advisor API",
    description="AI-powered API to help users discover eligible government schemes",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Pydantic Models ---

class ProfileAnswer(BaseModel):
    step: int
    answer: object  # Can be str, int, list


class UserProfile(BaseModel):
    name: Optional[str] = ""
    age: Optional[int] = 0
    gender: Optional[str] = ""
    state: Optional[str] = ""
    district: Optional[str] = ""
    area: Optional[str] = ""
    occupation: Optional[str] = ""
    income: Optional[int] = 0
    education: Optional[str] = ""
    category: Optional[str] = ""
    disability: Optional[str] = "none"
    special_conditions: Optional[list] = []
    language: Optional[str] = "en"


class ChatMessage(BaseModel):
    message: str
    profile: Optional[UserProfile] = None
    language: Optional[str] = "en"
    context: Optional[dict] = {}


class SchemeRequest(BaseModel):
    scheme_id: str
    profile: UserProfile
    language: Optional[str] = "en"


# --- API Endpoints ---

@app.get("/")
async def root():
    return {
        "service": "Government Scheme Advisor API",
        "version": "1.0.0",
        "status": "running",
        "integrations": {
            "chromadb": "active",
            "data_gov_in": "active" if data_gov.is_api_available else "fallback",
            "negd_api": "active" if negd_api.is_available else "fallback",
            "llm_groq": "active" if llm.is_available else "template_mode",
        }
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}


# --- Profiling Endpoints ---

@app.get("/api/profile/question/{step}")
async def get_question(step: int, language: str = "en"):
    """Get a profiling question by step number."""
    question = profiler.get_question(step, language)
    if not question:
        return {"done": True, "message": "Profile complete!"}
    return question


@app.post("/api/profile/validate")
async def validate_answer(data: ProfileAnswer):
    """Validate user's answer to a profiling question."""
    result = profiler.validate_answer(data.step, data.answer)
    return result


@app.get("/api/profile/total-steps")
async def get_total_steps():
    """Get total number of profiling steps."""
    return {"total_steps": profiler.total_steps}


# --- Scheme Matching Endpoints ---

@app.post("/api/schemes/match")
async def match_schemes(profile: UserProfile):
    """
    Main endpoint: Match eligible schemes for a user profile.
    Uses hybrid retrieval: ChromaDB + data.gov.in + NeGD API.
    """
    profile_dict = profile.model_dump()
    language = profile_dict.get("language", "en")

    # Step 1: ChromaDB semantic search
    chromadb_results = []
    try:
        chromadb_results = vector_store.search_by_profile(profile_dict, n_results=15)
    except Exception as e:
        print(f"⚠️ ChromaDB search error: {e}")

    # Step 2: data.gov.in structured filtering
    data_gov_thresholds = data_gov.get_state_income_thresholds(
        profile_dict.get("state", "")
    )

    # Step 3: Get all schemes for scoring
    all_schemes = vector_store.get_all_schemes()

    # Step 4: NeGD validation (for top candidates)
    negd_results = {}
    if negd_api.is_available:
        for scheme in all_schemes[:10]:
            negd_result = negd_api.validate_eligibility(scheme["id"], profile_dict)
            if negd_result:
                negd_results[scheme["id"]] = negd_result

    # Step 5: Score and rank
    scored = matcher.rank_schemes(
        schemes=all_schemes,
        profile=profile_dict,
        chromadb_results=chromadb_results,
        data_gov_thresholds=data_gov_thresholds,
        negd_results=negd_results,
    )

    # Step 6: Filter eligible
    eligible = matcher.get_eligible_schemes(scored, min_percentage=40)

    # Step 7: Build response with full scheme details
    results = []
    for score_data in eligible[:15]:
        scheme = vector_store.get_scheme_by_id(score_data["scheme_id"])
        if not scheme:
            continue

        # Choose language-specific fields
        name = scheme.get("name_hi" if language == "hi" else "name", scheme["name"])
        desc = scheme.get("description_hi" if language == "hi" else "description", scheme["description"])
        benefits = scheme.get("benefits_hi" if language == "hi" else "benefits", scheme["benefits"])
        docs = scheme.get(
            "documents_required_hi" if language == "hi" else "documents_required",
            scheme["documents_required"]
        )
        app_process = scheme.get(
            "application_process_hi" if language == "hi" else "application_process",
            scheme["application_process"]
        )

        # Get state-specific info
        state_info = data_gov.validate_state_scheme_availability(
            profile_dict.get("state", ""), scheme["id"]
        )

        # Get latest updates
        updates = negd_api.get_latest_scheme_updates(scheme["id"])

        results.append({
            "scheme_id": scheme["id"],
            "name": name,
            "description": desc,
            "benefits": benefits,
            "eligibility_score": score_data["percentage"],
            "eligibility_reasons": score_data["reasons"],
            "disqualifiers": score_data["disqualifiers"],
            "documents_required": docs,
            "application_url": myscheme_live.generate_application_link(name),
            "application_process": app_process,
            "ministry": scheme.get("ministry", ""),
            "category_tag": scheme.get("category_tag", ""),
            "data_sources": score_data["data_sources"],
            "state_note": state_info.get("state_note", ""),
            "latest_update": updates.get("latest_update", ""),
            "form_fields": scheme.get("form_fields", []),
        })

    return {
        "user_profile": profile_dict,
        "total_schemes_analyzed": len(all_schemes),
        "eligible_count": len(results),
        "eligible_schemes": results,
        "data_sources_used": {
            "chromadb": len(chromadb_results) > 0,
            "data_gov_in": bool(data_gov_thresholds),
            "negd_api": negd_api.is_available,
            "llm": llm.is_available,
        },
    }


@app.post("/api/schemes/{scheme_id}/details")
async def get_scheme_details(scheme_id: str, profile: UserProfile):
    """Get detailed information about a specific scheme."""
    scheme = vector_store.get_scheme_by_id(scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    profile_dict = profile.model_dump()
    language = profile_dict.get("language", "en")

    # Score this specific scheme
    data_gov_thresholds = data_gov.get_state_income_thresholds(
        profile_dict.get("state", "")
    )
    score_data = matcher.score_scheme(
        scheme=scheme,
        profile=profile_dict,
        data_gov_thresholds=data_gov_thresholds,
    )

    # Generate LLM summary
    summary = llm.generate_scheme_summary(scheme, profile_dict, score_data, language)

    # Get statistics
    stats = data_gov.get_scheme_statistics(scheme_id)

    # Real-time MyScheme check
    live_status = myscheme_live.check_scheme_status(scheme["name"])

    return {
        "scheme": scheme,
        "score": score_data,
        "summary": summary,
        "statistics": stats,
        "real_time_status": live_status,
    }


# --- Document Checklist ---

@app.post("/api/schemes/{scheme_id}/checklist")
async def get_document_checklist(scheme_id: str, profile: UserProfile):
    """Generate personalized document checklist for a scheme."""
    scheme = vector_store.get_scheme_by_id(scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    profile_dict = profile.model_dump()
    language = profile_dict.get("language", "en")

    docs_key = "documents_required_hi" if language == "hi" else "documents_required"
    documents = scheme.get(docs_key, scheme.get("documents_required", []))

    # Build personalized checklist
    checklist = []
    for doc in documents:
        item = {
            "document": doc,
            "required": True,
            "likely_available": _check_document_availability(doc, profile_dict),
            "where_to_get": _get_document_source(doc),
        }
        checklist.append(item)

    # Add category-specific documents
    category = profile_dict.get("category", "").lower()
    if category in ["sc", "st", "obc"]:
        checklist.append({
            "document": "Caste Certificate" if language == "en" else "जाति प्रमाण पत्र",
            "required": True,
            "likely_available": True,
            "where_to_get": "District Magistrate / Tehsildar office",
        })

    # Generate LLM guidance
    guidance = llm.generate_document_guidance(scheme, profile_dict, language)

    return {
        "scheme_name": scheme.get("name_hi" if language == "hi" else "name", scheme["name"]),
        "checklist": checklist,
        "guidance": guidance,
        "total_documents": len(checklist),
    }


# --- Form Assistance ---

@app.post("/api/schemes/{scheme_id}/form-assist")
async def get_form_assistance(scheme_id: str, profile: UserProfile):
    """Get form-filling assistance for a scheme."""
    scheme = vector_store.get_scheme_by_id(scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    profile_dict = profile.model_dump()
    language = profile_dict.get("language", "en")

    form_fields = scheme.get("form_fields", [])

    # Add profile-based suggestions to each field
    enhanced_fields = []
    for field in form_fields:
        enhanced = {**field}
        suggestion = _suggest_value(field["field"], profile_dict)
        if suggestion:
            enhanced["suggested_value"] = suggestion
        enhanced_fields.append(enhanced)

    # Generate LLM assistance
    assistance = llm.generate_form_assistance(scheme, profile_dict, language)

    return {
        "scheme_name": scheme.get("name_hi" if language == "hi" else "name", scheme["name"]),
        "application_url": scheme.get("application_url", ""),
        "form_fields": enhanced_fields,
        "assistance": assistance,
    }


# --- Chat Endpoint ---

@app.post("/api/chat")
async def chat(data: ChatMessage):
    """Conversational chat endpoint for general queries."""
    response = llm.generate_chat_response(
        data.message,
        data.context or {},
        data.language or "en"
    )
    return {"response": response}


# --- Scheme Search ---

@app.get("/api/schemes/search")
async def search_schemes(query: str, limit: int = 10):
    """Search schemes by text query using ChromaDB."""
    try:
        results = vector_store.search(query, n_results=limit)
        enriched = []
        for r in results:
            scheme = vector_store.get_scheme_by_id(r["scheme_id"])
            if scheme:
                enriched.append({
                    "scheme_id": r["scheme_id"],
                    "name": scheme["name"],
                    "description": scheme["description"],
                    "similarity": r["similarity"],
                    "category_tag": scheme.get("category_tag", ""),
                })
        return {"results": enriched, "query": query}
    except Exception as e:
        # Fallback: simple text search
        all_schemes = vector_store.get_all_schemes()
        results = [
            {
                "scheme_id": s["id"],
                "name": s["name"],
                "description": s["description"],
                "similarity": 0.5,
                "category_tag": s.get("category_tag", ""),
            }
            for s in all_schemes
            if query.lower() in s["name"].lower() or query.lower() in s["description"].lower()
        ][:limit]
        return {"results": results, "query": query, "method": "text_search_fallback"}


@app.get("/api/schemes/all")
async def get_all_schemes():
    """Get list of all available schemes."""
    schemes = vector_store.get_all_schemes()
    return {
        "total": len(schemes),
        "schemes": [
            {
                "id": s["id"],
                "name": s["name"],
                "name_hi": s.get("name_hi", s["name"]),
                "category_tag": s.get("category_tag", ""),
                "ministry": s.get("ministry", ""),
                "description": s["description"][:150] + "...",
            }
            for s in schemes
        ]
    }


# --- Helper Functions ---

def _check_document_availability(doc_name: str, profile: dict) -> bool:
    """Estimate if user likely has this document."""
    doc_lower = doc_name.lower()
    # Most people have Aadhaar
    if "aadhaar" in doc_lower or "aadhar" in doc_lower:
        return True
    if "mobile" in doc_lower:
        return True
    if "photograph" in doc_lower or "photo" in doc_lower:
        return True
    if "bank" in doc_lower:
        return True
    return False


def _get_document_source(doc_name: str) -> str:
    """Get where to obtain a document."""
    doc_lower = doc_name.lower()
    if "aadhaar" in doc_lower:
        return "UIDAI centers / Post Office / uidai.gov.in"
    if "income" in doc_lower:
        return "Tehsildar / District Magistrate office"
    if "caste" in doc_lower or "tribe" in doc_lower:
        return "District Magistrate / Tehsildar office"
    if "bank" in doc_lower:
        return "Your bank branch"
    if "birth" in doc_lower:
        return "Municipal Corporation / Gram Panchayat"
    if "land" in doc_lower or "khasra" in doc_lower:
        return "Revenue Department / Patwari office"
    if "bpl" in doc_lower or "ration" in doc_lower:
        return "Food & Civil Supplies Department"
    if "pan" in doc_lower:
        return "NSDL / Income Tax Department / incometax.gov.in"
    if "voter" in doc_lower:
        return "Election Commission / nvsp.in"
    if "marksheet" in doc_lower or "certificate" in doc_lower:
        return "Your school/college/university"
    return "Relevant government office"


def _suggest_value(field_name: str, profile: dict) -> Optional[str]:
    """Suggest form field value from profile."""
    field_lower = field_name.lower()
    if "name" in field_lower:
        return profile.get("name", "")
    if "age" in field_lower:
        return str(profile.get("age", ""))
    if "income" in field_lower:
        return f"₹{profile.get('income', 0):,}"
    if "category" in field_lower or "caste" in field_lower:
        return profile.get("category", "").upper()
    if "state" in field_lower:
        return profile.get("state", "")
    if "district" in field_lower:
        return profile.get("district", "")
    if "occupation" in field_lower:
        return profile.get("occupation", "")
    return None

import os
from fastapi.responses import FileResponse
from fastapi import Request
from starlette.exceptions import HTTPException as StarletteHTTPException

dist_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
if os.path.isdir(dist_path):
    print(f"📦 Mounting Frontend App from {dist_path}")
    
    # We use a Starlette Exception handler to serve index.html for 404s, 
    # instead of a greedy path wildcard which shadows docs and api rules.
    @app.exception_handler(404)
    async def custom_404_handler(request: Request, exc: StarletteHTTPException):
        if request.url.path.startswith("/api/"):
            return { "detail": "API route not found" }
        # Serve React frontend for all other unknown paths (for SPA routing)
        index_path = os.path.join(dist_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return { "detail": "Not Found" }

    # Explicit route for root mapping to index.html
    @app.get("/")
    async def root_ui():
        return FileResponse(os.path.join(dist_path, "index.html"))
        
    # Standard route for other assets
    @app.get("/{full_path:path}")
    async def serve_frontend_assets(full_path: str):
        if full_path.startswith("api/") or full_path == "docs" or full_path == "openapi.json":
            raise HTTPException(status_code=404, detail="Route not found")
            
        path = os.path.join(dist_path, full_path)
        if os.path.exists(path) and os.path.isfile(path):
            return FileResponse(path)
        return FileResponse(os.path.join(dist_path, "index.html"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
