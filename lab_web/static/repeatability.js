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
