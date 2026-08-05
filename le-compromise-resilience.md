# LE-Compromise-Resilient Architecture

**This doc answers one question: if law enforcement takes full control of the VPS (root, disk image, memory, network capture), how do our operations stay private?**

## The Zero-Trust Principle

The current DEPLOYMENT_SOP treats the VPS as *trusted infrastructure*. The design goal of this doc: **make the VPS a disposable, blind relay that, when seized, reveals nothing about the operator — no identity, no plaintext data, no keys, no query history.**

Assume compromise is **certain, and already happened**. If the architecture survives "LE has root and a disk image right now," it survives everything short of that.

---

## Threat Model: What LE Gets vs. What It Doesn't

| Artifact on VPS | LE gets | LE does NOT get |
|---|---|---|
| Tor traffic | Encrypted circuits, exit IPs | Destination APIs, query content (Tor encryption) |
| Operator SSH | Onion-address connection, ed25519 key | Real IP (Tails → Tor), key's private half (on Tails) |
| Payment trail | Njalla account, XMR tx (fungible) | KYC identity (Bisq, no-KYC exchange) |
| Scan database | **Ciphertext only** (if encrypted at rest) | Plaintext BSSIDs, coords, timestamps |
| API keys | Nothing (never stored on disk) | Credentials (held in Tails RAM only) |
| flock code | Scanner code (dumb relay version) | Analyzer code, operator tooling (on Tails) |
| Operator identity | Nothing | Everything |

The asymmetry is the point: **everything identifying lives on Tails, everything seizable lives on the VPS — and the VPS holds only ciphertext and Tor circuits.**

---

## Architecture Layers (in priority order)

### 1. Identity containment — nothing on the VPS links to you

Already covered by the SOP: Bisq XMR, ProtonMail via Tor, Njalla shielded WHOIS. The VPS is bought with zero identity. **Do not weaken this layer for convenience.**

### 2. Access containment — SSH only via Tor, never the public IP

- Run an SSH onion service (Tor hidden service) on the VPS; SSH **only** through the `.onion` address.
- Disable password auth, disable the public-IP SSH port entirely (listen on 127.0.0.1 only; onion service forwards to it).
- If LE seizes the VPS, the SSH onion service dies with it; no connection metadata ever touched the public internet.
- Operator's ed25519 private key lives only on Tails persistent storage; generate it there, never copy it off.

### 3. Credential containment — no secrets at rest, ever

- **API keys (WiGLE/Shodan/Censys) are typed or pasted into an SSH session per-run, held in RAM only.** Never written to `.env`, config files, or systemd environment.
- If a key must survive a session, encrypt it with `age` under the operator's key *before* it lands on the VPS disk. At rest = ciphertext.
- No `.env.example`-style files on the VPS. The repo ships without secrets; the VPS copy is scrubbed of any filled-in `.env`.

### 4. Data containment — ciphertext at rest, plaintext only in RAM

- Encrypt the SQLite DB with **SQLCipher** (or wrap the whole data dir in LUKS/dm-crypt with the key entered over SSH at boot and held in RAM).
- Even better for a scanner with session-scoped data: **mount `flock_data/` on `tmpfs` (RAM)**. Reboot = wipe. Seizure with the box off = nothing to image. Seizure with the box on = plaintext in RAM, which brings us to:
- **Prefer "sync-and-wipe" over "store-on-VPS":** after each scan session, pull results to Tails over SSH, then `shred -u` the VPS copy. VPS retention window = minutes, not weeks.
- Never let the VPS hold the *analytics*: analyzers (clustering, census, survival, canary detection) run on Tails against pulled data. The VPS runs a dumb scanner + encrypted store.

### 5. Execution containment — the VPS is a dumb relay

- The VPS runs: scanner (WiGLE/Shodan/Censys via Tor), encrypted storage, SSH onion. That's it.
- The operator runs: all analysis, all interpretation, all report generation — on Tails.
- If LE seizes the VPS they get a scanning tool with no brains and no data. Nothing more.

### 6. Forensics hardening — make the seizure worthless

On the VPS, when deploying:

```bash
# No swap, no hibernation, no core dumps
swapoff -a && sed -i '/swap/d' /etc/fstab
echo 'kernel.core_pattern=|/bin/false' >> /etc/sysctl.conf

# No shell history, no persistent logs
ln -sf /dev/null ~/.bash_history
ln -sf /dev/null /root/.bash_history
mkdir -p /var/log && rm -f /var/log/*.log  # recreated by syslog; suppress in journald
systemctl mask systemd-journald-flush.service

# No persistence of audit trails
echo 'Storage=volatile' >> /etc/systemd/journald.conf
systemctl restart systemd-journald

# No SSH known_hosts surprises, key-only
echo 'PermitRootLogin prohibit-password' >> /etc/ssh/sshd_config
systemctl restart sshd
```

