"""Run a bounded static check against a registered sample in the lab VM."""
from datetime import datetime, timezone
from uuid import uuid4

from stealer_agent.journal import Journal
from stealer_agent.vm_inputs import observed_identity


def verify_sample(root, vm, registry, sample):
    if not isinstance(sample, str) or sample not in registry:
        raise ValueError("Chọn một mẫu có trong danh mục VM.")
    entry = registry[sample]
    expected = entry["sha256"]
    run = "check-" + uuid4().hex[:12]
    journal = Journal(root / "evidence/local/vm-checks" / run)
    started = datetime.now(timezone.utc).isoformat()
    journal.append("check_started", sample=sample, expected=expected, run=run)
    vm.inspect()
    observations = []

    def call(tool):
        result = vm.call(tool, {"sample": sample})
        if (result.get("sample") != sample or result.get("sample_sha256") != expected
                or result.get("tool") != tool or result.get("status") != "ok"):
            journal.append("check_failed", tool=tool)
            raise ValueError(f"VM chưa xác nhận được {tool} trên đúng tệp. Kiểm tra nhật ký VM.")
        row = {key: result[key] for key in ("tool", "backend", "duration_s", "evidence_id", "output_sha256")}
        observations.append(row)
        journal.append("tool_checked", **row)
        return result

    facts = observed_identity(call("identify"))
    if not facts or facts["size_bytes"] != entry["size_bytes"]:
        raise ValueError("Kích thước hoặc nhận dạng tệp chưa khớp danh mục.")
    call("detect_it_easy")
    branch = facts["format"]
    if facts["is_dotnet"]:
        call("decompile_dotnet")
    elif facts.get("pyinstaller_cookie_present"):
        branch = "PE · PyInstaller"
        call("unpack_pyinstaller")
    journal.append("check_completed", branch=branch, sample_sha256=expected)
    return {"run": run, "started": started, "sample": sample, "sha256": expected,
            "branch": branch, "size": facts["size_bytes"], "observations": observations}
