/** Show technical grades for one version, with links only to matching local journals. */
export function renderCohortReview(panel, review, {el, table, button, percent, history, openReportClaim}) {
  const labels = {correct: "Đúng", incorrect: "Sai", unsupported: "Thiếu căn cứ"};
  const names = {aspnet: "ASP.NET Compiler", python: "PythonStealer", gomorrah: "Gomorrah"};
  const stages = {raw: "Trước tự duyệt", final: "Sau tự duyệt"};
  const local = new Set(history.map(h => h.run));
  const section = el("section");
  section.id = "cohort-review";
  panel.append(section);
  section.append(el("h3", "Đối chiếu từng nhận định"),
    el("p", "Bản chấm kỹ thuật trên ba tệp phát triển. Nhóm cần người duyệt độc lập xác nhận."));
  table(["Giai đoạn", "Số câu", "Đúng", "Sai", "Thiếu căn cứ", "Tỷ lệ thiếu căn cứ"],
    Object.entries(stages).map(([stage, name]) => {
      const {total, claims, unsupported_rate} = review.scores[stage];
      return [name, total, claims.correct, claims.incorrect, claims.unsupported, percent(unsupported_rate)];
    }), section);
  section.append(el("h3", "Độ bao phủ trên hai mẫu stealer"),
    el("p", "Mỗi mục đáp án chỉ được tính một lần. Một câu có thể nêu đúng thao tác và suy diễn thêm về kết quả."));
  table(["Giai đoạn", "Đúng", "Sai", "Thiếu căn cứ", "Bỏ sót", "Precision", "Recall", "F1"],
    Object.entries(stages).map(([stage, name]) => {
      const m = review.scores[stage].atomic;
      return [name, m.correct, m.incorrect, m.unsupported, m.missed, percent(m.precision), percent(m.recall), percent(m.f1)];
    }), section);

  const filter = el("select");
  for (const [id, title] of Object.entries(names)) filter.add(new Option(title, id));
  const label = el("label", "Báo cáo cần kiểm tra");
  filter.className = "evaluation-sample";
  label.append(filter);
  const detail = el("div");
  section.append(label, detail);
  function showSample() {
    detail.replaceChildren();
    const {run, claims} = review.cases[filter.value];
    const scores = review.scores[filter.value].final;
    const mistakes = claims.filter(c => c.kept && c.label !== "correct");
    detail.append(el("p", scores.claims.correct + "/" + scores.total + " câu giữ lại được chấm đúng. " +
      mistakes.length + " câu giữ lại cần sửa hoặc bổ sung căn cứ."));
    if (!local.has(run)) detail.append(el("p", "Mở trên máy có nhật ký của lượt " + run + " để xem câu gốc."));
    if (scores.missed) {
      const gaps = el("details");
      gaps.append(el("summary", "Bỏ sót " + scores.missed.length + " mục sau tự duyệt"));
      const groups = {
        missing_from_retrieval: "Công cụ chưa trả đủ dòng",
        retrieved_but_not_in_requests: "Đã lấy đủ, thiếu dòng khi hỏi mô hình",
        in_one_request: "Đủ dòng trong một lần hỏi",
        split_across_requests: "Dòng nằm rải rác ở nhiều lần hỏi",
        lost_at_review: "Mất sau tự duyệt",
      };
      table(["Vị trí thiếu", "Số mục", "Mã đáp án"], Object.entries(review.cases[filter.value].gaps)
        .map(([group, ids]) => [groups[group], ids.length, ids.join(" · ")]), gaps);
      gaps.append(el("p", "Phân nhóm theo dòng đã gửi ở bước tạo nhận định. Mỗi dòng vẫn cần được kiểm tra về ý nghĩa."));
      detail.append(gaps);
    }
    function rows(items, parent) {
      table(["Câu", "Tự duyệt", "Đánh giá", "Dòng dẫn chứng", "Mục khớp", "Căn cứ chấm"],
        items.map(c => [
          local.has(run) ? button(c.id, () => openReportClaim(run, c.id)) : c.id,
          c.kept ? "Giữ" : "Loại", labels[c.label],
          c.spans.map(([a, b]) => a === b ? a : a + "–" + b).join(", "),
          c.units.join(", ") || "—",
          c.reason || "Khớp nguyên văn nhận định, loại, giá trị, vị trí và trích dẫn đã chấm.",
        ]), parent);
    }
    if (mistakes.length) rows(mistakes, detail);
    const rest = el("details");
    rest.append(el("summary", "Các câu đúng được giữ và các câu đã loại"));
    rows(claims.filter(c => !c.kept || c.label === "correct"), rest);
    detail.append(rest);
  }
  filter.onchange = showSample;
  showSample();
}

