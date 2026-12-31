import re

PLATFORMS = ("Instagram Reels", "Facebook Reels", "TikTok", "YouTube Shorts")
TAG = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,39}")


def validate(profiles):
    if not isinstance(profiles, dict) or not profiles.keys() <= set(PLATFORMS):
        raise ValueError("Choose supported social platforms")
    for entry in profiles.values():
        if not isinstance(entry, dict) or set(entry) - {"title", "caption", "hashtags"}:
            raise ValueError("Check the social copy fields")
        for key, limit in (("caption", 2200), ("title", 100)):
            if key not in entry and key == "title":
                continue
            value = entry.get(key)
            if (
                not isinstance(value, str)
                or not value.strip()
                or len(value) > limit
                or any(x in value for x in "<>\0")
            ):
                raise ValueError("Check social title and caption")
        tags = entry.get("hashtags")
        if (
            not isinstance(tags, list)
            or not 1 <= len(tags) <= 5
            or not all(isinstance(t, str) and TAG.fullmatch(t) for t in tags)
            or len({t.lower() for t in tags}) != len(tags)
        ):
            raise ValueError(
                "Use one to five distinct topical hashtags without the # sign"
            )
        if re.search(r"(?<!\w)#\w", entry["caption"]):
            raise ValueError("Place hashtags in the hashtags list once")
