# Flock Safety ALPR — Attack Surface Research

**Status:** Research compilation from public sources (GainSec, Ben Jordan, 404 Media, CVE database, WiGLE, FCC filings, teardown repos)
**Date:** 2026-07-25
**CVEs documented:** 50+ (CVE-2025-59402 through CVE-2025-59409, CVE-2025-47822-47824, others pending)
**Devices:** Falcon (ALPR), Sparrow (ALPR), Condor (AI multi-sensor), Bravo (edge compute), Raven (gunshot detection)

> This is a security research reference document. All vulnerabilities described have been publicly disclosed, CVE-assigned, and reported to the vendor. No novel research here — this is a synthesis of published work.

## Development verification

After installing the project dependencies, run the suite from the repository root. The suite
uses only Python's standard library and adds no test-only dependencies:

```bash
python3 -m unittest discover -s tests -v
```

Optional static checks, when the development tools are installed:

```bash
ruff check flock_tools tests
mypy flock_tools
```

## Devices

| Model | Type | SoC | OS | Known Vulnerabilities |
|-------|------|-----|----|----------------------|
| Falcon | ALPR camera | Snapdragon 624/625 | Android Things 8.1 (EOL) | Unlocked bootloader, debug kernel, hardcoded WiFi creds, ADB over TCP, no secure boot |
| Sparrow | ALPR camera | Snapdragon 624/625 | Android Things 8.1 (EOL) | Same as Falcon |
| Condor | AI multi-sensor | Snapdragon | Android | Live feed exposed to open internet (no auth), 63+ cameras publicly accessible |
| Bravo | Edge compute box | Thundercomm TurboX 6490 | Android | Secure Boot disabled, EDL/Firehose accessible, BadUSB attack surface |
| Raven | Gunshot detection | - | - | Debug shell exposed |

## Attack Surface Summary

```
5 attack vectors, each independently sufficient for full compromise:
├── Physical (30s): Button combo → WiFi AP → ADB → root
├── RF (proximity): Rogue WiFi AP with hardcoded SSID → MITM
├── RF (long-range): IMSI catcher / fake cell tower → LTE intercept
├── USB (physical): BadUSB → auto-exec payload → persistent backdoor
└── Network (remote): Condor open RTSP feeds, Collins API port 8080
```

## Key References

- GainSec white paper: https://gainsec.com/2025/11/05/formalizing-my-flock-safety-security-research/
- Ben Jordan demo: https://www.youtube.com/watch?v=... (40-min full exploit walkthrough)
- 404 Media coverage: https://www.404media.co/flock-exposed-its-ai-powered-cameras-to-the-internet-we-tracked-ourselves/
- Hardware teardown: https://github.com/nxpatterns/flockcamre
- CEHRP dissection: https://www.cehrp.org/dissection-of-flock-safety-camera/
- WiGLE mapping: https://www.ryanohoro.com/post/spotting-flock-safety-s-falcon-cameras
- CVE feed: https://feedly.com/cve/vendors/flocksafety
