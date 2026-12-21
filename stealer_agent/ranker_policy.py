"""Compare source locations, independently of sample names, findings or labels."""
from hashlib import sha256
import json
from pathlib import Path


SOURCE_TOOLS = {"decompile_dotnet", "decompile_python", "decode_python_literals", "python_ast"}
WEIGHTS = "training/experiments/source-ranker-10k/model.json"
CANDIDATE_SHA = "f36a54dfd3e44eb25a0577133efceb8f012125e7e722455dee9dd1210816300e"
BASELINE_SHA = "030347e4b6d2662df8d68a5424918b835115d2738eb35e1ebb9575216a3d09fd"


def candidate_model(root):
    path = Path(root) / WEIGHTS
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 16384:
        raise ValueError("Missing or invalid 10k ranking checkpoint")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != CANDIDATE_SHA:
        raise ValueError("10k ranking checkpoint differs from the verified experiment")
    return {**json.loads(raw), "sha256": CANDIDATE_SHA}


def choose(deployed, candidate):
    """Keep an entire context set. Never merge two different tool outputs."""
    if (deployed != candidate and len(candidate) >= len(deployed)
            and set(deployed).intersection(candidate)):
        return "candidate"
    return "deployed"


def verify_selection(result):
    """Validate the recorded selection before using it and on journal readback."""
    info = result.get("ranker_comparison")
    if not isinstance(info, dict) or set(info) != {"deployed", "candidate", "selected"}:
        raise ValueError("Missing ranker comparison")
    count = result.get("hit_count")
    limit = result.get("total_lines")
    if (result.get("tool") not in SOURCE_TOOLS or type(count) is not int or type(limit) is not int
            or not 0 <= count <= limit <= 16000):
        raise ValueError("Unexpected source or line counts")
    for key in ("deployed", "candidate"):
        anchors = info[key]
        if (not isinstance(anchors, list) or len(anchors) > min(count, 2) or bool(anchors) != bool(count)
                or any(type(n) is not int or not 1 <= n <= limit for n in anchors)
                or len(anchors) == 2 and abs(anchors[0] - anchors[1]) <= 18):
            raise ValueError("Invalid ranking locations")
    selected = choose(info["deployed"], info["candidate"])
    expected = CANDIDATE_SHA if selected == "candidate" else BASELINE_SHA
    groups, rows = result.get("search_groups"), result.get("lines")
    if not isinstance(groups, list) or not isinstance(rows, list):
        raise ValueError("Missing evidence for ranking comparison")
    if any(not isinstance(group, dict) or type(group.get("anchor_line")) is not int for group in groups):
        raise ValueError("Invalid returned search groups")
    if any(not isinstance(row, dict) or type(row.get("line")) is not int
           or not 1 <= row["line"] <= limit for row in rows):
        raise ValueError("Invalid returned search rows")
    anchors = [group["anchor_line"] for group in groups]
    visible = {row["line"] for row in rows}
    if (info["selected"] != selected or result.get("retrieval_model_sha256") != expected
            or anchors != info[selected] or not set(anchors) <= visible or bool(visible) != bool(count)):
        raise ValueError("Selected ranker does not match the returned evidence")
    return info
