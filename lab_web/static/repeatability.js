function display(parent, data, {el, openReportClaim, history}) {
  parent.replaceChildren();
  const available = new Set(history.map(row => row.run));
  for (const [i, row] of data.attempts.entries()) {
    const detail = el("details", undefined, "ref");
    detail.append(el("summary", (i + 1) + ". " + row.run + " · " + row.status),
      el("p", (row.verdict || "Chưa có verdict") + " · " + row.claim_count + " nhận định"),
      el("small", "Tệp · " + data.sample_sha256));
    for (const [key, label] of [["model","Model"],["source","Mã nguồn"],["config","Cấu hình"],
                                ["vm","VM và danh mục công cụ"],["journal_tip","Cuối nhật ký"]]) {
      detail.append(el("small", label + " · " + (row[key] || "Chưa ghi")));
    }
    parent.append(detail);
  }
  if (!data.score) {
    parent.append(el("p", "Chưa chấm độ ổn định. " + data.reasons.join(" ")));
    return;
  }
  const s = data.score;
  const fraction = x => x?.ratio == null ? "Chưa xác định" :
    x.common + "/" + x.union + " (" + x.ratio.toLocaleString("vi", {style:"percent", maximumFractionDigits:2}) + ")";
  parent.append(el("h3", "Nhận định trùng cả ba lượt · " + fraction(s.claims)),
    el("p", "Ngưỡng trên slide ≥ 80%. Verdict ba lượt " + (s.verdict_agreement ? "giống nhau." : "khác nhau.") +
      (data.expected ? " Đối chiếu nhãn " + data.expected + " theo SHA-256: đúng " + data.correct_verdicts + "/3." :
        " Chưa có nhãn đối chiếu cho SHA-256 này.")),
    el("p", "Khoảng trích trùng dòng và nội dung gốc · " + fraction(s.raw_spans)),
    el("p", "Khoảng trích trùng cả mã băm toàn bộ đầu ra công cụ · " + fraction(s.output_spans)),
    el("p", "Trong các nhận định trùng cả ba lượt, " + s.stable_claim_evidence.shared + " có ít nhất một đoạn gốc chung, " +
      s.stable_claim_evidence.different + " dùng các đoạn khác nhau và " + s.stable_claim_evidence.unavailable + " chưa đủ dòng để kiểm."),
    el("small", "Số lần dẫn khớp nguyên văn VM: " + (s.quote_matches.raw || 0) +
      ". Chỉ khớp bản đã xử lý cho model: " + (s.quote_matches.model_view || 0) +
      ". Chưa khớp: " + (s.quote_matches.unverified || 0) + "."));
  const group = el("details", undefined, "ref");
  group.append(el("summary", "Tra mã câu qua ba lượt"));
  for (const [i, count] of s.frequency.entries()) {
    const block = el("div");
    block.append(el("h4", "Xuất hiện trong " + (i + 1) + "/3 lượt · " + count + " nhận định"));
    for (const line of s.membership.filter(r => r.ids.filter(ids => ids.length).length === i + 1)) {
      const row = el("div", undefined, "card");
      row.append(el("small", line.kind + (line.shared_raw == null ? "" : " · " + line.shared_raw + " đoạn gốc chung")));
      line.ids.forEach((ids, j) => {
        const run = data.attempts[j].run;
        for (const id of ids) {
          const name = "Lượt " + (j + 1) + " · " + id;
          const link = el(available.has(run) ? "button" : "span", name);
          if (available.has(run)) {
            link.type = "button";
            link.onclick = () => openReportClaim(run, id).catch(err => row.append(el("p", err.message)));
          }
          row.append(link, " ");
        }
      });
      block.append(row);
    }
    group.append(block);
  }
  parent.append(group);
}

function trialsTable(parent, el, headings, rows) {
  const frame = el("div", undefined, "table-wrap");
  const table = el("table");
  const head = table.createTHead().insertRow();
  for (const label of headings) head.append(el("th", label));
  const body = table.createTBody();
  for (const [name, ...values] of rows) {
    const row = body.insertRow();
    row.append(el("th", name));
    for (const value of values) row.insertCell().textContent = value ?? "—";
  }
  frame.append(table);
  parent.append(frame);
}

