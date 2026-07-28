import os
import json
import logging
from typing import Optional
from urllib.parse import urlencode

import requests

from .base import BaseScanner
from ..models import CameraSighting
from .. import db as db_mod

logger = logging.getLogger(__name__)

WIGLE_API = "https://api.wigle.net/api/v2"


class WiGLEScanner(BaseScanner):
    source = "wigle"

    def __init__(self, api_name: Optional[str] = None, api_token: Optional[str] = None):
        super().__init__(rate_limit=1.0)
        self.api_name = api_name or os.getenv("WIGLE_API_NAME", "")
        self.api_token = api_token or os.getenv("WIGLE_API_TOKEN", "")
        if not self.api_name or not self.api_token:
            raise ValueError(
                "WiGLE credentials required. Set WIGLE_API_NAME and WIGLE_API_TOKEN "
                "env vars or pass api_name/api_token."
            )

    def _get(self, path: str, params: dict) -> dict:
        self._throttle()
        url = f"{WIGLE_API}{path}?{urlencode(params)}"
        resp = requests.get(url, auth=(self.api_name, self.api_token), timeout=30)
        resp.raise_for_status()
        return resp.json()

    def search_ssid(self, ssid: str, **kwargs) -> list[CameraSighting]:
        params = {"ssid": ssid, **kwargs}
        data = self._get("/network/search", params)
        results = []

        for net in data.get("results", []):
            s = CameraSighting(
                ssid=net.get("ssid", ssid),
                bssid=net.get("netid", ""),
                lat=net.get("trilat", 0.0),
                lon=net.get("trilong", 0.0),
                signal=net.get("signal", None),
                channel=net.get("channel", None),
                encryption=net.get("encryption", None),
                source=self.source,
                raw_data=json.dumps(net),
            )
            results.append(s)

        return results

    def search_bbox(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float,
        ssid_filter: Optional[str] = None,
    ) -> list[CameraSighting]:
        params = {
            "latrange1": lat1, "latrange2": lat2,
            "lonrange1": lon1, "lonrange2": lon2,
        }
        if ssid_filter:
            params["ssid"] = ssid_filter

        data = self._get("/network/search", params)
        results = []

        for net in data.get("results", []):
            s = CameraSighting(
                ssid=net.get("ssid", ""),
                bssid=net.get("netid", ""),
                lat=net.get("trilat", 0.0),
                lon=net.get("trilong", 0.0),
                signal=net.get("signal", None),
                channel=net.get("channel", None),
                encryption=net.get("encryption", None),
                source=self.source,
                raw_data=json.dumps(net),
            )
            results.append(s)

        return results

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
        if ssid:
            results = self.search_ssid(ssid)
        else:
            results = self.search_all_flock()

        for r in results:
            db_mod.upsert_camera(r)

        if results:
            # Infer device types based on naming patterns
            self._infer_device_types()

        return len(results)

    def scan_bbox_and_save(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float,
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
            "SELECT device_id, ssid FROM cameras WHERE device_type IS NULL AND source = 'wigle'"
        ).fetchall()
        for device_id, ssid in rows:
            dtype = "falcon"
            upper = ssid.upper()
            if "CONDOR" in upper:
                dtype = "condor"
            elif "BRAVO" in upper:
                dtype = "bravo"
            elif "RAVEN" in upper:
                dtype = "raven"
            elif "SPARROW" in upper:
                dtype = "sparrow"
            conn.execute(
                "UPDATE cameras SET device_type = ? WHERE device_id = ? AND source = 'wigle'",
                (dtype, device_id),
            )
        conn.commit()
        conn.close()
