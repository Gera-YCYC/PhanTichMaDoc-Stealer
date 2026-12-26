/** Show technical grades for one version, with links only to matching local journals. */
export function renderCohortReview(panel, review, {el, table, button, percent, history, openReportClaim, openSourceRange, baseline}) {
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
  if (review.detail_audit) {
    const audit = review.detail_audit;
    const block = el("details", undefined, "card");
    block.id = "detail-audit";
    block.append(el("summary", "Thử bộ lọc mới trên các nhận định đã chấm"),
      el("p", "Nhóm áp dụng thêm bốn kiểm tra sau bước tự duyệt. Các đợt dùng lại ba tệp phát triển. " +
        "Bảng này chấm lại câu đã lưu, chưa đo lại kết luận của agent."));
    const counts = results => [results.claims.correct, results.claims.incorrect, results.claims.unsupported].join(" / ");
    table(["Đợt", "Đúng / Sai / Bịa trước", "Đúng / Sai / Bịa sau", "F1 trước", "F1 sau", "Ý bị mất"],
      audit.comparisons.map(({label, before, after}) => [
        label, counts(before), counts(after), percent(before.atomic.f1), percent(after.atomic.f1),
        Object.values(after.lost_units).flat().join(", ") || "0",
      ]), block);
    block.append(el("p", "Đợt 20/12 về đối số lời gọi. Bấm mã câu để xem trích dẫn gốc trên máy có nhật ký."));
    const changes = [];
    for (const [key, items] of Object.entries(audit.removed)) {
      const {run, claims} = review.cases[key];
      for (const item of items) {
        const row = claims.find(c => c.signature === item.signature && c.id === item.id);
        const id = local.has(run) ? button(item.id, () => openReportClaim(run, item.id)) : item.id;
        changes.push([names[key], id, labels[row.label], audit.notes[item.reason]]);
      }
    }
    table(["Tệp", "Câu", "Nhãn gốc", "Lý do loại khi thử lại"], changes, block);
    section.append(block);
  }
  section.append(el("h3", "Độ bao phủ trên hai mẫu stealer"),
    el("p", "Mỗi mục đáp án chỉ được tính một lần. Một câu có thể nêu đúng thao tác và suy diễn thêm về kết quả."));
  table(["Giai đoạn", "Đúng", "Sai", "Thiếu căn cứ", "Bỏ sót", "Precision", "Recall", "F1"],
    Object.entries(stages).map(([stage, name]) => {
      const m = review.scores[stage].atomic;
      return [name, m.correct, m.incorrect, m.unsupported, m.missed, percent(m.precision), percent(m.recall), percent(m.f1)];
    }), section);

  if (review.final_by_kind) {
    const kinds = {behavior: "Hành vi", ioc: "IOC", attack: "MITRE ATT&CK", observation: "Quan sát mã"};
    section.append(el("h3", "Điểm từng nhóm sau tự duyệt"),
      el("p", "Cột khớp đếm các ý đúng trong bộ đáp án. Khi chưa có ý để tính precision, ô sẽ hiện Chưa đo."));
    table(["Nhóm", "Khớp / tổng", "Sai", "Thiếu căn cứ", "Bỏ sót", "Precision", "Recall", "F1"],
      Object.entries(review.final_by_kind).map(([key, m]) => [
        kinds[key] ?? key, m.correct + "/" + (m.correct + m.missed), m.incorrect, m.unsupported,
        m.missed, percent(m.precision), percent(m.recall), percent(m.f1),
      ]), section);
  }

  if (baseline) {
    const previous = baseline.scores.final.atomic;
    const current = review.scores.final.atomic;
    const previousTitle = review.argument_recheck ? "Đối số ghi tệp" : "14/12";
    const currentTitle = review.argument_recheck ? "Đối số lời gọi" : "20/12";
    section.append(el("h3", "So sánh với đợt " + previousTitle),
      el("p", "Cùng mẫu, mô hình và cấu hình điều tra. F1 sau duyệt thay đổi từ " +
        percent(previous.f1) + " thành " + percent(current.f1) + "."));
    const changes = [];
    for (const key of ["python", "gomorrah"]) {
      const old = baseline.scores[key].final.matched;
      const now = review.scores[key].final.matched;
      const gained = now.filter(id => !old.includes(id));
      const lost = old.filter(id => !now.includes(id));
      const {run, claims} = review.cases[key];
      const links = el("div");
      for (const unit of gained) {
        const claim = claims.find(c => c.kept && c.units.includes(unit));
        const title = unit + " · " + claim.id;
        const line = el("p");
        line.append(local.has(run) ? button(title, () => openReportClaim(run, claim.id)) : title);
        links.append(line);
      }
      changes.push([names[key], old.length, now.length, gained.length ? links : "—", lost.join(", ") || "0"]);
    }
    table(["Mẫu", previousTitle, currentTitle, "Mục mới và câu gốc", "Mục mất"], changes, section);
  }

  const archive = review.archive_comparison;
  if (archive && archive.run === review.cases.python.run) {
    const block = el("details");
    block.id = "archive-comparison";
    const formatLines = ranges => ranges.map(([a, b]) => a === b ? a : a + "–" + b).join(", ");
    const labels = {
      mime_attach: "A20 · Đính kèm phần MIME",
      mime_serialize: "A21 · Chuyển thư thành chuỗi",
      attachment_payload: "Nội dung tệp → phần đính kèm",
      attachment_to_send: "Thư đã tạo → đối số gửi",
    };
    block.append(el("summary", "PythonStealer · Kiểm lại hai thao tác xử lý thư"),
      el("p", "Giữ cố định " + archive.searches + " truy vấn Python. Số thao tác đủ dòng để Qwen duyệt tăng từ " +
        archive.before + " lên " + archive.after + ". Điểm ở trên thuộc lượt điều tra gốc."));
    table(["Thao tác hoặc liên kết", "Dòng dẫn chứng", "Qwen duyệt riêng"],
      [...archive.sites, ...archive.flows].map(item => [
        labels[item.operation ?? item.route], formatLines(item.lines ?? item.ranges), item.selected ? "Giữ" : "Loại",
      ]), block);
    if (archive.message_send === "supported" && archive.write_archive === "partial") {
      block.append(el("p", "Mã nguồn cho thấy chuỗi vừa tạo được dùng làm đối số gửi. " +
        "Vẫn thiếu bằng chứng tệp đã ghi còn tồn tại lúc nén. Việc gửi thành công cũng chưa được xác nhận."));
    }
    const original = el("p", "Đối chiếu báo cáo gốc ");
    for (const [id, label] of [["C1", "câu ghép bị loại"], ["C20", "lần đính kèm ở dòng 94"], ["C43", "đọc tệp"]]) {
      const title = id + " · " + label;
      original.append(local.has(archive.run) ? button(title, () => openReportClaim(archive.run, id)) : title, " ");
    }
    block.append(original);
    section.append(block);
  }

  const archiveStudy = review.archive_technique;
  if (archiveStudy && archiveStudy.run === review.cases.python.run) {
    const block = el("details");
    block.id = "archive-technique";
    block.append(el("summary", "PythonStealer · Vì sao Qwen bỏ sót " + archiveStudy.technique + "?"),
      el("p", "Mục A29 có " + archiveStudy.count + " dòng tham chiếu. Trong mỗi lượt gốc, các dòng này nằm rải rác " +
        "ở nhiều câu hỏi. Bảng so sánh số dòng có mặt trong một câu hỏi trước và sau khi gom chứng cứ."));
    const versions = ["14/12 · Thành phần", "20/12 · Ghi tệp", "20/12 · Lời gọi"];
    table(["Đợt", "Số câu hỏi gốc", "Nhiều nhất", "Sau khi gom"], archiveStudy.rows.map((row, i) => [
      versions[i], row.requests, row.best + "/" + archiveStudy.count, row.grouped + "/" + archiveStudy.count,
    ]), block);
    block.append(el("p", "Qwen chỉ duyệt lại đợt cuối. Trong " + archiveStudy.model_calls + " lần gọi (" +
      archiveStudy.elapsed_s.toLocaleString("vi", {maximumFractionDigits: 1}) + " giây), mô hình giữ T1555.003 và " +
      archiveStudy.technique + ". Mã cho thấy khả năng nén có điều kiện. Chưa xác nhận tệp có mặt lúc nén. " +
      "Điểm và kết luận ở trên thuộc lượt ReAct gốc."));
    const sources = el("div", undefined, "actions");
    for (const [first, last] of archiveStudy.required) {
      const title = "Dòng " + first + "–" + last;
      sources.append(local.has(archiveStudy.run)
        ? button(title, () => openSourceRange(archiveStudy.run, archiveStudy.eid, first, last, archiveStudy.journal_sha256))
        : el("span", title));
    }
    block.append(sources);
    section.append(block);
  }

  if (review.argument_recheck) {
    const {run, claims} = review.cases.gomorrah;
    const block = el("section");
    block.id = "argument-recheck";
    block.append(el("h3", "Gomorrah · Hai câu bị loại ở bước kiểm tra trích dẫn"),
      el("p", "Qwen đã chọn cả hai câu. Bộ lọc cũ hiểu tên hàm là khẳng định giải mã thành công. " +
        "Khi kiểm lại trên nhật ký cũ, bản sửa chỉ xác nhận đối số tại lời gọi. " +
        "Điểm bên trên tính theo báo cáo gốc."));
    table(["Câu gốc", "Dòng nguồn", "Lượt chạy thật", "Kiểm lại trích dẫn"],
      review.argument_recheck.map(result => {
        const claim = claims.find(c => c.id === result.id && c.signature === result.signature);
        const lines = claim.spans.map(([a, b]) => a === b ? a : a + "–" + b);
        return [local.has(run) ? button(claim.id, () => openReportClaim(run, claim.id)) : claim.id,
          lines.join(", "), "Loại", "Giữ làm ngữ cảnh"];
      }), block);
    const replay = el("details");
    replay.id = "report-replay";
    const exchanges = Object.values(review.report_replay).reduce((sum, item) => sum + item.responses, 0);
    replay.append(el("summary", "Kiểm lại báo cáo với " + exchanges + " phản hồi Qwen đã lưu"),
      el("p", "Chỉ dùng lại phản hồi khi câu hỏi, cấu trúc đầu ra và chứng cứ khớp với nhật ký. " +
        "Các lượt chọn công cụ thuộc lần chạy gốc. Hai câu bổ sung chỉ mô tả đối số và được loại khỏi căn cứ kết luận."));
    table(["Mẫu", "Phản hồi đã đối chiếu", "Câu giữ lúc chạy", "Câu giữ khi kiểm lại", "Kết luận khi kiểm lại"],
      Object.entries(review.report_replay).map(([key, row]) => [
        names[key], row.responses, review.scores[key].final.total, row.retained, row.verdict,
      ]), replay);
    block.append(replay);
    section.append(block);
  }

  const study = review.field_comparison;
  if (study && study.run === review.cases.gomorrah.run) {
    const block = el("details");
    block.id = "field-comparison";
    block.append(el("summary", "Gomorrah · Kiểm lại lời gọi trong các câu đã loại"));
    block.append(el("p", "Trên " + study.searches + " truy vấn cố định của hai mẫu, số thao tác có thể duyệt tăng từ " +
      study.before + " lên " + study.after + ". Qwen chỉ đánh giá đối số tại lời gọi. Kết quả bên trong hàm còn bỏ ngỏ."));
    table(["Mục bị mất", "Câu đã loại", "Dòng nguồn", "Qwen duyệt riêng lời gọi"],
      study.sites.map(site => [
        site.unit,
        local.has(study.run) ? button(site.claim, () => openReportClaim(study.run, site.claim)) : site.claim,
        site.lines.join(", "), site.selected ? "Giữ" : "Loại",
      ]), block);
    block.append(el("p", "Đợt kiểm riêng có " + study.calls + " phản hồi sau " + study.prior_attempts +
      " lần dừng trước phản hồi đầu tiên. Điểm phía trên vẫn tính theo báo cáo gốc."));
    section.append(block);
  }

  const filter = el("select");
  for (const [id, title] of Object.entries(names)) filter.add(new Option(title, id));
  const label = el("label", "Báo cáo cần kiểm tra");
  filter.className = "evaluation-sample";
  label.append(filter);
  const detail = el("div");
  section.append(label, detail);
  function showSample() {
    detail.replaceChildren();
    const scores = review.scores[filter.value].final;
    showCase(detail, review.cases[filter.value], scores, {el, table, local, button, openReportClaim});
  }
  filter.onchange = showSample;
  showSample();
}

