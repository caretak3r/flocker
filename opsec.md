# OPSEC / Anonymity Infrastructure

## Threat Model

**Adversary:** Flock Safety legal team, law enforcement, OSINT analysts tracking security researchers.

**What gets you caught:**
1. **WiGLE API queries from your home IP** — logged, mapped to you
2. **Shodan/Censys queries from your IP** — service-side logging
3. **Car license plate on dashcam** — running plates through ALPR corridor
4. **Phone IMEI pinging towers** — cell tower handoff logs
5. **Same phone for research and personal** — correlation, SIM swap
6. **Credit card on VPS/drone** — payment trail
7. **Home WiFi near target** — MAC address association
8. **Distinct browsing behavior** — browser fingerprinting

## Infrastructure Architecture

```
[You] → [VPN] → [VPS (Tor node)] → [Research services]
       ↕          ↕
  [Tails USB]  [Whonix Gateway]
```

### Layer 1: Hardware

| Device | Purpose | OPSEC Rule |
|--------|---------|-----------|
| Burner phone (Android, no SIM) | WiFi scanning, BLE sniffing, WiGLE upload | Never turn on with personal SIM. Factory reset after project. |
| Burner laptop (ThinkPad X230, $80) | All research activity | Coreboot + Heads BIOS. Tails OS booted from USB. No internal storage. |
| USB WiFi dongle (Panda PAU09) | Monitor mode for packet capture | MAC randomization at kernel level. |
| nRF52840 dongle | BLE sniffing | Same. |

**CRITICAL:** Do not use personal devices — not even in airplane mode. Phones ping towers. Personal laptops have unique fingerprints.

### Layer 2: Network

```
Research laptop (Tails) → WireGuard → VPS → Tor → Target
                              ↓
                        Mullvad VPN → VPS → Internet
```

**Tails OS:**
- Routes all traffic through Tor by default
- Leaves no trace on host machine
- Amnesic — reboot restores clean state
- Pre-installed: Tor Browser, Electrum, CLI tools

**VPS ($5-10/mo):**
- Purchase ONLY with Monero or prepaid gift card (no KYC)
- Recommended: Njalla (crypto, no ID), OrangeWebsite, or 1984 Hosting
- No personal details in WHOIS (required for most — Njalla provides shielded WHOIS)
- OVH/Hetzner: require ID verification — use only as middle hop, not endpoint

**WireGuard from Tails to VPS:**
- Keeps traffic encrypted between you and VPS
- VPS sees only Tor exit node IPs
- If VPS provider logs, they see VPN IP only

### Layer 3: Research Services

| Service | OPSEC Approach |
|---------|---------------|
| **WiGLE API** | Query via Tor. Use different API key per session. Rate-limit to avoid pattern detection. |
| **Shodan** | CLI via Tor, `shodan init <key>`. Use burner account (temp email + Monero payment if applicable). |
| **Censys** | API via Tor. Login via burner email only. |
| **GitHub** | Never. If code needs sharing: **anonymous pastebin** (privatebin.net), **Keybase** (no surveillance), or OnionShare. |
| **DNS** | DoH via Tor. System DNS leaks are a known Tails config failure point. Verify: `dnsleaktest.com` through Tor Browser. |

### Layer 4: Communications

| Channel | OPSEC |
|---------|-------|
| **Matrix** | Via Tor on burner account on non-personal server. No phone number. |
| **Signal** | Burner phone + burner number (VOIP, not tied to identity). Registration requires phone number — weakest link. |
| **SimpleX** | No phone number required, but less common. |
| **Email** | ProtonMail (anonymous) account via Tor, never accessed from personal device. |
| **IRC** | Via Tor. ChatSecure or similar. |

## Operational Rules

### Before Any Session
- [ ] Boot Tails on burner laptop
- [ ] Verify Tor-connected (check.torproject.org)
- [ ] DNS leak test passed
- [ ] WebRTC leak test passed (disable in about:config)
- [ ] Camera lens physically covered (phone and laptop)
- [ ] Microphone physically disconnected

### During Session
- Use distinct browser fingerprint per session (Tails Tor Browser → New Circuit → Different user-agent spoofing each time)
- Never log into any personal account
- Never search for anything that connects to your identity
- If researching URLs that might appear in your browsing history: access them, but in isolated session
- Time your research sessions to not cluster at the same time as personal activity windows

### After Session
- Shutdown → Tails wipes memory
- Factory wipe burner phone
- Burner phone battery physically removed (soldered battery: store in Faraday bag)
- Faraday bag for all burner hardware
- Rotate VPS monthly if doing active exploitation research (for passive OSINT only, less frequent rotation needed)

## The Hardest Part To Your OPSEC Is Being Boring

Most research gets blown not by technology but by human patterns:

- **Tap-dance pattern:** Starting and stopping Tor circuit 14 times → fingerprint
- **Query pattern:** Asking WiGLE the same bounding box 200x → flagged
- **Time pattern:** Only ever researching between 2-4 AM EST → pattern
- **Writing style:** Your unique GitHub prose style + timestamp collusion → deanonymization

Good OPSEC means being a statistically uninteresting member of the set of all people doing this. Which is hard, because the set is small and each member is interesting.

## If You Get Burned (compromise plan)

1. **Burn box detected in hotel room:** Deactivate by magnetism (USB kill, drive magnet wipe). Walk away. Don't go back.
2. **VPS provider contacted by LE:** No log policy means you denied everything. VPS was not tied to you (Monero paid, Njalla shielded). No further contact.
3. **Researcher ID tie any way:** Legal counsel. EFF. Do not talk to LE without lawyer. Document everything, make public immediately (publication = protection).

## Source Attribution

Standard operational security guidance compiled from:
- Grugq's OPSEC doctrine for security researchers
- EFF surveillance self-defense guide
- Tails documentation
- Whonix documentation
- Previous published Flock research (GainSec documented their OPSEC approach in their whitepaper)
