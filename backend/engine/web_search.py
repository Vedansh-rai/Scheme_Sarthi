"""
Web Search Fallback for SchemeSarthi.
Uses DuckDuckGo HTML search (no API key required) to fetch
real-time information when the local database lacks answers.
"""

import logging
import re
from urllib.parse import quote_plus
from typing import List, Dict

import httpx

logger = logging.getLogger(__name__)

# Timeout for external HTTP calls (seconds)
_TIMEOUT = 8


def web_search(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """
    Perform a web search using DuckDuckGo HTML.
    Returns list of dicts: [{"title": ..., "snippet": ..., "url": ...}, ...]
    """
    results = []
    try:
        # Use DuckDuckGo HTML (lite) endpoint — no JS needed
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        }
        resp = httpx.get(url, headers=headers, timeout=_TIMEOUT, follow_redirects=True)
        resp.raise_for_status()
        html = resp.text

        # Parse results from the HTML using regex (avoids BeautifulSoup dep)
        # Each result is inside a <div class="result ..."> block
        blocks = re.findall(
            r'<a rel="nofollow" class="result__a" href="([^"]*)"[^>]*>(.*?)</a>'
            r'.*?<a class="result__snippet"[^>]*>(.*?)</a>',
            html,
            re.DOTALL,
        )

        for link, title, snippet in blocks[:max_results]:
            # Clean HTML tags from title and snippet
            clean_title = re.sub(r"<[^>]+>", "", title).strip()
            clean_snippet = re.sub(r"<[^>]+>", "", snippet).strip()
            if clean_title and clean_snippet:
                results.append({
                    "title": clean_title,
                    "snippet": clean_snippet,
                    "url": link,
                })

        logger.info("Web search for '%s' returned %d results", query, len(results))

    except Exception as e:
        logger.warning("Web search failed for '%s': %s", query, e)

    return results


def search_government_schemes(query: str) -> List[Dict[str, str]]:
    """Search specifically for Indian government scheme information."""
    enhanced_query = f"{query} Indian government scheme eligibility apply site:gov.in OR site:myscheme.gov.in"
    return web_search(enhanced_query, max_results=5)


def format_web_results_for_llm(results: List[Dict[str, str]]) -> str:
    """Format web search results into a text block for LLM context."""
    if not results:
        return ""

    lines = ["Web Search Results (use these for additional context):"]
    for i, r in enumerate(results, 1):
        lines.append(f"\n{i}. {r['title']}")
        lines.append(f"   {r['snippet']}")
        lines.append(f"   Source: {r['url']}")

    return "\n".join(lines)
