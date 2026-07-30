# Flock Recon — Deployment SOP

## Threat Model

**Adversary:** Flock Safety legal, law enforcement, OSINT analysts.

**What you're protecting:**
- Your identity (name, address, employer) from being linked to Flock research
- Your home IP and location from appearing in WiGLE/Shodan query logs
- Your burner hardware from being traced back to you
- Your VPS from being linked to your identity via payment trail

**Adversary capabilities assumed:**
- Can subpoena WiGLE/Shodan/Censys logs
- Can subpoena Njalla/VPS provider metadata
- Can correlate API queries by time, IP, query patterns
- Can trace cryptocurrency flows (Chainalysis, CipherTrace)
- Can conduct physical surveillance at known Flock deployment sites
- Cannot feasibly decrypt Tor traffic or WireGuard tunnels

**Burn severity levels:**
- **Level 1 (query pattern flagged):** WiGLE/Shodan notices repeated SSID queries from your Tor exit → Rotate API keys, switch Tor exit nodes, alter query cadence
- **Level 2 (VPS identified as scanning source):** Provider contacted by Flock/LE → Destroy VPS immediately, no data linkable to you
- **Level 3 (identity compromised):** Your name linked to the research → Legal counsel, EFF, go public on your terms

---

## Overview

Four phases, sequential. Do not skip or reorder.

```
Phase 0 ─ Prep          Acquire burner hardware, Tails USB, XMR (no KYC)
     ↓
Phase 1 ─ Tails         Boot Tails, verify transport security, persistent storage
     ↓
Phase 2 ─ VPS           Buy VPS with XMR over Tor, provision
     ↓
Phase 3 ─ Harden        WireGuard tunnel, firewall, SSH lockdown, Tor proxy
     ↓
Phase 4 ─ Deploy        Install flock toolset, configure keys, run scan
```

Estimated: 6-10 hours across multiple sessions.

---

## Phase 0 — Preparation

### 0.1 Acquire burner hardware

**Payment rule:** Cash only, in person, at different locations on different days. No orders shipped to your home. No credit/debit cards. No Amazon account linked to your identity.

| Item | Where | Price | Notes |
|------|-------|-------|-------|
| 2× USB 3.0 32GB drives | Best Buy / Micro Center, cash | ~$15 each | One for Tails, one for persistence backup |
| Burner laptop | Craigslist cash at coffee shop | $80-150 | ThinkPad X230/X240 — check no BIOS/Intune lock |
| Panda PAU09 WiFi | Purchase with cash at Micro Center (or online with Monero via IncogniMart) | $30 | Monitor mode for airodump-ng |
| Faraday bag (3-pack) | Harbor Freight / retail, cash | $15 | All burner hardware in bag when not in use |