function showCase(detail, {run, claims, gaps: missing}, scores, {el, table, local, button, openReportClaim}) {
  const labels = {correct: "Đúng", incorrect: "Sai", unsupported: "Thiếu căn cứ"};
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
    table(["Vị trí thiếu", "Số mục", "Mã đáp án"], Object.entries(missing)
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
        c.reason || (c.origin === "writer" && "Khớp nguyên câu và dẫn chứng đã chấm ở đợt đối số ghi tệp.") ||
        (c.origin === "component_v5"
          ? "Khớp nguyên câu, dữ liệu và dòng nguồn đã chấm ngày 14/12."
          : "Khớp nguyên văn nhận định, loại, giá trị, vị trí và trích dẫn đã chấm."),
      ]), parent);
  }
  if (mistakes.length) rows(mistakes, detail);
  const rest = el("details");
  rest.append(el("summary", "Các câu đúng được giữ và các câu đã loại"));
  rows(claims.filter(c => !c.kept || c.label === "correct"), rest);
  detail.append(rest);
}

export function renderDemoReview(panel, data, controls) {
  const {el, table, button, percent, history, openReportClaim} = controls;
  const local = new Set(history.map(item => item.run));
  const section = el("section");
  section.id = "demo-review";
  const {reports, coverage} = data;
  const titles = ["Python 2024 · Lượt 1", "Python 2024 · Lượt 2", "Gomorrah .NET"];
  const matched = reports.filter(report => report.expected && report.verdict === report.expected).length;
  section.append(el("h3", "Khớp " + coverage.matched + "/" + coverage.total + " ý · Recall " +
    percent(coverage.recall) + " · Cần thêm " + coverage.needed + " ý để đạt 70%"),
    el("p", "Hai lượt Python khớp cùng tập ý nên chỉ tính tệp này một lần. Kết luận trùng nhãn ở " +
      matched + "/" + reports.length + " lượt. Đây là kết quả chấm kỹ thuật, chờ kiểm tra độc lập."));
  table(["Báo cáo", "Khớp ý", "Precision", "Recall", "F1", "Agent", "Tham chiếu"],
    reports.map((report, index) => {
      const m = report.final.atomic;
      return [titles[index], m.correct + "/" + report.reference_count, percent(m.precision),
        percent(m.recall), percent(m.f1), report.verdict, report.expected ?? "Chưa có"];
    }), section);
  if (data.pairs?.length) {
    const pairs = el("details", undefined, "card");
    pairs.id = "demo-pairs";
    pairs.append(el("summary", "So sánh điểm gốc và điểm chấm lại trên hai tệp"),
      el("p", "Mỗi cặp gồm một lượt Python và cùng một lượt .NET. Điểm theo ý tính từ tổng số đúng, sai, thiếu căn cứ và bỏ sót của hai tệp."));
    const rows = [];
    for (const [index, pair] of data.pairs.entries()) {
      for (const [title, marks] of [["Gốc", pair.original], ["Chấm lại", pair.rechecked]]) {
        rows.push(["Python " + (index + 1) + " + .NET", title, marks.correct, marks.incorrect,
          marks.unsupported, marks.missed, percent(marks.precision), percent(marks.recall), percent(marks.f1)]);
      }
    }
    table(["Cặp", "Báo cáo", "Đúng", "Sai", "Bịa", "Bỏ sót", "Precision", "Recall", "F1"], rows, pairs);
    pairs.append(el("small", "Thử nghiệm hồi cứu trên dữ liệu phát triển. Để đo tác động lên kết luận cần chạy lại agent trên tệp giữ riêng."));
    section.append(pairs);
  }
  const picker = el("select", undefined, "evaluation-sample");
  const label = el("label", "Xem bằng chứng của lượt");
  reports.forEach((report, i) => picker.add(new Option(titles[i] + " · " + report.run, report.run)));
  if (reports.some(r => r.run === controls.selectedRun)) picker.value = controls.selectedRun;
  const detail = el("div");
  label.append(picker);
  section.append(label, detail);
  function showReport() {
    const report = reports[picker.selectedIndex];
    const {metrics, run, final, raw, replay, flagged, baseline, review} = report;
    const python = report.sample === "python";
    detail.replaceChildren();
    detail.append(el("p", metrics.tool_calls + " lần gọi công cụ · " + metrics.tool_errors + " lỗi · " +
      metrics.model_calls + " lần gọi mô hình · " + Math.round(metrics.elapsed_s) + " giây", "muted"));
    const note = python
      ? "Có thêm A20 (đính kèm) và A21 (chuyển thư thành chuỗi), thiếu A01 (đọc tệp cấu hình). " +
        "Chưa xác nhận tệp vừa ghi có mặt khi nén."
      : "Hai câu về đối số tại lời gọi từng bị loại nay đã được giữ. Kết quả thực thi hàm vẫn chưa xác định.";
    detail.append(el("p", "So với đợt đối chiếu ba tệp ngày 20/12, số ý khớp tăng từ " + baseline +
      " lên " + final.atomic.correct + ". " + note));
    if (local.has(run)) {
      const links = el("div", undefined, "evaluation-jump");
      links.append(el("strong", "Xem trích dẫn"));
      for (const id of python ? ["C34", "C35", "C44", "C45"] : ["C44", "C45"]) {
        links.append(button(id, () => openReportClaim(run, id)));
      }
      detail.append(links);
    }
    const stages = [["Bản nháp", raw], ["Báo cáo gốc", final]];
    if (flagged.length) stages.push(["Chỉ kiểm tên tệp nguồn", replay]);
    const checks = report.grounding_replay;
    if (checks) stages.push(["Kiểm lại với bộ lọc hiện tại", checks.score]);
    table(["Giai đoạn", "Tổng câu", "Đúng", "Sai", "Thiếu căn cứ", "F1 theo ý"],
      stages.map(([title, stage]) => [title, stage.total, stage.claims.correct, stage.claims.incorrect,
        stage.claims.unsupported, percent(stage.atomic.f1)]), detail);
    if (checks) {
      const block = el("div", undefined, "card");
      block.id = "demo-grounding";
      block.append(el("h3", "Kiểm lại các câu đã giữ"),
        el("p", "Chấm lại trên cùng nhật ký. Kết luận ở bảng tổng hợp thuộc lượt chạy gốc."));
      const jump = (key, label) => local.has(run) ? button(label, () => openReportClaim(run, key)) : el("strong", label);
      for (const row of checks.rejected) {
        const item = el("p");
        item.append(jump(row.id, row.id), " · ");
        if (row.reasons.includes("unverified_file_type_at_archive_root")) {
          item.append("Dòng " + row.remove_line + " cho thấy lời gọi thử xóa. Dòng " + row.archive_line +
            " dùng cùng biểu thức làm thư mục đầu vào khi nén. Chưa đủ căn cứ gọi đối tượng là tệp. ");
          if (row.archive_claim) item.append(jump(row.archive_claim, row.archive_claim + " · Dòng " + row.archive_line));
        } else if (row.reasons.includes("copy_source_name_mismatch")) {
          item.append("Tên biến bị nhầm với tên tệp nguồn.");
        } else if (row.reasons.includes("unverified_current_directory")) {
          item.append("Trích dẫn chưa xác định thư mục làm việc hiện tại.");
        } else {
          item.append(row.reasons.join(", "));
        }
        block.append(item);
      }
      if (checks.cited_by_verdict.length) {
        block.append(el("small", "Kết luận cũ từng dẫn " + checks.cited_by_verdict.join(", ") +
          ". Cần chạy lại agent để biết kết luận mới."));
      }
      detail.append(block);
    }
    showCase(detail, {run, claims: review, gaps: report.gaps}, final, {...controls, local});
  }
  picker.onchange = showReport;
  showReport();
  const windows = el("details", undefined, "card");
  const valid = data.windows.filter(w => w.score?.ratio != null);
  const passed = valid.filter(w => w.score.ratio >= 0.8);
  windows.append(el("summary", "Độ ổn định Python · " + passed.length + "/" + valid.length + " bộ ba đủ điều kiện đạt 80%"),
    el("p", "Mỗi hàng gồm ba lần thử liên tiếp. Hai hàng liền nhau dùng chung hai lần thử. " +
      "Điểm bằng số nhận định chung chia số nhận định khác nhau trong cả ba lượt."),
    el("p", "Lượt " + data.incomplete + " thiếu báo cáo cuối. Hai lượt Python ở trên chưa đủ để chấm bộ ba cuối."));
  table(["Ba lượt theo thứ tự thời gian", "Chung / Tổng", "Ổn định", "Lý do chưa chấm"],
    data.windows.map(w => {
      const runs = el("div");
      w.runs.forEach(id => runs.append(el("div", id)));
      return [runs, w.score ? w.score.common + "/" + w.score.union : "—", percent(w.score?.ratio), w.reasons.join(" ") || "—"];
    }), windows);
  section.append(windows);
  panel.append(section);
}

export function renderOperationWindow(panel, study, {el, table, names, report}) {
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
      "Cột cuối đối chiếu từng mục với một lượt ReAct riêng, trong đó Qwen tự chọn truy vấn. " +
      "Điểm toàn báo cáo nằm ở mục Ba mẫu chạy cùng bản agent."),
  );
  for (const [key, row] of cases) {
    const details = el("details");
    const changes = row.covered_gaps.filter(item => item.after && !item.before);
    details.append(el("summary", names[key] + " · " + changes.length + " mục mới đủ dòng"));
    const final = report?.scores[key]?.final;
    table(["Mục tham chiếu", "Dòng cần đối chiếu", "Báo cáo ReAct ngày 20/12"], changes.map(item => {
      let status = "Chưa đối chiếu";
      if (final) status = final.matched.includes(item.unit) ? "Đã khớp" : "Còn thiếu";
      return [item.unit, ranges(item.lines), status];
    }), details);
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
