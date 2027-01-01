from ipaddress import ip_address, ip_network
from typing import Annotated
from uuid import UUID

from fastapi import Header, HTTPException, Request

from app.services.rate_limit import SlidingWindow

# Anonymous learners are identified by a random ID that their browser keeps.
DeviceId = Annotated[UUID, Header(alias="X-Device-Id")]

# Writing answers needs no login yet, so cap it: per caller, and overall in case someone has many
# addresses. MAX_LEARNER_BYTES bounds total storage.
attempt_window = SlidingWindow(per_client=60, overall=600)


def client_address(request: Request) -> str:
    """The caller's address, from the one header they can't fake on Render.

    Cloudflare sits in front of Render, sets CF-Connecting-IP and refuses requests that bring their
    own. X-Forwarded-For is not used, because callers can put any address in it. Without a valid
    header, callers share the proxy's limit: stricter than intended, but not a way around it.
    """
    try:
        address = ip_address(request.headers.get("CF-Connecting-IP", ""))
    except ValueError:
        return request.client.host if request.client else "unknown"
    if address.version == 6:  # one connection gets a whole /64 of addresses
        return str(ip_network((address.packed[:8] + bytes(8), 64)))
    return str(address)


def limit_attempts(request: Request) -> None:
    """Call from inside the route, so requests that fail validation don't use up the limit."""
    if not attempt_window.allow(client_address(request)):
        raise HTTPException(429, "Too many answers in a short time. Try again in a minute.")
