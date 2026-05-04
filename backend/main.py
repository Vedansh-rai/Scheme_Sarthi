"""
Government Scheme Advisor — FastAPI Backend
Main server with all API endpoints.
"""

import os
import logging
from contextlib import asynccontextmanager
from typing import Any, Optional

# Suppress ChromaDB anonymized telemetry before any chroma import.
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
# Silence noisy ChromaDB posthog telemetry errors (anonymous telemetry is disabled
# anyway via env var above; the SDK still tries to send and logs errors).
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)
logger = logging.getLogger("schemesarthi")

from engine.profiler import UserProfiler
from engine.matcher import EligibilityMatcher
from engine.chromadb_store import SchemeVectorStore
from engine.data_gov import DataGovAPI
from engine.negd_api import NeGDAPI
from engine.llm import LLMResponseGenerator
from engine.myscheme_live import MySchemeLiveAPI
from engine.web_search import search_government_schemes, format_web_results_for_llm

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
    logger.info("Starting Government Scheme Advisor...")
    try:
        await run_in_threadpool(vector_store.initialize)
        logger.info("Scheme store initialized (%d schemes indexed)", len(vector_store.schemes_data))
    except Exception as e:
        logger.warning("ChromaDB init warning: %s", e)

    await run_in_threadpool(negd_api.check_availability)
    logger.info("NeGD API: %s", "Available" if negd_api.is_available else "Unavailable (using fallback)")
    logger.info("data.gov.in: %s", "Configured" if data_gov.is_api_available else "Using fallback data")
    logger.info("LLM (Groq): %s", "Available" if llm.is_available else "Using templates")
    logger.info("Server ready.")
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="Government Scheme Advisor API",
    description="AI-powered API to help users discover eligible government schemes",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: explicit allow-list. Override via CORS_ORIGINS env (comma-separated).
# Note: 'allow_credentials=True' with '*' is rejected by browsers, so we use an explicit list.
_default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"
allowed_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", _default_origins).split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Pydantic Models ---

class ProfileAnswer(BaseModel):
    step: int
    answer: Any  # Can be str, int, list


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
    history: Optional[list] = []


class AskQuery(BaseModel):
    question: str
    profile: Optional[UserProfile] = None
    language: Optional[str] = "en"
    history: Optional[list] = []


class SchemeRequest(BaseModel):
    scheme_id: str
    profile: UserProfile
    language: Optional[str] = "en"


# --- API Endpoints ---

