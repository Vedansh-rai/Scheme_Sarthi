"""
National e-Governance Division (NeGD) / UMANG API Integration.
Provides real-time scheme validation, application links, and status tracking.
"""

import logging
import os
import requests
from typing import Optional

logger = logging.getLogger(__name__)


class NeGDAPI:
    """
    Integration with NeGD / UMANG platform APIs.
    Provides real-time validation with graceful fallback.
    """

    # UMANG API endpoints (placeholder — actual endpoints need registration)
    UMANG_BASE = "https://api.umang.gov.in"
    DIGILOCKER_BASE = "https://api.digitallocker.gov.in"

    def __init__(self):
        self.umang_key = os.getenv("UMANG_API_KEY", "")
        self.digilocker_key = os.getenv("DIGILOCKER_API_KEY", "")
        self._available = False
        self._cache = {}

    def check_availability(self) -> bool:
        """Check if NeGD APIs are reachable."""
        if self.umang_key:
            try:
                response = requests.get(
                    f"{self.UMANG_BASE}/health",
                    headers={"Authorization": f"Bearer {self.umang_key}"},
                    timeout=5
                )
                self._available = response.status_code == 200
            except requests.exceptions.RequestException:
                self._available = False
        return self._available

    def validate_eligibility(self, scheme_id: str, profile: dict) -> dict:
        """
        Real-time eligibility validation via NeGD/UMANG API.
        Falls back to local validation if API unavailable.
        """
        if self._available and self.umang_key:
            return self._api_validate(scheme_id, profile)
        return self._fallback_validate(scheme_id, profile)

    def _api_validate(self, scheme_id: str, profile: dict) -> dict:
        """Validate eligibility via UMANG API."""
        try:
            payload = {
                "scheme_id": scheme_id,
                "applicant": {
                    "age": profile.get("age"),
                    "gender": profile.get("gender"),
                    "state": profile.get("state"),
                    "income": profile.get("income"),
                    "category": profile.get("category"),
                    "occupation": profile.get("occupation"),
                }
            }
            response = requests.post(
                f"{self.UMANG_BASE}/schemes/validate",
                json=payload,
                headers={"Authorization": f"Bearer {self.umang_key}"},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                return {
                    "eligible": data.get("eligible", False),
                    "reason": data.get("reason", ""),
                    "latest_benefits": data.get("benefits", ""),
                    "deadline": data.get("deadline", ""),
                    "data_source": "NeGD API",
                    "confidence": "high"
                }
        except requests.exceptions.RequestException as e:
            logger.warning("NeGD API error: %s", e)

        return self._fallback_validate(scheme_id, profile)

    def _fallback_validate(self, scheme_id: str, profile: dict) -> dict:
        """Local eligibility validation when API is unavailable."""
        return {
            "eligible": None,  # Will be determined by matcher engine
            "reason": "Real-time validation unavailable. Using local eligibility rules.",
            "latest_benefits": None,
            "deadline": None,
            "data_source": "fallback (local rules)",
            "confidence": "medium"
        }

    def get_application_status(self, application_id: str, scheme_id: str) -> dict:
        """
        Track application status via UMANG/DigiLocker.
        Requires user authentication in production.
        """
        if self._available and self.umang_key:
            try:
                response = requests.get(
                    f"{self.UMANG_BASE}/applications/{application_id}/status",
                    headers={"Authorization": f"Bearer {self.umang_key}"},
                    timeout=10
                )
                if response.status_code == 200:
                    return response.json()
            except requests.exceptions.RequestException:
                pass

        return {
            "status": "unavailable",
            "message": "Application tracking requires UMANG API registration. "
                       "Please check the official portal directly.",
            "portal_url": self._get_scheme_portal(scheme_id),
            "data_source": "fallback"
        }

    def get_latest_scheme_updates(self, scheme_id: str) -> dict:
        """Fetch latest updates, deadlines, and changes for a scheme."""
        if self._available:
            try:
                response = requests.get(
                    f"{self.UMANG_BASE}/schemes/{scheme_id}/updates",
                    headers={"Authorization": f"Bearer {self.umang_key}"},
                    timeout=10
                )
                if response.status_code == 200:
                    return {**response.json(), "data_source": "NeGD API"}
            except requests.exceptions.RequestException:
                pass

        return self._get_fallback_updates(scheme_id)

    def _get_fallback_updates(self, scheme_id: str) -> dict:
        """Fallback scheme update info."""
        updates = {
            "pm_kisan": {
                "latest_update": "PM-KISAN installment disbursement is ongoing.",
                "status": "Active - Applications Open",
                "data_source": "fallback"
            },
            "ayushman_bharat": {
                "latest_update": "Ayushman Bharat extended to all senior citizens (70+).",
                "status": "Active - Enrollment Open",
                "data_source": "fallback"
            },
            "pm_vishwakarma": {
                "latest_update": "PM Vishwakarma scheme registration ongoing.",
                "status": "Active - Registration Open",
                "data_source": "fallback"
            },
            "pm_surya_ghar": {
                "latest_update": "1 crore+ applications received for rooftop solar.",
                "status": "Active - Applications Open",
                "data_source": "fallback"
            },
        }
        return updates.get(scheme_id, {
            "latest_update": "Check official portal for latest updates.",
            "status": "Active",
            "data_source": "fallback"
        })

    def _get_scheme_portal(self, scheme_id: str) -> str:
        """Get official portal URL for a scheme."""
        portals = {
            "pm_kisan": "https://pmkisan.gov.in/",
            "ayushman_bharat": "https://pmjay.gov.in/",
            "pm_awas_gramin": "https://pmayg.nic.in/",
            "pm_awas_urban": "https://pmaymis.gov.in/",
            "pm_mudra": "https://www.mudra.org.in/",
            "ujjwala": "https://www.pmuy.gov.in/",
            "jan_dhan": "https://pmjdy.gov.in/",
            "pm_vishwakarma": "https://pmvishwakarma.gov.in/",
            "pm_surya_ghar": "https://pmsuryaghar.gov.in/",
            "pm_internship": "https://pminternship.mca.gov.in/",
        }
        return portals.get(scheme_id, "https://www.myscheme.gov.in/")

    def get_digilocker_documents(self, aadhaar: str) -> dict:
        """
        Fetch available documents from DigiLocker.
        Requires user consent and authentication in production.
        """
        # This requires OAuth flow in production
        return {
            "available": False,
            "message": "DigiLocker integration requires user authentication. "
                       "Visit https://digilocker.gov.in/ to access your documents.",
            "data_source": "fallback"
        }

    @property
    def is_available(self) -> bool:
        """Check if NeGD API is configured."""
        return self._available

    @property
    def data_source_label(self) -> str:
        """Return the active data source label."""
        return "NeGD API" if self._available else "Local Knowledge Base"
