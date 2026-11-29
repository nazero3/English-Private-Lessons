"""Address used to bucket failed code attempts.

The TCP peer is the address we actually accepted. When that peer is a
private proxy (the arcade nginx on the docker network, or loopback),
the student address is the X-Real-IP that proxy set. A public peer
cannot supply the header, so one school proxy is not the bucket for
every student, and a direct caller cannot pick someone else's bucket.
"""

from __future__ import annotations

import ipaddress

from fastapi import Request


def client_address(request: Request) -> str:
    peer = request.client.host if request.client else ""
    if _trusted_proxy(peer):
        forwarded = _ip(request.headers.get("x-real-ip"))
        if forwarded:
            return forwarded
    return _ip(peer) or (peer or "unknown")[:64]


# Same nets nginx accepts in set_real_ip_from. is_private is the wrong
# check here: this interpreter also marks documentation ranges private,
# and those ranges are not the arcade proxy.
_PROXY_NETS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("fc00::/7"),
)


def _trusted_proxy(host: str) -> bool:
    parsed = _ip(host)
    if parsed is None:
        return False
    addr = ipaddress.ip_address(parsed)
    if addr.is_loopback:
        return True
    return any(addr in net for net in _PROXY_NETS)


def _ip(value: str | None) -> str | None:
    if not value:
        return None
    candidate = value.strip().split(",")[0].strip()
    if candidate.startswith("[") and "]" in candidate:
        candidate = candidate[1 : candidate.index("]")]
    if "%" in candidate:
        candidate = candidate.split("%", 1)[0]
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None
