"""Slows password and PIN guessing on the sign-in routes.

Two limits share one window. The first is for one account from one address,
so a stranger cannot lock a parent out from elsewhere. The second is for one
account from every address, so changing address does not buy more guesses.

Counts live in this process. The API runs one worker, and a restart clearing
them is acceptable. More workers would each keep their own count.
"""

from __future__ import annotations

import ipaddress
import time
from collections import deque
from collections.abc import Callable
from threading import Lock

from fastapi import HTTPException, Request

WINDOW_SECONDS = 15 * 60
MAX_PER_ADDRESS = 5
MAX_PER_ACCOUNT = 30
_PRUNE_ABOVE = 10_000


class LoginGuard:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._failures: dict[tuple[str, str], deque[float]] = {}
        self._lock = Lock()

    def refuse_if_blocked(self, account: str, request: Request) -> None:
        """Call before the password is checked, so a blocked guess learns nothing."""
        with self._lock:
            waits = [self._wait(key, limit) for key, limit in self._limits(account, request)]
        wait = max(waits)
        if wait > 0:
            raise HTTPException(
                status_code=429,
                detail="محاولات كثيرة. انتظر قليلاً ثم حاول مجدداً. / Too many attempts. Try again later.",
                headers={"Retry-After": str(int(wait) + 1)},
            )

    def record_failure(self, account: str, request: Request) -> None:
        now = self._clock()
        with self._lock:
            if len(self._failures) > _PRUNE_ABOVE:
                self._failures = {k: v for k, v in self._failures.items() if v[-1] > now - WINDOW_SECONDS}
            for key, _limit in self._limits(account, request):
                self._failures.setdefault(key, deque(maxlen=MAX_PER_ACCOUNT)).append(now)

    def record_success(self, account: str, request: Request) -> None:
        """Forget this address only. The account-wide count still sees other addresses."""
        with self._lock:
            self._failures.pop((account, client_address(request)), None)

    def _limits(self, account: str, request: Request) -> list[tuple[tuple[str, str], int]]:
        return [((account, client_address(request)), MAX_PER_ADDRESS), ((account, "*"), MAX_PER_ACCOUNT)]

    def _wait(self, key: tuple[str, str], limit: int) -> float:
        stamps = self._failures.get(key)
        if not stamps:
            return 0
        oldest_kept = self._clock() - WINDOW_SECONDS
        while stamps and stamps[0] <= oldest_kept:
            stamps.popleft()
        if not stamps:
            del self._failures[key]
            return 0
        return stamps[-limit] - oldest_kept if len(stamps) >= limit else 0


def client_address(request: Request) -> str:
    """The visitor's address behind Caddy and nginx.

    Each proxy appends the peer it saw, so the right-most public address is
    the one our own proxy recorded. Anything left of it was sent by the caller.
    The header counts only when the direct peer is itself on a private network.
    """
    peer = request.client.host if request.client else ""
    if _is_public(peer):
        return peer
    for hop in reversed(request.headers.get("x-forwarded-for", "").split(",")):
        if _is_public(hop.strip()):
            return hop.strip()
    return peer or "unknown"


def _is_public(value: str) -> bool:
    try:
        return ipaddress.ip_address(value).is_global
    except ValueError:
        return False


login_guard = LoginGuard()