@app.get("/api/info")
async def api_info():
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
    Heavy work runs in a threadpool to keep the event loop responsive.
    """
    profile_dict = profile.model_dump()
    language = profile_dict.get("language", "en")

    return await run_in_threadpool(_match_schemes_sync, profile_dict, language)


def _match_schemes_sync(profile_dict: dict, language: str) -> dict:
    all_schemes = vector_store.get_all_schemes()
    total_count = len(all_schemes)

    # Step 1: ChromaDB semantic search to pre-filter candidates (fast)
    chromadb_results: list = []
    try:
        chromadb_results = vector_store.search_by_profile(profile_dict, n_results=50)
    except Exception as e:
        logger.warning("ChromaDB search error: %s", e)

    # Step 2: data.gov.in structured filtering
    data_gov_thresholds = data_gov.get_state_income_thresholds(
        profile_dict.get("state", "")
    )

    # Step 3: Build candidate set from ChromaDB hits + state/tag filtered
    candidate_ids = {cr["scheme_id"] for cr in chromadb_results}
    # Also include schemes that match the user's state or key profile attributes
    user_state = profile_dict.get("state", "").lower()
    user_occ = profile_dict.get("occupation", "").lower()
    for s in all_schemes:
        desc_lower = (s.get("description", "") + " " + s.get("eligibility", {}).get("raw_text", "")).lower()
        if user_state and user_state in desc_lower:
            candidate_ids.add(s["id"])
        if user_occ and user_occ in desc_lower:
            candidate_ids.add(s["id"])
        if len(candidate_ids) >= 200:
            break

    candidates = [s for s in all_schemes if s["id"] in candidate_ids]
    # Fallback: if too few candidates, use all schemes (original behavior)
    if len(candidates) < 10:
        candidates = all_schemes

    # Step 4: NeGD validation (for top candidates only)
    negd_results: dict = {}
    if negd_api.is_available:
        for scheme in candidates[:10]:
            negd_result = negd_api.validate_eligibility(scheme["id"], profile_dict)
            if negd_result:
                negd_results[scheme["id"]] = negd_result

    # Step 5: Score and rank candidates
    scored = matcher.rank_schemes(
        schemes=candidates,
        profile=profile_dict,
        chromadb_results=chromadb_results,
        data_gov_thresholds=data_gov_thresholds,
        negd_results=negd_results,
    )

    # Step 6: Filter eligible (lower threshold for broader results)
    eligible = matcher.get_eligible_schemes(scored, min_percentage=30)

    # Step 7: Build response with full scheme details
    results = []
    for score_data in eligible[:25]:
        scheme = vector_store.get_scheme_by_id(score_data["scheme_id"])
        if not scheme:
            continue

        # Choose language-specific fields (defensive .get with fallbacks)
        name = scheme.get("name_hi" if language == "hi" else "name") or scheme.get("name", "")
        desc = scheme.get("description_hi" if language == "hi" else "description") or scheme.get("description", "")
        benefits = scheme.get("benefits_hi" if language == "hi" else "benefits") or scheme.get("benefits", "")
        docs = scheme.get(
            "documents_required_hi" if language == "hi" else "documents_required",
        ) or scheme.get("documents_required", [])
        app_process = scheme.get(
            "application_process_hi" if language == "hi" else "application_process",
        ) or scheme.get("application_process", "")

        # Get state-specific info
        state_info = data_gov.validate_state_scheme_availability(
            profile_dict.get("state", ""), scheme["id"]
        )

        # Get latest updates
        updates = negd_api.get_latest_scheme_updates(scheme["id"])

        # Try finding exact MyScheme URL via sitemap (cached per scheme name).
        apply_url = scheme.get("application_url") or myscheme_live.find_scheme_url(scheme.get("name", ""))

        results.append({
            "scheme_id": scheme["id"],
            "name": name,
            "description": desc,
            "benefits": benefits,
            "eligibility_score": score_data["percentage"],
            "eligibility_reasons": score_data["reasons"],
            "disqualifiers": score_data["disqualifiers"],
            "documents_required": docs,
            "application_url": apply_url,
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
        "total_schemes_analyzed": total_count,
        "candidates_scored": len(candidates),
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
    """Conversational chat endpoint with web search fallback."""
    profile_dict = data.profile.model_dump() if data.profile else {}

    # Perform web search for real-time context
    web_context = ""
    try:
        web_results = await run_in_threadpool(
            search_government_schemes, data.message
        )
        if web_results:
            web_context = format_web_results_for_llm(web_results)
    except Exception as e:
        logger.warning("Web search failed for chat: %s", e)

    response = llm.generate_chat_response(
        data.message,
        data.context or {},
        data.language or "en",
        profile=profile_dict,
        history=data.history or [],
        web_context=web_context,
    )
    return {"response": response}


# --- Ask the Agent (Scheme Q&A) ---

@app.post("/api/ask")
async def ask_agent(data: AskQuery):
    """
    Smart Q&A endpoint: user can ask about ANY government scheme/subsidy.
    Searches ChromaDB for relevant schemes, enriches with full data,
    then uses Groq LLM to generate a comprehensive, personalized answer.
    """
    question = data.question.strip()
    language = data.language or "en"
    profile_dict = data.profile.model_dump() if data.profile else {}

    # Step 1: Search ChromaDB for semantically relevant schemes
    chromadb_results = []
    try:
        chromadb_results = vector_store.search(question, n_results=8)
    except Exception as e:
        print(f"⚠️ ChromaDB search error in /api/ask: {e}")

    # Step 2: Also do keyword search in local schemes JSON
    all_schemes = vector_store.get_all_schemes()
    q_lower = question.lower()
    keyword_matches = [
        s for s in all_schemes
        if q_lower in s.get("name", "").lower()
        or q_lower in s.get("description", "").lower()
        or any(kw in s.get("name", "").lower() or kw in s.get("description", "").lower()
               for kw in q_lower.split() if len(kw) > 3)
    ]

    # Step 3: Merge ChromaDB results with keyword matches
    seen_ids = set()
    relevant_schemes = []

    for r in chromadb_results:
        scheme = vector_store.get_scheme_by_id(r["scheme_id"])
        if scheme and scheme["id"] not in seen_ids:
            seen_ids.add(scheme["id"])
            relevant_schemes.append(scheme)

    for s in keyword_matches:
        if s["id"] not in seen_ids:
            seen_ids.add(s["id"])
            relevant_schemes.append(s)

    # If nothing found by search, include top schemes as general context
    if not relevant_schemes:
        relevant_schemes = all_schemes[:5]

    # Step 4: If profile is provided, score the relevant schemes for eligibility info
    eligibility_info = {}
    if profile_dict and any(v for v in profile_dict.values() if v):
        data_gov_thresholds = data_gov.get_state_income_thresholds(
            profile_dict.get("state", "")
        )
        for scheme in relevant_schemes[:5]:
            try:
                score_data = matcher.score_scheme(
                    scheme=scheme,
                    profile=profile_dict,
                    data_gov_thresholds=data_gov_thresholds,
                )
                eligibility_info[scheme["id"]] = score_data
            except Exception:
                pass

    # Step 4.5: Web search fallback when local DB has limited results
    web_context = ""
    web_searched = False
    if len(relevant_schemes) < 3:
        try:
            web_results = await run_in_threadpool(
                search_government_schemes, question
            )
            if web_results:
                web_context = format_web_results_for_llm(web_results)
                web_searched = True
                logger.info("Web search fallback used for: %s (%d results)", question, len(web_results))
        except Exception as e:
            logger.warning("Web search fallback failed: %s", e)

    # Step 5: Generate LLM response with full context + web fallback
    answer = llm.generate_scheme_qa(
        question=question,
        relevant_schemes=relevant_schemes[:8],
        profile=profile_dict if any(v for v in profile_dict.values() if v) else None,
        language=language,
        web_context=web_context,
    )

    # Step 6: Build related schemes list for the UI
    related = []
    for s in relevant_schemes[:5]:
        elig = eligibility_info.get(s["id"], {})
        related.append({
            "scheme_id": s["id"],
            "name": s.get("name_hi" if language == "hi" else "name", s.get("name", "")),
            "category_tag": s.get("category_tag", ""),
            "eligibility_score": elig.get("percentage", None),
            "application_url": s.get("application_url", ""),
        })

    return {
        "answer": answer,
        "related_schemes": related,
        "schemes_searched": len(all_schemes),
        "sources_used": {
            "chromadb": len(chromadb_results) > 0,
            "local_db": len(keyword_matches) > 0,
            "llm": llm.is_available,
            "web_search": web_searched,
        },
    }


# --- Scheme Search ---

@app.get("/api/schemes/search")
async def search_schemes(query: str, limit: int = 10):
    """Search schemes by text query. Tries ChromaDB; falls back to keyword scan."""
    enriched: list = []
    method = "chromadb"
    try:
        results = await run_in_threadpool(vector_store.search, query, limit)
        for r in results:
            scheme = vector_store.get_scheme_by_id(r["scheme_id"])
            if scheme:
                enriched.append({
                    "scheme_id": r["scheme_id"],
                    "name": scheme.get("name", ""),
                    "description": scheme.get("description", ""),
                    "similarity": r["similarity"],
                    "category_tag": scheme.get("category_tag", ""),
                })
    except Exception as e:
        logger.warning("ChromaDB search failed for %r: %s", query, e)

    # Fallback: keyword scan if ChromaDB returned nothing.
    if not enriched:
        method = "text_search_fallback"
        q_lower = query.lower()
        all_schemes = vector_store.get_all_schemes()
        enriched = [
            {
                "scheme_id": s["id"],
                "name": s.get("name", ""),
                "description": s.get("description", ""),
                "similarity": 0.5,
                "category_tag": s.get("category_tag", ""),
            }
            for s in all_schemes
            if q_lower in s.get("name", "").lower()
            or q_lower in s.get("description", "").lower()
            or q_lower in s.get("category_tag", "").lower()
        ][:limit]

    return {"results": enriched, "query": query, "method": method}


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


# --- MyScheme Discovery Endpoints ---

@app.get("/api/myscheme/discover")
async def discover_myscheme_urls():
    """Discover all scheme URLs from the MyScheme sitemap."""
    try:
        scheme_urls = myscheme_live.discover_scheme_urls()
        return {
            "total_schemes": len(scheme_urls),
            "schemes": scheme_urls[:100],
            "source": "https://www.myscheme.gov.in/sitemap.xml",
        }
    except Exception as e:
        return {"total_schemes": 0, "schemes": [], "error": str(e)}


@app.get("/api/myscheme/find")
async def find_myscheme_url(scheme_name: str):
    """Find the official MyScheme URL for a given scheme name."""
    url = myscheme_live.find_scheme_url(scheme_name)
    status = myscheme_live.check_scheme_status(scheme_name)
    return {
        "scheme_name": scheme_name,
        "official_url": url,
        "portal_status": status,
    }


# --- data.gov.in Search Endpoints ---

@app.get("/api/datagov/search")
async def search_datagov(query: str, limit: int = 10):
    """Search for datasets on data.gov.in."""
    results = data_gov.search_datasets(query, limit)
    return {
        "query": query,
        "total_results": len(results),
        "datasets": results,
        "api_available": data_gov.is_api_available,
    }


@app.get("/api/datagov/scheme-stats/{scheme_id}")
async def get_scheme_statistics(scheme_id: str):
    """Get statistics for a specific scheme from data.gov.in."""
    stats = data_gov.get_scheme_statistics(scheme_id)
    return stats


# --- Application Status Tracking ---

@app.get("/api/application/status")
async def track_application(application_id: str, scheme_id: str):
    """Track application status via NeGD/UMANG APIs."""
    status = negd_api.get_application_status(application_id, scheme_id)
    return status


@app.get("/api/schemes/{scheme_id}/updates")
async def get_scheme_updates(scheme_id: str):
    """Get latest updates for a scheme from NeGD APIs."""
    updates = negd_api.get_latest_scheme_updates(scheme_id)
    return updates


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


# --- SPA mount: serve built React frontend ---

_dist_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
if os.path.isdir(_dist_path):
    logger.info("Mounting frontend SPA from %s", _dist_path)

    # Serve hashed static assets directly (better caching than the catch-all).
    _assets_dir = os.path.join(_dist_path, "assets")
    if os.path.isdir(_assets_dir):
        app.mount("/assets", StaticFiles(directory=_assets_dir), name="assets")

    _index_html = os.path.join(_dist_path, "index.html")
    # Always force re-fetch of the SPA shell so users pick up new hashed asset
    # filenames immediately. The /assets/* responses can be cached forever
    # because Vite already content-hashes them.
    _NO_STORE = {"Cache-Control": "no-store, must-revalidate"}

    @app.get("/", include_in_schema=False)
    async def _spa_root():
        return FileResponse(_index_html, headers=_NO_STORE)

    @app.get("/{full_path:path}", include_in_schema=False)
    async def _spa_catch_all(full_path: str):
        # API and OpenAPI docs are handled by their own routes.
        if full_path.startswith("api/") or full_path in ("docs", "redoc", "openapi.json"):
            raise HTTPException(status_code=404, detail="Route not found")
        candidate = os.path.join(_dist_path, full_path)
        if os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(_index_html, headers=_NO_STORE)
else:
    # No SPA built: expose API info at the root for convenience.
    @app.get("/", include_in_schema=False)
    async def _root_info():
        return await api_info()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
