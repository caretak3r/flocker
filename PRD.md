# Flock Safety Camera Reconnaissance — PRD

## Problem Statement

Flock Safety deploys approximately 40,000 ALPR cameras (Falcon, Sparrow, Condor, Bravo, Raven) across 2,000+ US communities with no meaningful security posture. Fifty-one+ published CVEs document unlocked bootloaders, debug kernels, hardcoded universal credentials, cleartext LTE credential transmission, and EOL Android Things 8.1 firmware — yet Flock has shipped no patches since disclosure (November 2025). The hardware is mounted on public street poles accessible without tools. A 30-second physical exploit produces root shell. Every camera broadcasts uniquely identifiable Wi-Fi and BLE beacons that enable remote mapping of the entire deployment footprint.

The research community (GainSec, Ben Jordan, 404 Media, CEHRP, Ryan O'Horo) has done thorough vulnerability discovery. What does not exist is an operationalized, automated recon pipeline that any security researcher can run to:

- Map Flock camera deployments in any metro area without physical presence
- Track deployment changes over time (new cameras added, removed, relocated)
- Classify deployment patterns (intersection clusters vs. HOA entrance clusters vs. single-camera outliers)
- Automate APK analysis for continuous secret discovery across application versions
- Simulate the 30-second physical exploit without touching a live camera
- Visualize findings for reporting and analysis

## Solution

A Python CLI toolset (`flock`) that combines remote reconnaissance (WiGLE API, Shodan API, BLE wardriving field tool, APK decompile analysis) with local persistence (SQLite), spatial analysis (DBSCAN clustering), and change tracking. All research artifacts are documented in the project repo alongside the tooling.

## User Stories

1. As a security researcher, I want to query WiGLE for Flock SSIDs (FLCK-*, flock-*, FLOCK-*) by bounding box, so that I can map camera deployments without physical access
2. As a security researcher, I want to persist scan results to a local SQLite database, so that I can accumulate data across sessions and track changes over time
3. As a security researcher, I want to query Shodan for exposed Flock services (Collins admin ports, Condor RTSP streams), so that I can identify remotely-exploitable devices
4. As a security researcher, I want to export camera locations to GeoJSON, so that I can visualize deployments on kepler.gl / Leaflet / QGIS
5. As a security researcher, I want to cluster cameras by spatial proximity (DBSCAN with configurable radius), so that I can identify deployment patterns (intersections vs. HOAs vs. single-camera outliers)
6. As a security researcher, I want to run repeated WiGLE scans at configurable intervals (e.g., every 24h), so that I can detect new deployments and removed cameras over time
7. As a security researcher, I want to download and decompile the Collins Android APK (jadx), so that I can extract new API endpoints, secrets, and hardcoded credentials with each app version
8. As a security researcher, I want to scan decompiled APK sources against regex patterns for secrets (API keys, passwords, keystore creds, tokens), so that I can identify exposed credentials without manual grep
9. As a security researcher, I want to generate a text summary report from the DB (totals, recent scans, strongest signals, device type breakdown), so that I can share findings in a compact format
10. As a security researcher, I want to build and flash custom firmware to a test Falcon unit in a lab environment, so that I can reproduce the published physical exploits without risk of legal exposure
11. As a security researcher, I want to capture and analyze BLE advertisements from live cameras using an nRF52840 dongle, so that I can build an independent device identification method independent of WiGLE
12. As a security researcher, I want to infer device types from SSID naming patterns (Falcon vs. Condor vs. Bravo vs. Sparrow vs. Raven), so that the deployment map is enriched with device model data
13. As a security researcher, I want to search WiGLE by bounding box with optional SSID filter, so that I can run targeted regional surveys without pulling global results
14. As a security researcher, I want my research infrastructure to use OPSEC-hardened defaults (Tor, burners, Monero-paid VPS), so that I do not deanonymize myself during fieldwork
15. As a security researcher, I want to use the findings for publication, disclosure tracking, and community education, so that the security industry learns from Flock's failures

## Implementation Decisions

### Architecture
- Python 3.10+ CLI tool with modular subcommands (`init`, `wigle`, `shodan`, `list`, `export`, `stats`, `clusters`, `apk`, `track`)
- SQLite persistence via `~/.flock/flock.db` with WAL mode and four tables: `cameras`, `sightings`, `shodan_results`, `scan_sessions`
- Each scanner module wraps an external API (WiGLE REST, Shodan REST) with rate limiting and structured error handling

### API Contracts
- WiGLE scanner: authenticates via basic auth (`WIGLE_API_NAME`, `WIGLE_API_TOKEN`), queries `/api/v2/network/search` with SSID or bounding box params
- Shodan scanner: authenticates via API key (`SHODAN_API_KEY`), queries `shodan.search()` with port/service filters
- Each scan session is recorded in `scan_sessions` table with source, bounding box, result count, and status

### APK Analysis Pipeline
- Requires `jadx` (brew-installable) for decompilation
- Extracts `AndroidManifest.xml` for permissions, package name, version
- Scans decompiled sources against 14 regex patterns for secrets (API keys, passwords, tokens, endpoints, cert references)
- Results output as JSON or formatted text

### Spatial Clustering
- DBSCAN algorithm with haversine distance calculation
- Configurable epsilon (default 50m) and min-points (default 2)
- Outputs cluster centers, radii, member counts, device type breakdown
- Intended to distinguish intersection clusters (tight, 2-4 cameras) from HOA entrance clusters (tight, 4-8 cameras)

### Data Model
- Camera uniqueness: keyed on `(device_id, source)` from SSID
- Devices can be seen multiple times across scan sessions (sightings table)
- Device type inferred from SSID naming patterns on ingest

### OPSEC
- Recommendations document in `opsec.md` with Tails + burner hardware + Tor + Monero-paid VPS architecture
- The tooling itself does not enforce OPSEC — that is the operator's responsibility

## Testing Decisions

### Verification Gates
- All Python imports resolve in a fresh venv install (`pip install -e .`)
- Haversine distance function matches expected values (1° latitude ≈ 1112m)
- DBSCAN clustering correctly groups synthetic co-located points and isolates outliers
- CLI help output displays all 9 subcommands with correct argument signatures
- DB schema creates all 4 tables on `init`
- Empty-database edge cases (list, export, stats, clusters) produce clean output, not crashes

### Test Infrastructure
- Unit tests live in `tests/` using `unittest` / `pytest` (stdlib)
- No mocking framework needed — synthetic data fixtures for clustering tests
- Integration tests require real API keys (WiGLE/Shodan) — gated behind environment variable checks

### Prior Art
- Synthetic data + assertion pattern follows the `dbscan_cluster`/`haversine` inline verify block used during development

## Out of Scope

- Live device exploitation — this is a recon toolset, not an exploit framework
- Cellular IMSI catcher deployment — high legal risk, high hardware cost, already documented by GainSec
- Physical access attack hardware (BadUSB, Flipper Zero payloads) — documented in `attack-surface.md` but not automated
- Firmware reverse engineering beyond APK decompilation — requires test hardware
- Real-time alerting / push notifications — tracking is pull-based (interval polls)
- Web UI dashboard — export to GeoJSON and visualize in external tools
- Legal review or authorization — the operator is responsible for lawful use

## Further Notes

- All vulnerabilities described are already CVE-assigned and publicly disclosed by GainSec and CEHRP. This research synthesizes and operationalizes existing published work.
- GainSec's whitepaper, Ben Jordan's exploit walkthrough, 404 Media's investigation, and Ryan O'Horo's WiGLE mapping are the foundational sources. This project adds the automation layer.
- The landscape is moving: GainSec announced additional CVEs beyond the initial 11 in July 2026. The APK analysis pipeline enables continuous monitoring of each app version for newly exposed secrets.
- Flock's response to disclosures has been dilatory (no patches in ~8 months). The architecture decisions (EOL SoC + Android Things) make firmware fixes impossible without hardware replacement. This suggests the vulnerability surface will persist for years.
