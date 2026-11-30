const status = {confirmed: "Chấp nhận", insufficient: "Loại vì thiếu căn cứ", abstained: "Qwen để trống"};
const armNames = {
  original_options: "Lượt có nhãn phát triển",
  later_options: "Lượt sau, cùng mẫu",
  later_reversed: "Đảo thứ tự lựa chọn của lượt sau",
  later_without_reference_read: "Bỏ lựa chọn có cả truy vấn và lấy kết quả",
};
const roleNames = {
  sensitive_collection_claim_ids: "Đọc dữ liệu nhạy cảm",
  outbound_transfer_claim_ids: "Hàm gửi dữ liệu",
  data_link_claim_ids: "Dữ liệu đã đọc đi vào lần gửi",
};

export function renderScopeStudy(panel, cases, history, {el, table, button, openReportClaim}) {
  const section = el("details", undefined, "card");
  section.id = "scope-study";
  section.append(el("summary", "Qwen có đọc đúng phạm vi bảo vệ ở hai lời gọi .NET?"),
    el("p", "Cả hai dòng ILSpy đều truyền giá trị 0. Trong .NET, 0 là CurrentUser và 1 là LocalMachine. Mỗi hàng bên dưới là kết quả của một lượt phân tích thật trên cùng tệp Gomorrah."));
  const available = new Set(history.map(row => row.run));
  const labels = {correct: "Đúng", incorrect: "Sai", unspecified: "Chưa nêu"};
  const rows = [];
  for (const run of cases) {
    for (const site of run.sites) {
      if (!site.claims.length) {
        rows.push([run.run, site.line, site.enum_note ? "Có" : "Không", "Không có nhận định", "–"]);
      }
      for (const c of site.claims) {
        const cell = el("div");
        if (c.kept && available.has(run.run)) cell.append(button(c.id, () => openReportClaim(run.run, c.id)));
        cell.append(el("p", c.text));
        rows.push([run.run, site.line, site.enum_note ? "Có" : "Không", cell,
          labels[c.scope] + (c.kept ? " · đã giữ" : " · đã loại")]);
      }
    }
  }
  table(["Mã lượt", "Dòng ILSpy", "Gửi bảng enum", "Qwen viết", "Đối chiếu phạm vi"], rows, section);
  section.append(el("h3", "Chấm toàn báo cáo trên 40 mục phát triển"));
  const scores = [];
  for (const run of cases) {
    for (const [stage, key] of [["Trước duyệt", "raw"], ["Sau duyệt", "retained"]]) {
      const s = run[key];
      scores.push([run.run, stage, s.correct + "/40", s.incorrect, s.unsupported, s.missed,
        (100 * s.f1).toLocaleString("vi-VN", {maximumFractionDigits: 1}) + "%", run.verdict]);
    }
  }
  table(["Mã lượt", "Giai đoạn", "Tìm đúng", "Sai", "Thiếu căn cứ", "Bỏ sót", "F1", "Verdict cuối"], scores, section);
  section.append(el("h3", "Ai chọn lần tìm tiếp theo?"),
    el("p", "Bộ điều phối đề xuất mục tiêu và giới hạn lựa chọn. Cột truy vết đếm các lần khớp mục tiêu, JSON Qwen trả, truy vấn gửi sang VM và đầu ra công cụ."));
  table(["Mã lượt", "Lượt tìm truy vết được", "Chỉ có một loại hành động", "Chỉ có một truy vấn", "Liên kết đủ chứng cứ", "Liên kết cần kiểm thêm"],
    cases.map(r => [r.run, r.actions.matched + "/" + r.actions.searches, r.actions.single_action_searches,
      r.actions.single_query_searches, r.actions.outcomes.supported || 0, r.actions.outcomes.partial || 0]), section);
  section.append(el("p", "Một mục trùng ở nhiều câu chỉ tính một lần. Nhóm chấm bằng chứng tĩnh trên mẫu phát triển. Việc chương trình đã gửi dữ liệu khi chạy cần có quan sát riêng."));
  panel.append(section);
}

