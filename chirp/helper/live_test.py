"""
Runs the API against the live site and saves the results in live_results.txt.
Start the API first, then: python helper/live_test.py
"""
import asyncio
import json
import time

import httpx

FILTERS = [
    {"place_id": 120},
    {"hashtag_id": 72314},
    {"place_id": 102, "hashtag_id": 72314},
    {"place_id": 120, "min_likes": 1000},
    {"place_id": 120, "since": 1767000000},
    {"place_id": 120, "until": 1767000000},
]


async def main():
    out = open("live_results.txt", "a")

    def log(*parts):
        line = " ".join(map(str, (time.strftime("%H:%M:%S"), *parts)))
        print(line[:200], flush=True)
        out.write(line + "\n")
        out.flush()

    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=200) as client:
        response = await client.get("/lookup", params={"q": "w"})
        log("LOOKUP w", response.status_code, response.text)

        started = time.time()
        stamp = int(started)  # new words every run, so the cache doesn't answer
        responses = await asyncio.gather(*(client.get("/lookup", params={"q": f"{stamp}{i}"}) for i in range(200)))
        good = sum(r.status_code == 200 for r in responses)
        log(f"SPEED {good} of 200 lookups in {time.time() - started:.1f}s")

        started = time.time()
        responses = await asyncio.gather(*(client.get("/search", params=f) for f in FILTERS))
        log(f"SPEED {sum(r.status_code == 200 for r in responses)} of {len(FILTERS)} searches in {time.time() - started:.1f}s")
        for filters, response in zip(FILTERS, responses):
            data = response.json()
            log("SEARCH", json.dumps(filters), response.status_code, "total", data.get("total"), data.get("detail", ""))
            for post in data.get("posts", []):
                place = post["place"]["name"] if post["place"] else "no place"
                out.write(f"  {post['created_at'][:16]}  @{post['author']['name']}  ({place})  id {post['id']}\n"
                          f"    {post['text']}\n"
                          f"    likes {post['likes']}, replies {post['replies']}, reposts {post['reposts']}, "
                          f"impressions {post['impressions']}\n")

        ids, cursor, page = [], None, 0
        while page == 0 or cursor:
            response = await client.get("/search", params={"q": "weather", **({"cursor": cursor} if cursor else {})})
            data = response.json()
            if response.status_code != 200:
                log("PAGING stopped", response.status_code, data)
                return
            page, cursor = page + 1, data["next_cursor"]
            ids += [post["id"] for post in data["posts"]]
            log("PAGING page", page, "posts", len(ids), "unique", len(set(ids)), "of", data["total"])
        log("PAGING reached the end")


asyncio.run(main())
