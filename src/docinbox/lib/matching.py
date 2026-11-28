"""Score how well a written product name fits a product in the catalogue."""

import re
from difflib import SequenceMatcher

MAX_FUZZY_CONFIDENCE = 85  # a name guess never reaches the level of a code match


def norm_key(text):
    """Lower case letters and digits only: "AC-7731 " and "ac 7731" give the same key."""
    return re.sub(r"[^a-z0-9]+", "", (text or "").casefold())


def tokens(text):
    found = set()
    for word in re.findall(r"[a-z0-9]+", (text or "").casefold()):
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        found.add(word)
    return frozenset(found)


def _numbers(token_set):
    return {num for token in token_set for num in re.findall(r"\d+", token)}


def build_index(products):
    """products: list of dicts with id, name. Returns entries ready for rank_by_name."""
    return [
        {"id": p["id"], "name": p["name"], "tokens": tokens(p["name"]), "norm": norm_key(p["name"])} for p in products
    ]


def name_score(query_tokens, query_norm, entry):
    shared = query_tokens & entry["tokens"]
    if not shared:
        return 0.0
    jaccard = len(shared) / len(query_tokens | entry["tokens"])
    contain = 0.9 * len(shared) / min(len(query_tokens), len(entry["tokens"]))
    score = 0.5 * SequenceMatcher(None, query_norm, entry["norm"]).ratio() + 0.5 * max(jaccard, contain)
    query_nums, entry_nums = _numbers(query_tokens), _numbers(entry["tokens"])
    if query_nums and entry_nums and not (query_nums & entry_nums):
        score *= 0.7
    elif query_nums and not entry_nums:
        score *= 0.9
    return score


def rank_by_name(query, index, limit=3):
    """Return up to `limit` (score, entry) pairs, best first. Score is between 0 and 1."""
    query_tokens, query_norm = tokens(query), norm_key(query)
    if not query_tokens:
        return []
    scored = [(name_score(query_tokens, query_norm, entry), entry) for entry in index]
    scored = [item for item in scored if item[0] > 0.3]
    scored.sort(key=lambda item: -item[0])
    return scored[:limit]
