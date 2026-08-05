import csv
import json
import logging
from typing import Optional

from .. import db as db_mod

logger = logging.getLogger(__name__)


def export_csv(path: str, source: Optional[str] = None):
    cameras = db_mod.get_cameras(source=source, limit=100_000)
    if not cameras:
        logger.warning("No cameras to export")
        return

    keys = ["device_id", "ssid", "bssid", "lat", "lon", "signal",
            "channel", "encryption", "source", "device_type",
            "first_seen", "last_seen"]

    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for c in cameras:
            w.writerow({k: c.get(k, "") for k in keys})

    logger.info("Exported %d cameras to %s", len(cameras), path)


def export_geojson(path: str, source: Optional[str] = None):
    cameras = db_mod.get_cameras(source=source, limit=100_000)
    features = []

    for c in cameras:
        lat, lon = c.get("lat"), c.get("lon")
        if lat is None or lon is None:
            continue
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "device_id": c.get("device_id"),
                "ssid": c.get("ssid"),
                "device_type": c.get("device_type"),
                "source": c.get("source"),
                "signal": c.get("signal"),
                "last_seen": c.get("last_seen"),
            },
        })

    geojson = {"type": "FeatureCollection", "features": features}

    with open(path, "w") as f:
        json.dump(geojson, f, indent=2)

    logger.info("Exported %d features to %s", len(features), path)


def generate_report(path: Optional[str] = None, source: Optional[str] = None) -> str:
    stats = db_mod.get_stats(source=source)
    scans = db_mod.get_recent_scans(20)
    cameras = db_mod.get_cameras(source=source, limit=5000)

    lines = []
    lines.append("=" * 60)
    lines.append("Flock Camera Reconnaissance Report")
    lines.append("=" * 60)
    lines.append("")
    lines.append(f"Total cameras in DB:   {stats['total_cameras']}")
    lines.append(f"Last 7 days new:       {stats['last_7_days']}")
    lines.append("")
    lines.append("By type:")
    for dtype, count in sorted(stats["by_type"].items()):
        lines.append(f"  {dtype or 'unknown'}: {count}")
    lines.append("")
    lines.append("Recent scans:")
    for s in scans[:10]:
        lines.append(f"  [{s['source']:>8}] {s['started'][:19]}  "
                      f"{s['results_count']} results  [{s['status']}]")

    # Sample top signal
    lines.append("")
    lines.append("Strongest signals:")
    sorted_cam = sorted(cameras, key=lambda c: c.get("signal") or -999, reverse=True)
    for c in sorted_cam[:10]:
        sig = c.get('signal')
        sig_str = f"{sig:>4}" if sig is not None else "   ?"
        dtype = c.get('device_type') or '?'
        lines.append(f"  {c['device_id']:>20}  {c['ssid']:>16}  "
                      f"({c['lat']:.4f}, {c['lon']:.4f})  "
                      f"{sig_str} dBm  {dtype}")

    report = "\n".join(lines)

    if path:
        with open(path, "w") as f:
            f.write(report)
        logger.info("Report written to %s", path)

    return report
