import abc
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class BaseScanner(abc.ABC):
    source: str

    def __init__(self, rate_limit: float = 1.0):
        self.rate_limit = rate_limit
        self._last_call = 0.0

    def _throttle(self):
        elapsed = time.time() - self._last_call
        if elapsed < self.rate_limit:
            time.sleep(self.rate_limit - elapsed)
        self._last_call = time.time()

    @abc.abstractmethod
    def search(self, *args, **kwargs):
        ...
