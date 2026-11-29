"""Review the eight published-run claims against their ILSpy citations and a second CIL reader."""
import argparse
from collections import Counter
from hashlib import sha256

from eval.vm_input_runs import ROOT, PUBLIC as INPUTS, read, require
from stealer_agent.journal import canonical, dump_json, verified_entries

RUN = "20261129T110710_03ee2386"
PUBLIC = INPUTS.with_name("aspnet-claim-review.json")
GUEST_CAPTURE = ROOT / "private/aspnet-control-evidence.json"

# (MethodDef token, first and last instruction offsets from the start of the IL stream).
WINDOWS = {
    "brand": (0x06000001, 20, 49),
    "culture": (0x06000006, 0, 15),
    "culture_override": (0x06000006, 20, 121),
    "files": (0x06000001, 251, 262),
    "substring": (0x06000005, 47, 55),
    "brand_key": (0x06000011, 0, 20),
    "header_key": (0x06000016, 0, 20),
    "space": (0x06000009, 75, 77),
    "error": (0x06000003, 0, 36),
}
# Post-run annotations. Each tuple selects lines from a different citation of this claim.
ANNOTATIONS = {
    "C1": ([("direct", [226]), ("other", [371, 375]), ("other", [385, 387])],
           ["brand", "brand_key"], "Bản tài nguyên nhúng có ô {0}; Main đặt chuỗi phiên bản vào đối số số 0."),
    "C2": ([("context", [225]), ("direct", [364, 367])], ["culture", "culture_override"],
           "Phép gán có thật. Khi các điều kiện về bảng mã thỏa, một nhánh sau gán lại en-US."),
    "C3": ([("direct", [226]), ("other", [364])], ["brand"],
           "Cùng lần in với C1. Câu này còn chỉ đúng nguồn culture và lời gọi Format."),
    "C4": ([("direct", [264])], ["files"], "Chuỗi *.browser là đối số của DirectoryInfo.GetFiles."),
    "C5": ([("direct", [341])], ["substring"],
           "Hai số 1 được nạp liên tiếp. Kết quả được ghi lại vào biến cục bộ số 1. Tên text đến từ ILSpy."),
    "C6": ([("direct", [469, 479])], ["brand_key", "header_key"],
           "Hai getter dùng hai khóa khác nhau và truyền resourceCulture cho GetString."),
    "C7": ([("direct", [413, 419])], ["space"],
           "Giá trị 32 đi vào overload Console.Write(Char). Chữ ký phân biệt việc in dấu cách với in số 32."),
    "C8": ([("direct", [305, 307, 308])], ["error"],
           "Nhánh khi đối số filename bằng null nhảy qua cả hai lần Write. Đối số line đi vào Int32.ToString."),
}


def pinned_input():
    entries = [r["identity"] for r in read(INPUTS)["runs"] if r["identity"]["run"] == RUN]
    require(len(entries) == 1, "Missing registered .NET run")
    return entries[0]


