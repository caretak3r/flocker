# Wardriving Methodology

## Objective
Identify, locate, and catalog Flock camera deployments via their wireless emissions (WiFi, BLE, cellular) without physical interaction.

## Why It Works

Every Flock camera broadcasts uniquely identifiable wireless beacons:

| Wireless Type | Identifier | Notes |
|---------------|-----------|-------|
| WiFi (hotspot) | SSID: `FLCK-XXXXX` | Appears when triggered via button or during boot |
| WiFi (probe) | Probe requests for hardcoded SSIDs | Camera scans for preferred networks constantly |
| BLE | Specific BLE advertisement patterns | Always-on, unique per device |
| Cellular | IMEI/IMSI in LTE attach | Captured by IMSI catcher |

Source: Ryan O'Horo WiGLE mapping, GainSec firmware analysis, CEHRP device teardown.

## WiGLE Methodology

WiGLE.net is the primary approach — Flock cameras transmit WiFi beacons that get picked up by any passing phone with WiFi scanning enabled (Wardriving-as-a-Service).

### Automated API Method
```
REQUIREMENTS:
- WiGLE.net API key (free, basic)
- python3 + requests
- Lat/lon bounding box for target area

PROCEDURE:
1. Query WiGLE API with SSID filter `FLCK` + `flock` + hardcoded probe SSIDs
2. Parse results for `FLCK-*` SSIDs
3. Cross-reference with known Flock deployment patterns:
   - Mounted at ~7ft on street poles
   - Typically at intersections
   - Solar panel on top of camera
4. Export location data to KML/GeoJSON
5. Ground-truth via street view / drive-by

WI GLE QUERY PARAMETERS:
ssid=FLCK        # Matches FLCK-XXXXX hotspot SSIDs
ssid=flock       # Some variants use 'flock' prefix
ssid=<redacted>  # Hardcoded probe SSIDs from firmware
```

### Ryan O'Horo's Published Findings
- Mapped ~18,000 Flock cameras globally via WiGLE
- Published methodology at https://www.ryanohoro.com/post/spotting-flock-safety-s-falcon-cameras
- SSID patterns cluster: certain sub-prefixes appear per region (likely device batch identifiers)
- Temporal data shows camera density growth over time per region

### Self-Wardriving

For targeted regional surveys (not global-scale):
```
SETUP:
1. Phone with WiFi scanning app (WiFi Analyzer, Wigle WiFi)
2. Drive/cycle/walk target route
3. Log every FLCK-* SSID + GPS coordinate + signal strength
4. Upload to WiGLE or keep local DB

DIFFICULTIES:
- Hotspot only activates on boot or button press
- Passive probe requests are intermittent, lower power
- BLE range is short (~30m)
```

## BLE Beacon Mapping

Flock cameras broadcast BLE advertisements with specific UUID/pattern. Captured during GainSec's teardown.

```
EQUIPMENT:
- Bluetooth adapter (nRF52840 dongle, internal BT)
- Wireshark + BLE sniffer OR `btmon`
- Android with nRF Connect app

CAPTURE:
1. Approach camera within ~30m
2. Scan for BLE advertisements
3. Filter by manufacturer-specific data / UUID pattern
4. Log MAC, RSSI, advertised data, timestamp
5. Cross-reference with WiFi for confirmation

IDENTIFICATION:
- BLE packet contains device-specific identifier
- Pattern consistent across Falcon/Sparrow family
- Can map individual devices even without hotspot active
```

## Shodan / Censys (Condor + Backend)

Condor cameras and Collins admin interfaces listen on public IPs:

```
QUERIES:
- port:8080 "flock" → Collins admin panels
- "Flock Safety" OR "Flock" + RTSP → exposed Condor streams
- region + "Flock" → Geo-filtered

GRANULARITY:
- Shodan captures ~63 Condor cameras (GainSec)
- Public RTSP streams visible without auth
- Admin API (port 8080) provides full control
```

## Infrared / Visual ID

If drive-by RF scanning isn't enough, visual confirmation helps:

```
VISUAL IDENTIFIERS:
- Cylindrical camera body (white/gray)
- Solar panel mounted above
- Opaque lens housing for ALPR
- Hose clamps on street pole at ~7ft
- "Flock Safety" branding or fade to "FS"

INFRARED:
- Cameras have IR illuminators for night ALPR
- Visible through phone camera at night (purple glow)
- Goes double for Raven (gunshot) units
```

## Data Schema

Store per-camera finding in structured format:

```yaml
camera_id: FLCK-A1B2C
lat: 33.7701
lon: -84.3927
address: "Intersection of Marietta St NW & Centennial Olympic Park Dr"
method: wigle_api
ssid: FLCK-A1B2C
first_seen: 2025-01-15
last_seen: 2025-11-20
signal_strength: -72 dBm
confirmed_visual: false
device_type: falcon
notes: "Downtown Atlanta, pole-mounted, solar panel present"
```

## Source Attribution

- Ryan O'Horo WiGLE methodology: https://www.ryanohoro.com/post/spotting-flock-safety-s-falcon-cameras
- GainSec SSID + BLE analysis: https://gainsec.com/2025/11/05/formalizing-my-flock-safety-security-research/
- 404 Media Shodan survey: https://www.404media.co/flock-exposed-its-ai-powered-cameras-to-the-internet-we-tracked-ourselves/
- CEHRP RF teardown: https://www.cehrp.org/dissection-of-flock-safety-camera/
