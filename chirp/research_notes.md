# Research Notes

## timeline
START: 13:55
TOKEN_EXPIRES: 16:55
## Research Plan
Before starting the timer on my token, id want to map out everything I want to find out.

### Site Map
- Which pages and features exist?
- What does each feature do in the UI?
- How does the GUI look like?

### Request Layout
| Feature | Method + endpoint | Parameters / body | Headers / cookies needed | Response shape |

Create a spreadsheet and fill in the gaps for each of those fields

### Authentication and Session
- How is the key used?
- What cookies get set, and by which request?
- Are there more tokens? Where do they come from? How long do they last?

### Anti-Bot Checks
- Which headers are actually required?
- Is there a JS challenge, or a value computed in JS?
- Anything based on fingerprints or behavior?

### Lookup (Finding Ids)
- Which entity types exist? (places, hashtags, people)
- One endpoint per type, or one shared endpoint with a type parameter?
- How does matching work?
- How many results per lookup? Can I ask for more?
- What do ids look like?

### Search
- Every filter from the UI **and** from the JS bundle (look for parameters the UI doesn't show)
- The format and valid values of each filter
- Can filters be combined? Several ids of the same type?
- Sorting options?

### Rate Limits
- The limit per IP? Per key? Per endpoint?
- What happens when you exceed it?
- Calculation: 10 proxies × the per-IP limit >= 20 lookups/s and 5 searches/s?

### Proxies
- Does each proxy work? Its latency?

### Output Design
- Which fields I keep and drop for each entity type and for posts, and why
- My clean JSON format


## Browser Based Research
I started by playing with the UI and seeing what's going on. We have a simple blank site with a search bar, upon input inside the search bar there's a list of things related to our search.

For example:
![](__assets__/Pasted%20image%2020261227140448.png)

We see 3 types of objects: Place, Hashtag, usernames. Upon clicking on a place or a hashtag we're getting a page consisting of all posts featuring that place or hashtag, page isn't loaded fully we would have to press load more to get more posts. 

However upon pressing on one of the usernames were not getting their posts, which is weird and I think we can use the API to find a way to do that. Also every object has an id next to it but the usernames don't.

A post looks like that:
![](__assets__/Pasted%20image%2020261227141107.png)

I think this concludes our "Site Map" goal from before for now and we could continue.

## Request Layout

| Feature                    | Method + endpoint                                | Parameters / body                                                                                                                                                                                                                                                                                                                                                                                                                                                               | Headers / cookies needed                                                                                                                                                               | Response shape                                                                                                                              |
| -------------------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Token based authentication | GET https://chirp.clerix.io/?t=TESTER_TOKEN      | Only query param being token                                                                                                                                                                                                                                                                                                                                                                                                                                                    | No custom special headers                                                                                                                                                              | 200 OK and we get redirected                                                                                                                |
| Session creation           | POST https://chirp.clerix.io/api/v1/session      | None                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | Request:<br><br>Referrer added and x-tester<br><br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id                           | "token":"TOKEN","ttlMs":1200000<br>JSON representing a session token and a ttl in ms.                                                       |
| Booting the page           | GET https://chirp.clerix.io/api/v1/boot          | None                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | Request:<br>x-session<br>x-tester<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id<br>                                     | obfuscated JS code the table to how to read the protobuf in the following responses                                                         |
| Challenge                  | GET https://chirp.clerix.io/api/v1/challenge     | None                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | Request:<br>x-session<br>x-tester<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id                                         | {"nonce":"NONCE","bits":16,"ttlMs":20000}<br>A JSON containing the challenge                                                                |
| Validate                   | POST https://chirp.clerix.io/api/v1/validate     | {"nonce":"NONCE","pow":23259,"proof":"eb001f2317370701f2343ebda2b5d4a15149c7213ab14351c7046ea0e57005eb","device":{"platform":"Linux x86_64","hw":8,"mem":0,"sw":2560,"sh":1440,"dpr":1,"tz":-120,"lang":"en-US","canvas":"9be53c872fc5326c371f9418494ba4f5a3f73456a6cc02cc0cb5b3cb757a40df","webgl":"llvmpipe, or similar","fonts":"0d6744509c77e623f17f53952b5840d6ab32e114f0919049449f510f54883244","touch":0}}<br><br><br>Fingerprint of our device and the challenge answer | Request:<br>x-edge-key<br>x-seq<br>x-session<br>x-tester<br>x-sig<br>x-ts<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id | {"ok":true,"ttlMs":150000}<br>Confirms the challenge                                                                                        |
| Searching a value          | POST https://chirp.clerix.io/api/v1/search/posts | q: "a" <br>the value we searched for (enter key pressed)                                                                                                                                                                                                                                                                                                                                                                                                                        | Request:<br>x-edge-key<br>x-seq<br>x-session<br>x-tester<br>x-sig<br>x-ts<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id | protobuf value containing some new api url: <br>/api/v1/export<br>I assume since a alone isnt searchable <br>                               |
| Search bar                 | GET https://chirp.clerix.io/api/v1/typeahead?q=a | query param containing our search                                                                                                                                                                                                                                                                                                                                                                                                                                               | Request:<br>x-edge-key<br>x-seq<br>x-session<br>x-tester<br>x-sig<br>x-ts<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id | protobuf value containing all of the available places, hashtags and username with our searched string along side the /api/v1/export api<br> |
| Clicking on a hashtag      | POST https://chirp.clerix.io/api/v1/search/posts | {"hashtag_id":72314}                                                                                                                                                                                                                                                                                                                                                                                                                                                            | Request:<br>x-edge-key<br>x-seq<br>x-session<br>x-tester<br>x-sig<br>x-ts<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id | protobuf value containing all of the available posts with our searched hashtag alongside the /api/v1/export                                 |
| Clicking on a place<br>    | POST https://chirp.clerix.io/api/v1/search/posts | {"place_id":114}                                                                                                                                                                                                                                                                                                                                                                                                                                                                | Request:<br>x-edge-key<br>x-seq<br>x-session<br>x-tester<br>x-sig<br>x-ts<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id | protobuf value containing all of the available posts with our searched place along side /api/v1/export                                      |
| Clicking on a username     | POST https://chirp.clerix.io/api/v1/search/posts | {"q":"perfect_terrace22"}<br>looks like the regular search without any clicking                                                                                                                                                                                                                                                                                                                                                                                                 | Request:<br>x-edge-key<br>x-seq<br>x-session<br>x-tester<br>x-sig<br>x-ts<br>Response:<br>ratelimit-limit<br>ratelimit-remaining<br>ratelimit-reset<br>ratelimit-scope<br>x-request-id | protobuf value containing the <br>/api/v1/export api url                                                                                    |

That's the table completed now we can take a closer look at the anomaly with the user ids being 0 in the ui and to look at the values of all the new headers we saw.

Using Claude we can take the protobuf table from boot and write a small helper in python to get the real values:
```json
### typeahead?q=pe 
{
  "items": [
    {
      "label": "#perfume",
      "count": 158,
      "id": 33576,
      "type": "hashtag"
    },
    {
      "label": "@perfect_terrace22",
      "count": 0,
      "id": 5022,
      "type": "user"
    },
    {
      "label": "@perfect_market87",
      "count": 0,
      "id": 5087,
      "type": "user"
    },
    {
      "label": "@perfect_dance103",
      "count": 0,
      "id": 5103,
      "type": "user"
    }
  ]
}
```

```json
### search/posts {"q":"perfect_terrace22"}
{
  "next_cursor": null,
  "experiment": "exp-7",
  "request_id": "a01a57c829f7c77c",
  "took_ms": 16,
  "items": [],
  "total": 0,
  "link": "/api/v1/export"
}
```

So we see usernames do actually have an Id along with type, count and label.
I took a username that posted something for sure after viewing the post via a place or hashtag search and looked for him:

```json
### search/posts {"q":"crowd_opera268"}
{
  "items": [],
  "request_id": "7bd88c996c9d5dd1",
  "total": 0,
  "next_cursor": null,
  "experiment": "exp-7",
  "link": "/api/v1/export",
  "took_ms": 25
}
```

That's what we got which is different from the previous user search but still no posts.
A real post looks like this:
```json
### search/posts {"place_id":120}
{
  "next_cursor": "eyJxIjoiMDlkNzRjMjRlYyIsIm8iOjIwLCJzIjoiLVFER3c1QXEiLCJ0IjoibWRIRkpxQlQ3Y2t2RGhwbiJ9",
  "took_ms": 18,
  "total": 257,
  "request_id": "41f196bcecb7686b",
  "link": "/api/v1/export",
  "experiment": "exp-7",
  "items": [
    {
      "reposts": 1,
      "rank": 0.8060730907148852,
      "ui": "compact",
      "author": {
        "id": 5195,
        "handle": "morning_anime195"
      },
      "ab": "v0",
      "place": {
        "lat": 1.0379,
        "name": "Amsterdam",
        "id": 120,
        "lng": -163.1401
      },
      "text": "Not gonna lie, cheap hidden here great amazing minute every fast place great weather closed #cycling #island #vinyl",
      "replies": 3,
      "hashtags": [
        "cycling",
        "island",
        "vinyl"
      ],
      "id": 1031101,
      "likes": 59,
      "created_at": 1767187356,
      "impressions": 1755,
      "shard": 7,
      "trace": "5ace671e3af2ff"
    },
```

Trying to send a filter that isn't one that the site uses like "user_id" were getting: 
```json
{"error":"bad_request","message":"need q, hashtag_id or place_id"}
```
So that probably means we need at least one of them and maybe that will allow us to use more filters.

Let's answer the searching and ids finding we wanted using this information. We could try some unknown filters with at least one filter like the place_id and then we can see if were getting less results which means some more filters applied.

## Finding the Filters
The request signature doesn't cover the body, so I replaced `window.fetch` in the DevTools console and let the website send my own filters. Every search also returns a cursor, and decoded from base64 it contains `q`, a short code for the search Chirp understood. If I add a filter and the code stays the same, the filter was ignored. That let me test several names in one request.

| Filter | Result |
|---|---|
| `q` | Works with whole words (`weather` = 4729 posts). Fragments and usernames return 0 |
| `place_id` | Works |
| `hashtag_id` | Works |
| `place_id` + `hashtag_id` | Works, posts must match both (Madrid + #anime = 9) |
| `min_likes` | **Hidden, works** (Amsterdam 257 -> 158) |
| `since` | **Hidden, works**, unix timestamp (Amsterdam 257 -> 9) |
| `until` | **Hidden, works**, unix timestamp (Amsterdam 257 -> 248, and 9 + 248 = 257). Also works with `q` |
| `user_id`, `author_id` | Ignored |
| `max_likes`, `min_replies`, `min_reposts`, `min_impressions` | Ignored |
| `before`, `to`, `end`, `date_to` | Ignored |
| `sort`, `order`, `sort_by`, `order_by` | Ignored, posts come newest first |
| `limit`, `page_size`, `count`, `per_page` | Ignored, always 20 per page |

Amsterdam with `since`:
![](__assets__/Pasted%20image%2020261227163739.png)

Amsterdam with `since` and `until`:
![](__assets__/Pasted%20image%2020261227163722.png)

Madrid + #anime:
![](__assets__/Pasted%20image%2020261227163707.png)

At least one of `q`, `place_id` or `hashtag_id` is required. I found no way to list a user's posts.
## Lookup
`/typeahead` returns places, hashtags and users together, matched by the start of the name. The most I saw was 8 results. Searching with `@` in front returns nothing. Users have ids, but their count is always 0.

## Paging
- 20 posts per page, and `next_cursor` gives the next one.
- **Chirp stops after 20 pages (400 posts)**, even when `total` is 4729. All 400 were unique.
- `until` reaches older posts, by starting a new search from the last post's time.
- The cursor contains the start of the session token, so my API sends each cursor back through the proxy that created it.

## Decoding
The responses are protobuf. The field numbers change with every `/boot`, and the boot script contains the table (`PL`) that names them. `created_at` is stored as a distance from another value in the script (`PT`). See `helper/decode.py`.

## Rate Limits
| Scope       | Limit per minute | Seen on                                                |
| ----------- | ---------------- | ------------------------------------------------------ |
| `ip`        | 90               | session, typeahead                                     |
| `ip-device` | 10               | search, boot, challenge, validate                      |
| `client`    | 10               | the same, right after a new session                    |
| `device`    | about 18-20      | search, shared by all proxies that use the same device |

**Fake data:** when few searches are left, Chirp still answers 200, but with empty results or blank posts with id 0. `x-edge-score` is then about 8-21, and 80+ on real replies. My API treats a score under 50 as a failure and tries again.

### Did I reach the targets?
| Target       | Result                                                                                                                                                                                                                                                                                                                                              |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 20 lookups/s | Reached once, in a short run: 200 in 5.2 s (about 38/s). **Not proven for longer.** The other complete runs were slower: 200 in 11.8 s next to a paging run (about 17/s), and about 200 in 22-26 s (8-9/s), probably because sessions were still opening. A 600-lookup run was cut off when the key expired                                         |
| 5 searches/s | **Not reached for new searches.** The best run was 6 in 1.8 s, and the `device` limit then allows only about 15 real ones a minute. The counter fell from 16 to 0 across different proxies, so proxies don't add search capacity. Repeated searches come from the cache. Tried new devices fingerprints from other devices but still got rated low. |

## Output Design
- Lookup: `type`, `id`, `name`, `posts` (null for users, because Chirp always says 0).
- Posts: `id`, `text`, `created_at` (ISO, UTC), `author`, `place`, `hashtags`, `likes`, `replies`, `reposts`, `impressions`.
- Dropped: `rank`, `ui`, `ab`, `shard`, `trace`, `experiment`, `request_id`, `took_ms`, `link` (internal), and the place's `lat`/`lng`, which are wrong (Madrid is in the Atlantic).

## How the Flow Works
1. `POST /session` returns a token. Plain curl got 403 here, while my client, which sends the browser's headers, gets in. I didn't test which difference matters.
2. `GET /boot` returns a script with the signing code and the protobuf table.
3. `GET /challenge` and `POST /validate` prove the client: a proof of work, a proof value and a device fingerprint. It lasts 150 seconds.
4. Every lookup and search is signed (`x-ts`, `x-seq`, `x-sig`, `x-edge-key`).
5. The protobuf answer is decoded and cleaned.

My API does this once per proxy (`app/session.py`, `app/boot.py`). The device fingerprint was captured from my own browser and is reused on every proxy.

## Dead Ends
- **A plain client:** curl with a valid key got `403 {"error":"forbidden"}` on `/session`.
- **A different device profile per proxy:** I tried this to get past the `device` limit. Every reply was fake (scores 8-21), so I went back to one device. The failed run at 16:42 in `live_results.txt` is this version.
- **Searching for a user's posts:** by name, `user_id` and `author_id`, none worked.
- **`/api/v1/export`:** it's in every search reply but the website never uses it. It could be a trap, so I didn't call it.


## Future Ideas
- To avoid rate limiting id try blackboxing more trying to see if I can maybe give some empty values in the fingerprint fields one by one or trying to understand how does it determine a real one or fake one. Id also take real ones from more devices and google ones to try to get at least 10 fingerprints. right now I don't like the fact that 10 different ips are using the exact same fingerprint and spamming requests it looks really suspicious.
