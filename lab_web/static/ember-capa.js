export function renderEmberStudy(panel, study, { el, table }) {
  const names = { source: "Thứ tự trong báo cáo", ranked: "Xếp hạng đã huấn luyện" };
  const outcomes = { correct: "Đúng, có dẫn nguồn", wrong: "Sai", abstained: "Bỏ ngỏ",
    uncited: "Thiếu dẫn nguồn", invalid: "Phản hồi sai cấu trúc", no_response: "Thiếu phản hồi" };
  const section = el("section", undefined, "card");
  section.id = "ember-capa-study";
  const merged = Boolean(study.cases[0]?.source_rows);
  section.append(el("h2", merged ? "Capa theo SHA · 20 tệp giữ riêng tiếp theo" : "Capa từ dòng đầu · 20 tệp ban đầu"),
    el("p", "Mỗi tệp được hỏi hai lần với cùng câu hỏi. Qwen nhận tối đa tám đặc trưng. Nhãn đối chiếu do EMBER2024 công bố."));
  table(["Đầu vào", "Đúng có dẫn nguồn", "Lành đúng", "Stealer đúng", "Bỏ ngỏ", "Có dẫn ID", "Tệp lành bị đánh dấu đáng ngờ"],
    Object.entries(study.counts).map(([arm, r]) => [names[arm], (r.correct || 0) + "/" + r.total,
      r.correct_benign + "/" + study.cases.filter(s => s.label === "benign").length,
      r.correct_malicious + "/" + study.cases.filter(s => s.label === "malicious").length,
      r.abstained || 0, r.cited + "/" + r.total,
      study.cases.filter(s => s.label === "benign" && s[arm].verdict === "suspicious").length]), section);
  const p = study.paired;
  section.append(el("p", "Khi đổi cách chọn đặc trưng, " + p.gained + " tệp chuyển sang đúng và " +
    p.lost + " tệp mất kết quả đúng. Danh sách hoặc thứ tự đặc trưng thay đổi trên " +
    p.changed_card_order_or_selection + "/" + study.cases.length + " tệp."));
  const selector = el("select");
  const label = el("label", "Mở kết quả của từng tệp");
  study.cases.forEach((s, index) => selector.add(new Option("Tuần " + s.week + " · " +
    (s.label === "benign" ? "lành" : "stealer") + " · " + s.sha256.slice(0, 12), index)));
  label.append(selector);
  const details = el("div");
  function showCase() {
    const row = study.cases[Number(selector.value)];
    const lines = row.source_rows?.map(r => r.line).join(", ") || row.physical_line;
    details.replaceChildren(el("p", row.member + " · dòng JSONL " + lines),
      el("code", row.sha256));
    for (const [arm, title] of Object.entries(names)) {
      const item = row[arm];
      const view = el("details", undefined, "ref");
      view.append(el("summary", title + " · " + (item.verdict || "—") + " · " + outcomes[item.outcome]));
      if (item.cards.length) {
        table(["ID gửi Qwen", "Dòng JSONL · vị trí capa", "Không gian tên", "Khả năng", "Qwen trích"], item.cards.map(c => {
          const source = row.locations?.[c.id] || {line: row.physical_line, cap_index: c.id};
          return [c.id, source.line + " · " + source.cap_index, c.namespace, c.capability,
            item.citations.includes(c.id) ? "Có" : "—"];
        }), view);
      } else view.append(el("p", "Bản ghi nguồn có 0 đặc trưng đủ điều kiện."));
      view.append(el("pre", item.raw_response ?? "Chưa thu được phản hồi."));
      details.append(view);
    }
  }
  selector.onchange = showCase;
  showCase();
  section.append(label, details);
  panel.append(section);
}
