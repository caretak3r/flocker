import random
import time

class ProxyManager:
    """
    Manages a pool of proxies and provides rotation logic for anonymous requests.
    Supports standard HTTP/SOCKS5 proxies and Tor integration.
    """
    def __init__(self, proxy_list=None, use_tor=False):
        self.proxies = proxy_list if proxy_list else []
        self.use_tor = use_tor
        self.current_proxy = None
        self._rotate()

    def _rotate(self):
        """Rotates to a new proxy from the list."""
        if self.use_tor:
            self.current_proxy = "socks5h://127.0.0.1:9050" # Default Tor SOCKS port
        elif self.proxies:
            self.current_proxy = random.choice(self.proxies)
        else:
            self.current_proxy = None

    def get_proxy(self):
        """Returns the current proxy or rotates if needed."""
        # In a real implementation, we might rotate based on time or request count
        self._rotate()
        return self.current_proxy

    def get_jittered_delay(self, base_seconds):
        """Returns a delay with added jitter to break temporal patterns."""
        jitter = random.uniform(0.5, 1.5)
        return base_seconds * jitter

if __name__ == "__main__":
    # Quick Test
    proxies = ["http://proxy1.com:8080", "http://proxy2.com:8080"]
    pm = ProxyManager(proxy_list=proxies)
    print(f"Initial Proxy: {pm.get_proxy()}")
    print(f"Jittered Delay (5s): {pm.get_jittered_delay(5):.2f}s")
