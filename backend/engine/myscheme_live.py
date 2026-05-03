"""
Real-time integration with MyScheme Official (https://www.myscheme.gov.in)
Provides runtime verification, deep-linking, and scheme discovery via sitemap.
"""

import logging
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)


class MySchemeLiveAPI:
    """Handles real-time lookups and linking to the official MyScheme portal."""

    BASE_URL = "https://www.myscheme.gov.in"
    SITEMAP_URL = "https://www.myscheme.gov.in/sitemap.xml"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/91.0.4472.124 Safari/537.36"
            )
        })
        self._sitemap_cache: Optional[List[Dict[str, str]]] = None
        self._scheme_url_cache: Dict[str, Optional[str]] = {}

    def generate_application_link(self, scheme_name: str) -> str:
        """Generate a direct search/application deep link for MyScheme."""
        encoded_query = quote_plus(scheme_name)
        return f"{self.BASE_URL}/search?q={encoded_query}"

    def check_scheme_status(self, scheme_name: str) -> Dict[str, Any]:
        """
        Real-time check of the scheme portal.
        Verifies the portal is serving content for the query.
        """
        url = self.generate_application_link(scheme_name)
        try:
            response = self.session.get(url, timeout=5)
            return {
                "portal_live": response.status_code == 200,
                "deep_link": url,
                "verified_at": "Real-time",
                "source": "MyScheme Official",
            }
        except requests.exceptions.RequestException as e:
            return {
                "portal_live": False,
                "deep_link": url,
                "error": str(e),
                "verified_at": "Real-time",
                "source": "MyScheme Official",
            }

    def enrich_scheme_data(self, scheme_data: dict) -> dict:
        """Append real-time MyScheme official linkage to a scheme object."""
        scheme_name = scheme_data.get("name", "")
        if scheme_name:
            live_status = self.check_scheme_status(scheme_name)
            scheme_data["real_time_status"] = live_status
            scheme_data["apply_url"] = live_status["deep_link"]
        return scheme_data

    # --- Sitemap-based scheme discovery ---

    def fetch_sitemap_urls(self) -> List[Dict[str, str]]:
        """
        Parse the MyScheme sitemap XML to discover all listed scheme URLs.
        Returns a list of dicts with 'url' and optionally 'lastmod'.
        """
        if self._sitemap_cache is not None:
            return self._sitemap_cache

        entries: List[Dict[str, str]] = []
        try:
            response = self.session.get(self.SITEMAP_URL, timeout=10)
            if response.status_code != 200:
                return entries

            root = ET.fromstring(response.content)
            # XML namespace used in sitemaps
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

            for url_elem in root.findall(".//sm:url", ns):
                loc = url_elem.findtext("sm:loc", default="", namespaces=ns)
                lastmod = url_elem.findtext("sm:lastmod", default="", namespaces=ns)
                if loc:
                    entries.append({"url": loc, "lastmod": lastmod})

            # Also handle sitemap index (links to child sitemaps)
            for sitemap_elem in root.findall(".//sm:sitemap", ns):
                child_loc = sitemap_elem.findtext("sm:loc", default="", namespaces=ns)
                if child_loc:
                    try:
                        child_resp = self.session.get(child_loc, timeout=10)
                        if child_resp.status_code == 200:
                            child_root = ET.fromstring(child_resp.content)
                            for url_elem in child_root.findall(".//sm:url", ns):
                                loc = url_elem.findtext("sm:loc", default="", namespaces=ns)
                                lastmod = url_elem.findtext("sm:lastmod", default="", namespaces=ns)
                                if loc:
                                    entries.append({"url": loc, "lastmod": lastmod})
                    except Exception:
                        continue

            self._sitemap_cache = entries
        except Exception as e:
            logger.warning("MyScheme sitemap fetch error: %s", e)

        return entries

    def discover_scheme_urls(self) -> List[Dict[str, str]]:
        """
        Filter sitemap entries to only scheme detail pages.
        Scheme pages typically match /schemes/<slug> pattern.
        """
        all_urls = self.fetch_sitemap_urls()
        scheme_urls = []
        for entry in all_urls:
            url = entry["url"]
            # MyScheme scheme pages are under /schemes/ path
            if "/schemes/" in url and url != f"{self.BASE_URL}/schemes/":
                slug = url.rstrip("/").split("/")[-1]
                scheme_urls.append({
                    "url": url,
                    "slug": slug,
                    "lastmod": entry.get("lastmod", ""),
                })
        return scheme_urls

    def get_scheme_count(self) -> int:
        """Get total number of schemes listed on the MyScheme portal."""
        return len(self.discover_scheme_urls())

    def find_scheme_url(self, scheme_name: str) -> Optional[str]:
        """
        Try to find the exact MyScheme URL for a scheme by matching its name
        against sitemap slugs. Result is cached per scheme_name.
        """
        if not scheme_name:
            return None
        if scheme_name in self._scheme_url_cache:
            return self._scheme_url_cache[scheme_name]

        scheme_urls = self.discover_scheme_urls()
        name_lower = scheme_name.lower().replace(" ", "-").replace("(", "").replace(")", "")

        # Try exact slug match first
        for entry in scheme_urls:
            if entry["slug"].lower() == name_lower:
                self._scheme_url_cache[scheme_name] = entry["url"]
                return entry["url"]

        # Try partial match
        name_words = set(scheme_name.lower().split())
        best_match = None
        best_score = 0
        for entry in scheme_urls:
            slug_words = set(entry["slug"].lower().replace("-", " ").split())
            overlap = len(name_words & slug_words)
            if overlap > best_score:
                best_score = overlap
                best_match = entry["url"]

        result = best_match if best_score >= 2 else self.generate_application_link(scheme_name)
        self._scheme_url_cache[scheme_name] = result
        return result
