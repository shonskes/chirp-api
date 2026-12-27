"""
The API, endpoints and server setup.
"""
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import chirp_client, models

app = FastAPI(title="Chirp API")


@app.get("/lookup")
async def lookup(q: str):
    return models.clean_lookup(await chirp_client.lookup(q))


@app.get("/search")
async def search(request: Request):
    return models.clean_search(await chirp_client.search(dict(request.query_params)))


@app.exception_handler(httpx.HTTPError)
async def chirp_failed(request, error):
    return JSONResponse({"error": str(error)}, status_code=502)
