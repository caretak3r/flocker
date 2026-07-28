from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional
import json


def _now():
    return datetime.utcnow()


@dataclass
class CameraSighting:
    ssid: str
    bssid: str
    lat: float
    lon: float
    source: str
    signal: Optional[float] = None
    channel: Optional[int] = None
    encryption: Optional[str] = None
    first_seen: datetime = field(default_factory=_now)
    last_seen: datetime = field(default_factory=_now)
    device_type: Optional[str] = None
    raw_data: Optional[str] = None

    @property
    def device_id(self) -> str:
        parts = self.ssid.split("-")
        return parts[-1] if len(parts) > 1 else self.bssid


@dataclass
class ShodanResult:
    ip: str
    port: int
    transport: str
    lat: float
    lon: float
    hostnames: list[str] = field(default_factory=list)
    org: Optional[str] = None
    data: Optional[str] = None
    timestamp: datetime = field(default_factory=_now)
    source: str = "shodan"


@dataclass
class ScanSession:
    source: str
    bounding_box: Optional[str]
    started: datetime = field(default_factory=_now)
    completed: Optional[datetime] = None
    results_count: int = 0
    status: str = "running"
