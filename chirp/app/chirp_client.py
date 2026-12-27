"""
The API logic implementation, everything that talks to chirp (requests, tokens, sessions).
"""
import os
import time
from urllib.parse import quote

import httpx
from dotenv import load_dotenv

from helper.decode import decode

from .proxy_pool import ProxyPool

load_dotenv("app/.env")
pool = ProxyPool("proxy_pool.txt", os.environ["TESTER_KEY"])
cache = {}
CACHE_SECONDS = 300


async def send(kind, method, path, body=None, number=None):
    """Sends a request and returns the decoded answer and the number of the proxy that got it."""
    key = (path, str(body), number)
    if key in cache and cache[key][0] > time.monotonic():
        return cache[key][1]
    problem = ""
    for _ in range(3):
        n = await pool.get(kind, number)
        proxy = pool.proxies[n]
        limit = pool.device_limit if kind == "search" else proxy.limits[kind]
        try:
            session = await proxy.get_session()
            response = await proxy.client.request(
                method, path, json=body, headers=session.signed_headers(method, path))
        except httpx.HTTPError as error:
            problem = f"proxy {n + 1}: {type(error).__name__} {error}"
            for proxy_limit in proxy.limits.values():
                proxy_limit.block(30)
            continue
        if response.status_code == 401:
            problem = "session expired"
            proxy.session = None
        elif response.status_code == 429:
            problem = "rate limited"
            limit.block(int(response.headers.get("retry-after", 10)))
        elif int(response.headers.get("x-edge-score", 100)) < 50:
            problem = "chirp returned fake data"
            limit.block(20)
        elif response.status_code != 200:
            raise httpx.HTTPError(f"chirp answered {response.status_code}: {response.text[:200]}")
        else:
            message = "TA" if kind == "lookup" else "Resp"
            result = decode(response.content, session.boot.schema, session.boot.time_offset, message), n
            cache[key] = time.monotonic() + CACHE_SECONDS, result
            return result
    raise httpx.HTTPError(f"gave up after 3 tries, last problem: {problem}")


async def lookup(text):
    raw, _ = await send("lookup", "GET", "/api/v1/typeahead?q=" + quote(text, safe=""))
    return raw


async def search(filters, cursor=None):
    # A cursor only works in the session that made it, so ours starts with the proxy number
    number = None
    if cursor:
        number, chirp_cursor = cursor.split(".", 1)
        number, filters = int(number), {**filters, "cursor": chirp_cursor}
    raw, number = await send("search", "POST", "/api/v1/search/posts", filters, number)
    if raw["next_cursor"]:
        raw = {**raw, "next_cursor": f"{number}.{raw['next_cursor']}"}
    return raw
