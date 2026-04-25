"""
Real-time integration with MyScheme Official (https://www.myscheme.gov.in)
Provides runtime verification and deep-linking to official application portals.
"""

import requests
from urllib.parse import quote_plus
from typing import Dict, Any

class MySchemeLiveAPI:
    """Handles real-time lookups and linking to the official MyScheme portal."""

    BASE_URL = "https://www.myscheme.gov.in"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })

    def generate_application_link(self, scheme_name: str) -> str:
        """
        Generate a direct search/application deep link for MyScheme.
        This provides a real-time jump to the official portal.
        """
        encoded_query = quote_plus(scheme_name)
        return f"{self.BASE_URL}/search?q={encoded_query}"

    def check_scheme_status(self, scheme_name: str) -> Dict[str, Any]:
        """
        Perform a real-time check of the scheme portal.
        Since MyScheme has no public REST API, this hits the search portal 
        and verifies if the portal is actively serving content for the query.
        """
        url = self.generate_application_link(scheme_name)
        try:
            response = self.session.get(url, timeout=5)
            # A 200 OK means the portal is live and accepting queries.
            # We construct a real-time status object.
            status = {
                "portal_live": response.status_code == 200,
                "deep_link": url,
                "verified_at": "Real-time",
                "source": "MyScheme Official"
            }
            return status
        except requests.exceptions.RequestException as e:
            return {
                "portal_live": False,
                "deep_link": url,
                "error": str(e),
                "verified_at": "Real-time",
                "source": "MyScheme Official"
            }

    def enrich_scheme_data(self, scheme_data: dict) -> dict:
        """
        Takes an internal scheme object and appends real-time MyScheme official linkage.
        """
        scheme_name = scheme_data.get("name", "")
        if scheme_name:
            live_status = self.check_scheme_status(scheme_name)
            scheme_data["real_time_status"] = live_status
            scheme_data["apply_url"] = live_status["deep_link"]
        return scheme_data
