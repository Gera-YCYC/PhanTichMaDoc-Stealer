"""Look up the evaluation label by exact file digest, outside inference."""
import json

from stealer_agent.demo_samples import RICH_SHA256


def expected_verdict(root, sample_sha256):
    folder = root / "eval/corpora"
    corpus = json.loads((folder / "real-yara-development-v3.json").read_bytes())["corpora"]
    releases = json.loads((folder / "release-controls-v1.json").read_bytes())["samples"]
    labels = set()
    for part in corpus.values():
        for item in part:
            if item["sha256"] == sample_sha256:
                if type(item["positive"]) is not bool:
                    raise ValueError("Nhãn trong bộ mẫu phải là giá trị đúng/sai.")
                labels.add("malicious" if item["positive"] else "benign")
    labels.update(item["expected_verdict"] for item in releases.values() if item["sha256"] == sample_sha256)
    if sample_sha256 == RICH_SHA256:
        labels.add("benign")
    if len(labels) > 1 or labels.difference({"benign", "malicious"}):
        raise ValueError("Danh mục có nhãn xung đột hoặc không hợp lệ cho SHA-256 này.")
    return next(iter(labels), None)