function showTrials(parent, data, el) {
  parent.replaceChildren();
  const modes = {baseline: "Gốc", consensus: "Kết hợp", other: "Khác"};
  const number = value => value == null ? "—" : value.toLocaleString("vi-VN", {maximumFractionDigits: 2});
  const percent = value => value == null ? "—" : number(100 * value) + "%";
  const attempts = data.attempts.map((row, index) => {
    const finished = row.status.startsWith("completed");
    const status = finished ? row.verdict : row.status === "no_terminal_event" ? "Thiếu kết thúc" : "Dừng sớm";
    const search = row.mode === "consensus" ? row.switched + "/" + row.searches : row.searches;
    const fields = [modes[row.mode], status, row.responses + "/" + row.requests, search,
      number(row.cost.elapsed_s), row.grade ? "Đã chấm" : finished ? "Chờ chấm" : "—"];
    return [index + 1, ...fields];
  });
  parent.append(el("strong", data.measurements ? "Đủ điều kiện so sánh" : "Chưa thể so sánh"));
  for (const reason of data.reasons) parent.append(el("p", reason));
  trialsTable(parent, el, ["Lượt", "Chế độ", "Kết quả", "Qwen", "Tìm mã", "Giây", "Phiếu cuối"], attempts);
  parent.append(el("small", "Qwen hiển thị số phản hồi trên số yêu cầu. Ở chế độ kết hợp, Tìm mã ghi số lần chọn bản 10.000 tệp trên tổng lượt tìm mã thành công."));
  if (data.attempts.some(row => row.standalone_checks)) {
    parent.append(el("p", "Một số nhật ký cũ ghi riêng lần Qwen duyệt nhận định. Mở phần tra mã lượt để xem tổng số lần gọi."));
  }
  const source = el("details");
  source.append(el("summary", "Tra mã lượt và nguồn chấm"));
  data.attempts.forEach((row, index) => {
    const ref = el("div", undefined, "ref");
    ref.append(el("strong", (index + 1) + ". " + row.run),
      el("small", "Mã nguồn · " + (row.code || "Chưa ghi")),
      el("small", "Nhật ký · " + (row.journal_tip || "Thiếu kết thúc")));
    if (row.standalone_checks) {
      ref.append(el("p", row.responses + " phản hồi và " + row.standalone_checks + " lần duyệt ghi riêng."));
    }
    if (row.cost.model_calls != null) {
      ref.append(el("small", "Tổng số lần gọi Qwen · " + number(row.cost.model_calls) +
        " · Token đầu vào " + number(row.cost.prompt_tokens) + " · Token sinh " + number(row.cost.completion_tokens)));
    }
    const changes = row.changes_from_first;
    if (changes?.count) {
      ref.append(el("p", changes.count + " tệp khác lượt đầu"));
      for (const file of changes.modules) ref.append(el("div", file));
    }
    for (const issue of row.issues) ref.append(el("p", issue));
    if (row.grade) ref.append(el("small", "Đáp án · " + row.grade.reference + " · Phiếu lần " + row.grade.revision));
    source.append(ref);
  });
  parent.append(source);
  if (!data.measurements) return;
  const {baseline, consensus} = data.measurements;
  const table = [];
  for (const [key, title] of [["elapsed_s", "Thời gian (giây)"], ["tool_calls", "Lượt gọi công cụ"],
    ["tool_errors", "Lỗi công cụ"], ["model_calls", "Lượt gọi Qwen"], ["prompt_tokens", "Token đầu vào"],
    ["completion_tokens", "Token sinh"], ["host_peak_rss_bytes", "RAM đỉnh tiến trình (MiB)"],
    ["model_vram_bytes_after_run", "VRAM model sau lượt (MiB)"], ["api_cost_usd", "Chi phí API (USD)"]]) {
    const show = row => row.cost[key] == null ? "—" : number(row.cost[key] / (key.includes("bytes") ? 1048576 : 1));
    table.push([title, show(baseline), show(consensus)]);
  }
  const stability = row => percent(row.stability.ratio) + " · " + row.stability.common + "/" + row.stability.union;
  table.push(["Ổn định nhận định", stability(baseline), stability(consensus)]);
  if (data.expected) {
    table.push(["Kết luận đúng theo danh mục", baseline.verdict_correct + "/3", consensus.verdict_correct + "/3"]);
  }
  parent.append(el("p", "Chi phí tính trung bình mỗi lượt. Độ ổn định là tỷ lệ nhận định trùng trong cả ba lần trên tổng số nhận định khác nhau."));
  if (data.scores) {
    for (const [key, label] of [["precision", "Precision"], ["recall", "Recall theo phiếu"], ["f1", "F1"],
      ["grounding_rate", "Có dẫn chứng"], ["hallucination_rate", "Bịa"], ["coverage", "Bao phủ đáp án"],
      ["verdict_accuracy", "Kết luận đúng theo phiếu"], ["missed", "Số ý bỏ sót"]]) {
      const show = key === "missed" ? number : percent;
      table.push([label, show(data.scores.baseline[key]), show(data.scores.consensus[key])]);
    }
    parent.append(el("p", "Điểm là trung bình ba phiếu cuối của mỗi chế độ, cùng một bản đáp án đã lưu."));
  }
  trialsTable(parent, el, ["Tiêu chí", "Gốc", "Kết hợp"], table);
  if (data.grading) parent.append(el("p", data.grading + " Cần sáu phiếu cuối với cùng một tệp đáp án để so điểm."));
  if (data.changes?.length) {
    parent.append(el("p", "Các ý có số lần được ghi nhận khác nhau giữa hai chế độ"));
    trialsTable(parent, el, ["Mục đáp án", "Gốc", "Kết hợp"],
      data.changes.map(row => [row.unit, row.before + "/3", row.after + "/3"]));
  }
}

