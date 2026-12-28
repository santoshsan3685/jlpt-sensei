import threading
import time
from collections import defaultdict, deque


class SlidingWindow:
    """In-memory limiter: fine for one API instance, which is what the free plan runs."""

    def __init__(self, per_client: int, overall: int, seconds: float = 60) -> None:
        self.per_client, self.overall, self.seconds = per_client, overall, seconds
        self._all: deque[tuple[float, str]] = deque()
        self._counts: dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()  # sync routes run in a thread pool

    def allow(self, client: str) -> bool:
        with self._lock:
            return self._allow(client)

    def _allow(self, client: str) -> bool:
        now = time.monotonic()
        while self._all and self._all[0][0] <= now - self.seconds:
            _, old = self._all.popleft()
            self._counts[old] -= 1
            if not self._counts[old]:
                del self._counts[old]
        if len(self._all) >= self.overall or self._counts.get(client, 0) >= self.per_client:
            return False
        self._all.append((now, client))
        self._counts[client] += 1
        return True
