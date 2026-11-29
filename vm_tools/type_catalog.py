"""Select bounded navigation options from ILSpy's actual list of classes."""
import re

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.+`]{0,149}")


def candidates(listing):
    limit = 16
    names = sorted({s[6:] for s in listing.splitlines() if s.startswith("Class ") and NAME.fullmatch(s[6:])})
    if len(names) <= limit:
        return names
    # Common entry-class spellings guide navigation only. No claim of reachability.
    chosen = [s for s in names if s.rsplit(".",1)[-1] in {"Program","Application","App"}][:4]
    others = [s for s in names if s not in chosen]
    slots = limit-len(chosen)
    return chosen + [others[i*(len(others)-1)//(slots-1)] for i in range(slots)]