function trialPanel(panel, run, {el, api}) {
  const block = el("details", undefined, "card");
  block.id = "ranker-trials";
  const button = el("button", "Kiểm tra sáu lượt");
  const output = el("div");
  output.setAttribute("aria-live", "polite");
  button.type = "button";
  block.append(el("summary", "So sánh bản gốc và bản kết hợp trên cùng tệp"),
    el("p", "Mở báo cáo đầu tiên của đợt đo. Hệ thống kiểm tra ba lượt gốc rồi ba lượt kết hợp liên tiếp, kể cả lần dừng sớm. Điểm lấy từ các phiếu đã lưu."), button, output);
  button.onclick = async () => {
    button.disabled = true;
    output.textContent = "Đang kiểm tra nhật ký và phiếu chấm…";
    try { showTrials(output, await api("ranker-trials/" + run), el); }
    catch (err) { output.textContent = err.message; }
    finally { button.disabled = false; }
  };
  panel.append(block);
}

export function liveSeries(panel, run, helpers) {
  const {el, api} = helpers;
  const block = el("details", undefined, "card");
  block.id = "local-repeat-series";
  const button = el("button", "Kiểm ba lượt liên tiếp"), output = el("div");
  button.type = "button";
  block.append(el("summary", "Độ ổn định từ lượt đang xem"),
    el("p", "So nhận định của báo cáo cuối sau duyệt. Mốc so là lượt này và hai lần thử tiếp theo trên cùng tệp."), button, output);
  button.onclick = async () => {
    button.disabled = true;
    output.textContent = "Đang kiểm chuỗi băm nhật ký…";
    try { display(output, await api("repeat-series/" + run), helpers); }
    catch (err) { output.textContent = err.message; }
    finally { button.disabled = false; }
  };
  panel.append(block);
  trialPanel(panel, run, helpers);
}

export function publishedSeries(panel, studies, helpers) {
  const {el} = helpers;
  const root = el("section");
  root.id = "published-repeat-series";
  const label = el("label", "Bộ nhật ký đã đối chiếu");
  const select = el("select");
  for (const [key, row] of Object.entries(studies)) select.add(new Option(row.label, key));
  label.append(select);
  const content = el("div");
  select.onchange = () => display(content, studies[select.value], helpers);
  root.append(label, content);
  panel.append(root);
  select.onchange();
}