- `PRAGMA secure_delete=ON` (already in the main flock toolset) so deleted rows can't be carved.
- `destroy.sh` in the main toolset already shreds DB/WAL/SHM/decompiled/pycache — reuse it verbatim on the VPS.

### 7. Compromise detection — find the seizure before it finishes

You can't stop LE, but you can detect them and burn the box:

- **Canary files + baseline hashes:** before each session, hash a handful of sentinel files (`/etc/ssh/sshd_config`, the VPS kernel, systemd units). On next login, re-hash; any mismatch = box was touched.
- **Host key pinning:** verify the SSH host key fingerprint against a value recorded on Tails at first setup. A new host key = the box was imaged and replaced, or MITM.
- **Process/network baseline:** snapshot `ps auxww` and `ss -tulpn` at deploy; diff each session. Unexpected `sshd` spawns, `tcpdump`, `strace`, or kernel modules (`lsmod`) = active interception.
- **File system tripwire:** `find / -mtime -1 -type f` from a fresh session — anything new outside expected paths is suspicious.
- **VPS memory canary:** a long passphrase typed into SSH is trivially readable if LE has an agent in RAM — assume **anything typed is captured**. This is why keys never touch the VPS and data is pulled, not pushed.
- **Physical shutdown signal:** if you suspect an in-progress seizure, `poweroff` immediately via SSH. With tmpfs + no swap, the RAM data is gone at power-off. Then destroy the VPS from the Njalla panel via Tor Browser.

### 8. Dead-man switch — self-destruct on operator absence

A systemd timer that requires a signed heartbeat from the operator:

```bash
# /etc/systemd/system/flock-heartbeat.service
[Service]
ExecStart=/opt/flock/scripts/heartbeat_check.sh
```
```bash
#!/bin/bash
# /opt/flock/scripts/heartbeat_check.sh
# Fail if no heartbeat file touched within 72h → shred everything
if [[ -n $(find /opt/flock/heartbeat -mmin +4320) ]]; then
    shred -u -n 3 /opt/flock/flock_data/* 2>/dev/null
    rm -rf /opt/flock/flock_data
    systemctl disable flock-heartbeat.timer
fi
```
```bash
# Operator, each session (on Tails):
ssh -o StrictHostKeyChecking=yes flock-vps 'touch /opt/flock/heartbeat'
```

Missed heartbeats (operator gone, box seized, or operator disappeared) → full shred. The window is a trade-off: too short, false positives nuke data; too long, a seized box keeps data warm. 72h is a reasonable default for weekly ops.

### 9. Burn the box — the emergency sequence

1. Suspect compromise → `poweroff` over SSH immediately (kills RAM).
2. Tor Browser → Njalla panel → Destroy VPS (30 seconds, existing SOP).
3. Do **not** log into the box again. Assume every keystroke was captured; the box is hostile.
4. Buy a new VPS with fresh XMR from a fresh wallet (never reuse the wallet or email).
5. New SSH keypair on Tails (never reuse the old key).
6. If the old box's onion SSH ever responds again, **do not connect** — it's LE.

---

## The Two-Tier VPS Model (optional escalation)

For high-risk operations, split the VPS into two:

```
Tails ──Tor──▶ Entry VPS (dumb, public: Tor SOCKS only, no data)
                    │  (all data flows encrypted end-to-end)
                    ▼
               Work VPS (onion-only: does the scanning, holds ciphertext)
```

- Entry VPS: knows nothing, holds nothing, is the only box with a public IP. Seized → nothing.
- Work VPS: reachable only via the entry's Tor circuit (or onion hop). Seized → ciphertext + Tor.

Cost doubles, but compromise of either box reveals nothing. This is the architecture for **active** research (port scanning, APK scraping) rather than passive WiGLE queries.

---

## Audit Checklist (run before every deployment)

- [ ] No `.env`, API keys, or passwords anywhere on VPS disk
- [ ] `flock_data/` on tmpfs OR SQLCipher-encrypted with key only in RAM
- [ ] SSH listen-only-on-127.0.0.1 + onion service; no public SSH port
- [ ] Swap off, core dumps off, journald volatile, bash history nulled
- [ ] Heartbeat timer installed (72h shred window)
- [ ] Canary baseline hashes + host key fingerprint recorded on Tails
- [ ] Analyzers NOT deployed to VPS (Tails-only)
- [ ] `secure_delete=ON`, destroy.sh shred present
- [ ] XMR wallet/email/SSH key never reused across deployments

## Bottom Line

**A compromised VPS is only a problem if it knows who you are, what you queried, or what it's holding. Fix all three, and seizure becomes a burned relay — not a burned op.** The VPS should be the most boring, most deniable, most disposable object in the operation. Everything that matters lives on Tails, in RAM, or encrypted with keys that never left the operator's hands.
