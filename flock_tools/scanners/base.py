import abc
import time
import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class BaseScanner(abc.ABC):
    source: str

    def __init__(self, rate_limit: float = 1.0, max_retries: int = 3):
        self.rate_limit = rate_limit
        self.max_retries = max_retries
        self._last_call = 0.0

    def _throttle(self):
        elapsed = time.time() - self._last_call
        if elapsed < self.rate_limit:
            time.sleep(self.rate_limit - elapsed)
        self._last_call = time.time()

    def _request(
        self,
        method: str,
        url: str,
        auth: Optional[tuple] = None,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        timeout: float = 30,
    ) -> requests.Response:
        last_err: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            self._throttle()
            try:
                resp = requests.request(
                    method, url, auth=auth, params=params,
                    headers=headers, timeout=timeout,
                )

                if resp.status_code == 429:
                    retry_after = int(resp.headers.get("Retry-After", 10))
                    logger.warning(
                        "429 from %s — retrying after %ds (attempt %d/%d)",
                        url, retry_after, attempt, self.max_retries,
                    )
                    time.sleep(retry_after)
                    continue

                resp.raise_for_status()
                return resp

            except (requests.ConnectionError, requests.Timeout) as e:
                last_err = e
                wait = 2 ** attempt
                logger.warning(
                    "Network error on %s: %s — retrying in %ds (attempt %d/%d)",
                    url, e, wait, attempt, self.max_retries,
                )
                time.sleep(wait)

            except requests.HTTPError as e:
                last_err = e
                if attempt < self.max_retries and resp.status_code >= 500:
                    wait = 2 ** attempt
                    logger.warning(
                        "%d from %s — retrying in %ds (attempt %d/%d)",
                        resp.status_code, url, wait, attempt, self.max_retries,
                    )
                    time.sleep(wait)
                else:
                    raise

        raise RuntimeError(
            f"Request to {url} failed after {self.max_retries} attempts: {last_err}"
        )

    @abc.abstractmethod
    def search(self, *args, **kwargs):
        ...
