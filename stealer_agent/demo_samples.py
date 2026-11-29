"""Hash-pinned inputs for the live demo, including a signed clean comparator."""
import json
from pathlib import Path

MALWARE = "real-public-malware-local-slm-vm"
CLEAN = "signed-clean-control-local-slm-vm"
CONTROL = "clean_ms_addinprocess.bin"
SOURCE_CONTROL = "upstream-source-control-local-slm-vm"
RICH_SAMPLE = "rich_export_format.py"
RICH_SHA256 = "ab1815de72a75d0bb585f6e7455b303d8cbe030220d57d0b482e3b70ae6cf239"


def bundled_registry(root: Path):
    public = json.loads((root / "config/public-samples.json").read_bytes())["samples"]
    manifest = json.loads((root / "eval/corpora/real-yara-development-v3.json").read_bytes())
    result = {name: {**r, "evidence_kind": MALWARE} for name, r in public.items()}
    for name in (CONTROL, "clean_ms_addinprocess32.bin", "clean_ms_addinutil.bin"):
        row, = (r for r in manifest["source_manifest"]["rows"] if r["sample"] == name)
        if (row["positive"] is not False or row["signature_status"] != "Valid" or
                "Microsoft Corporation" not in row["publisher"] or not any(
                    r["sample"] == name and r["positive"] is False and r["sha256"] == row["sha256"]
                    for r in manifest["corpora"]["holdout"])):
            raise ValueError("Hồ sơ đối chứng khác bộ tệp sạch đã kiểm chữ ký.")
        result[name] = {"branch": ".NET · đối chứng sạch có chữ ký Microsoft", "sha256": row["sha256"],
                        "size_bytes": row["bytes"], "evidence_kind": CLEAN}
    result[RICH_SAMPLE] = {"branch": "Python · mẫu định dạng HTML/SVG của Rich 13.4.2 (đối chứng sạch)",
                           "sha256": RICH_SHA256, "size_bytes": 2100, "evidence_kind": SOURCE_CONTROL}
    controls = json.loads((root/"eval/corpora/release-controls-v1.json").read_bytes())
    for name, entry in controls["samples"].items():
        result[name] = {"branch":entry["branch"] + " · " + entry["product"],
                        "sha256":entry["sha256"], "size_bytes":entry["size_bytes"],
                        "evidence_kind":SOURCE_CONTROL}
    return result


def registry(root: Path):
    from .vm_inputs import records
    return {**records(root), **bundled_registry(root)}
