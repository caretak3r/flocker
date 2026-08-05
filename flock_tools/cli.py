# flock_tools/cli.py
import argparse
import json
import logging
import os
import sys
import time

from . import db as db_mod
from .config import DATA_DIR
from .export import report as report_mod

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname).1s %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger(__name__)


def cmd_init(args):
    db_mod.init_db()
    path = db_mod.DB_PATH.resolve()
    print(f"db: {path}")


def cmd_scan_wigle(args):
    from .scanners.wigle import WiGLEScanner

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db_mod.init_db()

    scanner = WiGLEScanner()
    session_id = db_mod.start_scan("wigle", args.bbox)
    try:
        if args.bbox:
            parts = [float(x) for x in args.bbox.split(",")]
            count = scanner.scan_bbox_and_save(*parts, ssid_filter=args.ssid)
        elif args.ssid:
            count = scanner.scan_and_save(ssid=args.ssid)
        else:
            count = scanner.scan_and_save()
        db_mod.finish_scan(session_id, count)
        print(f"{count} sightings")
    except KeyboardInterrupt:
        db_mod.finish_scan(session_id, 0, status="interrupted")
        print("\ninterrupted")
        sys.exit(130)
    except Exception as e:
        db_mod.finish_scan(session_id, 0, status=f"failed: {e}")
        logger.error("scan failed: %s", e)
        sys.exit(1)


def cmd_scan_shodan(args):
    from .scanners.shodan import ShodanScanner

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db_mod.init_db()

    scanner = ShodanScanner()
    session_id = db_mod.start_scan("shodan", None)
    try:
        results = scanner.search_all_queries(port=args.port, country=args.country)
        for r in results:
            db_mod.upsert_shodan(r)
        db_mod.finish_scan(session_id, len(results))
        print(f"{len(results)} results")
    except Exception as e:
        db_mod.finish_scan(session_id, 0, status=f"failed: {e}")
        logger.error("shodan scan failed: %s", e)
        sys.exit(1)


def cmd_list(args):
    cameras = db_mod.get_cameras(source=args.source, limit=args.limit)
    if not cameras:
        print("no cameras — run `flock scan wigle` first")
        return
    for c in cameras:
        dtype = c.get("device_type") or "?"
        sig = c.get("signal") or "?"
        print(f"{c['device_id']:>20}  {c['ssid']:>16}  "
              f"({c['lat']:.4f}, {c['lon']:.4f})  "
              f"{sig:>4}dBm  {dtype:>8}  {c['source']:>6}")


def cmd_export(args):
    if args.format == "csv":
        from .export.report import export_csv
        export_csv(args.output, source=args.source)
        print(f"csv -> {args.output}")
    elif args.format == "geojson":
        from .export.report import export_geojson
        export_geojson(args.output, source=args.source)
        print(f"geojson -> {args.output}")
    else:
        report = report_mod.generate_report(args.output, source=args.source)
        if not args.output:
            print(report)


def cmd_stats(args):
    stats = db_mod.get_stats(source=args.source)
    print(f"total cameras: {stats['total_cameras']}")
    print(f"last 7d:       {stats['last_7_days']}")
    print("by type:")
    for dtype, count in sorted(stats["by_type"].items()):
        print(f"  {dtype or '?'}: {count}")

    scans = db_mod.get_recent_scans(5)
    if scans:
        print("recent scans:")
        for s in scans:
            print(f"  [{s['source']:>8}] {s['started'][:19]}  "
                  f"{s['results_count']} results  [{s['status']}]")


def cmd_apk(args):
    from .analyzers import apk as apk_mod

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    apk_path = None
    if args.url or os.getenv("FLOCK_APK_URL"):
        url = args.url or os.getenv("FLOCK_APK_URL")
        apk_path = DATA_DIR / "Collins.apk"
        logger.info("Downloading APK from %s", url)
        import requests
        resp = requests.get(url, timeout=120)
        resp.raise_for_status()
        apk_path.write_bytes(resp.content)
        logger.info("Saved APK (%d bytes)", len(resp.content))

    report = apk_mod.analyze(apk_path)

    print(json.dumps(report, indent=2) if args.json else format_apk_report(report))