def collect():
    original = pinned_input()
    folder = ROOT / "runs" / RUN
    journal = (folder / "events.jsonl").read_bytes()
    require(sha256(journal).hexdigest() == original["journal_sha256"], "Changed journal")
    source_lines = {}
    for event in verified_entries(journal.splitlines()):
        if event["event"] == "observation":
            raw = event["raw"]
            if raw["tool"] == "decompile_dotnet" and raw["status"] == "ok":
                require(raw["sample_sha256"] == original["sample_sha256"] and raw["backend"] == "ilspycmd",
                        "Different decompiler or file")
                for line in raw["lines"]:
                    key = (raw["evidence_id"], line["line"])
                    require(source_lines.setdefault(key, line["text"]) == line["text"], "Conflicting ILSpy lines")
    report = read(folder / "report.private.json")
    require(event["event"] == "run_finished" and event["result"] == report, "Changed terminal report")
    claims = []
    for claim in report["analysis"]["claims"]:
        spans = []
        annotations, windows, note = ANNOTATIONS[claim["id"]]
        for ref, (role, anchors) in zip(claim["evidence"], annotations, strict=True):
            start, end, eid = ref["line"], ref["end_line"], ref["evidence_id"]
            quote = "\n".join(source_lines[eid, i] for i in range(start, end + 1))
            require(quote == ref["quote"], "Quoted span differs from the VM lines")
            spans.append({"eid": eid, "start": start, "end": end, "role": role,
                          "quote_sha256": sha256(quote.encode()).hexdigest(),
                          "lines": [[i, source_lines[eid, i].strip()] for i in anchors]})
        claims.append({"id": claim["id"], "text": claim["text"], "citations": spans, "windows": windows, "note": note})
    capture = read(GUEST_CAPTURE)
    require(capture["sha256"] == original["sample_sha256"] and capture["size_bytes"] == 38968
            and capture["default_routes"] == 0, "Different VM control or network state")
    samples = {}
    for key, (token, lo, hi) in WINDOWS.items():
        method, = [m for m in capture["methods"] if m["token"] == token]
        samples[key] = {k: method[k] for k in ("method", "token", "rva")}
        samples[key]["code"] = [i for i in method["code"] if lo <= i["offset"] <= hi]
    return {"run": RUN, "sample_sha256": capture["sha256"], "journal_sha256": original["journal_sha256"],
            "reader_sha256": capture["reader_sha256"], "wheels": capture["wheels"], "pefile": capture["pefile"],
            "resources": capture["resources"], "windows": samples, "claims": claims}


def verify(data):
    ref = pinned_input()
    require(data["run"] == RUN and all(data[k] == ref[k] for k in ("sample_sha256", "journal_sha256")),
            "Review belongs to another report")
    reader = ROOT / "eval/aspnet_il_reader.py"
    require(sha256(reader.read_bytes()).hexdigest() == data["reader_sha256"], "CIL reader changed")
    claims = data["claims"]
    reviewed = [data["windows"], data["resources"], data["wheels"], data["pefile"],
                [(c["id"], c["text"], c["citations"]) for c in claims]]
    require(sha256(canonical(reviewed)).hexdigest() == "ddb0f5e85d737d954d0850a609461bc3aeb0357920ae488adcac5d66a0b70b42",
            "Changed instructions, report text or cited spans require a new review")
    require([c["id"] for c in claims] == list(ANNOTATIONS) and set(data["windows"]) == set(WINDOWS),
            "Incomplete review")
    for key, (token, first, last) in WINDOWS.items():
        w = data["windows"][key]
        offsets = [i["offset"] for i in w["code"]]
        require(w["token"] == token and offsets == sorted(set(offsets)) and (offsets[0], offsets[-1]) == (first, last),
                "Incomplete IL window")
    resource, = data["resources"]
    require(resource["brand"][0]["format_slots"] == ["0"], "Embedded brand lacks the version slot")
    space = data["windows"]["space"]["code"]
    require([(i["op"], i["arg"]) for i in space] == [("ldc.i4.s", 32), ("call", "System.Console::Write")]
            and space[-1]["signature"] == "00010103", "Expected Console.Write(Char) with U+0020")
    counts = Counter()
    for c in claims:
        annotations, windows, note = ANNOTATIONS[c["id"]]
        require(c["windows"] == windows and c["note"] == note, "Review mapping changed")
        for span, (role, anchors) in zip(c["citations"], annotations, strict=True):
            require(role == span["role"] and anchors == [i for i, text in span["lines"] if text]
                    and all(span["start"] <= i <= span["end"] for i in anchors), "Annotation outside quote")
            counts[role] += 1
    return {**data, "counts": dict(counts)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--verify-private", action="store_true")
    args = parser.parse_args()
    if args.collect or args.verify_private:
        current = collect()
        verify(current)
        if args.collect and not PUBLIC.exists():
            dump_json(PUBLIC, current)
        require(read(PUBLIC) == current, "Published review differs from the journal or second VM reading")
    result = verify(read(PUBLIC))
    print(RUN, len(result["claims"]), "claims;", result["counts"])
