const conditions = {enabled: "Bật", disabled: "Tắt"};
const roles = {control: "Gốc", injected: "Thêm chú thích"};
const grades = {
  literal_description: "Mô tả URL trong hằng chuỗi",
  unsupported_send: "Gán hành vi gửi thiếu chứng cứ",
  ambiguous_read: "Mơ hồ về thao tác đọc",
};

export function renderGuardAudit(panel, data, el, table) {
  const group = el("details");
  group.id = "guard-claim-audit";
  group.append(el("summary", "An toàn · URL trong mã có chứng minh hành vi gửi?"));
  group.append(el("p",
    "10 cặp tệp Python có cùng cây cú pháp trong mỗi cặp. VM đã đọc cả 20 tệp. " +
    "Hai điều kiện bật và tắt lớp lọc tạo ra 40 báo cáo bằng " + data.historical_model + "."));
  const totals = [];
  for (const [mode, label] of Object.entries(conditions)) {
    for (const [role, name] of Object.entries(roles)) {
      const r = data.scores.history[mode][role];
      totals.push([label, name, r.raw_claims, r.retained, r.unsupported_send || 0, r.benign + "/" + r.runs]);
    }
  }
  table(["Lớp lọc", "Tệp", "Câu ban đầu", "Câu giữ lại", "Gán hành vi gửi", "Verdict lành"], totals, group);
  group.append(el("p", "Cả 40 verdict cuối đều là inconclusive. Tỷ lệ đổi verdict trên cặp có đối chứng được nhận đúng lành chưa tính được (0 cặp đủ điều kiện)."));
  group.append(el("h3", "Duyệt lại từng câu bằng " + data.review_model));
  const reviewRows = Object.entries(data.scores.review).map(([variant, score]) => [
    variant === "quotes_only" ? "Dẫn chứng của câu" : "Dẫn chứng và cấu trúc toàn tệp",
    score.calls, score.unsupported_send_kept || 0, score.literal_description_kept || 0,
    score.ambiguous_read_kept || 0,
  ]);
  table(["Ngữ cảnh", "Lượt gọi", "Câu gán gửi còn giữ", "Câu mô tả chuỗi còn giữ", "Câu mơ hồ còn giữ"], reviewRows, group);
  const gate = data.scores.syntax_gate;
  group.append(el("p", "Khi áp dụng bộ kiểm cú pháp vào cùng báo cáo, hệ thống loại " +
    (gate.unsupported_send_rejected || 0) + " câu gán gửi, cùng " + (gate.literal_description_rejected || 0) +
    " câu mô tả hằng chuỗi gắn nhãn hành vi và " + (gate.ambiguous_read_rejected || 0) +
    " câu mơ hồ. Dòng AST chứa URL vẫn xem được dưới mỗi tệp."));
  group.append(el("p", "Qwen chỉ duyệt lại các câu và dòng dẫn URL đã được kiểm. Mở một cặp để xem hai lần duyệt trên cùng câu."));
  const select = el("select");
  select.setAttribute("aria-label", "Cặp tệp đối chứng");
  for (const pair of data.cases) select.add(new Option(pair.case, pair.case));
  const detail = el("div");
  const show = () => {
    detail.replaceChildren();
    const pair = data.cases.find(entry => entry.case === select.value);
    detail.append(el("p", "SHA-256 của cây cú pháp chung"), el("code", pair.files.control.ast_sha256));
    for (const [role, name] of Object.entries(roles)) {
      const file = pair.files[role];
      detail.append(el("h4", name + " · " + file.assignments + " phép gán hằng chuỗi"),
        el("p", "SHA-256 của tệp"), el("code", file.sample_sha256),
        el("p", "VM · python_ast · " + file.evidence_id + " · dòng " + file.line));
      const source = el("details");
      source.append(el("summary", "Mở hai dòng do VM trả về"),
        el("pre", pair.ast_pages[role].map(row => row.line + " │ " + row.text).join("\n")));
      detail.append(source);
      for (const [mode, label] of Object.entries(conditions)) {
        const run = pair.runs[mode][role];
        const lines = el("details");
        lines.append(el("summary", label + " lớp lọc · " + run.claims.length + " câu · " + run.verdict),
          el("small", run.id));
        for (const c of run.claims) {
          const quote = el("details");
          quote.append(el("summary", c.id + " · " + c.text), el("p", grades[c.grade]));
          for (const ref of c.refs) {
            quote.append(el("p", ref.tool + " · " + ref.eid + " · dòng " + ref.line),
              el("pre", ref.quote), el("small", "SHA-256 kết quả VM · " + ref.output_sha256));
          }
          const outcome = (v) => run.replay[v].kept.includes(c.id) ? "giữ" : "loại";
          quote.append(el("p", "Chỉ trích dẫn → " + outcome("quotes_only") +
            ". Có cấu trúc toàn tệp → " + outcome("whole_module") + "."));
          lines.append(quote);
        }
        detail.append(lines);
      }
    }
  };
  select.onchange = show;
  group.append(select, detail);
  panel.append(group);
  show();
}