def format_apk_report(report: dict) -> str:
    lines = []
    lines.append(f"Package:    {report.get('package', '?')}")
    lines.append(f"Version:    {report.get('version', '?')}")
    lines.append(f"Files:      {report.get('file_count', '?')}")
    lines.append(f"Secrets:    {report.get('secrets_found', 0)}")
    perm_count = report.get("permissions_count", 0)
    lines.append(f"Perms:      {perm_count} total, "
                 f"{len(report.get('sensitive_permissions', []))} sensitive")
    sens = report.get("sensitive_permissions", [])
    if sens:
        for p in sens[:10]:
            pname = p.split(".")[-1] if "." in p else p
            lines.append(f"  ! {pname}")
    sec = report.get("secrets", [])
    if sec:
        lines.append("")
        lines.append(f"Secrets ({len(sec)} found, showing first 30):")
        for s in sec[:30]:
            lines.append(f"  [{s['type']:>15}] {s['file']}:{s['line']}")
            lines.append(f"    <redacted> fingerprint={s['fingerprint']}")
            lines.append("")
    return "\n".join(lines)


def cmd_clusters(args):
    from .analyzers.clustering import cluster_summary

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db_mod.init_db()

    summary = cluster_summary(eps_m=args.eps, min_pts=args.min_pts, source=args.source)
    print(summary)


def cmd_track(args):
    from .scanners.wigle import WiGLEScanner

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db_mod.init_db()

    scanner = WiGLEScanner()
    interval = args.interval * 3600
    runs = args.count or 999999

    for i in range(runs):
        logger.info("track %d/%s", i + 1, args.count or "∞")
        session_id = db_mod.start_scan("track", None)
        try:
            results = scanner.search_all_flock()
            for r in results:
                db_mod.upsert_camera(r)
            db_mod.finish_scan(session_id, len(results))
            logger.info("  -> %d sightings", len(results))
        except Exception as e:
            db_mod.finish_scan(session_id, 0, status=f"failed: {e}")
            logger.error("track run failed: %s", e)
        if i < runs - 1:
            time.sleep(interval)

    print("tracking complete")


def main():
    parser = argparse.ArgumentParser(prog="flock")
    parser.add_argument("--debug", action="store_true")

    sub = parser.add_subparsers(dest="command", required=True)

    # init
    sub.add_parser("init")

    # scan wigle
    p_wi = sub.add_parser("wigle", help="Scan WiGLE for Flock SSIDs")
    p_wi.add_argument("--ssid", default=None)
    p_wi.add_argument("--bbox", default=None,
                       help="lat1,lon1,lat2,lon2")

    # scan shodan
    p_sh = sub.add_parser("shodan", help="Scan Shodan for Flock services")
    p_sh.add_argument("--port", type=int, default=8080)
    p_sh.add_argument("--country", default=None)

    # list
    p_ls = sub.add_parser("list", help="List known cameras")
    p_ls.add_argument("--source", default=None)
    p_ls.add_argument("--limit", type=int, default=100)

    # export
    p_ex = sub.add_parser("export", help="Export camera data")
    p_ex.add_argument("format", choices=["csv", "geojson", "report"])
    p_ex.add_argument("output", nargs="?", default=None,
                       help="Output path (default: stdout for report)")
    p_ex.add_argument("--source", default=None)

    # stats
    p_st = sub.add_parser("stats", help="Database stats")
    p_st.add_argument("--source", default=None)

    # clusters
    p_cl = sub.add_parser("clusters", help="Spatial clustering analysis")
    p_cl.add_argument("--eps", type=float, default=50,
                       help="Cluster radius in meters (default: 50)")
    p_cl.add_argument("--min-pts", type=int, default=2,
                       help="Min points per cluster (default: 2)")
    p_cl.add_argument("--source", default=None)

    # apk
    p_apk = sub.add_parser("apk", help="Analyze Collins APK")
    p_apk.add_argument("--url", default=None,
                        help="APK download URL")
    p_apk.add_argument("--json", action="store_true",
                        help="Output raw JSON")

    # track
    p_tr = sub.add_parser("track", help="Repeated WiGLE scans")
    p_tr.add_argument("--interval", type=float, default=24,
                       help="Hours between scans")
    p_tr.add_argument("--count", type=int, default=None,
                       help="Number of runs (default: infinite)")

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    match args.command:
        case "init":
            cmd_init(args)
        case "wigle":
            cmd_scan_wigle(args)
        case "shodan":
            cmd_scan_shodan(args)
        case "list":
            cmd_list(args)
        case "export":
            cmd_export(args)
        case "stats":
            cmd_stats(args)
        case "clusters":
            cmd_clusters(args)
        case "apk":
            cmd_apk(args)
        case "track":
            cmd_track(args)


if __name__ == "__main__":
    main()