export function renderNamedReaders(panel, study, history, {el, table, button, openReportClaim}) {
  const block = el("details", undefined, "card");
  block.id = "named-reader-study";
  block.append(el("summary", "Nguồn, bảng và trường nào được đọc trong mã .NET?"),
    el("h3", "Kiểm lại các nhận định đã lưu trên Gomorrah"),
    el("p", "Qwen chọn đúng ba dòng cho " + study.historical_matches + "/" + study.historical_eligible +
      " nhận định có nguồn trực tiếp. Bốn nhận định đến từ hai lượt trên cùng một tệp."));
  const runs = new Set(history.map(item => item.run));
  table(["Lượt gốc", "Nhận định", "Dòng tạo đối tượng → chọn bảng → đọc trường"],
    study.decisions.map(d => [d.run, runs.has(d.run) ? button(d.claim, () => openReportClaim(d.run, d.claim)) : d.claim,
      d.lines.length ? d.lines.join(" → ") : "Thiếu nguồn trực tiếp"]), block);
  block.append(el("h3", "Hai lượt phân tích mới từ web"),
    el("p", "Cột nhãn lấy từ danh mục đối chiếu theo SHA-256 sau khi agent kết thúc."));
  table(["Tệp", "Mã lượt", "Qwen / công cụ", "Lần hỏi về đối tượng đọc", "Verdict", "Nhãn", "Chấm nghiêm"],
    study.web.map(r => [r.sample, r.run, r.responses + " / " + r.observations, r.reader_calls,
      r.actual, r.expected, r.strict_correct ? "Đúng" : "Chưa đúng"]), block);
  panel.append(block);
}

export function renderReadComparison(panel, study, history, {el, table, button, openReportClaim}) {
  const {initial, explicit, replay} = study;
  const section = el("details", undefined, "card");
  section.id = "credential-read-study";
  section.append(el("summary", "Vì sao agent giữ bằng chứng đọc dữ liệu?"),
    el("p", "Qwen đọc đặc trưng đã lưu từ hai lượt trên cùng tệp PythonStealer. Nhóm đã chốt câu đối chiếu trước phép thử. Ba hàng đầu dùng chung một thao tác đọc trong mã."));
  const label = id => id === "none" ? "Để trống" : id;
  const choice = a => label(a.choice) + " · " + status[a.status];
  table(["Điều kiện", "Đáp án phát triển", "Qwen đọc mã thao tác", "Qwen đọc mô tả thao tác"], explicit.arms.map((arm, i) =>
    [armNames[arm.arm], label(arm.expected), choice(initial.arms[i]), choice(arm)]), section);
  const s = explicit.synthesis;
  section.append(el("p", "Từ " + s.feature_count + " nhận định hành vi, Qwen dẫn " + s.synthesis_citations.join(", ") +
    ". Sau khi kiểm thao tác đọc, danh sách có " + s.reserved_citations.join(", ") + "."));
  const runs = new Set(history.map(h => h.run));
  const source = (run, id) => runs.has(run) ? button("Mở " + id + " trong lượt " + run, () => openReportClaim(run, id)) : el("span", run + " · " + id);
  const olderRun = Object.keys(explicit.journals).find(run => run !== s.run);
  section.append(source(olderRun, explicit.arms[0].expected), source(s.run, explicit.arms[1].expected));
  section.append(el("h3", "Tính lại bước kết luận"),
    el("p", replay.used.length + " cặp yêu cầu–phản hồi khớp toàn bộ đầu vào của bước tương ứng. Kết quả bên trái thuộc lượt VM gốc. Cột bên phải dùng lại bằng chứng đã lưu."));
  table(["Vai trò", "Lượt gốc", "Tính lại"], Object.entries(roleNames).map(([key, name]) =>
    [name, replay.old_roles[key].join(", ") || "Chưa có", replay.replayed_roles[key].join(", ") || "Chưa có"]), section);
  const lost = replay.old_final_citations.filter(id => !replay.replayed_citations.includes(id));
  section.append(el("p", "Verdict gốc " + replay.old_verdict + " · tính lại " + replay.replayed_verdict +
    ". Câu rời danh sách dẫn sau khi phân bổ lại chỗ: " + (lost.join(", ") || "không có") + "."),
    el("small", "Nhật ký VM " + replay.journal_sha256),
    el("p", "Hai hồ sơ .NET được kiểm không có lựa chọn SQLite phù hợp trong những câu đã giữ. Kết quả này chỉ mô tả phạm vi truy xuất."));
  panel.append(section);
}

export function renderReadReview(section, run, review, {el, button, openReportClaim}) {
  const box = el("details", undefined, "card");
  box.append(el("summary", "Cách chọn câu chứng minh thao tác đọc"),
    el("p", "Qwen chọn " + review.choice + " · " + status[review.status] + "."),
    el("p", "Danh sách dẫn do bước tổng hợp đề xuất: " + (review.synthesis_citations.join(", ") || "trống") + "."));
  for (const item of review.options) {
    const op = item.operation === "sql_fetchall" ? "truy vấn và lấy các hàng kết quả" : "truy vấn";
    const row = el("p", item.table + " (" + item.fields.join(", ") + ") · " + op + " · dòng " +
      (item.query === item.call ? item.call : item.query + "–" + item.call) + " ");
    row.append(button("Xem " + item.claim, () => openReportClaim(run, item.claim)));
    box.append(row);
  }
  section.append(box);
}
