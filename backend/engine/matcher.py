"""
Eligibility Matching & Scoring Engine.
Combines ChromaDB similarity, data.gov.in rules, and NeGD validation
to produce a ranked list of eligible schemes.
"""

from typing import Optional


class EligibilityMatcher:
    """
    Multi-source eligibility scoring engine.
    Priority: NeGD API > data.gov.in > ChromaDB > Local rules.
    """

    # Weight distribution for scoring
    WEIGHTS = {
        "age": 15,
        "gender": 10,
        "income": 20,
        "occupation": 20,
        "category": 10,
        "area": 10,
        "education": 5,
        "special": 5,
        "chromadb_similarity": 5,
    }

    EDUCATION_LEVELS = {
        "any": 0,
        "none": 0,
        "below_8th": 1,
        "8th_pass": 2,
        "10th_pass": 3,
        "12th_pass": 4,
        "graduate": 5,
        "post_graduate": 6,
        "phd": 7,
    }

    def score_scheme(
        self,
        scheme: dict,
        profile: dict,
        chromadb_similarity: float = 0.0,
        data_gov_thresholds: dict = None,
        negd_result: dict = None,
    ) -> dict:
        """
        Calculate comprehensive eligibility score for a scheme against a profile.
        Returns score breakdown and overall eligibility.
        """
        eligibility = scheme.get("eligibility", {})
        score = 0
        max_score = 100
        reasons = []
        disqualifiers = []  # list of {"text": str, "severity": "hard"|"soft"}
        data_sources = []

        def _hard(text: str) -> None:
            disqualifiers.append({"text": text, "severity": "hard"})

        def _soft(text: str) -> None:
            disqualifiers.append({"text": text, "severity": "soft"})

        # --- 1. NeGD API result (highest priority) ---
        if negd_result and negd_result.get("eligible") is not None:
            if negd_result["eligible"]:
                data_sources.append("NeGD API (validated)")
                reasons.append("✅ Eligibility confirmed via NeGD API")
                return {
                    "scheme_id": scheme["id"],
                    "scheme_name": scheme["name"],
                    "score": 95,
                    "max_score": max_score,
                    "percentage": 95,
                    "eligible": True,
                    "reasons": reasons,
                    "disqualifiers": [],
                    "data_sources": data_sources,
                    "negd_benefits": negd_result.get("latest_benefits"),
                    "deadline": negd_result.get("deadline"),
                }
            else:
                return {
                    "scheme_id": scheme["id"],
                    "scheme_name": scheme["name"],
                    "score": 0,
                    "max_score": max_score,
                    "percentage": 0,
                    "eligible": False,
                    "reasons": [],
                    "disqualifiers": [negd_result.get("reason", "Not eligible per API")],
                    "data_sources": ["NeGD API"],
                }

        # --- 2. Age check ---
        age = profile.get("age", 0)
        min_age = eligibility.get("min_age", 0)
        max_age = eligibility.get("max_age", 99)
        if min_age <= age <= max_age:
            score += self.WEIGHTS["age"]
            reasons.append(f"Age {age} is within eligible range ({min_age}-{max_age})")
        else:
            _hard(f"Age {age} is outside eligible range ({min_age}-{max_age})")

        # --- 3. Gender check ---
        gender = profile.get("gender", "").lower()
        scheme_gender = eligibility.get("gender", "all").lower()
        if scheme_gender == "all" or scheme_gender == gender:
            score += self.WEIGHTS["gender"]
            if scheme_gender != "all":
                reasons.append(f"Scheme is specifically for {scheme_gender} applicants")
        else:
            _hard(f"Scheme is only for {scheme_gender} applicants")

        # --- 4. Income check ---
        income = profile.get("income", 0)
        max_income = eligibility.get("max_income", 99999999)

        # Use data.gov.in thresholds if available
        effective_max_income = max_income
        if data_gov_thresholds:
            data_sources.append("data.gov.in")
            # Check for state-specific income limits
            scheme_tag = scheme.get("category_tag", "")
            if scheme_tag == "education" and "sc" in eligibility.get("category", []):
                state_limit = data_gov_thresholds.get("scholarship_sc_st")
                if state_limit:
                    effective_max_income = state_limit
            elif scheme_tag == "housing":
                state_limit = data_gov_thresholds.get("pmay_ews")
                if state_limit:
                    effective_max_income = state_limit

        if income <= effective_max_income:
            score += self.WEIGHTS["income"]
            if effective_max_income < 99999999:
                reasons.append(f"Annual income ₹{income:,} is within limit (₹{effective_max_income:,})")
            else:
                reasons.append("No income restriction for this scheme")
        else:
            _hard(f"Income ₹{income:,} exceeds limit of ₹{effective_max_income:,}")

        # --- 5. Occupation check ---
        occupation = profile.get("occupation", "").lower()
        eligible_occupations = [o.lower() for o in eligibility.get("occupation", [])]
        if not eligible_occupations:
            # Open to all occupations
            score += self.WEIGHTS["occupation"]
        elif occupation and any(
            occupation in o or o in occupation
            for o in eligible_occupations
        ):
            score += self.WEIGHTS["occupation"]
            reasons.append(f"Occupation '{occupation}' is eligible for this scheme")
        else:
            # Soft disqualifier — many CSV schemes have imprecise occupation data
            _soft(
                f"Occupation '{occupation}' may not match: {', '.join(eligible_occupations)}"
            )
            score += self.WEIGHTS["occupation"] * 0.3  # Partial credit

        # --- 6. Category check ---
        category = profile.get("category", "").lower()
        eligible_categories = [c.lower() for c in eligibility.get("category", [])]
        if not eligible_categories or category in eligible_categories:
            score += self.WEIGHTS["category"]
            if eligible_categories:
                reasons.append(f"Category '{category.upper()}' is eligible")
        else:
            _hard(f"Category '{category.upper()}' is not eligible for this scheme")

        # --- 7. Area check ---
        area = profile.get("area", "").lower()
        eligible_areas = [a.lower() for a in eligibility.get("area", [])]
        if not eligible_areas or area in eligible_areas:
            score += self.WEIGHTS["area"]
            if eligible_areas:
                reasons.append(f"{'Rural' if area == 'rural' else 'Urban'} area is eligible")
        else:
            _hard(f"Scheme is only for {', '.join(eligible_areas)} areas")

        # --- 8. Education check ---
        education = profile.get("education", "any").lower()
        required_education = eligibility.get("education", "any").lower()
        user_level = self.EDUCATION_LEVELS.get(education, 0)
        required_level = self.EDUCATION_LEVELS.get(required_education, 0)
        if required_education == "any" or user_level >= required_level:
            score += self.WEIGHTS["education"]
            if required_education != "any":
                reasons.append("Education qualification met")
        else:
            _soft(
                f"Minimum education required: {required_education.replace('_', ' ')}"
            )

        # --- 9. Special conditions ---
        special_reqs = eligibility.get("special", [])
        if not special_reqs:
            # No special requirement: don't penalize.
            score += self.WEIGHTS["special"]
        else:
            user_specials = [s.lower() for s in profile.get("special_conditions", [])]
            matched = [s for s in special_reqs if s.lower() in user_specials]
            # Check if any required special is something the profiler actually asks about.
            asked_specials = {
                "widow", "ex_serviceman", "bpl", "senior_citizen",
                "pregnant", "girl_child", "artisan",
            }
            requirement_is_asked = any(s.lower() in asked_specials for s in special_reqs)
            if matched:
                score += self.WEIGHTS["special"]
                reasons.append(f"Special condition matched: {', '.join(matched)}")
            elif not requirement_is_asked:
                # We never asked the user; give benefit of the doubt rather than penalize.
                score += self.WEIGHTS["special"]
            else:
                _soft(
                    f"Scheme expects: {', '.join(special_reqs)}"
                )

        # --- 10. ChromaDB similarity bonus ---
        if chromadb_similarity > 0:
            data_sources.append("ChromaDB")
            similarity_score = chromadb_similarity * self.WEIGHTS["chromadb_similarity"]
            score += similarity_score

        # Calculate percentage
        percentage = round((score / max_score) * 100, 1)

        # Determine overall eligibility from disqualifier severity (not list position).
        has_hard_disqualifier = any(d["severity"] == "hard" for d in disqualifiers)
        eligible = not has_hard_disqualifier and percentage >= 40

        if not data_sources:
            data_sources.append("Local Knowledge Base")

        return {
            "scheme_id": scheme["id"],
            "scheme_name": scheme["name"],
            "score": round(score, 1),
            "max_score": max_score,
            "percentage": percentage,
            "eligible": eligible,
            "reasons": reasons,
            # Backward-compatible: callers expect a flat list of strings.
            "disqualifiers": [d["text"] for d in disqualifiers],
            "data_sources": data_sources,
        }

    def rank_schemes(
        self,
        schemes: list,
        profile: dict,
        chromadb_results: list = None,
        data_gov_thresholds: dict = None,
        negd_results: dict = None,
    ) -> list:
        """
        Score and rank all schemes for a user profile.
        Returns sorted list of eligible schemes.
        """
        scored = []
        chromadb_map = {}

        if chromadb_results:
            for cr in chromadb_results:
                chromadb_map[cr["scheme_id"]] = cr["similarity"]

        for scheme in schemes:
            negd_result = None
            if negd_results and scheme["id"] in negd_results:
                negd_result = negd_results[scheme["id"]]

            result = self.score_scheme(
                scheme=scheme,
                profile=profile,
                chromadb_similarity=chromadb_map.get(scheme["id"], 0.0),
                data_gov_thresholds=data_gov_thresholds,
                negd_result=negd_result,
            )
            scored.append(result)

        # Sort by score descending
        scored.sort(key=lambda x: x["percentage"], reverse=True)

        # Return only eligible schemes (or all if requested)
        return scored

    def get_eligible_schemes(self, scored_schemes: list, min_percentage: float = 40) -> list:
        """Filter to only eligible schemes above threshold."""
        return [s for s in scored_schemes if s["eligible"] and s["percentage"] >= min_percentage]
