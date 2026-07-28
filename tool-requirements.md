# Tool Requirements

## Core Toolstack

### ADB (Android Debug Bridge)
```
Required for: 30-second physical exploit
Available: part of Android platform-tools
Usage: adb connect <ip>:5555 → adb root → adb shell
Notes: Wireless ADB enable command must be sent to port 5555 before connecting
```

### WiFi Tools
```
Tool: aircrack-ng / airodump-ng
Required for: Rogue WiFi vector (capture camera probe requests, identify target)
Install: brew install aircrack-ng (macOS) or apt install (Linux)

Tool: hostapd (host access point daemon)
Required for: Setting up rogue AP with matching SSID
Notes: DNS + DHCP config needed for MITM position

Tool: dnsmasq
Required for: DHCP server on rogue AP
Alternatives: hostapd can bundle this

Tool: Python + scapy
Required for: Capture analysis, packet crafting
Notes: Probe request analysis is straightforward

Tool: Wireshark / tshark
Required for: pcap analysis of captured traffic
```

### BLE Sniffing
```
Option A: nRF52840 dongle + Wireshark (most reliable)
  - ~$15 on Amazon
  - Captures full BLE advertisement data
  - Works with Wireshark for decoding

Option B: Internal Bluetooth adapter + btmon (Linux)
  - No hardware cost
  - Less reliable (some adapters don't support monitor mode)
  - btmon captures HCI traces

Option C: Android nRF Connect app
  - Simple BLE scanning
  - Can't capture raw packets
  - Good for preliminary survey
```

### Cellular (IMSI Catcher)
```
Tool: YateBTS + YateBTS GUI
Notes: Requires USRP B210 ($1500) or bladeRF
Difficulty: High setup complexity
Legal: Very likely illegal without authorization in most jurisdictions
```

### SDR (Software Defined Radio)
```
Tool: GNU Radio, GQRX
Hardware: RTL-SDR v3 (~$30), HackRF One (~$300)
Use: General RF monitoring, identify FLCK signaling patterns
Notes: RTL-SDR can't transmit (not needed for passive)
```

### Shodan / Censys CLI
```
Shodan:
  pip install shodan
  shodan init <API_KEY>
  shodan search port:8080 "flock"

Censys:
  pip install censys
  censys search "services.service_name: FLOCK"
```

### WiGLE
```
CLI:
  pip install wigle-api
  # Or use curl with API key

Web: https://wigle.net/search (requires account)

API Query Example:
  curl -u "API_NAME:API_TOKEN" \
    "https://api.wigle.net/api/v2/network/search?ssid=FLCK"
```

### USB Attack Tools
```
Tool: Flipper Zero + Rubber Ducky / BadUSB script
Alternatives: Arduino Micro (Leonardo) programmed as HID keyboard
Script: Write HID payload to enable ADB over WiFi and install backdoor
Notes: Tested on Bravo (confirmed working), assumed applicable to Falcon/Sparrow
```

## Complete Shopping List

| Item | Price | Priority | Purpose |
|------|-------|----------|---------|
| Burner Android phone (no SIM) | $50-100 | Essential | WiFi scanning, BLE, field tool |
| Burner laptop (used ThinkPad) | $80-200 | Essential | All research |
| Panda PAU09 WiFi adapter | $30 | Essential | Monitor mode ** — built-in adapters rarely support it |
| nRF52840 BLE dongle | $15 | High | BLE capture |
| RTL-SDR v3 | $30 | Medium | RF monitoring, identifying signals |
| Faraday bag (set of 3) | $20 | Essential | Storage for burner devices |
| USB kill / drive magnet | $10 | Low | Emergency wipe |
| USB-C to A adapter | $5 | Essential | Falcon's USB-C port — may need adapter |
| Flipper Zero | $200 | Optional | BadUSB script delivery, WiFi dev board |
| USRP B210 | $1500 | Very Low | IMSI catcher — high cost, high legal risk |
| Tails USB (16GB+) | $10 | Essential | Bootable OS, contains everything else |

**Total core essential spend:** ~$200-375

The ADB exploit needs literally only a laptop with WiFi — everything else on the list is for additional vectors or reconnaissance.

## Test Bench (Lab Setup)

For testing exploit reproducibility without touching a live camera:
```
Option A: Buy used Falcon from eBay (~$200-300, frequently listed)
Option B: Android Things 8.1 emulator (limited — no physical button)
Option C: Any Snapdragon 625 device with unlocked bootloader + Android Things 8.1
```

Flock sells to HOAs and property management — units get replaced and end up on eBay regularly. The teardown team bought theirs this way.
