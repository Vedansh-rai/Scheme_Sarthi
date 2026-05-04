"""
Convert updated_data.csv → schemes.json for the SchemeSarthi backend.

The CSV has free-text eligibility so we extract structured fields via regex
heuristics and keep the raw text as a fallback for semantic search.
"""

import csv
import json
import re
import sys
import os

INPUT_CSV = os.path.join(os.path.dirname(__file__), "data", "updated_data.csv")
OUTPUT_JSON = os.path.join(os.path.dirname(__file__), "data", "schemes.json")

# ── helpers ───────────────────────────────────────────────────────────

CATEGORY_MAP = {
    "Agriculture,Rural & Environment": "agriculture",
    "Education & Learning": "education",
    "Health & Wellness": "health",
    "Social welfare & Empowerment": "social_welfare",
    "Business & Entrepreneurship": "business",
    "Women and Child": "women_child",
    "Skills & Employment": "skills",
    "Banking,Financial Services and Insurance": "finance",
    "Housing & Shelter": "housing",
    "Utility & Sanitation": "utility",
    "Science,IT & Communications": "science_it",
    "Sports & Culture": "sports_culture",
    "Transport & Infrastructure": "transport",
    "Travel & Tourism": "tourism",
    "Public Safety,Law & Justice": "law_justice",
}


def _extract_age_range(text: str) -> tuple:
    """Try to pull min/max age from free-text eligibility."""
    # Patterns like "18 to 60 years", "between 18 and 35"
    m = re.search(r'(?:between|age[d ]?\s*(?:group)?[:\s]*of?\s*)(\d{1,2})\s*(?:to|and|-|–)\s*(\d{1,2})\s*years?', text, re.I)
    if m:
        return int(m.group(1)), int(m.group(2))
    # "above 18 years"
    m = re.search(r'(?:above|at least|minimum|not less than)\s*(\d{1,2})\s*years?', text, re.I)
    if m:
        return int(m.group(1)), 99
    # "below 60 years"
    m = re.search(r'(?:below|not (?:more|exceed)|under|up to|maximum)\s*(\d{1,2})\s*years?', text, re.I)
    if m:
        return 0, int(m.group(1))
    # "18 years or more" / "18 years or above"
    m = re.search(r'(\d{1,2})\s*years?\s*(?:or more|or above|and above)', text, re.I)
    if m:
        return int(m.group(1)), 99
    return 0, 99


def _extract_gender(text: str) -> str:
    t = text.lower()
    if any(kw in t for kw in ["only for women", "women only", "girl child", "women entrepreneur", "mahila", "female"]):
        return "female"
    if any(kw in t for kw in ["only for men", "men only", "male only"]):
        return "male"
    return "all"


