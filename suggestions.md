# Anonymity & Operational Security (OPSEC) Suggestions

## 1. Staying Anonymous During Attacks
To maintain high anonymity, you must decouple your physical identity from your digital footprint at every layer of the attack lifecycle.

### Network Layer
* **Multi-Tiered Proxying:** Never connect directly. Use a chain: `Your Machine -> Tor/VPN -> Residential Proxy -> Target`.
* **Residential Proxies:** Avoid data center IPs (AWS, DigitalOcean) for recon; they are easily flagged. Use residential IP pools to appear as a standard home user.
* **DNS over HTTPS (DoH):** Always use DoH to prevent DNS hijacking or sniffing by local ISPs.
* **Traffic Jittering:** Implement random delays between requests to break temporal patterns that EDR/IDS look for.

### Host Layer
* **MAC Address Randomization:** Before any wireless or local network recon, rotate your MAC address.
* **Fingerprint Masking:** Use tools like `uTLS` to randomize TLS fingerprints (JA3) so your Python/Go client doesn't look like a standard library.
* **Metadata Stripping:** Always run `exiftool` or custom scripts on any files/payloads generated to remove timestamps, hostnames, and user IDs.

### Application Layer
* **Protocol Mimicry:** Exfiltrate data via common protocols (HTTPS, DNS, NTP) rather than custom TCP ports.
* **Dead Drop Resolvers:** Use public services (GitHub Gists, Pastebin, Twitter/X bios) to host C2 IP addresses instead of hardcoding them.

## 2. Purchasing a VPS Anonymously
A VPS is your "Jump Box." If the VPS is tied to your credit card, your anonymity is gone.

### Payment Methods
* **Cryptocurrency (The Gold Standard):** Use Monero (XMR) for maximum privacy. Bitcoin is okay if tumbled/mixed, but XMR is natively anonymous.
* **Privacy-Focused Prepaid Cards:** Use virtual cards (like Privacy.com, though they require identity) or physical prepaid Visa/Mastercards bought with cash.
* **Crypto-to-VPS Providers:** Use providers that accept crypto directly without requiring a full KYC (Know Your Customer) process.

### Recommended Anonymous VPS Providers
* **Njalla:** Founded by Pirate Parties; focuses heavily on privacy and allows registration via email + crypto.
* **Vultr/Linode (with caution):** Good if you use a burner email and crypto, but they may eventually ask for KYC.
* **OrangeWebsite:** Based in Iceland, known for high privacy and crypto support.
* **BuyVM:** Excellent for low-cost, high-performance slices with crypto options.

### Registration Best Practices
* **Burner Identity:** Use a dedicated "Ops" email (ProtonMail or Tutanota) created via Tor/VPN.
* **No Real Name:** Use an alias for the account registration.
* **Access via VPN/Tor:** Always access your VPS management dashboard through a different proxy than the one you use for the actual attack.
