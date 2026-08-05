import os
import logging
import re
from typing import Optional

from .base import BaseScanner
from ..models import ShodanResult

logger = logging.getLogger(__name__)

FLOCK_QUERIES = [
    "port:8080 'flock'",
    "'Flock Safety' RTSP",
    "Flock-Camera",
    "FlockALPR",
    "Condor-RTSP",
]


def _constrain_query(query: str, port: int, country: Optional[str]) -> str:
    query = re.sub(r"\bport:\d+\b", "", query).strip()
    constrained = f"{query} port:{port}"
    if country:
        constrained += f" country:{country}"
    return constrained


class ShodanScanner(BaseScanner):
    source = "shodan"

    def __init__(self, api_key: Optional[str] = None):
        super().__init__(rate_limit=1.5, max_retries=3)
        import shodan

        key = api_key or os.getenv("SHODAN_API_KEY", "")
        if not key:
            raise ValueError("SHODAN_API_KEY env var required")
        self.api = shodan.Shodan(key)
        self._api_error = shodan.exception.APIError

    def search(self, query: Optional[str] = None,
               port: int = 8080,
               country: Optional[str] = None,
               max_pages: int = 5) -> list[ShodanResult]:
        if not query:
            query = f"port:{port}"
            if country:
                query += f" country:{country}"

        logger.info("Shodan query: %s", query)
        results = []
        page = 1
        first_total = 0

        while page <= max_pages:
            self._throttle()
            try:
                data = self.api.search(query, page=page)
            except self._api_error as e:
                logger.warning("Shodan API error on page %d: %s", page, e)
                break

            for svc in data.get("matches", []):
                r = ShodanResult(
                    ip=svc.get("ip_str", ""),
                    port=svc.get("port", port),
                    transport=svc.get("transport", ""),
                    lat=svc.get("location", {}).get("latitude", 0.0),
                    lon=svc.get("location", {}).get("longitude", 0.0),
                    hostnames=svc.get("hostnames", []),
                    org=svc.get("org", ""),
                    data=svc.get("data", "")[:2000],
                )
                results.append(r)

            total = data.get("total", 0)
            if page == 1:
                first_total = total

            logger.info("  page %d: %d results (total: %d)",
                        page, len(data.get("matches", [])), total)

            if len(data.get("matches", [])) < 100:
                break
            page += 1

        if first_total > len(results):
            logger.warning(
                "Shodan result truncated: %d total, fetched %d (max_pages=%d)",
                first_total, len(results), max_pages,
            )

        return results

    def search_all_queries(self, port: int = 8080,
                           country: Optional[str] = None) -> list[ShodanResult]:
        seen = set()
        all_results = []

        for query in FLOCK_QUERIES:
            results = self.search(query=_constrain_query(query, port, country))
            for r in results:
                key = (r.ip, r.port)
                if key not in seen:
                    seen.add(key)
                    all_results.append(r)

        return all_results
