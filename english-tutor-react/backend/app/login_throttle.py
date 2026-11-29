"""Failed sign-in counter.

Five failures on one account, or forty from one client address, inside
fifteen minutes refuse the next attempt. A successful sign-in clears
that account only. One good password must not reset the address bucket
that stops a single machine from trying many accounts.

The API process is one uvicorn worker, so this memory is the whole
limit. A second worker would keep its own count.
"""

from __future__ import annotations

import math
import threading
import time
from collections.abc import Callable


class LoginThrottle:
    def __init__(
        self,
        *,
        account_limit: int = 5,
        address_limit: int = 40,
        window_seconds: int = 15 * 60,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.account_limit = account_limit
        self.address_limit = address_limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def retry_after(self, account: str, address: str) -> int | None:
        """Seconds until the next attempt is allowed, or None when it is."""
        with self._lock:
            now = self._clock()
            waits = [
                self._wait(key, limit, now)
                for key, limit in (
                    (self._account_key(account), self.account_limit),
                    (self._address_key(address), self.address_limit),
                )
            ]
            pending = [wait for wait in waits if wait is not None]
            if not pending:
                return None
            return max(1, max(pending))

    def record_failure(self, account: str, address: str) -> None:
        with self._lock:
            now = self._clock()
            for key in (self._account_key(account), self._address_key(address)):
                stamps = self._live(key, now)
                stamps.append(now)
                self._failures[key] = stamps

    def record_success(self, account: str) -> None:
        """Drop this account's failures. The address bucket stays."""
        with self._lock:
            self._failures.pop(self._account_key(account), None)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()

    def _wait(self, key: str, limit: int, now: float) -> int | None:
        stamps = self._live(key, now)
        if stamps:
            self._failures[key] = stamps
        else:
            self._failures.pop(key, None)
        if len(stamps) < limit:
            return None
        remaining = self.window_seconds - (now - stamps[0])
        return max(1, math.ceil(remaining))

    def _live(self, key: str, now: float) -> list[float]:
        cutoff = now - self.window_seconds
        return [stamp for stamp in self._failures.get(key, []) if stamp > cutoff]

    @staticmethod
    def _account_key(account: str) -> str:
        return f"account\0{account}"

    @staticmethod
    def _address_key(address: str) -> str:
        return f"address\0{address}"


login_throttle = LoginThrottle()
