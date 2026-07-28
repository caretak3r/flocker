# Attack Surface Documentation

## 1. Physical Access — 30-Second Root (Public, CVE-Assigned)

### Vector
Falcon/Sparrow cameras have a physical button on the back panel accessible from a public street pole (mounted ~7ft with hose clamps).

### Exploit Sequence (Ben Jordan, GainSec, verified by 404 Media)
```
1. Press button on back of camera 3×
2. Wait ~10s — camera creates open WiFi hotspot (SSID: FLCK-XXXXX)
3. Connect to hotspot from any device (laptop, phone, Flipper Zero)
4. Send ADB enable command to port 5555
5. `adb connect <camera-ip>:5555`
6. `adb root` → root shell
```

**Total time:** <30s (Jordan: "longest part is waiting for the hotspot to turn on")
**Tools required:** Device with WiFi + ADB ($0 marginal cost)
**Password:** Hardcoded, universal across all tested devices (`test_flck` — CVE-2025-59409)

### Post-Exploitation (root shell grants)
- Full filesystem access — all stored images (license plates, people, environment)
- Modify/delete evidence on device
- Install persistent malware (survives reboot — system partition writable)
- Clone device identity for spoofing
- Intercept/modify video streams in real-time
- Use device as botnet node (LTE backhaul, always-on, solar-powered)
- Extract WiFi credentials from nearby devices (honeypot)
- Disable camera / DoS

### Defensive Countermeasure (vendor)
None. Flock's response: "requires physical access and intimate knowledge of internal device hardware" — widely criticized as gaslighting since cameras are on public poles.

---

## 2. Rogue WiFi — No Physical Access Required (CVE-2025-59409)

### Vector
Cameras have hardcoded preferred WiFi network SSIDs in firmware. When LTE signal drops below threshold, the camera scans for these SSIDs and connects automatically.

### Exploit
```
1. Set up rogue access point with matching SSID (known from firmware analysis)
2. Camera detects weak/no LTE, scans for preferred networks, connects to yours
3. Camera sends credentials in cleartext over the WiFi connection
4. MITM capture via Wireshark → cleartext credentials extracted
5. Use credentials for backend API access
```

**Hardcoded SSID:** Known from GainSec firmware analysis (redacted in public writeups)
**Password for AP:** N/A — camera connects to open networks matching SSID
**Range:** Standard WiFi (~100m with outdoor antenna)
**Detection:** Camera probes for preferred SSIDs — visible in Wireshark as probe requests

---

## 3. IMSI Catcher / Fake Cell Tower (CVE-2025-59404)

### Vector
Cameras don't validate cellular tower authenticity. Standard IMSI catcher (Stingray, fake BTS) can intercept LTE traffic.

### Exploit
```
1. Deploy fake cell tower (YateBTS + USRP B210, ~$1500)
2. Camera connects to fake tower (stronger signal wins)
3. Intercept all LTE traffic from camera
4. Extract cleartext credentials from unencrypted traffic
5. Access backend APIs with extracted creds
```

**Notable:** GainSec documented this specifically — cameras transmit credentials in cleartext over LTE. Confirmed via pcap analysis.

---

## 4. Exposed USB — BadUSB / Rubber Ducky (CVE-Assigned)

### Vector
Falcon and Bravo devices have exposed USB-C ports with no physical protection. Devices accept USB connections without authentication and auto-execute HID devices.

### Exploit
```
1. Approach camera with pre-programmed BadUSB ($5-15)
2. Plug into exposed USB port
3. Device recognizes as keyboard, auto-executes payload
4. Payload enables ADB over WiFi → persistent backdoor via LTE
5. Walk away — malware phones home
```

**Total time on device:** <5s
**Use case:** No button pressing required, no hotspot waiting. Works on Bravo compute boxes that lack the physical button exploit.

---

## 5. Condor/API — Remote, No Physical Access (CVE-2025-59403)

### Vector
Condor cameras broadcast live footage to open internet. Collins app (com.flocksafety.android.collins) exposes admin API on port 8080 without authentication.

### Exploit
```
1. Identify Condor cameras via Shodan / Censys (port 8080, specific banner)
2. Access RTSP stream directly — no auth
3. OR hit port 8080 admin API — full camera control via unauthenticated endpoints
4. Live + archived footage accessible
```

**Scale:** 63+ Condor cameras documented by GainSec, locations published. 404 Media independently verified.

---

## 6. Firmware — Unlocked Bootloader + EDL (CVE-2025-59408, CVE-2025-59402)

### Vector
Falcon/Sparrow run Android Things 8.1 (EOL 2021, no security patches) with unlocked bootloader. Bravo ships with Secure Boot disabled and accepts default Firehose loader in EDL mode.

### Exploit
```
1. Physical access to device
2. Boot into EDL mode (Qualcomm emergency download — no auth by default on Bravo)
3. Flash arbitrary firmware via Firehose loader
4. OR: Boot custom recovery via unlocked bootloader
5. Full persistent compromise at firmware level
```

**Significance:** Even if Flock pushes OTA updates, firmware-level compromise persists. Bootloader cannot be re-locked without Flock's signing keys.

---

## 7. Hardcoded Secrets in APKs (CVE-2025-59405, CVE-2025-59406, CVE-2025-59407)

### Vector
Flock Android applications bundle secrets in cleartext in APK binaries — trivially extractable via decompilation.

### Secrets Found
```
- DataDog API key (cleartext) — CVE-2025-59405
- Auth0 OAuth client secret (cleartext) — CVE-2025-59406
- Java Keystore (flock_rye.bks) with password "flockhibiki17" — CVE-2025-59407
- Private key inside keystore
- AWS/Azure tokens
- ArcGIS API keys
```

### Impact
These grant backend API access, cloud resource access, and OAuth token generation capability.

---

## Attack Surface Matrix

| Vector | Physical Access? | Tools Cost | Time | Persistence | Detection Risk |
|--------|-----------------|------------|------|-------------|----------------|
| Button → ADB | Yes | $0 | 30s | Yes | Medium (visible) |
| Rogue WiFi | No (proximity) | $20-100 | Hours | No (while connected) | Low |
| IMSI Catcher | No (proximity) | $1500 | Setup | No (while intercepting) | Low |
| BadUSB | Yes | $15 | 5s | Yes | Low (fast) |
| Condor/API | No | $0 | Seconds | No | Low (remote) |
| EDL/Firehose | Yes | $0 | Minutes | Yes (permanent) | Medium |
| APK secrets | No | $0 | Hours | N/A | None |

The 30-second button exploit + BadUSB are the highest-impact per-effort. Rogue WiFi is the only zero-physical-access vector for Falcon/Sparrow. Condor/API is the only truly remote vector.