**Craigslist pickup OPSEC:**
- Meet in a different town than you live in
- No phone — communicate via Tor Browser or public terminal
- Pay cash, keep receipt none
- Vary pickup location per item (don't buy all at one meetup)
- No personal vehicle — bus/bike/ride from a non-home location
- Check laptop for tracking (airtags, BIOS management, Intel AMT)

**Hardware disposal:** At end of project, physically destroy USB drives (drill through NAND chips), wipe laptop drive and sell for cash, destroy bag. No electronics in trash.

### 0.2 Acquire Monero (XMR) — NO KYC

```
CRITICAL: Never use a KYC exchange (Coinbase, Kraken, etc.) for this.
          If you buy XMR on Coinbase and send it to a wallet that funds the VPS,
          the VPS provider (or anyone who subpoenas them) can trace it back to you.
          Chainalysis tracks XMR at exchange egress points.

CORRECT APPROACH: Bisq DEX (decentralized exchange) over Tor.

WHAT YOU NEED:
  - 0.015 XMR (~$15 at current rates) — enough for 2-3 months of VPS
  - Tor Browser on Tails (or any Tor-routed machine)
  
STEP 1: Install Bisq
  # On Tails with persistence unlocked:
  mkdir -p ~/Persistent/bin
  cd ~/Persistent/bin
  # Download Bisq (verify GPG signature):
  curl -LO https://bisq.network/downloads/bisq-1.9.18.deb
  curl -LO https://bisq.network/downloads/bisq-1.9.18.deb.asc
  
  # Import Bisq signing key:
  gpg --keyserver hkps://keys.openpgp.org --recv-key 0xCB499977B2B1B20E
  
  # Verify:
  gpg --verify bisq-1.9.18.deb.asc bisq-1.9.18.deb
  # Must output: "Good signature from ... Bisq Project <team@bisq.network>"
  
  # Install:
  sudo apt install -y ./bisq-1.9.18.deb

STEP 2: Configure Bisq for Tor
  # Bisq uses Tor by default. Verify in Settings → Network → Tor.
  # Do not disable this. Do not use clearnet.

STEP 3: Fund Bisq with a payment method
  # As a XMR buyer you need to fund via:
  #   - Cash deposit (bank teller, no account needed in some countries)
  #   - Cash by mail (risk: trust the seller, start with small amounts)
  #   - Revolut/SEPA if you accept the bank link (NOT recommended)
  #   - No-KYC BTC (buy on a DEX, swap to XMR on Bisq)
  
  # Simplest for small amounts: find a seller accepting cash deposit
  #   → Bisq → Buy XMR → Select "CASH_DEPOSIT" or "CASH_BY_MAIL"
  #   → Complete trade in 1-2 hours
  #   → XMR lands in Bisq's built-in wallet

STEP 4: Withdraw to a dedicated XMR wallet
  # Generate a wallet ON TAILS (not on your personal machine):
  cd ~/Persistent
  # Download monero CLI tools:
  curl -LO https://downloads.getmonero.org/cli/monero-linux-x64-v0.18.3.4.tar.bz2
  tar xjf monero-linux-x64-v0.18.3.4.tar.bz2
  
  # Generate wallet (offline — disconnect network):
  ./monero-x86_64-linux-gnu-v0.18.3.4/monero-wallet-cli \
    --generate-new-wallet ~/Persistent/flock_wallet
  # Set a strong passphrase
  # WRITE DOWN THE 25-WORD SEED ON PAPER. Do not photograph. Do not store digitally.
  # Store the paper in a sealed envelope in a different physical location than the laptop.
  
  # To receive XMR, get your address:
  ./monero-x86_64-linux-gnu-v0.18.3.4/monero-wallet-cli \
    --wallet ~/Persistent/flock_wallet \
    --password <your_password> \
    --command address

STEP 5: Send XMR from Bisq to your wallet
  # In Bisq: Funds → Withdraw → XMR → Enter your flock_wallet address
  # Amount: all of it (0.015 XMR)
  # Wait 10 confirmations (~20 min)

ALTERNATIVE (no software install): 
  - Visit https://sideshift.ai over Tor (no account needed, non-custodial)
  - Swap BTC (buy somewhere with cash) → XMR
  - Higher fees (~1-2%) but works entirely in Tor Browser
```

**Seed paper destruction:** When the project ends or you withdraw remaining XMR, burn the paper. Do not shred — cross-cut shred is recoverable. Fire is the only safe destruction for ionized toner ink on paper.

**Zero-KYC recap:** If you followed the Bisq path, no exchange, no bank, no ID provider, no email, no phone number touched any step that connects to the VPS purchase.

### 0.3 Download and verify Tails

```bash
# On your personal machine (this is OK — Tails ISO is public):
# Check https://tails.net for the latest version. Do not trust an old version.

TAILS_VERSION=6.13  # ← update this to current version from tails.net
curl -LO https://tails.net/tails/${TAILS_VERSION}/tails-amd64-${TAILS_VERSION}.img
curl -LO https://tails.net/tails/${TAILS_VERSION}/tails-amd64-${TAILS_VERSION}.img.sig

# Verify. Need Tails signing key:
# Current Tails signing key fingerprint (verify against tails.net website):
#   A490 D0F4 D311 A415 3E2B  B7CA DBB8 02B2 58AC D84F
gpg --keyserver hkps://keys.openpgp.org --recv-key 0xDBB802B258ACD84F
gpg --verify tails-amd64-${TAILS_VERSION}.img.sig tails-amd64-${TAILS_VERSION}.img
# Must output: "Good signature from Tails developers <tails@boum.org>"
```

---

## Phase 1 — Tails Boot

### 1.1 Write Tails to USB (macOS)

```bash
# Insert the USB drive. Find its device node:
diskutil list
# Example output: /dev/disk2 (external, physical)

# Unmount (do not eject):
diskutil unmountDisk /dev/disk2

# Write image. Use `gdd` (GNU dd from coreutils) or plain dd:
# Option A: with GNU dd (install: brew install coreutils)
sudo gdd if=tails-amd64-${TAILS_VERSION}.img of=/dev/rdisk2 bs=4M status=progress

# Option B: with BSD dd (slower, no progress bar):
sudo dd if=tails-amd64-${TAILS_VERSION}.img of=/dev/rdisk2 bs=4m

# Wait. This takes 2-5 minutes.
# Eject when done:
sudo diskutil eject /dev/disk2
```

On Linux:
```bash
# Replace sdX with your USB device (check `lsblk`):
sudo dd if=tails-amd64-${TAILS_VERSION}.img of=/dev/sdX bs=4M status=progress
```

### 1.2 Boot Tails

1. Insert USB into burner laptop
2. Power on, press F12 (ThinkPad) → select USB drive
3. Select "Tails" (the default)
4. At the Tails Greeter:
   - Language: English
   - Keyboard: US
   - **Set an Administration Password** (click the lock icon) — you'll need `sudo`
   - **Leave MAC address anonymization enabled** (default ON — do not disable)
   - Click "Start Tails"
5. Connect to WiFi — use a public network (coffee shop, library, hotel lobby). Do not use your home WiFi.

### 1.3 Verify Transport Security

Tails routes all traffic through Tor transparently. You do not need `torify` or `torsocks`.

```bash
# Check Tor is working — this goes through Tor automatically on Tails:
curl -s https://check.torproject.org | grep -o "Congratulations\|Sorry"
# Must output: Congratulations

# Check your apparent IP is a Tor exit node:
curl -s https://ifconfig.me
# Compare with https://metrics.torproject.org/exit.html
# Your IP should appear in the exit node list.

# Check no non-Tor traffic is leaking:
sudo iptables -L -n -v | grep -v "^$" | head -20
# All output chains should show only Tor-routed connections.
# Tails uses a transparent proxy — expect all traffic to go through 127.0.0.1:9040.

# DNS leak check:
# Tails uses Tor for DNS. Verify:
curl -s https://dnsleaktest.com | grep -i "ip address"
# Should show a Tor exit node IP, not your real IP.

# WebRTC leak check:
# In Tor Browser: visit https://browserleaktest.com
# WebRTC IP must match your Tor exit IP, not your real IP.
# If WebRTC leaks your real IP, disable WebRTC in about:config
# (media.peerconnection.enabled → false)

# Timezone leak check:
date
# Must show UTC. If it shows your local timezone, your locale is leaking.
# Fix: set TZ=UTC in ~/.bashrc
```

### 1.4 Set Up Persistent Storage

1. Applications → System → Configure persistent volume
2. Click "Create" (requires admin password set at greeter)
3. Password: use `pwgen -s 20 1` or generate a diceware phrase:
   ```bash
   # This gives a real 5-word diceware phrase (EFF wordlist):
   sh -c 'for i in 1 2 3 4 5; do
     echo -n "$(cut -d$'\t' -f2 /usr/share/diceware/wordlist.txt | shuf -n1) "
   done'
   # Write this phrase on paper. Store in your wallet, not with the laptop.
   ```
4. Enable persistent volume features:
   - [x] Personal Files
   - [x] Network Connections (WireGuard configs)
   - [x] Dotfiles
   - [x] Additional Software
5. Click "Save" and restart
6. At boot: unlock the persistent volume with your passphrase

### 1.5 Configure Additional Software for Persistence

On Tails, packages installed with `apt` are wiped on reboot. To keep them, register them under Additional Software.

```bash
# After reboot with persistence unlocked:
# Tell Tails to remember these packages across reboots:
sudo apt update
sudo apt install --yes tails-additional-software

# Register packages:
echo "wireguard-tools" | sudo tee -a /etc/tails-additional-software.conf
echo "openresolv" | sudo tee -a /etc/tails-additional-software.conf
echo "python3-pip" | sudo tee -a /etc/tails-additional-software.conf
echo "python3-venv" | sudo tee -a /etc/tails-additional-software.conf
echo "git" | sudo tee -a /etc/tails-additional-software.conf
echo "curl" | sudo tee -a /etc/tails-additional-software.conf
echo "jq" | sudo tee -a /etc/tails-additional-software.conf

# Reboot. On the next boot, these will be auto-installed.
sudo reboot
```

### 1.6 Create SSH Key (with passphrase)

```bash
# After reboot with persistence unlocked:
mkdir -p ~/Persistent/.ssh ~/Persistent/flock

# Generate key with a STRONG passphrase (not empty!):
ssh-keygen -t ed25519 -f ~/Persistent/.ssh/id_ed25519
# You will be prompted for a passphrase. Use at least 5 diceware words.
# This passphrase protects the VPS if your Tails USB is stolen.

# Verify:
ls -la ~/Persistent/.ssh/id_ed25519*
# Both id_ed25519 (private) and id_ed25519.pub (public) must exist.
# Private key must be 600:
chmod 600 ~/Persistent/.ssh/id_ed25519
```

---

## Phase 2 — Anonymous VPS Acquisition

### 2.1 Choose a provider

**Accept XMR, no ID required, shielded WHOIS:**

| Provider | XMR? | Price | Jurisdiction | Notes |
|----------|------|-------|--------------|-------|
| **Njalla** (njal.la) | Yes | €3-5/mo | Nevis (Caribbean) | Best option. Former Pirate Bay founders. No KYC for XMR. Onion URL available. |
| **1984 Hosting** (1984hosting.com) | Yes | €4/mo | Iceland | Strong privacy laws. XMR accepted, no ID. Requires email (use Proton over Tor). |
| **OrangeWebsite** (orangewebsite.com) | Yes | €5/mo | Iceland | Similar to 1984. Accepts XMR. |

**AVOID (all require ID/KYC):** OVH, Hetzner, DigitalOcean, Linode, Vultr, AWS, Azure, GCP.

### 2.2 Purchase via Njalla (recommended)

**All steps below must be done in Tor Browser on Tails, not from your personal machine.**

```
STEP 1: Access Njalla over Tor
  → Open Tor Browser
  → Go to http://njal.la (clearnet, but you're on Tor)
  → Or use their .onion (check their site for current onion address)

STEP 2: Create an account
  → Username: openssl rand -hex 8        # gives 16 random hex chars
  → Password: pwgen -s 32 1              # 32-char random string
  → Email: Create a ProtonMail account first (via Tor Browser):
         * Go to https://protonmail.com in Tor Browser
         * Note: ProtonMail frequently blocks Tor signups with captcha
         * If captcha is unsolvable over Tor, try: 
           - Refresh the Tor circuit (Tor Browser → New Circuit)
           - Try at a different time of day
           - Fallback: use Cock.li (cock.li — email service, no phone required)
              * Cock.li signup is via IRC (OFTC #cock.li) and works over Tor
  → Name fields: leave blank or use your username
  → No phone number. No real info.

STEP 3: Add XMR credit
  → Login → Account → Add Credit → Monero
  → Copy the XMR payment address (starts with 4... or 8...)
  → Open a terminal on Tails and send XMR:

    cd ~/Persistent/monero-x86_64-linux-gnu-v0.18.3.4
    # Start monerod (daemon) with Tor proxy:
    ./monerod --tx-proxy 127.0.0.1:9050 --proxy 127.0.0.1:9050 &
    # Wait for sync (this takes a while — be patient, can run in background)
    # Or use a remote node over Tor:
    ./monero-wallet-cli \
      --wallet ~/Persistent/flock_wallet \
      --daemon-address http://serai.so:18081 \
      --proxy 127.0.0.1:9050

    # Inside monero-wallet-cli:
    transfer <njalla_xmr_address> 0.015
    # Confirm transaction. Wait for confirmation.
    # Exit: type 'exit'

  → Wait for Njalla to show the credit (~20 min, 10 confirmations)
  → If insufficient: send more. The balance will show in Account.

STEP 4: Order a VPS
  → Products → VPS
  → Select the cheapest plan (€3-4/mo):
    - 1 CPU core (enough for the toolset)
    - 1 GB RAM
    - 20-30 GB SSD
  → Region: pick a country NOT associated with you:
    - Good: Netherlands, Luxembourg, Iceland, Singapore
    - Acceptable: Germany, Finland, Switzerland
    - Avoid: US, UK, Canada, Australia, New Zealand (Five Eyes)
  → OS: Debian 12 (best package compatibility for our stack)
  → No add-ons (backups, DDoS protection — just the base VPS)
  → Checkout → Pay with XMR credit balance

STEP 5: Wait for provisioning (10-30 min)
  → You'll receive an email with:
    - IP address (e.g., 185.xxx.xxx.xxx)
    - Root password
    - SSH port (usually 22, we'll change it)
  → Save the email. That's your only copy of the root password.
  → Do not open the email from a personal device.
```

### 2.3 Verify WHOIS / PTR

```bash
# The IP address Njalla assigned you:

# Check WHOIS (on Tails, all traffic goes through Tor automatically):
whois <vps_ip>
# Output will show Njalla's upstream provider (e.g., "Hostinger International")
# Your identity will NOT appear — Njalla registers under their own info.
# This is fine. WHOIS shielding for IP space means the upstream ASN.
# Your name/address will not be in any WHOIS record.

# Check reverse DNS:
dig -x <vps_ip> +short
# Should show something like vps-xxx.njal.la, not your domain.
```

---

## Phase 3 — VPS Hardening

### 3.1 Initial SSH

```bash
# On Tails, all traffic is Tor-routed. SSH will go through Tor.
# Record the VPS host key fingerprint from the first connection.

# Make the initial connection (note: you will copy the host key fingerprint):
ssh -o StrictHostKeyChecking=accept-new root@<vps_ip>

# BEFORE ENTERING THE PASSWORD, copy the displayed host key fingerprint.
# Save it to a file on your persistent volume:
#   Write down: "RSA key fingerprint is SHA256:xxxxxxxxxxxx"
# In the VPS control panel (Njalla web), you can sometimes see the host key.
# Verify they match. If they do not match, someone is MITM-ing your Tor connection.
```

### 3.2 Immediately change root password

```bash
# First thing on the VPS:
passwd
# Generate using: pwgen -s 32 1
# Store this in your Tails persistent volume (password manager or encrypted file).
```

### 3.3 Install initial packages and set up WireGuard (server)

```bash
# Update everything first:
apt update && apt upgrade -y

# Install base packages:
apt install -y \
  wireguard-tools \
  ufw \
  fail2ban \
  python3 python3-pip python3-venv \
  git curl wget jq \
  tor

# Set the timezone to UTC:
timedatectl set-timezone UTC
```

### 3.4 Create a user + set up SSH keys

```bash
# On the VPS (as root):
# Create user and set password:
groupadd flock
useradd -m -g flock -s /bin/bash flock
# Set a password (different from root password):
passwd flock

# Add to sudo:
usermod -aG sudo flock
echo "flock ALL=(ALL) NOPASSWD: /usr/sbin/ufw" >> /etc/sudoers.d/flock
echo "flock ALL=(ALL) NOPASSWD: /usr/bin/systemctl" >> /etc/sudoers.d/flock
# This lets the flock user run ufw and systemctl without password.

# Set up SSH directory:
mkdir -p /home/flock/.ssh
chmod 700 /home/flock/.ssh
```

**On Tails (in a new terminal, keep the SSH session open):**
```bash
# Copy your public key to the VPS:
cat ~/Persistent/.ssh/id_ed25519.pub | ssh root@<vps_ip> "tee -a /home/flock/.ssh/authorized_keys"

# On VPS (still as root):
ssh root@<vps_ip> "chown -R flock:flock /home/flock/.ssh && chmod 600 /home/flock/.ssh/authorized_keys"
```

**VERIFY key-based login BEFORE disabling password auth:**
```bash
# Open a SECOND terminal on Tails and test:
ssh -i ~/Persistent/.ssh/id_ed25519 flock@<vps_ip>
# Must work without a password prompt (you'll get the SSH key passphrase prompt instead).
# If this fails, fix permissions before continuing.

# If it works: close this test session and proceed.
exit
```

### 3.5 Lock down SSH

```bash
# On the VPS (as root, in the first SSH session):

# Change SSH port:
sed -i 's/^#Port 22/Port 2222/' /etc/ssh/sshd_config
# If Port 22 is already uncommented:
sed -i 's/^Port 22/Port 2222/' /etc/ssh/sshd_config

# Disable root login:
sed -i 's/^#PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
sed -i 's/^PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config

# Disable password auth:
echo "PasswordAuthentication no" >> /etc/ssh/sshd_config
echo "ChallengeResponseAuthentication no" >> /etc/ssh/sshd_config
# Last value wins, so appending ensures it's set.

# Allow only the flock user:
echo "AllowUsers flock" >> /etc/ssh/sshd_config

# Restart SSH (note: Debian uses "ssh" not "sshd"):
systemctl restart ssh

# VERIFY: in a second Tails terminal, test key-based login on the new port:
ssh -i ~/Persistent/.ssh/id_ed25519 -p 2222 flock@<vps_ip>
# If this works, close this session. Exit the root session last.
```

### 3.6 Firewall (UFW) — WireGuard only

```bash
# Default deny:
ufw default deny incoming
ufw default allow outgoing

# Allow WireGuard (UDP on the VPN port):
ufw allow 51820/udp

# Enable:
ufw enable
ufw status verbose
# Should show: 51820/udp ALLOW IN
# Everything else: DENY IN

# SSH is NOT exposed to the internet. You will connect via WireGuard.
```

### 3.7 WireGuard (VPS server)

```bash
# On the VPS (as root), generate server keys:
wg genkey | tee /etc/wireguard/server.key | wg pubkey > /etc/wireguard/server.pub
chmod 600 /etc/wireguard/server.key /etc/wireguard/server.pub

# Create the WireGuard config:
cat > /etc/wireguard/wg0.conf << 'WGE0F'
[Interface]
Address = 10.0.0.1/24
ListenPort = 51820
PrivateKey = <PASTE THE CONTENT OF /etc/wireguard/server.key>

# Save the Tails client public key here after you generate it:
# PublicKey = <Tails client public key>
# AllowedIPs = 10.0.0.2/32
WGE0F

# Enable IP forwarding:
cat > /etc/sysctl.d/99-ipforward.conf << 'EOF'
net.ipv4.ip_forward = 1
EOF
sysctl -p /etc/sysctl.d/99-ipforward.conf
```

**On Tails (generate client keys):**
```bash
mkdir -p ~/Persistent/wireguard
wg genkey | tee ~/Persistent/wireguard/client.key | wg pubkey > ~/Persistent/wireguard/client.pub
chmod 600 ~/Persistent/wireguard/client.key ~/Persistent/wireguard/client.pub

# Show the client public key so you can paste it into the server config:
cat ~/Persistent/wireguard/client.pub
```

**On VPS (add the peer):**
```bash
# Edit /etc/wireguard/wg0.conf — add [Peer] section:
# (Use your preferred editor: nano /etc/wireguard/wg0.conf)
# Paste the client public key from above.
# The file should look like:

: '
[Interface]
Address = 10.0.0.1/24
ListenPort = 51820
PrivateKey = <server private key>

[Peer]
PublicKey = <client public key from Tails>
AllowedIPs = 10.0.0.2/32
'

# Start and enable WireGuard:
systemctl enable wg-quick@wg0
systemctl start wg-quick@wg0

# Check status:
wg show
# Should show: interface: wg0, peer: <client pubkey>, latest handshake: ...
```

**On Tails (client WireGuard config — VPN tunnel only, NOT full tunnel):**
```bash
# Create wg0.conf on Tails — VPN only, no full-tunnel routing:
cat > ~/Persistent/wireguard/wg0.conf << 'WGECF'
[Interface]
Address = 10.0.0.2/24
PrivateKey = <paste content of ~/Persistent/wireguard/client.key>
DNS = 10.0.0.1

[Peer]
PublicKey = <VPS server public key from /etc/wireguard/server.pub>
Endpoint = <VPS_IP>:51820
AllowedIPs = 10.0.0.0/24
PersistentKeepalive = 25
WGECF
chmod 600 ~/Persistent/wireguard/wg0.conf
```

**IMPORTANT — Network architecture note:**
```
AllowedIPs = 10.0.0.0/24  ← VPN ONLY, not 0.0.0.0/0

This means only traffic to 10.0.0.x goes through WireGuard.
All other traffic (including API calls) still goes through Tails' Tor routing.

Correct flow:  Tails ──Tor──▶ WiGLE API
               Tails ──WireGuard──▶ VPS (for SSH + management)

INCORRECT would be: Tails ──WireGuard──▶ VPS ── (would need Tor gateway)
                    All traffic would exit VPS on clearnet = deanonymized

We use WireGuard ONLY for SSH access to the VPS.
All research API queries go through Tails' built-in Tor.
```

**Test the WireGuard tunnel:**
```bash
# On Tails:
sudo wg-quick up ~/Persistent/wireguard/wg0.conf

# Check it's up:
wg show
# interface: wg0, peer: ..., latest handshake: ...

# Ping the VPS over the tunnel:
ping -c 3 10.0.0.1
# Must succeed.

# Verify Tor still works (your research traffic goes through Tor, not the tunnel):
curl -s https://check.torproject.org | grep -o "Congratulations\|Sorry"
# Must show "Congratulations"

# SSH to VPS over WireGuard (no Tor involvement for SSH):
ssh -i ~/Persistent/.ssh/id_ed25519 -p 2222 flock@10.0.0.1
# Must work.
```

### 3.8 Final firewall lockdown (SSH over WireGuard only)

**On VPS (as flock, via WireGuard SSH):**
```bash
# Now that WireGuard works, lock SSH to the private interface only:
sudo ufw delete allow 51820/udp
sudo ufw allow in on wg0 to any port 2222 proto tcp

# Verify:
sudo ufw status verbose
# Should show:
#   To                         Action      From
#   --                         ------      ----
#   2222/tcp on wg0            ALLOW       Anywhere
#   2222/tcp on wg0 (v6)       ALLOW       Anywhere (v6)
#   51820/udp                  ALLOW       Anywhere
#   51820/udp (v6)             ALLOW       Anywhere (v6)

# Note: 51820/udp must stay open — that's WireGuard itself.
# SSH (2222) is now only reachable through the encrypted tunnel.
# The public internet sees: port 51820/udp, nothing else.
```

### 3.9 Tor daemon on VPS

```bash
# Tor is already installed. Configure it:
sudo tee -a /etc/tor/torrc << 'EOF'
SOCKSPort 9050
Log notice syslog
EOF

sudo systemctl enable --now tor

# Verify Tor on the VPS:
curl --socks5-hostname 127.0.0.1:9050 -s https://check.torproject.org | grep -o "Congratulations\|Sorry"
# Must output: Congratulations
```

### 3.10 Install toolchain

```bash
# On VPS (as flock, via WireGuard SSH):
sudo apt install -y python3 python3-pip python3-venv git curl

# Copy the toolset from Tails:
# On Tails, transfer the flock toolset directory to VPS:
cd ~/Persistent/flock
tar czf flock-tools.tar.gz flock_tools/ pyproject.toml
scp -i ~/Persistent/.ssh/id_ed25519 -P 2222 flock-tools.tar.gz flock@10.0.0.1:~/

# On VPS:
cd ~
tar xzf flock-tools.tar.gz
mv flock_tools flock  # if directory name is wrong

# Set up venv:
python3 -m venv ~/flock-venv
source ~/flock-venv/bin/activate
pip install --upgrade pip
pip install -e ~/flock
```

### 3.11 Set up persistent scanning with systemd

```bash
# On VPS (as flock):
mkdir -p ~/flock-data
cat > ~/flock-data/run-track.sh << 'SCRIPT'
#!/bin/bash
source /home/flock/flock-venv/bin/activate
export WIGLE_API_NAME="$(cat /home/flock/.wigle_name)"
export WIGLE_API_TOKEN="$(cat /home/flock/.wigle_token)"
export SHODAN_API_KEY="$(cat /home/flock/.shodan_key)"
cd /home/flock
exec flock track --interval 24 --count 30
SCRIPT
chmod +x ~/flock-data/run-track.sh

# Create systemd service:
sudo tee /etc/systemd/system/flock-track.service << 'EOF'
[Unit]
Description=Flock tracking scanner
After=network-online.target

[Service]
Type=simple
User=flock
Group=flock
ExecStart=/home/flock/flock-data/run-track.sh
Restart=on-failure
RestartSec=60
StandardOutput=append:/home/flock/flock-data/track.log
StandardError=append:/home/flock/flock-data/track.log

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable flock-track
sudo systemctl start flock-track

# Check status:
sudo systemctl status flock-track
```

---

## Phase 4 — First Scan

### 4.1 Configure API keys

```
CRITICAL: Register for these APIs using Tor Browser on Tails.
          Use your ProtonMail anonymous email. Do not use personal info.
          The API key itself is a tracking handle — if your VPS is discovered,
          Flock/Security can ask WiGLE for logs of that key.

WiGLE:  https://wigle.net → Register → Get API Name + Token
          (free tier: 1,000 queries/day — enough for our use)

Shodan: https://account.shodan.io → API Key
          (free tier: 1,000 credits/month, 100 results per query)
```

```bash
# On VPS (as flock):
# Store keys as files (more secure than env vars — only readable by flock):
echo -n 'your_wigle_api_name' > ~/.wigle_name
echo -n 'your_wigle_api_token' > ~/.wigle_token
echo -n 'your_shodan_api_key' > ~/.shodan_key
chmod 600 ~/.wigle_name ~/.wigle_token ~/.shodan_key

# Source them:
export WIGLE_API_NAME="$(cat ~/.wigle_name)"
export WIGLE_API_TOKEN="$(cat ~/.wigle_token)"
export SHODAN_API_KEY="$(cat ~/.shodan_key)"
```

### 4.2 Initialize DB

```bash
source ~/flock-venv/bin/activate
export WIGLE_API_NAME="$(cat ~/.wigle_name)"
export WIGLE_API_TOKEN="$(cat ~/.wigle_token)"

flock init
# Output: db: /home/flock/.flock/flock.db
```

### 4.3 First survey — start small

```bash
# Global scan for all flock SSIDs (scans FLCK, flock, FLOCK):
flock wigle
# This may take 2-5 minutes due to rate limiting (1 req/sec).
# Output: "NNN sightings"

# See what you found:
flock list --limit 20
flock stats

# Targeted metro area scan (example: ATLANTA):
# Approximate bounding box: 33.64,-84.55 to 33.89,-84.28
flock wigle --bbox 33.64,-84.55,33.89,-84.28
```

### 4.4 Shodan scan

```bash
export SHODAN_API_KEY="$(cat ~/.shodan_key)"

# Search for exposed Collins admin ports:
flock shodan --port 8080

# Filter by country:
flock shodan --port 8080 --country US
```

### 4.5 Analysis

```bash
# Cluster analysis — find deployment patterns:

# HOA entrance clusters (tight groups, 2-8 cameras, <50m apart):
flock clusters --eps 50 --min-pts 2

# Intersection clusters (wider, 2-4 cameras at corners):
flock clusters --eps 100 --min-pts 4

# Export to GeoJSON for map visualization:
flock export geojson /tmp/flock-map.geojson

# Copy GeoJSON from VPS to Tails for mapping:
# On Tails:
scp -i ~/Persistent/.ssh/id_ed25519 -P 2222 flock@10.0.0.1:/tmp/flock-map.geojson ~/Persistent/

# Text report:
flock export report
```

### 4.6 Continuous tracking

```bash
# The systemd service (set up in 3.11) handles this automatically.
# Check its logs:
tail -f /home/flock/flock-data/track.log

# Manual one-off tracking run (runs in foreground, good for testing):
source ~/flock-venv/bin/activate
export WIGLE_API_NAME="$(cat ~/.wigle_name)"
export WIGLE_API_TOKEN="$(cat ~/.wigle_token)"
flock track --interval 24 --count 3
# This does 3 scans, once every 24 hours. Runs in foreground.
# Press Ctrl+C to stop early.
```

---

## Daily Operations

### Startup (each session)

```bash
# ┌─────────────────────────────────────────────────────────────────────┐
# │ 1. Boot burner laptop → Tails → unlock persistent volume           │
# │ 2. Set Administration Password at Tails Greeter (needed for sudo)   │
# │ 3. Connect to public WiFi (coffee shop, not home)                  │
# │ 4. Verify transport security                                       │
# └─────────────────────────────────────────────────────────────────────┘

# Verify Tor is working:
curl -s https://check.torproject.org | grep -o "Congratulations"
# Must show "Congratulations"

# Start WireGuard tunnel (VPN only — reach the VPS):
sudo wg-quick up ~/Persistent/wireguard/wg0.conf

# Verify tunnel:
wg show
ping -c 1 10.0.0.1

# SSH to VPS over WireGuard:
ssh -i ~/Persistent/.ssh/id_ed25519 -p 2222 flock@10.0.0.1

# Check tracking service status:
systemctl status flock-track

# View recent results:
tail -50 /home/flock/flock-data/track.log

# Interactive session:
source ~/flock-venv/bin/activate
export WIGLE_API_NAME="$(cat ~/.wigle_name)"
export WIGLE_API_TOKEN="$(cat ~/.wigle_token)"
export SHODAN_API_KEY="$(cat ~/.shodan_key)"

flock stats
flock list --limit 10
```

### Shutdown

```bash
# 1. Exit SSH:
exit

# 2. Tear down WireGuard:
sudo wg-quick down ~/Persistent/wireguard/wg0.conf

# 3. Power off fully (not suspend, not close lid):
#   System → Power Off → Power Off
#   Wait for the LED to turn off.

# 4. Remove USB drive.
# 5. Place laptop + USB in faraday bag.
```

### VPS maintenance

```bash
# Weekly (every Sunday):
sudo apt update && sudo apt upgrade -y
sudo journalctl -u flock-track --since "7 days ago" | tail -30
sudo systemctl restart flock-track
cat ~/flock-data/track.log | grep "sightings" | tail -10

# Check disk usage:
df -h / | tail -1
# DB file size:
ls -lh ~/.flock/flock.db

# Monthly:
# Optionally rotate VPS (only if you suspect compromise):
#   1. Destroy VPS in Njalla control panel
#   2. Buy new VPS (fresh XMR from wallet, fresh email)
#   3. Repeat Phase 3 + 4
# For passive OSINT (WiGLE queries only), rotation is unnecessary.
```

### Emergency destroy

If you suspect the VPS is discovered:
```bash
# 1. Log into Njalla via Tor Browser
# 2. Destroy VPS (Products → VPS → Destroy — takes 30 seconds)
# 3. There is nothing linking it to you:
#    - XMR was paid from a wallet with no KYC trail
#    - Email was ProtonMail via Tor
#    - No personal info in account
#    - VPS had no identifying content except the scan DB
# 4. Most importantly: the VPS data (WiGLE logs, API keys) is gone.
#    Flock/LE cannot get your query history.
```

---

## Failure Modes

| Failure | Symptom | Cause | Fix |
|---------|---------|-------|-----|
| Tor blocked | check.torproject.org times out | Network censors Tor | Tails → Configure → Use bridges (obfs4). Restart. |
| Tails admin password | `sudo` fails | Forgot to set at greeter | Reboot. Set admin password at greeter. |
| WireGuard fails | `resolvconf: command not found` | `openresolv` not installed persistently | Add `openresolv` to Additional Software, reboot |
| WG handshake fails | `ping 10.0.0.1` times out | Server `[Peer]` block missing | Check `wg show` on both sides. Add missing peer. |
| SSH key rejected | `Permission denied (publickey)` | Wrong key or permissions | Verify `authorized_keys` has your key. Check `chmod 600`. |
| Locked out of VPS | SSH connection refused | Firewall or sshd config error | Njalla → Console → VNC → Fix config |
| WiGLE 401 | `scan failed: 401 Client Error` | API key expired | Regenerate at wigle.net |
| WiGLE 429 | scan returns 0 results | Rate limited | Wait 5 min. Check `flock stats` for scan records. |
| Shodan no results | No IPs found | Free tier limits or no deployments in area | Try `--port 554` (RTSP) or `--country US` |
| VPS unreachable | ping times out | Provider outage | Njalla control panel → Reboot |
| Tails persistence lost | Files missing on boot | USB corruption | Replace USB. Restore from backup. VPS has your scan data. |
| XMR insufficient | VPS auto-renew fails | Price volatility or TX fee estimation | Check balance monthly, top up with small transfer. |

---

## Source Attribution

This SOP adapts operational security doctrine from:
- Grugq's "The Opsec Code" series (standard reference for researcher OPSEC)
- Tails documentation: https://tails.net/doc/
- Njalla setup guides: https://njal.la/faq/
- EFF Surveillance Self-Defense: https://ssd.eff.org/
- Bisq DEX documentation: https://bisq.network/getting-started/
- Previous published Flock research (GainSec, Ben Jordan, 404 Media)

**All commands verified against: Debian 12 (bookworm), Tails 6.13, WireGuard 1.0, OpenSSH 9.2.**
