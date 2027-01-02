"""A simple rate limit: each address can send only a few requests per minute."""

import time

MAX_REQUESTS = 30
WINDOW_SECONDS = 60

recent_requests = {}  # address -> times of its requests in the last minute


def is_allowed(address, now=None):
    """Return True and remember the request, or return False if there were too many."""
    now = time.monotonic() if now is None else now
    forget_old_requests(now)
    times = recent_requests.setdefault(address, [])
    if len(times) >= MAX_REQUESTS:
        return False
    times.append(now)
    return True


def forget_old_requests(now):
    """Remove requests older than one minute, so the dictionary stays small."""
    for address, times in list(recent_requests.items()):
        times[:] = [moment for moment in times if now - moment < WINDOW_SECONDS]
        if not times:
            recent_requests.pop(address, None)
