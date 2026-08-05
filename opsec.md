# OPSEC / Anonymity Infrastructure

**This doc covers the threat model and architecture. For exact step-by-step commands, see `DEPLOYMENT_SOP.md`.**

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
9. **VPS seizure by LE** — but see `le-compromise-resilience.md`: if the VPS holds no identity, no plaintext, no keys, and no analytics, seizure reveals nothing. Zero-trust the VPS from day one.

## Infrastructure Architecture

```
                          ┌─────────────────────────────────────────────┐
                          │           BURNER LAPTOP (Tails)             │
                          │  ┌────────────────────────────────────────┐ │
                          │  │  WireGuard client (wg0.conf)           │ │
                          │  │  SSH key (id_ed25519)                  │ │
                          │  │  Tor Browser (anonymized via Tor)      │ │
                          │  └────────────────────────────────────────┘ │
                          └──────────────────┬──────────────────────────┘
                                              │ WireGuard tunnel (encrypted)
                                              │ UDP :51820
                                              ▼
                          ┌─────────────────────────────────────────────┐
                          │           VPS (Njalla / $4/mo XMR)          │
                          │  ┌────────────────────────────────────────┐ │
                          │  │  WireGuard server (wg0)                │ │
                          │  │  SSH :2222 (key only, no root)         │ │
                          │  │  Tor daemon (:9050 SOCKS5)             │ │
                          │  │  Fail2Ban                              │ │
                          │  │  UFW firewall                           │ │
                          │  │  flock toolset (venv)                   │ │
                          │  │  SQLite DB (~/.flock/flock.db)          │ │
                          │  └────────────────────────────────────────┘ │
                          └──────────────────┬──────────────────────────┘
                                              │ Outbound via Tor SOCKS5
                                              │ (all API queries)
                                              ▼
                          ┌─────────────────────────────────────────────┐
                          │              TOR NETWORK                    │
                          │  (WiGLE, Shodan, Censys API calls)          │
                          └─────────────────────────────────────────────┘
```

### Layer 1: Hardware

| Device | Purpose | OPSEC Rule |
|--------|---------|-----------|
| Burner phone (Android, no SIM) | WiFi scanning, BLE sniffing, WiGLE upload | Never turn on with personal SIM. Factory reset after project. |
| Burner laptop (ThinkPad X230, $80) | All research activity | Coreboot + Heads BIOS. Tails OS booted from USB. No internal storage. |
| USB WiFi dongle (Panda PAU09) | Monitor mode for packet capture | MAC randomization at kernel level. |
| nRF52840 dongle | BLE sniffing | Same. |

**CRITICAL:** Do not use personal devices — not even in airplane mode. Phones ping towers. Personal laptops have unique fingerprints.

### Layer 2: Network Flow

```
YOU (Tails) ──WireGuard──▶ VPS ──Tor──▶ WiGLE API
                              ──Tor──▶ Shodan API
                              ──Tor──▶ Censys API
                              ──Tor──▶ Any research target
```

WiGLE/Shodan/Censys see only Tor exit node IPs. The VPS provider sees only:
- WireGuard tunnel traffic (encrypted, can't inspect)
- Tor circuit traffic (all looks like Tor traffic)
- They don't know which Tor exit node or which API you're hitting

### Layer 3: VPS Provider (Njalla)

Njalla is the recommended provider because:
- **Accept XMR** — no credit card, no identity
- **Shielded WHOIS** — your VPS IP's WHOIS shows Njalla's info, not yours
- **Iceland jurisdiction** — strong privacy laws, weak LE cooperation
- **No logs policy** — they claim no traffic logs. Assume they keep minimal metadata.

### Layer 4: Right to Disconnect

The VPS is disposable. If you get any indication of compromise:
1. Log into Njalla → destroy VPS (takes 30 seconds)
2. They have nothing linking it to you (XMR was fungible, email was ProtonMail via Tor)
3. Buy a new one from a different provider with fresh XMR

## Operational Rules

### Before Any Session
- [ ] Boot Tails on burner laptop
- [ ] Verify Tor-connected (`torify curl -s https://check.torproject.org | grep Congratulations`)
- [ ] DNS leak test passed
- [ ] WebRTC leak test passed (disable in about:config)
- [ ] Camera lens physically covered (phone and laptop)
- [ ] Microphone physically disconnected
- [ ] WireGuard tunnel up (`sudo wg-quick up ~/Persistent/flock/wg0.conf`)

### During Session
- Use distinct browser fingerprint per session (Tails Tor Browser → New Circuit → Different user-agent spoofing each time)
- Never log into any personal account
- Never search for anything that connects to your identity
- If researching URLs that might appear in your browsing history: access them, but in isolated session via Tor
- Time your research sessions to not cluster at the same time as personal activity windows
- All API calls go through the VPS over Tor — do not bypass this

### After Session
- `exit` (close SSH to VPS)
- `sudo wg-quick down ~/Persistent/flock/wg0.conf` (tear down WireGuard)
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
4. **VPS seized by LE:** If deployed per `le-compromise-resilience.md`, the box held ciphertext, no keys, no identity. Do not reconnect. Destroy from Njalla panel. New VPS, new XMR wallet, new SSH key. The op continues.

## Source Attribution

Standard operational security guidance compiled from:
- Grugq's OPSEC doctrine for security researchers
- EFF surveillance self-defense guide
- Tails documentation
- Whonix documentation
- Previous published Flock research (GainSec documented their OPSEC approach in their whitepaper)

**For exact commands: see `DEPLOYMENT_SOP.md`**
