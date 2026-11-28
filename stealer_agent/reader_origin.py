"""Public labels for literal directory names in an already bound reader constructor."""

PRODUCT_FOLDERS = {
    ("google", "chrome"): "Chrome",
    ("opera software", "opera stable"): "Opera",
    ("microsoft", "edge"): "Edge",
    ("bravesoftware", "brave-browser"): "Brave",
}
STORE_NAMES = {"login data": "Login Data", "web data": "Web Data", "history": "History", "cookies": "Cookies"}


def origin_label(fact):
    origin = fact.get("reader_origin")
    if not isinstance(origin, dict) or set(origin) != {"product", "store"}:
        return None
    if origin["product"] in PRODUCT_FOLDERS.values() and origin["store"] in STORE_NAMES.values():
        return origin
    return None