export function renderOperationWindow(panel, study, {el, table, names}) {
  const cases = Object.entries(study.cases);
  const total = key => cases.reduce((sum, [, row]) => sum + row[key], 0);
  const added = cases.flatMap(([, row]) => row.covered_gaps.filter(item => item.after && !item.before));
  const metrics = study.metrics;
  panel.append(
    el("h3", "Từ " + total("eligible_before") + " lên " + total("eligible_after") + " thao tác đủ căn cứ để duyệt"),
    el("p", "Chạy lại " + total("searches") + " truy vấn ngày 14/12 trong VM. Khi các dòng cần thiết đã có sẵn, " +
      "công cụ trả thêm tối đa 4 thao tác. Qwen duyệt từng đề xuất trên cùng các dòng nguồn."),
  );
  table(["Mẫu", "Truy vấn", "Giới hạn 4", "Giới hạn 8", "Qwen giữ"], cases.map(([key, row]) =>
    [names[key], row.searches, row.eligible_before, row.eligible_after, row.selected]));
  panel.append(
    el("h3", added.length + " mục bỏ sót có thêm trích dẫn đủ dòng"),
    el("p", "Các dòng tham chiếu của mỗi mục nay xuất hiện cùng nhau trong một nhận định. " +
      "Cần chấm nội dung từng câu và chạy lại toàn bộ agent để tính recall và F1."),
  );
  for (const [key, row] of cases) {
    const details = el("details");
    const changes = row.covered_gaps.filter(item => item.after && !item.before);
    details.append(el("summary", names[key] + " · " + changes.length + " mục mới đủ dòng"));
    table(["Mục tham chiếu", "Dòng cần đối chiếu"],
      changes.map(item => [item.unit, ranges(item.lines)]), details);
    table(["Thao tác bổ sung", "Dòng gọi", "Qwen duyệt"],
      row.added.map(item => [item.operation, item.line, item.selected ? "Giữ" : "Loại"]), details);
    table(["Nhận định liên kết", "Khoảng dòng đã duyệt", "Qwen duyệt"],
      row.flow.map(item => [item.route, item.ranges.map(([lo, hi]) => lo === hi ? lo : lo + "–" + hi).join(", "),
        item.selected ? "Giữ" : "Loại"]), details);
    details.append(el("p", "Nhật ký đối chiếu ngày 14/12 · " + row.source_run));
    panel.append(details);
  }
  panel.append(
    el("p", "Đã đối chiếu đường dẫn tệp nén với đối số đính kèm. Vẫn thiếu bằng chứng tệp dữ liệu có mặt lúc nén."),
    el("p", total("vm_calls") + " lượt gọi VM · " + total("tool_errors") + " lỗi công cụ · " +
      metrics.model_calls + " lượt gọi " + study.model + " · " +
      metrics.inference_s.toLocaleString("vi") + " giây suy luận."),
  );

  function ranges(lines) {
    const spans = [];
    for (const line of lines) {
      const last = spans.at(-1);
      if (last && line === last[1] + 1) last[1] = line;
      else spans.push([line, line]);
    }
    return spans.map(([lo, hi]) => lo === hi ? lo : lo + "–" + hi).join(", ");
  }
}
