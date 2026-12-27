"""
The API, endpoints and server setup.
"""
from typing import Optional

import httpx
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse

from . import chirp_client, models

app = FastAPI(title="Chirp API")


@app.get("/lookup")
async def lookup(q: str):
    """Text to places, hashtags and users with their ids."""
    return models.clean_lookup(await chirp_client.lookup(q))


@app.get("/search")
async def search(q: Optional[str] = None, place_id: Optional[int] = None, hashtag_id: Optional[int] = None,
                 min_likes: Optional[int] = None, since: Optional[int] = None, until: Optional[int] = None,
                 cursor: Optional[str] = Query(None, pattern=r"^\d\.[\w-]+$")):
    """Ids and filters to posts, 20 per page. Needs q, place_id or hashtag_id. `since` and `until` are unix timestamps."""
    filters = {"q": q, "place_id": place_id, "hashtag_id": hashtag_id, "min_likes": min_likes, "since": since, "until": until}
    filters = {name: value for name, value in filters.items() if value is not None}
    return models.clean_search(await chirp_client.search(filters, cursor))


@app.exception_handler(httpx.HTTPError)
async def chirp_failed(request, error):
    return JSONResponse({"detail": str(error)}, status_code=502)
