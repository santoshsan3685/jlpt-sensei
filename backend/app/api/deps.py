from typing import Annotated
from uuid import UUID

from fastapi import Header, HTTPException, Request

from app.services.rate_limit import SlidingWindow

# Anonymous learners are identified by a random ID that their browser keeps.
DeviceId = Annotated[UUID, Header(alias="X-Device-Id")]

# Writing answers needs no login yet, so cap it. The client address can be spoofed through proxy
# headers, so the overall cap bounds the write rate and MAX_LEARNER_BYTES bounds total storage.
attempt_window = SlidingWindow(per_client=60, overall=600)


def limit_attempts(request: Request) -> None:
    """Call from inside the route, so requests that fail validation don't use up the limit."""
    if not attempt_window.allow(request.client.host if request.client else "unknown"):
        raise HTTPException(429, "Too many answers in a short time. Try again in a minute.")