def _extract_income(text: str) -> int:
    """Pull max income figure from eligibility text."""
    # Match patterns like "₹75,000", "₹2,00,000", "Rs. 2,50,000", etc.
    patterns = [
        r'(?:income|annual[^.]*?income)[^₹₨]*?[₹₨Rs.]+\s*([\d,]+)',
        r'(?:not exceed|should not exceed|less than|below)[^₹₨]*?[₹₨Rs.]+\s*([\d,]+)',
        r'[₹₨Rs.]+\s*([\d,]+)[/-]*\s*(?:per annum|annually|per year)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            val = m.group(1).replace(",", "")
            try:
                return int(val)
            except ValueError:
                pass
    return 99999999


def _extract_categories(text: str) -> list:
    """Extract social categories (SC/ST/OBC/General) from eligibility."""
    cats = []
    t = text.lower()
    if "scheduled caste" in t or " sc " in t or "(sc)" in t:
        cats.append("sc")
    if "scheduled tribe" in t or " st " in t or "(st)" in t:
        cats.append("st")
    if "obc" in t or "other backward" in t:
        cats.append("obc")
    if "general" in t:
        cats.append("general")
    if "ews" in t or "economically weaker" in t:
        cats.append("ews")
    # If none extracted, it's open to all
    if not cats:
        cats = ["general", "sc", "st", "obc", "ews"]
    return cats


def _extract_occupations(text: str) -> list:
    """Extract occupation keywords from eligibility."""
    occ = []
    t = text.lower()
    occ_map = {
        "farmer": ["farmer", "kisan", "agriculture", "cultivat"],
        "student": ["student", "studying", "scholar"],
        "labourer": ["labourer", "laborer", "labour", "worker", "shramik", "construction worker"],
        "artisan": ["artisan", "craftsman", "handicraft", "vishwakarma", "weaver"],
        "entrepreneur": ["entrepreneur", "msme", "enterprise", "business"],
        "fisherman": ["fisherman", "fisher", "fishing"],
        "self_employed": ["self-employed", "self employed"],
        "unemployed": ["unemployed"],
    }
    for occ_key, keywords in occ_map.items():
        if any(kw in t for kw in keywords):
            occ.append(occ_key)
    return occ


def _extract_areas(text: str) -> list:
    """Extract area type (rural/urban/both) from eligibility."""
    t = text.lower()
    areas = []
    if "rural" in t:
        areas.append("rural")
    if "urban" in t:
        areas.append("urban")
    if not areas:
        areas = ["rural", "urban"]
    return areas


def _split_documents(docs_text: str) -> list:
    """Split the documents string into a list."""
    if not docs_text or not docs_text.strip():
        return []
    # Try splitting on common delimiters
    parts = re.split(r'\.\s+(?=[A-Z])', docs_text)
    if len(parts) < 2:
        parts = [p.strip() for p in docs_text.split(". ") if p.strip()]
    return [p.strip().rstrip(".") for p in parts if len(p.strip()) > 3]


def _map_category(raw: str) -> str:
    """Map CSV schemeCategory to our tag."""
    raw = raw.strip()
    for key, val in CATEGORY_MAP.items():
        if key.lower() in raw.lower() or raw.lower() in key.lower():
            return val
    # Try first word match
    first = raw.split(",")[0].strip().lower()
    for key, val in CATEGORY_MAP.items():
        if first in key.lower():
            return val
    return "general"


def _get_myscheme_url(slug: str) -> str:
    if slug:
        return f"https://www.myscheme.gov.in/schemes/{slug}"
    return ""


# ── main conversion ──────────────────────────────────────────────────

def convert():
    schemes = []
    seen_ids = set()

    with open(INPUT_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            name = (row.get("scheme_name") or "").strip().strip('"')
            slug = (row.get("slug") or "").strip()
            if not name or not slug:
                continue
            # Deduplicate by slug
            if slug in seen_ids:
                continue
            seen_ids.add(slug)

            details = (row.get("details") or "").strip()
            benefits = (row.get("benefits") or "").strip()
            eligibility_text = (row.get("eligibility") or "").strip()
            application = (row.get("application") or "").strip()
            documents = (row.get("documents") or "").strip()
            level = (row.get("level") or "Central").strip()
            category_raw = (row.get("schemeCategory") or "").strip()
            tags_raw = (row.get("tags") or "").strip()

            # Extract structured eligibility
            min_age, max_age = _extract_age_range(eligibility_text)
            gender = _extract_gender(eligibility_text)
            max_income = _extract_income(eligibility_text)
            categories = _extract_categories(eligibility_text)
            occupations = _extract_occupations(eligibility_text)
            areas = _extract_areas(eligibility_text)

            scheme = {
                "id": slug,
                "name": name,
                "description": details[:1000] if details else name,
                "benefits": benefits[:1000] if benefits else "",
                "eligibility": {
                    "min_age": min_age,
                    "max_age": max_age,
                    "gender": gender,
                    "max_income": max_income,
                    "occupation": occupations,
                    "category": categories,
                    "area": areas,
                    "education": "any",
                    "special": [],
                    "raw_text": eligibility_text[:1500],
                },
                "documents_required": _split_documents(documents),
                "application_process": application[:1500] if application else "",
                "application_url": _get_myscheme_url(slug),
                "ministry": "",
                "category_tag": _map_category(category_raw),
                "level": level,
                "tags": [t.strip() for t in tags_raw.split(",") if t.strip()],
                "form_fields": [],
            }
            schemes.append(scheme)

    # Keep the original 25 schemes if they exist (higher quality structured data)
    # and merge with the new ones
    original_path = os.path.join(os.path.dirname(__file__), "data", "schemes_original.json")
    if os.path.exists(original_path):
        with open(original_path, "r", encoding="utf-8") as f:
            original = json.load(f)
        original_ids = {s["id"] for s in original}
        # Put originals first (higher quality), then add new ones
        merged = original + [s for s in schemes if s["id"] not in original_ids]
        schemes = merged

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(schemes, f, ensure_ascii=False, indent=2)

    print(f"✅ Converted {len(schemes)} schemes to {OUTPUT_JSON}")
    return schemes


if __name__ == "__main__":
    convert()
