import os
import re
import json
import hashlib
import logging
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

SECRET_PATTERNS = [
    (re.compile(r'["\'](?P<key>[A-Za-z0-9_-]{20,64})["\']', re.MULTILINE), "potential_key"),
    (re.compile(r'(?i)(api[_-]?key|api[_-]?secret|auth[_-]?token|bearer)\s*[:=]\s*["\']([A-Za-z0-9_\-\.=]{16,})["\']'), "named_secret"),
    (re.compile(r'(?i)(password|pwd|passwd|secret)\s*[:=]\s*["\']([^"\']{4,})["\']'), "password"),
    (re.compile(r'(?i)(aws_access_key_id|aws_secret_access_key)\s*[:=]\s*["\']([^"\']{16,})["\']'), "aws_cred"),
    (re.compile(r'(?i)(datadog|dd_api_key|dd_app_key)\s*[:=]\s*["\']([^"\']{20,})["\']'), "datadog_key"),
    (re.compile(r'(?i)(auth0|oauth)[_-]?(client[_-]?id|client[_-]?secret|domain)\s*[:=]\s*["\']([^"\']{10,})["\']'), "auth0_cred"),
    (re.compile(r'(?i)(keystore[_-]?password|truststore[_-]?password|key[_-]?store[_-]?password)\s*[:=]\s*["\']([^"\']{4,})["\']'), "keystore_pw"),
    (re.compile(r'(?i)(https?://[a-z0-9.-]+(?:amazonaws\.com|cloudfront\.net))'), "aws_endpoint"),
    (re.compile(r'(?i)(https?://[a-z0-9.-]*datadoghq\.com[^\s"\'<>]*)'), "datadog_endpoint"),
    (re.compile(r'(?i)(https?://[a-z0-9.-]*auth0\.com[^\s"\'<>]*)'), "auth0_endpoint"),
    (re.compile(r'(?i)(https?://[a-z0-9.-]*flocksafety\.com[^\s"\'<>]*)'), "flock_endpoint"),
    (re.compile(r'(?i)(https?://[a-z0-9.-]*arcgis\.com[^\s"\'<>]*)'), "arcgis_endpoint"),
    (re.compile(r'https?://\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'), "ip_endpoint"),
    (re.compile(r'(?i)(let\s+encrypt|ssl_cert|tls_cert)\s*[:=]\s*["\']([^"\']{10,})["\']'), "cert_ref"),
]


def find_apk() -> Optional[Path]:
    paths = [
        Path.home() / "Downloads" / "Collins.apk",
        Path.cwd() / "Collins.apk",
        Path.cwd() / "apk" / "Collins.apk",
        Path.cwd() / "Collins-*.apk",
    ]
    for p in paths:
        expanded = list(Path.cwd().glob("Collins-*.apk")) if "*" in str(p) else [p]
        for ep in expanded:
            if ep.exists():
                return ep
    return None


def download_apk(output: Path, source_url: Optional[str] = None, max_retries: int = 3) -> Optional[Path]:
    import requests as req_lib
    url = source_url or os.getenv("FLOCK_APK_URL")
    if not url:
        logger.warning("No APK URL. Set FLOCK_APK_URL env or pass --url")
        return None

    logger.info("Downloading APK from %s", url)
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = req_lib.get(url, timeout=120)
            resp.raise_for_status()
            output.write_bytes(resp.content)
            logger.info("APK saved to %s (%d bytes)", output, len(resp.content))
            return output
        except (req_lib.ConnectionError, req_lib.Timeout, req_lib.HTTPError) as e:
            last_err = e
            if attempt < max_retries:
                wait = 2 ** attempt
                logger.warning("Download failed (attempt %d/%d): %s — retrying in %ds",
                               attempt, max_retries, e, wait)
                import time
                time.sleep(wait)
            else:
                raise RuntimeError(f"APK download failed after {max_retries} attempts: {last_err}")
    return None


