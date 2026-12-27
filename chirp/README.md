# Client usage guide
## Setup
Run everything from this folder (`chirp/`).
```
cd chirp
pip install -r requirements.txt
export TESTER_KEY=<your key>
```
Put the proxies in `proxy_pool.txt`, one `host:port:username:password` per line (10 at most).
## Run
```
uvicorn app.main:app
```
- `/lookup?q=warsaw`: places, hashtags and users with their ids
- `/search?place_id=112`: posts. Filters: `q`, `place_id`, `hashtag_id` (at least one), `min_likes`, `since`, `until` (unix timestamps). For the next page, send the same search with `cursor=<next_cursor>`

## Limits
- Paging stops at 20 pages (400 posts), which is where Chirp stops. To see older posts, search again with `until`.
- Chirp allows about 15 new searches a minute per device. Extra ones wait up to about a minute for a free slot. Repeated searches are answered from a 5-minute cache.

`python helper/live_test.py` checks the running API against the live site. My results are in `live_results.txt`.
