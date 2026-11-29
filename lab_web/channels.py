"""Read the two supported static send operations and credential shapes from a case."""

from stealer_agent.operation_assertions import APIS
from stealer_agent.operation_context import valid_operations

SHAPE_FIELDS = {
    "kind",
    "credential_shape_present",
    "evidence_id",
    "sample_sha256",
    "output_sha256",
    "line",
}


def remember_shapes(records, raw):
    """A VM can report a shape in its index before a page contains the source line."""
    if raw.get("status") != "ok" or not raw.get("channel_shapes"):
        return
    record = records.get(raw.get("evidence_id"))
    if not record or any(
        raw.get(k) != record[k] for k in ("sample_sha256", "output_sha256", "tool")
    ):
        raise ValueError("Chỉ dấu kênh gửi thiếu nguồn công cụ khớp nhật ký.")
    shapes = record.setdefault("verified_channel_shapes", [])
    for shape in raw["channel_shapes"]:
        if (
            set(shape) != SHAPE_FIELDS
            or shape["kind"] != "discord_webhook_literal"
            or shape["credential_shape_present"] is not True
            or type(shape["line"]) is not int
            or not 1 <= shape["line"] <= raw["total_lines"]
            or any(
                shape[k] != record[k]
                for k in ("evidence_id", "sample_sha256", "output_sha256")
            )
        ):
            raise ValueError(
                "Chỉ dấu kênh gửi khác nguồn VM hoặc có trường ngoài phạm vi."
            )
        if shape not in shapes:
            shapes.append(shape)


def channels(records, digest):
    calls = []
    configurations = []
    for record in records.values():
        if record.get("status") != "ok" or record.get("sample_sha256") != digest:
            continue
        for fact in valid_operations(record):
            op = fact["operation"]
            if op not in {"smtp_send", "file_upload"} or fact["api"] != APIS[op]:
                continue
            base = {
                "eid": record["evidence_id"],
                "output_sha256": record["output_sha256"],
                "tool": record["tool"],
            }
            refs = [
                {**base, "line": span["line"], "end": span["end_line"]}
                for span in fact["ranges"]
            ]
            calls.append(
                {
                    "operation": op,
                    "api": fact["api"],
                    "fact": fact["fact_id"],
                    "refs": refs,
                    "report_claim": record.get("send_claims", {}).get(fact["fact_id"]),
                }
            )
        for s in record.get("verified_channel_shapes", []):
            configurations.append(
                {**s, "line_in_returned_pages": s["line"] in record["line_map"]}
            )
    calls.sort(key=lambda c: (c["refs"][-1]["eid"], c["refs"][-1]["line"], c["fact"]))
    return {"calls": calls, "configurations": configurations}
