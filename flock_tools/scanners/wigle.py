import os
import json
import logging
from typing import Optional

from .base import BaseScanner
from ..models import CameraSighting
from .. import db as db_mod

logger = logging.getLogger(__name__)

WIGLE_API = "https://api.wigle.net/api/v2"
PAGE_SIZE = 100


def infer_device_type(ssid: str) -> str:
    upper = ssid.upper()
    for device_type in ("condor", "bravo", "raven", "sparrow"):
        if device_type.upper() in upper:
            return device_type
    return "falcon"


def _parse_sighting(net: dict, source: str) -> CameraSighting:
    ssid = net.get("ssid", "")
    return CameraSighting(
        ssid=ssid,
        bssid=net.get("netid", ""),
        lat=net.get("trilat", 0.0),
        lon=net.get("trilong", 0.0),
        signal=net.get("signal", None),
        channel=net.get("channel", None),
        encryption=net.get("encryption", None),
        source=source,
        device_type=infer_device_type(ssid),
        raw_data=json.dumps(net),
    )


class WiGLEScanner(BaseScanner):
    source = "wigle"

    def __init__(self, api_name: Optional[str] = None, api_token: Optional[str] = None):
        super().__init__(rate_limit=1.0, max_retries=3)
        self.api_name = api_name or os.getenv("WIGLE_API_NAME", "")
        self.api_token = api_token or os.getenv("WIGLE_API_TOKEN", "")
        if not self.api_name or not self.api_token:
            raise ValueError(
                "WiGLE credentials required. Set WIGLE_API_NAME and WIGLE_API_TOKEN "  # noqa: E501
                "env vars or pass api_name/api_token."
            )

    def _search_paginated(self, params: dict) -> list[CameraSighting]:
        results = []
        page_start = 0

        while True:
            params["start"] = page_start
            params["pageend"] = page_start + PAGE_SIZE

            resp = self._request(
                "GET", f"{WIGLE_API}/network/search",
                auth=(self.api_name, self.api_token),
                params=params,
                timeout=30,
            )
            data = resp.json()

            for net in data.get("results", []):
                results.append(_parse_sighting(net, self.source))

            total = data.get("totalResults", 0)
            logger.debug(
                "  wigle page start=%d  got=%d  total=%d",
                page_start, len(data.get("results", [])), total,
            )

            if len(data.get("results", [])) < PAGE_SIZE:
                break
            if total > 0 and len(results) >= total:
                break

            page_start += PAGE_SIZE

        return results

    def search(self, ssid: Optional[str] = None, **kwargs) -> list[CameraSighting]:
        return self.search_ssid(ssid, **kwargs) if ssid else self.search_all_flock(**kwargs)

    def search_ssid(self, ssid: str, **kwargs) -> list[CameraSighting]:
        params = {"ssid": ssid, **kwargs}
        return self._search_paginated(params)

    def search_bbox(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float,
        ssid_filter: Optional[str] = None,
    ) -> list[CameraSighting]:
        params: dict[str, object] = {
            "latrange1": lat1, "latrange2": lat2,
            "lonrange1": lon1, "lonrange2": lon2,
        }
        if ssid_filter:
            params["ssid"] = ssid_filter
        return self._search_paginated(params)

    def search_all_flock(self, **kwargs) -> list[CameraSighting]:
        seen = set()
        all_results = []

        for ssid_pattern in ["FLCK", "flock", "FLOCK"]:
            results = self.search_ssid(ssid_pattern, **kwargs)
            for r in results:
                key = (r.bssid, r.ssid)
                if key not in seen:
                    seen.add(key)
                    all_results.append(r)
            logger.info("SSID pattern %s: %d results", ssid_pattern, len(results))

        return all_results

    def scan_and_save(self, ssid: Optional[str] = None) -> int:
        results = self.search(ssid=ssid)
        for r in results:
            db_mod.upsert_camera(r)
        return len(results)

    def scan_bbox_and_save(
        self, lat1: float, lon1: float, lat2: float, lon2: float,
        ssid_filter: Optional[str] = None,
    ) -> int:
        results = self.search_bbox(lat1, lon1, lat2, lon2, ssid_filter)
        for r in results:
            db_mod.upsert_camera(r)
        return len(results)

    @staticmethod
    def _infer_device_types():
        conn = db_mod.get_conn()
        rows = conn.execute(
            "SELECT device_id, ssid FROM cameras WHERE device_type IS NULL AND source = 'wigle'"  # noqa: E501
        ).fetchall()
        for device_id, ssid in rows:
            dtype = infer_device_type(ssid)
            conn.execute(
                "UPDATE cameras SET device_type = ? WHERE device_id = ? AND source = 'wigle'",  # noqa: E501
                (dtype, device_id),
            )
        conn.commit()
        conn.close()