def decompile(apk_path: Path, out_dir: Optional[Path] = None) -> Path:
    if out_dir is None:
        out_dir = Path(tempfile.mkdtemp(prefix="flock-apk-"))

    logger.info("Decompiling %s -> %s", apk_path, out_dir)
    result = subprocess.run(
        ["jadx", "--deobf", "--show-bad-code",
         "-d", str(out_dir), str(apk_path)],
        capture_output=True, text=True, timeout=300,
    )
    if result.returncode != 0:
        logger.error("jadx failed: %s", result.stderr[:500])
        raise RuntimeError(f"jadx failed: {result.stderr[:200]}")

    logger.info("Decompile complete: %d files", count_files(out_dir))
    return out_dir


def count_files(directory: Path) -> int:
    return sum(1 for _ in directory.rglob("*") if _.is_file())


def scan_for_secrets(source_dir: Path) -> list[dict]:
    findings = []

    # Scan all Java/Kotlin sources + resources
    extensions = (".java", ".kt", ".xml", ".json", ".properties", ".yml", ".yaml", ".txt")

    for fpath in source_dir.rglob("*"):
        if not fpath.is_file() or fpath.suffix not in extensions:
            continue

        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        rel = fpath.relative_to(source_dir)

        # Skip generated/minified files
        if any(p in str(rel).lower() for p in ["/r$", "/buildconfig", "/databinding"]):
            continue

        for pattern, label in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                line_num = text[:match.start()].count("\n") + 1
                fingerprint = hashlib.sha256(
                    match.group(0).encode("utf-8")
                ).hexdigest()[:12]
                findings.append({
                    "file": str(rel),
                    "line": line_num,
                    "type": label,
                    "fingerprint": fingerprint,
                    "preview": "<redacted>",
                })

    return findings


def scan_manifest(source_dir: Path) -> dict:
    manifest_path = source_dir / "resources" / "AndroidManifest.xml"
    if not manifest_path.exists():
        manifest_path = source_dir / "AndroidManifest.xml"
    if not manifest_path.exists():
        discovered = next(source_dir.rglob("AndroidManifest.xml"), None)
        if discovered is None:
            return {}
        manifest_path = discovered

    text = manifest_path.read_text(encoding="utf-8", errors="replace")

    info = {}
    pkg = re.search(r'package="([^"]+)"', text)
    if pkg:
        info["package"] = pkg.group(1)

    version = re.search(r'android:versionName="([^"]+)"', text)
    if version:
        info["version"] = version.group(1)

    # Permissions
    perms = re.findall(r'android:name="(android\.permission\.[^"]+)"', text)
    info["permissions"] = perms

    # Activities
    activities = re.findall(r'android:name="([^"]+)"', text)
    info["activities"] = activities

    return info


def analyze(apk_path: Optional[Path] = None) -> dict:
    if apk_path is None:
        apk_path = find_apk()
    if apk_path is None:
        logger.error("No APK found. Download one or place in current dir.")
        return {}

    out_dir = decompile(apk_path)

    manifest = scan_manifest(out_dir)

    secrets = scan_for_secrets(out_dir)
    unique_secrets = {}
    for s in secrets:
        key = (s["file"], s["type"], s["fingerprint"])
        if key not in unique_secrets:
            unique_secrets[key] = s
    secrets = list(unique_secrets.values())

    # Sensitive permissions
    sensitive = [p for p in manifest.get("permissions", [])
                 if any(k in p.lower() for k in ["camera", "location", "internet",
                                                  "access_wifi", "bluetooth",
                                                  "record_audio", "read_external"])]

    report = {
        "package": manifest.get("package", "?"),
        "version": manifest.get("version", "?"),
        "permissions_count": len(manifest.get("permissions", [])),
        "sensitive_permissions": sensitive,
        "secrets_found": len(secrets),
        "secrets": secrets[:50],
        "file_count": count_files(out_dir),
    }

    # Cleanup temp
    shutil.rmtree(out_dir, ignore_errors=True)

    return report


def cmd_analyze(args):
    if args.url:
        apk_path = Path("Collins.apk")
        download_apk(apk_path, args.url)
    else:
        apk_path = find_apk()

    if not apk_path:
        print("No APK found. Pass --url or place Collins.apk in current dir.")
        return

    report = analyze(apk_path)
    print(json.dumps(report, indent=2))
