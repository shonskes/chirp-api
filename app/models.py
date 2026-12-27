"""
Responsible for cleaning output format.
"""


# TODO: pick the real fields once we have seen Chirp's responses.
def clean_lookup(raw):
    return {"results": raw}


def clean_search(raw):
    return {"posts": raw, "next_cursor": None}
