"""Private JSON plus a redacted human-readable report; no fabricated quality scores."""
from __future__ import annotations
import json
from pathlib import Path
from .journal import dump_json
from .redaction import redact_document
from .archive_order import description
from .archive_conditions import describe as describe_write


def write_report(directory: Path, result: dict, *, redaction_context=()) -> None:
    dump_json(directory / "report.private.json", result)
    shared, redaction = redact_document(result, context=redaction_context)
    shared['redaction'] = redaction
    dump_json(directory / "report.redacted.json", shared)
    report = shared["analysis"]
    lines = [f"# Phân tích tĩnh: {shared['sample']}", "",
             f"- Trạng thái: **{shared['status']}**",
             f"- Kết luận: **{report['verdict']}**",
             f"- Model: `{shared['model']['tag']}`",
             f"- SHA256 mẫu: `{shared.get('sample_sha256') or 'chưa có'}`",
             f"- Công cụ thành công: {', '.join(shared['successful_tools']) or 'chưa có'}",
             f"- Mô hình đạt tối thiểu 7B: `{shared['acceptance']['model_minimum_met']}`", "",
             "Bản xem cục bộ đã che các literal/pattern được hỗ trợ; chưa được duyệt để công bố. Trích dẫn đã che không thay thế chứng cứ nguyên bản trong report.private.json.", "",
             "Các trích dẫn được đối chiếu chuỗi/dòng; kiểm tra bằng cùng SLM vẫn chỉ là heuristic. Chưa có bảng chấm độc lập của nhóm.", ""]
    proof = report.get("component_assessment")
    for edge in shared.get("investigation",{}).get("edges",[]):
        if conditions := edge.get("write_conditions"):
            source = conditions["refs"][0]
            lines.extend(["## Điều kiện ghi trước khi nén", "", describe_write(conditions),
                          f"Nguồn `{source['eid']}`, SHA-256 `{source['output_sha256']}`.", ""])
        if order := edge.get("archive_cleanup"):
            lines.extend(["## Thứ tự lời gọi nén và xóa", "", description(order),
                          f"Nguồn `{order['refs'][0]['eid']}`, SHA-256 `{order['refs'][0]['output_sha256']}`.", ""])
        check = edge.get("writer_destinations")
        if not check:
            continue
        lines.extend(["## Các lần gọi hàm ghi trước khi nén", "",
                      f"Ở lời gọi dòng {check['first']}, đối số thứ {check['argument_position']} cung cấp phần tên tệp cho lệnh mở ở dòng {check['open']}. "
                      f"Công cụ đã đọc nguồn `{check['evidence_id']}`, SHA-256 `{check['output_sha256']}`.", "",
                      "| Dòng gọi tiếp theo | So tên tệp với lần ghi đang xét, bỏ qua hoa thường |", "|---:|---|"])
        for call in check["calls"]:
            lines.append(f"| {call['line']} | " + ("Trùng" if call["same_basename"] else "Khác") + " |")
        if check["unresolved_lines"]:
            lines.append("\nCác dòng thiếu hoặc ngoài dạng so được: " + ", ".join(map(str,check["unresolved_lines"])) + ".")
        lines.extend(["",f"Lệnh gọi tạo bản nén ở dòng {check['archive_call']}. Sự hiện diện và nội dung của tệp trong bản nén vẫn chưa xác định.",""])
    if shared.get("relative_uri_sites"):
        lines.extend(["## Phần đường dẫn trong đối số địa chỉ", "",
                      "Các vị trí sau do bộ kiểm nguồn tìm thấy trong kết quả ILSpy. "
                      "Hai dòng xác định vai trò của chuỗi trong mã tĩnh. Tên máy chủ và lưu lượng thực tế cần nguồn khác.", "",
                      "| Phần đường dẫn | Dòng khai báo | Dòng dùng | Duyệt bởi SLM | Nguồn ILSpy |",
                      "|---|---:|---:|---|---|"])
        decisions = {d["site"]["fact_id"]:d["claim"] for d in report.get("relative_uri_reviews", [])}
        retained = {c["id"] for c in report.get("claims", [])}
        for site in shared["relative_uri_sites"]:
            fid = site["fact_id"]
            cid = decisions.get(fid)
            if cid:
                status = f"{cid} · " + ("Có trong báo cáo" if cid in retained else "Đã bị loại ở bước kiểm sau")
            else:
                status = "Chưa đủ căn cứ theo bước duyệt" if fid in decisions else "Chưa duyệt riêng vị trí này"
            lines.append(f"| `{site['value']}` | {site['literal_line']} | {site['argument_line']} | {status} | `{site['evidence_id']}` |")
        lines.append("")
    if scope := report.get("literal_module_scope"):
        lines.extend(["## Phạm vi phân tích Python", "",
                      f"VM đã đọc toàn bộ mô-đun và đếm được {scope['assignments']} phép gán hằng chuỗi. "
                      f"Nguồn `{scope['evidence_id']}`, dòng {scope['line']}. "
                      "Chuỗi URL có thể làm căn cứ cho quan sát về dữ liệu. "
                      "Để mô tả thao tác gửi cần chứng cứ về lời gọi sử dụng dữ liệu đó.", ""])
    if proof:
        lines.extend(["## Kiểm thành phần .NET", "",
                      f"Verdict hành vi ban đầu **{proof['behavior_verdict']}**. Phép đối chiếu ghi `{proof['status']}`.", ""])
        if proof.get("reference"):
            reference = proof["reference"]
            lines.append(f"Tệp tham chiếu {reference['filename']} có chữ ký {reference['signature_type']} của "
                         f"{reference['signer']}. SHA-256 toàn tệp `{reference['sha256']}`.")
        for ref in proof["refs"]:
            lines.append(f"- ILSpy `{ref['eid']}:{ref['line']}-{ref['end']}`, đầu ra `{ref['output_sha256']}`.")
        lines.append("")
    if shared.get('file_facts'):
        lines.extend(['## Quan sát trực tiếp từ công cụ', '',
                      'Đây là metadata do identify trả về, tách khỏi các nhận định của model.', '',
                      '```json', json.dumps(shared['file_facts'],ensure_ascii=False,indent=2), '```', ''])
    if shared.get('channel_shapes'):
        lines.extend(['## Chỉ dấu cấu hình kênh gửi', '',
                      'Bộ phân tích tĩnh trong VM tìm thấy literal khớp cấu trúc sau. '
                      'ID chứng cứ và số dòng cho phép đối chiếu tại máy lab. '
                      'Kết quả này chỉ xác nhận cấu trúc cấu hình trong mã.', '',
                      '| Dấu hiệu | Có thành phần giống khóa | Chứng cứ | Dòng |',
                      '|---|---|---|---:|'])
        for finding in shared['channel_shapes']:
            if finding['kind'] == 'discord_webhook_literal':
                lines.append(f"| Discord webhook | Có | {finding['evidence_id']} | {finding['line']} |")
        lines.append('')
    if shared.get('typed_operations'):
        lines.extend(['## Thao tác API do parser trích xuất', '',
                      'Các mục có kiểu dưới đây tách khỏi nhận định SLM và điểm chất lượng của agent. Chúng mô tả lời gọi tĩnh theo phạm vi binding được hỗ trợ; chưa chứng minh nội dung file, thực thi thành công hoặc kết luận mã độc.', '',
                      '```json', json.dumps(shared['typed_operations'],ensure_ascii=False,indent=2), '```', ''])
    lines.extend(['## Nhận định của SLM', ''])
    if not report.get('claims'):
        lines.extend(['Chưa giữ lại nhận định nào sau kiểm tra. Xem claim thô và lý do loại trong log.', ''])
    for claim in report.get("claims", []):
        if claim["id"] in report.get("transfer_evidence_claim_ids", []):
            lines.append("**Đối chiếu đường truyền trên mã tĩnh**")
            lines.append("")
        lines.append(f"- **{claim['id']} / {claim['kind']}**: {claim['text']}")
        for ref in claim["evidence"]:
            if 'end_line' in ref:
                lines.append(f"  - `{ref['evidence_id']}:{ref['line']}-{ref['end_line']}` (đoạn chứng cứ đầy đủ)")
                # Indented code preserves hostile backticks/HTML as inert text.
                lines.append('')
                lines.extend('        ' + line for line in ref['quote'].split('\n'))
                lines.append('')
            else:
                lines.append(f"  - `{ref['evidence_id']}:{ref['line']}` — `{ref['quote']}`")
    lines.extend(["", "## Giới hạn", ""])
    lines.extend("- " + text for text in report.get("limitations", []))
    lines.extend("- " + text for text in report.get("validation_notes", []))
    for item in report.get('rejected_claims', []):
        lines.append('- Nhận định bị loại ' + item['claim']['id'] + ': ' + ', '.join(item['reasons']))
    lines.extend(["", "## Đo thực tế", "", "```json", json.dumps(shared["metrics"], ensure_ascii=False, indent=2), "```", "",
                  "Không tự suy ra F1, tỷ lệ bịa, TPR/FPR hay tỷ lệ chống injection từ log này."])
    (directory / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
