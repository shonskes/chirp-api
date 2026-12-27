# Research plan for the 3-hour key

The clock starts with the first request that carries the key. **Opening the website with `?t=<KEY>` counts.**

## Before starting the clock
- [ ] `TESTER_KEY` is in `app/.env`
- [ ] Packages installed
- [ ] Browser open with DevTools > Network: "Preserve log" on, "Disable cache" on, filter on Fetch/XHR
- [ ] `research_notes.md` open next to it
- [ ] Three uninterrupted hours

## Timetable
| Time | Do | Done when |
|---|---|---|
| 0:00 - 0:25 | **Explore.** Write down the time, open the site, use every feature and filter once. Export a HAR **outside the repo** (it contains the key) | Every filter in the UI has a request in the log |
| 0:25 - 0:50 | **Inventory.** Fill notes sections 1 and 2. Search the JS bundle for `/api`, `x-`, `token`, `cursor`, `sort`, `filter` | You know the lookup request, the search request and where any token comes from |
| 0:50 - 1:10 | **Headers.** Run `probe.py`, then remove headers one by one | Python gets the same response as the browser, with the smallest header set |
| 1:10 - 1:40 | **Lookup, search, paging.** Save one raw response per entity type, per filter, per error, and the last page | Sections 5, 6 and 7 filled, raw responses saved |
| 1:40 - 1:55 | **Proxies and limits.** Try each proxy once, then raise the rate slowly through one proxy until it refuses | You know the limit, and whether it is per IP or per key |
| 1:55 - 2:35 | **Wire it up.** Fill the TODOs in `app/chirp_client.py` and `app/models.py` | `/lookup` and `/search` return real data |
| 2:35 - 2:55 | **Prove it live.** 20 lookups/s and 5 searches/s through your own API, and page to the end | Numbers written in section 8 |
| 2:55 - 3:00 | Spare | |

If you are behind, cut from exploring edge cases. Do not cut the last two working blocks: after the key expires you cannot test the API for real.

## Command
`python helper/probe.py "/some/path?q=london"` sends the same request four ways and prints the results.
Paste the browser's headers into `BROWSER` in that file, then delete them one by one to see which matter.

## Questions that decide the design
1. Is there a token or cookie from an earlier request? What is it tied to (IP, key, time)?
2. Is the rate limit per IP, per key or per session? **If it is per key, the proxies add no capacity.**
3. Can each proxy sustain 2 lookups/s and 0.5 searches/s? That is what 20/s and 5/s need across 10 proxies.
4. Does a paging cursor still work from a different proxy?
5. Can several ids and filters be combined in one search? Is it AND or OR?
6. Does the site report failure with a status code, or with 200 and an empty or fake result?
