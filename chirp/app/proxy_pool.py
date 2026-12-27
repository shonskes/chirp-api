"""
Handles the proxy logic: loads proxies from a file, gives each one its own Chirp session
(session -> boot -> challenge -> validate, all sent through that proxy), signs requests,
and spreads them over the proxies within their rate limits.
"""
import asyncio
import time

import httpx

from .rate_limit import RateLimiter
from .session import open_session

BASE_URL = "https://chirp.clerix.io"


def browser_headers(key):
    """The headers Firefox on Linux sends with the website's API calls (captured in DevTools).
    Firefox matches the captured device fingerprint (platform Linux x86_64, mem 0)."""
    return {
        "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:162.0) Gecko/20100101 Firefox/162.0",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",  # httpx can't decode br/zstd without extra packages
        "Referer": f"{BASE_URL}/?t={key}",
        "Origin": BASE_URL,
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "Pragma": "no-cache",
        "Cache-Control": "no-cache",
        "x-tester": key,
    }


class Proxy:
    def __init__(self, line, key):
        host, port, user, password = line.split(":")
        self.client = httpx.AsyncClient(
            proxy=f"http://{user}:{password}@{host}:{port}",
            base_url=BASE_URL, headers=browser_headers(key), timeout=15)
        # Per minute. Chirp allows 10 searches per proxy, but the last 2 return fake posts
        self.limits = {"lookup": RateLimiter(130), "search": RateLimiter(8)}
        self.session = None
        self.lock = asyncio.Lock()

    async def get_session(self):
        async with self.lock:  # so parallel requests don't all open one
            if self.session is None or not self.session.is_valid():
                # boot, challenge and validate count as searches
                while wait := self.limits["search"].wait_time(3):
                    await asyncio.sleep(wait)
                self.session = await open_session(self.client, self.session)
            return self.session


class ProxyPool:
    def __init__(self, path, key):
        self.proxies = [Proxy(line, key) for line in open(path).read().split()]
        # Chirp also counts searches per device, and all proxies share ours
        self.device_limit = RateLimiter(15)

    async def get(self, kind, number=None, max_wait=65):
        """Returns the number of the least used proxy that can send now, with the slot already counted.
        Pass a number to insist on that proxy (e.g. to follow a cursor on the session that made it)."""
        deadline = time.monotonic() + max_wait
        numbers = range(len(self.proxies)) if number is None else [number]
        while kind == "search" and (wait := self.device_limit.wait_time()):
            if time.monotonic() + wait > deadline:
                raise httpx.HTTPError(f"search limit reached, try again in {wait:.0f} seconds")
            await asyncio.sleep(wait)
        while True:
            waits = []
            for n in sorted(numbers, key=lambda n: len(self.proxies[n].limits[kind].sent)):
                wait = self.proxies[n].limits[kind].wait_time()
                if wait == 0:
                    return n
                waits.append(wait)
            if time.monotonic() + min(waits) > deadline:
                raise httpx.HTTPError(f"all proxies are busy, try again in {min(waits):.0f} seconds")
            await asyncio.sleep(min(waits))
