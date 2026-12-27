"""
Responsible for cleaning output format.
"""
from datetime import datetime, timezone


def clean_lookup(raw):
    return {"results": [
        # chirp always says 0 posts for users, so we don't show it
        {"type": item["type"], "id": item["id"], "name": item["label"],
         "posts": None if item["type"] == "user" else item["count"]}
        for item in raw["items"]
    ]}


def clean_search(raw):
    return {
        "total": raw["total"],
        "posts": [clean_post(post) for post in raw["items"]],
        "next_cursor": raw["next_cursor"] or None,
    }


def clean_post(post):
    # dropped: rank, ui, ab, shard, trace (internal) and the place's lat/lng (they are wrong)
    place = post["place"]
    return {
        "id": post["id"],
        "text": post["text"],
        "created_at": datetime.fromtimestamp(post["created_at"], timezone.utc).isoformat(),
        "author": {"id": post["author"]["id"], "name": post["author"]["handle"]},
        "place": {"id": place["id"], "name": place["name"]} if place else None,
        "hashtags": post["hashtags"],
        "likes": post["likes"],
        "replies": post["replies"],
        "reposts": post["reposts"],
        "impressions": post["impressions"],
    }
