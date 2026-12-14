def clip_value(val: int, hi: int) -> int:
    return min(max(val, 0), hi)
