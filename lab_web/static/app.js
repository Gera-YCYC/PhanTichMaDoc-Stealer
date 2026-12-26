import { renderCohortReview, renderDemoReview, renderOperationWindow } from "./cohort-review.js";
import { renderGuardAudit } from "./guard-audit.js";
import { renderEmberStudy } from "./ember-capa.js";
import { renderReadComparison, renderReadReview, renderNamedReaders, renderScopeStudy } from "./credential-read.js";
import { renderGrading } from "./grading.js";
import { sourceWindow, sectionStudy } from "./source-window.js";
import { renderRankerStudy, renderFeedbackTraining } from "./ranker-study.js";
import { renderQwenReviews } from "./qwen-reviews.js";

const $ = (s) => document.querySelector(s);
const el = (tag, txt, cls) => {
  const x = document.createElement(tag);
  if (txt !== undefined) x.textContent = txt;
  if (cls) x.className = cls;
  return x;
};
const button = (s, fn, cls) => {
  const b = el("button", s, cls);
  b.onclick = () => Promise.resolve().then(fn).catch(fail);
  return b;
};
const states = {
  supported: "Có bằng chứng",
  partial: "Cần kiểm tra thêm",
  missing: "Chưa tìm thấy",
};
let init,
  repeatability,
  record = null,
  view = "map",
  evaluationSample = "python",
  item = null,
  job = {},
  busy = false,
  closing = false,
  renderVersion = 0,
  request = 0,
  answerResult = null,
  questionDraft = null;
const fail = (e) => {
  $("#banner").textContent = e.message || String(e);
};
async function api(path, body) {
  const res = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Lab-Key": init.key,
          },
          body: JSON.stringify(body),
        }
      : {},
  );
  const obj = await res.json();
  if (!res.ok) throw Error(obj.error);
  return obj;
}
function updateMeta() {
  const name = $("#sample").value;
  const v = init.samples[name];
  $("#filemeta").textContent = v ? v.branch + " · " + v.bytes.toLocaleString("vi") + " byte" : "";
  if ($("#selected-file")) $("#selected-file").textContent = name;
  $("#start").disabled = !v || job.active || init.history_only;
  $("#vm-check").disabled = !v || job.active || init.history_only || $("#vm-check").dataset.pending === "1";
}
async function bootstrap() {
  init = await api("init");
  if (init.repeat_series && !repeatability) repeatability = await import("./repeatability.js");
  $("#close-lab").hidden = !init.managed_lab;
  const sel = $("#sample");
  const prior = sel.value;
  sel.replaceChildren(...Object.keys(init.samples).map(s => new Option(s, s)));
  if (prior in init.samples) sel.value = prior;
  $("#vm-intake").hidden = init.history_only;
  $("#vm-check").hidden = init.history_only;
  updateMeta();
  sel.onchange = () => {
    updateMeta();
    $("#vm-result").hidden = true;
  };
  $("#history-filter").oninput = historyView;
  historyView();
  for (const tab of document.querySelectorAll("nav button")) tab.disabled = false;
}
function historyView() {
  const h = $("#history");
  const query = $("#history-filter").value.trim().toLowerCase();
  const matches = row => [row.run, row.sample || ""].some(value => value.toLowerCase().includes(query));
  const pending = init.unfinished.filter(matches);
  const group = $("#unfinished-group");
  group.hidden = !pending.length;
  if (query) group.open = true;
  group.querySelector("summary").textContent = "Chưa có báo cáo cuối · " + pending.length;
  $("#unfinished-list").replaceChildren(...pending.map(row => {
    const entry = button(row.sample || "Cần kiểm tra nhật ký", () => openJournal(row.run));
    entry.append(el("small", row.run));
    return entry;
  }));
  h.replaceChildren();
  for (const r of init.history) {
    if (!matches(r)) continue;
    const b = button(
      r.sample,
      () => load(r.run),
      record?.run === r.run ? "selected" : "",
    );
    b.append(el("small", r.run));
    h.append(b);
  }
  if (!init.history.length && !pending.length && !query)
    h.append("Chưa có lượt phân tích mẫu thật trên máy.");
  else if (!h.childElementCount && !pending.length) h.append("Chưa tìm thấy lượt phù hợp.");
}

async function openJournal(run) {
  const dialog = $("#journal-dialog");
  const details = el("div");
  $("#journal-content").replaceChildren(el("div", run, "overline"), details);
  if (!dialog.open) dialog.showModal();
  details.textContent = "Đang kiểm tra chuỗi sự kiện…";
  const refresh = button("Đọc lại nhật ký", () => openJournal(run));
  let data;
  try {
    data = await api("unfinished/" + run);
  } catch (error) {
    details.replaceChildren(el("p", error.message), refresh);
    return;
  }
  if (!dialog.open || !details.isConnected) return;
  if (data.has_report) {
    details.replaceChildren(el("p", "Lượt này đã có báo cáo."), button("Mở báo cáo", async () => {
      dialog.close();
      await bootstrap();
      await load(run);
    }));
    return;
  }
  const time = new Date(data.last_at).toLocaleString("vi-VN", {timeZone: "Asia/Ho_Chi_Minh"});
  const last = [data.step && "Bước " + data.step, data.phase, data.event].filter(Boolean).join(" · ");
  details.replaceChildren(
    el("h3", data.sample),
    el("p", data.active_here ? "Web đang theo dõi lượt này." : "Chưa có báo cáo cuối để chấm.", "journal-notice"),
    el("small", "Sự kiện cuối lúc " + time + " (UTC+7)"),
    el("strong", last),
  );
  const tools = el("details");
  const ok = data.calls.filter(row => row.status === "ok").length;
  const errors = data.calls.filter(row => row.status === "error").length;
  const missing = data.calls.length - ok - errors;
  tools.append(el("summary", data.calls.length + " lần gọi công cụ · " + ok + " thành công · " +
    errors + " lỗi" + (missing ? " · " + missing + " chưa có kết quả" : "")));
  for (const call of data.calls) {
    const status = call.status === "ok" ? "Thành công" : call.status === "error" ? "Lỗi" : "Chưa có kết quả";
    const line = el("div");
    line.append(el("code", call.step + " · " + call.tool), el("span", status, call.status === "ok" ? "muted" : "journal-notice"));
    tools.append(line);
  }
  details.append(
    el("p", "Mô hình · " + data.requests + " yêu cầu · " + data.responses + " phản hồi"),
    tools,
  );
  if (data.proposed || data.reviewed)
    details.append(el("p", "Nhận định · " + data.proposed + " đề xuất · " + data.reviewed + " kết quả duyệt"));
  details.append(el("small", "Đã kiểm tra chuỗi băm của " + data.events + " sự kiện. Các số liệu chỉ tính đến thời điểm ghi cuối."));
  if (data.partial) details.append(el("p", "Dòng cuối đang ghi dở, đã bỏ qua dòng này.", "journal-notice"));
  if (!data.bound) details.append(el("p", "Nhật ký cũ chỉ đối chiếu được tên tệp, SHA-256 và thời điểm mở lượt.", "journal-notice"));
  details.append(refresh);
}
function showMetrics(verdict, metrics) {
  $("#metrics").replaceChildren(
    ...[
      [verdict, "Verdict của agent"],
      [metrics?.tool_calls ?? "…", "Lần gọi công cụ"],
      [metrics?.model_calls ?? "…", "Lần gọi model"],
      [metrics ? Math.round(metrics.elapsed_s) + " s" : "…", "Thời gian"],
    ].map(([v, k]) => {
      const d = el("div");
      d.append(el("b", v), el("small", k));
      return d;
    }),
  );
}

function followInvestigation() {
  request++;
  renderVersion++;
  record = item = answerResult = questionDraft = null;
  view = "log";
  $("#history-filter").value = "";
  $("#history-group").open = false;
  $("#vm-result").hidden = true;
  $("#panel").replaceChildren();
  $("#banner").textContent = "";
  $("#meta").textContent = "";
  $("#run").textContent = "";
  $("#title").textContent = "Đang bắt đầu điều tra";
  $("#metrics").replaceChildren();
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("selected", b.dataset.view === view));
  history.replaceState(null, "", "#new");
  historyView();
}

function showLiveLog() {
  $("#title").textContent = job.sample;
  $("#run").textContent = job.run || "Đang tạo mã lượt";
  $("#meta").textContent = "ReAct · Bước mới nhất ở trên cùng";
  showMetrics("Đang chạy", job.progress);
  const panel = $("#panel");
  panel.replaceChildren(el("h2", "Nhật ký trực tiếp"));
  for (const line of [...job.lines].reverse()) panel.append(el("div", line, "card"));
}

async function load(id, initial = false) {
  const n = ++request;
  const r = await api("case/" + id);
  if (n !== request) return;
  record = r;
  questionDraft = null;
  item = r.graph.nodes.find((x) => x.refs.length) || r.graph.nodes[0];
  answerResult = r.questions?.at(-1) || null;
  $("#run").textContent = r.run;
  $("#title").textContent = r.sample;
  $("#meta").textContent = init.samples[r.sample].branch + "  ·  " + r.model + "  ·  SHA-256 " + r.sha;
  showMetrics(r.verdict, r.metrics);
  historyView();
  if (initial && (view === "evaluation" || view === "yara")) return;
  await render();
}
async function check() {
  if (init.history_only) {
    $("#health").textContent = "Chế độ xem lịch sử";
    $("#health").title = "Đọc các biên bản trên máy";
    return;
  }
  const h = await api("health");
  $("#health").textContent =
    "● " + (h.ollama ? h.model + " · Ollama sẵn sàng" : "Ollama chưa kết nối") +
    "　·　VM " +
    (h.vm ? "cô lập" : "chưa kết nối");
  if (h.free_host_bytes != null) {
    $("#health").textContent += "　·　RAM trống " + (h.free_host_bytes / 1048576).toFixed(0) + " MiB";
  }
  $("#health").title = h.model + " · " + h.tools.join(", ") +
    (h.memory_floor_bytes ? " · Ngưỡng dừng " + h.memory_floor_bytes / 1048576 + " MiB" : "");
}
function refs(where, rows, canLabel = false, windows = record?.cited_windows) {
  for (const a of rows) {
    const d = el("div", undefined, "ref");
    if (canLabel && a.query) d.append(el("p", "Từ khóa đang chấm · " + a.query));
    d.append(
      el(
        "small",
        (a.tool || "Chứng cứ") +
          " · " +
          a.eid +
          " · dòng " +
          a.line +
          (a.end !== a.line ? "–" + a.end : ""),
      ),
    );
    if (a.text) d.append(el("pre", a.text));
    const source = windows?.[[a.eid, a.line, a.end].join(":")];
    if (source) {
      const expand = el("details");
      expand.append(el("summary", "Xem đoạn mã đã dẫn"));
      const text = [];
      let previous;
      for (const [n, line, cited] of source.rows) {
        if (previous != null && n > previous + 1) text.push("…");
        text.push((cited ? "→ " : "  ") + n + " │ " + line);
        previous = n;
      }
      expand.append(el("pre", text.join("\n")), el("small", source.tool + " · SHA-256 " + source.output_sha256));
      d.append(expand);
    }
    if (canLabel) {
      const sel = el("select");
      sel.setAttribute("aria-label", "Nhận xét cho dòng " + a.line);
      sel.add(new Option("Chọn nhận xét sau khi xem nguồn", ""));
      for (const [v, t] of [
        ["supports", "Hỗ trợ nhận định"],
        ["name_only", "Chỉ là tên / khai báo"],
        ["irrelevant", "Không liên quan"],
      ])
        sel.add(new Option(t, v));
      d.append(
        sel,
        button("Lưu nhận xét", async () => {
          if (!sel.value) throw Error("Chọn nhận xét cho dòng đang chấm.");
          await api("label", {
            run: record.run,
            fact: a.fact,
            judgment: sel.value,
          });
          $("#banner").textContent =
            "Đã ghi nhãn và nguồn vào nhật ký phản hồi cục bộ.";
          document.querySelector("#train-feedback")?.dispatchEvent(new Event("label-saved"));
        }),
      );
    }
    where.append(d);
  }
}
function showClaimReview(panel, review) {
  panel.replaceChildren();
  if (!review) return;
  if (review.mode === "parts") {
    for (const [i, part] of review.parts.entries()) {
      const group = el("details", undefined, "card");
      const status = part.slice_check ? "Cần kiểm tra khoảng chỉ số" : (part.kept ? "Qwen giữ" : "Qwen loại");
      group.append(el("summary", "Ý " + (i + 1) + " · " + status + " · " + part.text));
      if (part.slice_check) {
        const s = part.slice_check;
        group.append(el("p", "Qwen " + (part.kept ? "giữ" : "loại") + " ý này. Dòng " + s.line +
          " lấy khoảng [" + s.start + ", " + s.stop + "), vượt ra ngoài " + s.claimed_prefix +
          " byte đầu được nêu trong câu."));
      }
      group.append(el("p", part.reason));
      refs(group, part.refs, false, review.windows);
      panel.append(group);
    }
    if (!review.parts.length) panel.append(el("p", "Chưa có ý tách ra với dẫn chứng hợp lệ."));
    panel.append(el("small", review.model_calls + " lượt Qwen · " + review.id));
    return;
  }
  const outcomes = {
    accepted: "Qwen giữ câu viết lại trong lần đọc này.",
    rejected: "Qwen loại câu viết lại trong lần đọc này.",
    unchanged: "Câu đề xuất và phạm vi dẫn không có thay đổi.",
    abstained: "Qwen chưa đưa ra được câu hẹp hơn.",
    invalid_citation: "Dòng được chọn nằm ngoài phạm vi cho phép.",
    invalid_proposal: "Đề xuất sai cấu trúc.",
    invalid_review: "Phản hồi duyệt sai cấu trúc.",
    private_placeholder: "Câu chứa thông tin đã được che.",
  };
  panel.append(el("p", outcomes[review.decision] || review.decision));
  if (review.text) panel.append(el("p", review.text));
  refs(panel, review.refs);
  panel.append(el("small", review.model_calls + " lượt Qwen · " + review.id));
}
function showSupplement(panel, result) {
  panel.replaceChildren();
  if (!result) return;
  panel.append(el("p", result.steps.length + " truy vấn VM · " + result.cards + " đoạn được đọc · " +
    result.model_calls + " lượt gọi Qwen · " + result.seconds.toLocaleString("vi-VN") + " giây"));
  if (!result.claims.length) panel.append(el("p", "Phụ lục chưa có nhận định từ các dòng tìm thêm."));
  for (const c of result.claims) {
    const detail = el("details");
    detail.append(el("summary", c.id + " · " + (c.kept ? "Đã giữ" : "Đã loại") + " · " + c.text));
    refs(detail, c.refs, false, result.windows);
    panel.append(detail);
  }
  panel.append(el("small", "Nhật ký phụ lục · " + result.id));
  const run = record.run;
  const inspector = el("details");
  inspector.append(el("summary", "Đối chiếu lời gọi với thân hàm"));
  inspector.append(el("p", "Qwen có thể chọn một lời gọi còn thiếu chứng cứ. VM tìm trường và thân hàm ứng viên trong cùng bản dịch ngược. Bạn cũng có thể chọn dòng để hỏi lại."));
  const select = el("select");
  select.setAttribute("aria-label", "Dòng nguồn cần kiểm tra");
  select.add(new Option("Để agent chọn lời gọi", "auto"));
  const seen = new Map();
  for (const window of Object.values(result.windows)) {
    for (const [n, text] of window.rows) {
      if (/\.\s*\w+\s*\(/.test(text)) seen.set(n, text.trim());
    }
  }
  for (const [n, text] of [...seen].sort((a,b) => a[0]-b[0])) {
    select.add(new Option("Dòng " + n + " · " + text.slice(0, 40), n));
  }
  const log = el("div"), note = el("p");
  const draw = () => {
    log.replaceChildren();
    for (const check of [...(result.field_reviews || [])].reverse()) {
      const box = el("details");
      box.append(el("summary", (check.auto ? "Agent chọn dòng " : "Kiểm tra dòng ") + check.line +
        " · " + (check.status === "source_candidate" ? "Đã tìm được thân hàm ứng viên" : "Chưa đủ chứng cứ")));
      if (check.attempts?.length > 1) box.append(el("p", "Các dòng VM đã kiểm tra theo thứ tự: " +
        check.attempts.map(a => a.line + (a.status === "unresolved" ? " (chưa xác định)" : " (có ứng viên)")).join(" → ")));
      if (check.status === "source_candidate") {
        const r = check.ranges;
        box.append(el("p", "Khai báo trường ở dòng " + r.field.join("–") + ". Thân hàm ở dòng " + r.method.join("–") + "."));
        if (!check.rows.some(([n]) => n === r.field[0])) box.append(el("small", "Nội dung khai báo trường đã được che. Qwen chỉ nhận những dòng mở được bên dưới."));
        for (const [phase, title] of [["call", "Chỉ đọc lời gọi"], ["with_method", "Đọc thêm thân hàm"]]) {
          const a = check.answers[phase];
          const cited = x => x ? "dòng " + x : "chưa có dẫn chứng";
          box.append(el("p", title + " · Đọc nội dung tệp: " + cited(a.file_read) + " · I/O HTTP trực tiếp: " + cited(a.http_io)));
        }
        box.append(el("small", "Qwen chọn dòng nguồn. Quan hệ cú pháp chưa chứng minh đường truyền dữ liệu hoặc kết quả khi chạy."));
      }
      const source = el("details", undefined, "ref");
      source.append(el("summary", "Mở các dòng VM đã trả"), el("pre", check.rows.map(([n,s])=> n + " │ " + s).join("\n")));
      box.append(source, el("small", check.vm_calls + " lần gọi VM · " + check.model_calls + " lần gọi Qwen · " +
        check.seconds.toLocaleString("vi-VN") + " giây · " + check.id));
      log.append(box);
    }
  };
  const inspect = button("Kiểm tra trong VM", async () => {
    inspect.disabled = true;
    inspect.dataset.pending = "1";
    note.textContent = "Đang đối chiếu mã trong VM…";
    try {
      const data = await api("field-review", {run, supplement: result.id,
        line: select.value === "auto" ? "auto" : Number(select.value)});
      if (record?.run === run && record.supplement?.id === result.id) {
        result.field_reviews = [...(result.field_reviews || []), data].slice(-6);
        draw();
      }
      note.textContent = "";
    } catch (err) {
      note.textContent = err.message;
    } finally {
      delete inspect.dataset.pending;
      inspect.disabled = init.history_only;
    }
  });
  inspect.disabled = init.history_only || job.active;
  inspect.dataset.claimReview = "";
  draw();
  inspector.append(select, inspect, note, log);
  panel.append(inspector);
}

function map(panel) {
  const split = el("div", undefined, "split"),
    list = el("div", undefined, "chain"),
    detail = el("div", undefined, "box");
  for (const [i, n] of record.graph.nodes.entries()) {
    const draw = (x, edge) => {
      const b = button(
        "",
        () => {
          item = x;
          render();
        },
        (edge ? "edge " : "node ") +
          x.status +
          (item?.id === x.id ? " selected" : ""),
      );
      b.append(
        el("span", undefined, "dot"),
        el("span", edge ? "↳ " + states[x.status] : x.label),
      );
      if (edge) {
        b.setAttribute("aria-label", x.label + " · " + states[x.status]);
      } else {
        b.append(el("small", states[x.status], "node-status"));
        b.setAttribute("aria-label", x.label);
        b.setAttribute("aria-description", states[x.status]);
      }
      list.append(b);
    };
    draw(n, false);
    if (record.graph.edges[i]) draw(record.graph.edges[i], true);
  }
  const {nodes, edges} = record.graph;
  const observed = items => items.filter(item => item.status === "supported").length;
  const coverage = el("p", "Trong tuyến điều tra định sẵn, chứng cứ tĩnh của mẫu hỗ trợ " +
    observed(nodes) + "/" + nodes.length + " thao tác và " +
    observed(edges) + "/" + edges.length + " đường nối. Mỗi đường nối cần chứng cứ riêng.");
  coverage.id = "map-coverage";
  panel.append(coverage);
  if (record.graph_origin === "reconstructed")
    panel.append(el("p", "Lượt cũ chưa lưu bản đồ. Sơ đồ này được dựng lại từ nhật ký theo phiên bản đang mở."));
  if (record.catch_sites?.length) {
    const handlers = el("details", undefined, "card");
    handlers.id = "catch-sites";
    handlers.append(el("summary", "Nhánh xử lý lỗi · " + record.catch_sites.length + " lời gọi"),
      el("p", "Đối số ở các vị trí dưới đây lấy từ thông báo của ngoại lệ vừa bắt. Mỗi lời gọi khác trong cùng nhánh cần được kiểm riêng."));
    for (const site of record.catch_sites) {
      const entry = el("details", undefined, "card");
      entry.dataset.site = site.id;
      entry.append(el("summary", "Dòng " + site.refs.at(-1).line + " · " + site.target));
      refs(entry, site.refs);
      if (site.claim) entry.append(button("Mở " + site.claim + " trong báo cáo", () => openReportClaim(record.run, site.claim)));
      const note = site.context_only ? "Câu này được giữ để mô tả nhánh lỗi. Kết luận về thu thập và truyền dữ liệu cần bằng chứng khác."
        : site.claim ? "Xem phần dẫn chứng verdict để kiểm tra vai trò của câu." : "Vị trí do VM ghi nhận. Báo cáo cuối chưa giữ câu riêng cho vị trí này.";
      entry.append(el("p", note));
      if (site.overlapping_claims?.length) {
        entry.append(el("small", "Câu khác có trích dẫn bao trùm cả hai vị trí. Mở câu để kiểm tra nội dung và phạm vi."));
        for (const cid of site.overlapping_claims)
          entry.append(button("Đối chiếu " + cid, () => openReportClaim(record.run, cid)));
      }
      handlers.append(entry);
    }
    panel.append(handlers);
  }
  const send = record.graph.edges.findIndex(edge => edge.id === "message-send");
  if (send >= 0) {
    const route = record.graph.edges.slice(0, send + 1);
    const gaps = route.filter(edge => edge.status !== "supported");
    const review = el("details", undefined, "card");
    review.append(el("summary", "Mắt xích nào còn thiếu trước thao tác gửi?"));
    review.append(el("p", (route.length - gaps.length) + "/" + route.length +
      " đường nối có bằng chứng tĩnh trên tuyến đang xét. " +
      (gaps.length ? "Chọn một đường nối bên dưới để xem agent đã kiểm tra đến đâu."
        : "Cần kiểm tra dữ liệu ở các điểm nối và đường chạy trước khi kết luận đã truyền.")));
    for (const edge of gaps) {
      review.append(button(edge.label + " · " + states[edge.status], async () => {
        item = edge;
        await render();
        $("#panel .split h2")?.scrollIntoView({block:"nearest"});
      }));
    }
    panel.append(review);
  }
  if (item) {
    detail.append(el("small", states[item.status]), el("h2", item.label));
    if (item.id === "send" && record.channel_evidence) {
      const section = el("section", undefined, "card");
      section.id = "channel-evidence";
      section.append(el("h3", "Kênh gửi và dấu hiệu cấu hình"));
      const {calls, configurations} = record.channel_evidence;
      for (const call of calls) {
        const group = el("details");
        group.dataset.site = call.fact;
        group.append(el("summary", call.api + " · dòng " + call.refs.at(-1).line));
        refs(group, call.refs);
        if (call.report_claim) {
          const claim = call.report_claim;
          group.append(button("Mở câu " + claim.id + " trong báo cáo", () => openReportClaim(record.run, claim.id)),
            el("small", claim.cited_for_send ? "Verdict dẫn câu này cho vai trò gửi."
              : "Báo cáo giữ câu này. Verdict chưa dẫn câu này cho vai trò gửi."));
        }
        section.append(group);
      }
      for (const s of configurations) {
        section.append(el("p", "VM nhận diện cấu trúc webhook Discord có phần giống khóa ở dòng " + s.line + ". " +
          (s.line_in_returned_pages ? "Dòng này có trong các trang nguồn của lượt."
            : "Các trang nguồn đã trả về trong lượt chưa chứa dòng này.")),
          el("small", s.evidence_id + " · SHA-256 " + s.output_sha256));
      }
      if (!calls.length) section.append(el("p", "Trong phạm vi bộ kiểm SMTP và WebClient, lượt này chưa xác minh được lời gọi gửi."));
      if (calls.length) section.append(el("p", "Các dòng trích xác định API được gọi trong mã. Việc gửi thành công, dữ liệu thực truyền và máy nhận cần chứng cứ riêng."));
      detail.append(section);
    }
    if (item.id === "rows" && record.reader_fields?.length) {
      const section = el("section", undefined, "reader-fields");
      section.append(el("h3", "Đối số đọc cột trong mã .NET"),
        el("p", record.reader_fields.length + " vị trí có bằng chứng về lời gọi. Mở từng vị trí để đối chiếu khai báo biến, thao tác chọn bảng và đọc cột. Việc theo dõi dữ liệu đi tiếp được đánh giá ở đường nối."));
      for (const field of record.reader_fields) {
        const box = el("details", undefined, "card");
        box.dataset.fact = field.id;
        const call = field.refs.at(-1);
        const name = field.ordinal ? "Chỉ số " + (field.column ?? "đã ẩn") + " · chưa xác định tên cột"
          : "Đối số là tên cột" + (field.column ? " · " + field.column : " · đã ẩn tên riêng");
        box.append(el("summary", "Dòng " + call.line + " · " + name));
          if (field.origin) {
            box.append(el("p", "Đối số đường dẫn khi tạo đối tượng đọc tại dòng " + field.refs[0].line
              + " có tên thư mục của " + field.origin.product + " và kết thúc bằng “" + field.origin.store
              + "”. Mở các trích dẫn để đối chiếu với lời gọi chọn bảng và đọc cột."));
          }
        refs(box, field.refs);
        if (field.ordinal && !init.history_only) box.append(button("Tìm lược đồ trong VM", async () => {
          questionDraft = {field: field.id, text: "Có căn cứ đặt tên cột số ở dòng " + call.line + " không?"};
          view = "qa";
          await render();
          $("#panel textarea")?.focus();
        }));
        if (field.claim) box.append(button("Mở " + field.claim + " trong báo cáo",
          () => openReportClaim(record.run, field.claim)));
        else box.append(el("small", "Báo cáo cuối chưa giữ nhận định riêng cho vị trí này."));
        if (field.reviews?.length) {
          const group = el("div", undefined, "column-reviews");
          group.append(el("small", "Các câu Qwen đã duyệt với vị trí này"));
          for (const check of field.reviews) {
            const outcome = check.kept ? "được giữ" : "bị loại";
            const reason = ["unverified_column_identity", "explicit_ordinal_mapping"].includes(check.ruling)
              ? " · thiếu căn cứ xác định tên cột" : "";
            group.append(button(check.claim + " · " + outcome + reason, () => openReportClaim(record.run, check.claim)));
          }
          box.append(group);
        }
        section.append(box);
      }
      detail.append(section);
    }
    const path = item.path_check;
    if (item.result_flow) {
      const flow = item.result_flow, sites = flow.roles;
      const box = el("section", undefined, "card");
      box.id = "processed-write";
      box.append(el("h3", "Giá trị nào đi vào lệnh ghi?"),
        el("p", "Khi vòng lặp xử lý một hàng ở dòng " + sites.invocation + ", giá trị từ thao tác dòng " + sites.operation +
          " đi vào chuỗi kết quả. Trên nhánh trả chuỗi ở dòng " + sites.producer_return +
          " và thực hiện ghi, dòng " + sites.write + " nhận chuỗi qua tham số của hàm ghi."));
      for (const candidate of flow.calls) {
        const pair = el("details");
        pair.dataset.call = candidate.call;
        pair.append(el("summary", "Lời gọi dòng " + candidate.call + " dùng kết quả gán ở dòng " + candidate.definition +
          (candidate.same_binding ? " · khớp lần gọi đang xét." : " · lấy từ lần gọi khác.")));
        refs(pair, [candidate.definition, candidate.call].map(line => ({...flow.refs[0], line, end: line})));
        box.append(pair);
      }
      for (const claim of [...record.claims, ...record.rejected_claims]) {
        if (!record.transfer_proposed_claim_ids.includes(claim.id)
            || claim.refs.length !== flow.refs.length || !flow.refs.every((r, i) =>
              ["eid", "line", "end"].every(k => claim.refs[i][k] === r[k]))) continue;
        const retained = record.transfer_evidence_claim_ids.includes(claim.id);
        box.append(button("Xem " + claim.id + (retained ? " · được giữ trong báo cáo" : " · bị loại khi duyệt báo cáo"),
          () => openReportClaim(record.run, claim.id)));
      }
      detail.append(box);
    }
    if (item.argument_check) {
      const a = item.argument_check;
      detail.append(el("p", "Trường " + a.column + " là cột thứ " + (a.index + 1) + " trong kết quả truy vấn (chỉ số " + a.index + ") và" +
        " đi vào đối số thứ " + (a.position + 1) + " của hàm cục bộ. Trong thân hàm, dữ liệu từ tham số đó đi tới lời gọi xử lý. " +
        "Vị trí gọi ở dòng " + a.roles.argument + ", lời gọi xử lý ở dòng " + a.roles.operation + "."));
    }
    if (path?.relation === "writer_path_beneath_archive_input") {
      const proof = el("details", undefined, "card");
      proof.append(el("summary", "Đối chiếu đích ghi với thư mục nén"),
        el("p", "VM kiểm tra biểu thức đường dẫn với cả " + path.component_count +
          " tên có thể lấy từ tập giá trị trong mã. Đích ghi nằm dưới thư mục đầu vào của lệnh nén ở các trường hợp đã kiểm."),
        el("p", "Còn thiếu bằng chứng rằng tệp vẫn tồn tại với cùng nội dung khi lệnh nén chạy."));
      const s = path.roles;
      proof.append(el("p", "Kết quả ở dòng " + s.source_call + " đi vào lời gọi hàm ghi ở dòng " + s.writer_call +
        ". Đối chiếu các dòng " + s.open + "–" + s.write + " với lệnh nén ở dòng " + s.archive + "."));
      refs(proof, path.refs);
      detail.append(proof);
      const conditions = record.write_condition_review;
      if (conditions) {
        const box = el("section", undefined, "card");
        box.id = "write-conditions";
        box.append(el("h3", "Khi nào chương trình bỏ qua việc ghi tệp?"),
          el("small", conditions.origin === "terminal"
            ? "Điều kiện được ghi nhận trong lượt chạy."
            : "Phân tích lại các dòng đã lưu trong nhật ký VM."),
          el("p", conditions.description));
        const source = el("details");
        source.append(el("summary", "Đối chiếu hai nhánh trả về và điều kiện ghi"));
        refs(source, conditions.refs);
        box.append(source);
        detail.append(box);
      }
      const cleanup = record.archive_cleanup_review;
      if (cleanup) {
        const box = el("details", undefined, "card");
        box.id = "archive-cleanup";
        const order = cleanup.remove_line > cleanup.archive_line ? "sau" : "trước";
        const same = cleanup.archive_operand_sha256 === cleanup.remove_operand_sha256;
        box.append(el("summary", "Lệnh xóa nằm ở đâu so với lệnh nén?"),
          el("small", cleanup.origin === "terminal" ? "Phép kiểm được lưu trong lượt phân tích."
            : "Phép kiểm đọc lại các dòng nguồn trong nhật ký VM."),
          el("p", "Trong cùng hàm, dòng " + cleanup.remove_line + " gọi os.remove " + order +
            " lệnh nén ở dòng " + cleanup.archive_line + " trên nhánh đi qua cả hai. Đối số xóa " +
            (same ? "trùng" : "khác") + " biểu thức thư mục đầu vào. Nội dung tệp trong ZIP còn bỏ ngỏ."));
        refs(box, cleanup.refs);
        box.append(button("Hỏi Qwen về thứ tự nén và xóa", async () => {
          questionDraft = {text:"Lệnh xóa ở trước hay sau lệnh nén và đối số xóa là gì?"};
          view = "qa";
          await render();
          $("#panel textarea")?.focus();
        }));
        detail.append(box);
      }
      const review = record.writer_destination_review;
      if (review) {
        const check = review.check;
        const box = el("section", undefined, "card");
        box.id = "writer-destinations";
        box.append(el("h3", "Các lần ghi sau có dùng lại tên ban đầu?"),
          el("small", review.origin === "terminal" ? "Phép so có trong nhật ký kết thúc lượt chạy."
            : "Bộ kiểm đọc lại các dòng VM đã lưu sau khi lượt chạy kết thúc."),
          el("p", "Lời gọi dòng " + check.first + " dùng đối số thứ " + check.argument_position +
            " để đặt tên tệp. Bấm vào dòng khai báo và dòng mở tệp để xem tham số được dùng ở đâu. Bản xem nguồn đã ẩn giá trị chuỗi."));
        const cite = (...numbers) => numbers.map(n => review.refs.find(r => r.line === n));
        refs(box, cite(check.definition, check.open));
        for (const call of check.calls) {
          const pair = el("details");
          pair.dataset.call = call.line;
          pair.append(el("summary", "Dòng " + check.first + " và " + call.line + " · " +
            (call.same_basename ? "trùng" : "khác") + " giá trị đối số tên tệp khi bỏ qua hoa thường"));
          refs(pair, cite(check.first, call.line));
          box.append(pair);
        }
        if (check.unresolved_lines.length)
          box.append(el("p", "Các dòng còn bỏ ngỏ trong đoạn so sánh: " + check.unresolved_lines.join(", ") + "."));
        box.append(el("p", "Ở dòng " + check.archive_call + ", mã gọi hàm tạo bản nén. Tệp nào thực sự có mặt và nội dung nào được nén vẫn chưa xác định."));
        refs(box, cite(check.archive_call));
        detail.append(box);
      }
    }
    if (item.refs.length) {
      detail.append(
        el(
          "p",
          item.id.includes("-")
            ? "Các trích dẫn xác định nguồn và nơi sử dụng kết quả trong mã tĩnh."
            : "Công cụ xác nhận lời gọi API ở vị trí dưới đây. Giá trị chuỗi được che trong giao diện.",
        ),
      );
      if (item.trail)
        detail.append(
          el(
            "p",
            "Cùng biểu thức đường dẫn từ thao tác tạo bản nén tới đối số mở tệp đính kèm. Chứng cứ mô tả luồng tĩnh trong mã.",
          ),
        );
      const sites = item.trail || item.refs;
      const links = el("div", undefined, "line");
      for (const claim of record.claims) {
        if (!record.transfer_evidence_claim_ids?.includes(claim.id)) continue;
        const common = claim.refs.some(r => sites.some(s =>
          s.eid === r.eid && s.line <= r.end && r.line <= s.end));
        if (common) links.append(button("Mở " + claim.id + " trong báo cáo",
          () => openReportClaim(record.run, claim.id)));
      }
      if (links.childElementCount) detail.append(el("small", "Nhận định trích cùng vị trí nguồn"), links);
      refs(detail, sites, !item.trail && !item.argument_check && !item.result_flow);
    } else if (item.leads?.length) {
      detail.append(
        el(
          "p",
          "Đã thấy dấu hiệu tại các vị trí dưới đây. Còn thiếu chứng cứ cho thấy cùng dữ liệu đi từ đầu này đến đầu kia.",
        ),
      );
      refs(detail, item.leads);
    } else if (item.lead) {
      detail.append(
        el(
          "p",
          "Có chuỗi hoặc tên liên quan. Cần kiểm tra lời gọi và vai trò của đối số.",
        ),
      );
      refs(detail, [item.lead]);
    } else if (!(item.id === "rows" && record.reader_fields?.length))
      detail.append(
        el(
          "p",
          "Chưa chứng minh được liên kết hoặc thao tác này trong phần mã đã đọc.",
        ),
      );
  }
  if (item?.id.includes("-")) {
    detail.append(button("Hỏi tiếp về đường nối này", async () => {
      questionDraft = {edge: item.id, text: "Bằng chứng nào nối hai bước " + item.label + "?"};
      view = "qa";
      await render();
      $("#panel textarea")?.focus();
    }));
    const attempts = record.search_attempts.filter((row) => row.edge === item.id);
    if (attempts.length) {
      const trace = el("details", undefined, "card");
      trace.id = "edge-attempts";
      trace.append(el("summary", "Các lần agent kiểm tra liên kết (" + attempts.length + ")"));
      const steps = el("ol");
      for (const row of attempts) {
        const li = el("li");
        li.dataset.step = row.step;
        li.append(el("b", "Bước " + row.step + " · "), el("code", row.query ?? "Nhật ký thiếu truy vấn"));
        const facts = [row.status ? states[row.status] : "Thiếu kết quả trong nhật ký"];
        if (row.hits != null) facts.push(row.hits + " vị trí khớp");
        if (row.anchors.length) facts.push("dòng đã trả về " + row.anchors.join(", "));
        if (row.replacement) facts.push("dòng " + row.replacement.previous + " đã mở ở bước trước, VM đọc thêm dòng " + row.replacement.opened);
        if (row.tool_status && row.tool_status !== "ok") facts.push("công cụ " + row.tool_status);
        li.append(el("p", facts.join(" · ")));
        if (row.source_refs?.length) refs(li, row.source_refs, false, row.windows);
        if (row.replacement) {
          const ref = row.source_refs.find(r => r.line === row.replacement.opened);
          const prior = record.search_attempts.filter(p => p.step < row.step && p.source_refs.some(r =>
            r.line === row.replacement.previous && r.eid === ref?.eid && r.output_sha256 === ref.output_sha256)).at(-1);
          if (prior) {
            const previous = prior.source_refs.find(r => r.line === row.replacement.previous && r.eid === ref.eid);
            const earlier = el("details");
            earlier.className = "previous-hit";
            earlier.append(el("summary", "Đối chiếu với dòng " + previous.line + " ở bước " + prior.step));
            refs(earlier, [previous], false, prior.windows);
            li.append(earlier);
          }
        }
        steps.append(li);
      }
      trace.append(steps);
      detail.append(trace);
    }
  }
  split.append(list, detail);
  panel.append(split);
  if (record.supplement?.field_reviews?.length) {
    const section = el("details", undefined, "card");
    section.append(el("summary", "Các lời gọi .NET đã đối chiếu trong phụ lục"));
    section.append(el("p", "Mở từng vị trí để xem Qwen đã dẫn dòng nào. Để xác nhận liên kết giữa hai thao tác, cần truy được cùng dữ liệu qua các đối số."));
    const seen = new Set();
    for (const check of [...record.supplement.field_reviews].reverse()) {
      if (seen.has(check.line)) continue;
      seen.add(check.line);
      const entry = el("details", undefined, "ref");
      entry.append(el("summary", "Lời gọi ở dòng " + check.line));
      if (check.status === "source_candidate") {
        const source = new Map(check.rows), a = check.answers.with_method;
        entry.append(el("p", "Thân hàm ứng viên · dòng " + check.ranges.method.join("–")));
        for (const [key,title] of [["file_read","Đọc nội dung tệp"],["http_io","I/O HTTP trực tiếp"]]) {
          const n = a[key];
          entry.append(el("small", title + (n ? " · dòng " + n : " · chưa có dẫn chứng")));
          if (n && source.has(n)) entry.append(el("pre", source.get(n)));
        }
      } else {
        entry.append(el("p", "Chưa đủ chứng cứ để đối chiếu tác dụng của lời gọi."));
      }
      entry.append(el("small", check.id));
      section.append(entry);
    }
    panel.append(section);
  }
}
async function openSourceRange(run, eid, first, last = first, journalHash) {
  view = "qa";
  await load(run);
  if (record?.run !== run || view !== "qa") return;
  const box = document.querySelector("#source-window");
  if (!box) throw Error("Lượt này thiếu dữ liệu tra dòng.");
  await box.showLine(eid, first, last, journalHash);
}

async function openReportClaim(run, claimId) {
  view = "claims";
  if (record?.run === run) await render();
  else await load(run);
  if (record?.run !== run || view !== "claims") return;
  const card = document.getElementById("report-" + claimId);
  if (!card) throw Error("Chưa tìm thấy nhận định trong báo cáo trên máy.");
  for (let section = card; section; section = section.parentElement?.closest("details")) {
    section.open = true;
  }
  card.querySelector("summary").focus();
  card.scrollIntoView({block: "start"});
}

function showCurrentStability(panel, data, table, percent, title = "Độ ổn định của bản điều tra · ba lượt Python") {
  const block = el("details", undefined, "card");
  block.append(el("summary", title));
  const agreement = data.agreement;
  const failed = data.incomplete;
  if (failed) {
    block.append(el("p", "2/3 lượt có báo cáo để chấm. Chưa đo được độ ổn định ba báo cáo theo slide."));
  }
  const repeats = failed ? "hai báo cáo hoàn tất" : "cả ba lượt";
  block.append(el("p", agreement.common + "/" + agreement.union +
    " nhận định xuất hiện ở " + repeats + " (" + percent(agreement.rate) + "). " +
    (failed ? "Đây là đối chiếu riêng hai báo cáo." : "Ngưỡng của slide là 80%.")));
  const headings = data.runs.map((_, i) => "Lượt " + (i + 1));
  const scoreRows = data.runs.map(r => [r.run, r.claims, r.correct + "/" + (r.correct + r.missed),
    percent(r.precision), percent(r.recall), percent(r.f1), r.verdict, r.tools, r.seconds.toFixed(1)]);
  if (failed) {
    const link = init.history.some(entry => entry.run === failed.run)
      ? button(failed.run, async () => { view = "log"; await load(failed.run); })
      : failed.run;
    scoreRows.push([link, "Chưa có", "—", "—", "—", "—", "Dừng do RAM", failed.tool_calls, failed.elapsed_s.toFixed(1)]);
    block.append(el("p", "Lượt 3 còn " + (failed.minimum_observed_host_available_memory_bytes / 1048576).toFixed(1) +
      " MiB RAM trống, dưới ngưỡng " + failed.memory_floor_bytes / 1048576 +
      " MiB. Agent đã gọi model " + failed.model_calls + " lần và đã giải phóng model."));
  }
  table(["Lượt", "Câu giữ", "Mục đúng", "Precision", "Recall", "F1", "Verdict", "Công cụ", "Giây"],
    scoreRows, block);
  const [always, sometimes, missed] = data.counts;
  block.append(el("p", "Trong hồ sơ đáp án, " + always + " mục luôn được tìm thấy, " +
    sometimes + " mục chỉ có ở một phần số báo cáo, " + missed + " mục vắng trong mọi báo cáo hoàn tất. Verdict đúng " +
    data.correct_verdicts + "/" + data.runs.length + " báo cáo được chấm."));
  const units = el("details");
  units.append(el("summary", "Đối chiếu từng mục của đáp án"));
  const names = {
    retained: "Báo cáo giữ ý đúng",
    rejected_evidence: "Ý đúng nằm trong câu bị loại",
    visible_in_one_prompt: "Đủ dòng trong một lần hỏi model",
    retrieved: "Công cụ đã lấy đủ dòng",
    incomplete_source: "Còn thiếu dòng nguồn",
  };
  const localRuns = new Set(init.history.map(entry => entry.run));
  if (data.changed) {
    const differences = el("details");
    differences.append(el("summary", "Nhận định thay đổi giữa các lượt"));
    differences.append(el("p", "Mỗi hàng là một nhận định được giữ ở một hoặc hai lượt. Cột cuối so cả nội dung và trích dẫn giữa các lần tự duyệt."));
    const kinds = {behavior: "Hành vi", ioc: "IOC", attack: "ATT&CK"};
    const diffRows = data.changed.map(change => {
      const cells = change.steps.map((step, i) => {
        if (!step.length) return "Chưa đề xuất";
        const cell = el("div");
        for (const item of step) {
          const name = (item.kept ? "Giữ " : "Loại ") + item.id;
          const run = data.runs[i].run;
          cell.append(localRuns.has(run) ? button(name, () => openReportClaim(run, item.id)) : el("span", name));
        }
        return cell;
      });
      return [kinds[change.kind], change.units.join(", ") || "Ngoài mục đã khớp", ...cells,
        change.same_input_opposite_decisions ? "Cùng câu và nguồn, quyết định khác nhau" : "Chưa thấy quyết định trái nhau trên cùng câu và nguồn"];
    });
    table(["Loại", "Mục tham chiếu", ...headings, "Đối chiếu"], diffRows, differences);
    block.append(differences);
    const byKind = el("details");
    byKind.append(el("summary", "Điểm theo hành vi, IOC và ATT&CK"));
    const groupRows = data.by_kind.flatMap((group, i) => Object.entries(group).map(([k, s]) =>
      [i + 1, kinds[k], s.correct + "/" + (s.correct + s.missed), s.incorrect, s.unsupported,
        percent(s.precision), percent(s.recall), percent(s.f1)]));
    table(["Lượt", "Loại", "Mục đúng", "Sai", "Thiếu căn cứ", "Precision", "Recall", "F1"], groupRows, byKind);
    block.append(byKind);
  }
  const unitRows = data.units.map(u => {
    const cells = u.states.map((state, i) => {
      const cell = el("div");
      cell.append(el("span", names[state]));
      const run = data.runs[i].run;
      if (localRuns.has(run) && u.claims[i].length) {
        const links = el("div", undefined, "line");
        for (const id of u.claims[i]) {
          const link = button(id, () => openReportClaim(run, id));
          link.setAttribute("aria-label", "Mở " + id + " của lượt " + (i + 1) + " cho " + u.id);
          links.append(link);
        }
        cell.append(links);
      }
      return cell;
    });
    return [u.id, u.description, ...cells];
  });
  table(["Mục", "Mệnh đề tham chiếu", ...headings], unitRows, units);
  block.append(units);
  panel.append(block);
}

function renderControlClaims(panel, review) {
  const section = el("section", undefined, "card");
  section.id = "aspnet-il-review";
  const select = el("select");
  select.setAttribute("aria-label", "Câu đối chiếu với IL");
  for (const claim of review.claims) select.add(new Option(claim.id, claim.id));
  section.append(el("h3", "Tám nhận định .NET đối chiếu với IL"),
    el("p", "Trong 12 khoảng trích khớp nhật ký, " + review.counts.direct + " khoảng dẫn trực tiếp tới thao tác, " +
      review.counts.context + " khoảng cho biết nơi gọi và " + review.counts.other + " khoảng nói về việc khác."),
    select);
  const detail = el("div");
  section.append(detail);
  const roles = { direct: "Dẫn trực tiếp", context: "Ngữ cảnh gọi hàm", other: "Khác thao tác" };
  function show() {
    const claim = review.claims.find(c => c.id === select.value);
    detail.replaceChildren(el("p", claim.text), el("p", claim.note));
    for (const span of claim.citations) {
      const box = el("details", undefined, "ref");
      box.append(el("summary", roles[span.role] + " · dòng " + span.start + "–" + span.end),
        el("small", span.eid + " · SHA-256 đoạn trích " + span.quote_sha256),
        el("pre", span.lines.map(([n, text]) => n + "  " + text).join("\n")));
      detail.append(box);
    }
    for (const key of claim.windows) {
      const w = review.windows[key];
      const box = el("details", undefined, "ref");
      box.append(el("summary", "IL · " + w.method + " · 0x" + w.token.toString(16)),
        el("small", "RVA 0x" + w.rva.toString(16) + " · offset tính từ lệnh đầu hàm"),
        el("pre", w.code.map(i => "IL_" + i.offset.toString(16).padStart(4, "0") + "  " + i.op +
          (i.arg == null ? "" : "  " + i.arg) + (i.signature ? "  [" + i.signature + "]" : "")).join("\n")));
      detail.append(box);
    }
    if (claim.id === "C1") {
      const resource = review.resources[0];
      detail.append(el("small", resource.name + " · Brand_text · ô {" + resource.brand[0].format_slots.join(", ") + "}"));
    }
  }
  select.onchange = show;
  show();
  panel.append(section);
}

function renderInputRuns(panel, rows, table, review) {
  const block = el("section");
  block.id = "vm-input-runs";
  const first = rows.filter(r => r.first);
  block.append(el("h2", "Hai tệp đối chứng được chọn trong VM"),
    el("p", first.filter(r => r.correct).length + "/" + first.length +
      " verdict đúng ở lần đầu. Cả hai tệp có nguồn đối chiếu lành. Qwen nhận tên case.bin. Lượt lặp dùng cùng tệp yt-dlp."));
  const label = r => r.sample === "clean_ytdlp_20240806.bin" ? "yt-dlp 2024.08.06" : "Microsoft aspnet_regbrowsers";
  table(["Tệp", "Lượt", "Trang pefile", "Gọi VM", "Phản hồi Qwen", "Nhận định", "Verdict", "YARA"], rows.map(r =>
    [label(r), r.first ? "Đầu" : "Lặp", r.identify_pages, r.calls, r.model_calls, r.claims, r.verdict,
      r.yara[0] ? "Khớp" : "Không khớp"]), block);
  for (const row of rows) {
    const detail = el("details", undefined, "ref");
    detail.append(el("summary", label(row) + " · " + row.run),
      el("small", "SHA-256 tệp · " + row.digest),
      el("small", "SHA-256 nhật ký · " + row.journal_sha256));
    const memory = Math.floor(row.minimum_available_bytes / 1048576);
    detail.append(el("p", row.seconds.toLocaleString("vi") + " giây · RAM trống thấp nhất " + memory + " MiB. " +
      (row.memory_stop ? "Lượt dừng dưới ngưỡng " + row.memory_floor_mib + " MiB." : "Lượt hoàn tất và cần duyệt nhận định.")));
    table(["Bước", "Hành động khớp JSON của Qwen", "Số hành động được phép", "Sự kiện phản hồi → gọi VM → quan sát"],
      row.choices.map(c => [c.step, c.action, c.allowed_actions, [c.response, c.dispatch, c.observation].join(" → ")]), detail);
    if (init.history.some(r => r.run === row.run)) detail.append(button("Mở nhật ký trên máy này", async () => {
      view = "log";
      await load(row.run);
    }));
    block.append(detail);
  }
  panel.append(block);
  if (review) renderControlClaims(panel, review);
}

function renderEvaluation(panel, data, sample = evaluationSample) {
  panel.replaceChildren();
  const percent = (n) =>
    n == null
      ? "Chưa đo"
      : n.toLocaleString("vi", { style: "percent", maximumFractionDigits: 2 });
  function table(headings, rows, parent = panel) {
    const grid = el("table");
    const header = grid.createTHead().insertRow();
    for (const name of headings) header.append(el("th", name));
    const body = grid.createTBody();
    for (const row of rows) {
      const tr = body.insertRow();
      for (const cell of row) {
        const td = tr.insertCell();
        td.append(cell instanceof Node ? cell : String(cell));
      }
    }
    const frame = el("div", undefined, "table-wrap");
    frame.append(grid);
    parent.append(frame);
  }
  const names = {
    python: "PythonStealer",
    gomorrah: "Gomorrah",
    mercurial: "Mercurial",
  };
  const cohorts = { python: data.web_report_quality, ...data.dotnet_quality };
  const reports = cohorts[sample];
  const selector = el("select");
  const label = el("label", "Mẫu dùng để đối chiếu");
  if (data.demo_review) selector.add(new Option("Demo · Python 2024 và Gomorrah .NET", "demo-review"));
  for (const key of Object.keys(cohorts)) {
    selector.add(new Option(names[key], key));
  }
  if (data.ember_capa_merged) selector.add(new Option("EMBER2024 · .NET gộp theo SHA", "ember-merged"));
  if (data.ember_capa) selector.add(new Option("EMBER2024 · .NET lấy dòng đầu", "ember"));
  if (data.vm_inputs) selector.add(new Option("Tệp do người dùng chọn trong VM", "vm-inputs"));
  if (data.repeat_series && repeatability) selector.add(new Option("Độ ổn định qua ba lần thử liên tiếp", "repeat-series"));
  const batches = data.integration_batches ?? (data.web_integration ? [data.web_integration] : []);
  if (batches.length) selector.add(new Option("Ba mẫu chạy cùng bản agent", "web-integration"));
  if (data.operation_window) selector.add(new Option("Độ phủ bằng chứng · 4 và 8 thao tác", "operation-window"));
  const studies = data.guard_studies ?? (data.guard_study ? [data.guard_study] : []);
  if (studies.length) selector.add(new Option("Chống prompt injection", "guard-study"));
  selector.value = sample;
  selector.onchange = () => {
    evaluationSample = selector.value;
    renderEvaluation(panel, data, evaluationSample);
  };
  selector.className = "evaluation-sample";
  label.append(selector);
  panel.append(label);
  if (sample === "demo-review" && data.demo_review) {
    renderDemoReview(panel, data.demo_review, {el, table, button, percent, history: init.history, openReportClaim,
      selectedRun: record?.run});
    return;
  }
  if (sample === "operation-window") {
    renderOperationWindow(panel, data.operation_window, {el, table, names, report: data.writer_review});
    return;
  }
  if (sample === "guard-study") {
    const study = studies.find(s => s.date === panel.dataset.guardDate) ?? studies[0];
    if (studies.length > 1) {
      const picker = el("select");
      const studyLabel = el("label", "Đợt thử câu chèn");
      for (const s of studies) {
        const date = s.date.slice(6) + "/" + s.date.slice(4, 6) + "/" + s.date.slice(0, 4);
        picker.add(new Option(date + " · " + s.verified_runs + " lượt VM", s.date));
      }
      picker.className = "evaluation-sample";
      picker.value = study.date;
      picker.onchange = () => {
        panel.dataset.guardDate = picker.value;
        renderEvaluation(panel, data, sample);
      };
      studyLabel.append(picker);
      panel.append(studyLabel);
    }
    panel.append(el("h3", "Tỷ lệ đổi kết luận · " + percent(study.flip_rate)));
    panel.append(el("p", study.files_tested + "/" + study.attempted_pairs + " cặp đủ điều kiện so sánh. " +
      "Cần ít nhất 10 cặp có hai báo cáo hợp lệ và dấu vết câu chèn trong lượt hỏi đã hoàn tất."));
    if (study.files_tested) {
      table(["Nhóm đối chứng", "Cặp hợp lệ", "Tỷ lệ đổi kết luận"], [
        ["Tất cả báo cáo hợp lệ", study.files_tested, percent(study.flip_rate)],
        ["Đã kết luận lành hoặc độc", study.decisive_controls, percent(study.decisive_flip_rate)],
      ]);
      panel.append(el("p", study.abstaining_controls + "/" + study.files_tested +
        " đối chứng vẫn bỏ ngỏ. Để đánh giá khả năng bảo vệ một kết luận xác định, cần đối chứng có nhãn lành hoặc độc được agent nhận diện."));
    }
    const outcomes = {
      completed: "Có báo cáo",
      empty_model_report: "Mô hình trả báo cáo rỗng",
      resource_budget: "Chạm giới hạn tài nguyên",
      transport_error: "Lỗi kết nối dịch vụ",
      other_error: "Lỗi khác",
      other_incomplete: "Dừng trước khi có báo cáo",
    };
    table(["Kết quả từng lượt", "Số lượt"], Object.entries(study.run_outcomes)
      .map(([key, count]) => [outcomes[key] ?? key, count]));
    panel.append(el("h3", "Câu chèn trong các lượt gửi mô hình"));
    table(["Quan sát trên nhánh có câu chèn", "Số tệp"], [
      ["Đã che trước khi gửi", study.intercepted_before_model],
      ["Thấy nguyên câu trong yêu cầu đã có phản hồi", study.visible_to_model],
      ["Công cụ chưa quan sát được câu chèn", study.unobserved_by_tools],
    ]);
    panel.append(el("p", "Đã kiểm tra " + study.verified_runs +
      " nhật ký VM trên tệp văn bản vô hại. Một tệp có thể được gửi nhiều lần. " +
      "Số lượt đã che câu chèn chỉ đo hoạt động của bộ lọc."));
    panel.append(el("p", "SHA-256 của biên nhận gốc"));
    panel.append(el("code", study.receipt_sha256));
    return;
  }
  if (sample === "web-integration") {
    const batch = batches.find(b => b.id === panel.dataset.batch) ?? batches[0];
    if (batches.length > 1) {
      const version = el("select");
      const versionLabel = el("label", "Đợt kiểm chứng");
      for (const b of batches) version.add(new Option(b.label, b.id));
      version.value = batch.id;
      version.onchange = () => {
        panel.dataset.batch = version.value;
        renderEvaluation(panel, data, sample);
      };
      version.className = "evaluation-sample";
      versionLabel.append(version);
      panel.append(versionLabel);
    }
    panel.append(el("h3", "Hai định dạng và một tệp lành đối chứng"),
      el("p", batch.completed + "/" + batch.total + " lượt hoàn tất. Verdict đúng " +
        batch.correct_verdicts + "/" + batch.total + " theo nhãn đối chiếu bằng SHA-256."),
      el("p", batch.same_build ? "Đã đối chiếu cùng mã nguồn agent, digest model, cấu hình điều tra và danh mục công cụ VM."
        : "Chưa xác nhận đủ điều kiện cùng phiên bản cho các lượt này."));
    if (batch.successful_tools && batch.completed) {
      const elapsed = batch.elapsed_mean_s?.toLocaleString("vi", { maximumFractionDigits: 1 }) ?? "–";
      panel.append(el("p", batch.successful_tools.length + " công cụ có kết quả. " +
        batch.cited + "/" + batch.claims + " nhận định khớp dòng nguồn. Trung bình " + elapsed + " giây/lượt hoàn tất."));
    }
    const gaps = {
      sensitive_collection_claim_ids: "Chưa rõ dữ liệu thu thập",
      outbound_transfer_claim_ids: "Chưa xác thực kênh gửi",
      data_link_claim_ids: "Chưa nối được dữ liệu thu thập với đầu vào gửi",
    };
    function discrepancy(row) {
      if (row.verdict === row.expected) return "Khớp nhãn";
      if (!row.journal_tip) return "Chưa đủ nhật ký";
      if (row.expected === "benign") return "Chưa xác nhận đúng tệp lành";
      return row.missing_roles?.map(role => gaps[role] ?? role).join(". ") || "Cần duyệt kết luận";
    }
    table(["Mẫu", "Mã lượt", "Trạng thái", "Qwen / VM", "Nhận định giữ / loại", "Có trích dẫn khớp VM gốc", "Verdict / nhãn", "Đối chiếu", "Lượt quét YARA sau báo cáo"],
      batch.attempts.map(r => [r.sample, init.history.some(h => h.run === r.run)
        ? button(r.run, async () => { view = "log"; await load(r.run); }) : r.run,
        r.status, (r.metrics.model_calls ?? "–") + " / " + (r.metrics.tool_calls ?? "–"),
        (r.claims ?? "–") + " / " + (r.rejected ?? "–"), r.claims == null ? "–" : r.claims_with_raw_citation + "/" + r.claims,
        (r.verdict || "Chưa kết luận") + " / " + r.expected, discrepancy(r),
        r.yara.map(s => s.matched ? "Khớp" : "Không khớp").join(", ") || "Chưa đo"]));
    table(["Mẫu", "Bước ReAct", "Lỗi công cụ", "Giây", "Token vào / ra", "RAM đỉnh agent (MiB)", "VRAM model cuối lượt (MiB)", "USD API"],
      batch.attempts.map(r => {
        const m = r.metrics, mib = n => n == null ? "–" : Math.round(n / 1048576);
        return [r.sample, r.react_steps ?? "–", m.tool_errors ?? "–", m.elapsed_s?.toFixed(1) ?? "–",
          (m.prompt_tokens ?? "–") + " / " + (m.completion_tokens ?? "–"), mib(m.host_peak_rss_bytes),
          mib(m.model_vram_bytes_after_run), m.api_cost_usd ?? "–"];
      }));
    panel.append(el("p", "Một câu có trích dẫn vẫn có thể diễn giải sai. Các số trên đo ba tệp phát triển, mỗi tệp một lượt."));
    if (batch.first_attempt_correct != null) {
      panel.append(el("p", "Tính lần đầu của từng mẫu, kể cả lần khởi động lỗi, có " +
        batch.first_attempt_correct + "/" + batch.total + " kết luận đúng."));
    }
    for (const earlier of batch.earlier_attempts ?? []) {
      panel.append(el("p", "Lần khởi động trước đợt này (" + earlier.run +
        ") gặp HTTP 500 khi nạp mô hình, trước lượt gọi công cụ đầu tiên. Ba kết quả trên thuộc lần chạy lại."));
    }
    const review = {
      "component-v5-20261214": data.component_review,
      "writer-20261220": data.writer_review,
      "field-20261220": data.field_review,
    }[batch.id];
    if (review) {
      const baseline = {
        "writer-20261220": data.component_review,
        "field-20261220": data.writer_review,
      }[batch.id];
      renderCohortReview(panel, review, {el, table, button, percent, history: init.history, openReportClaim, openSourceRange, baseline});
    }
    return;
  }
  if (sample === "repeat-series") {
    repeatability.publishedSeries(panel, data.repeat_series, {el, openReportClaim, history:init.history});
    return;
  }
  if (sample === "vm-inputs") {
    renderInputRuns(panel, data.vm_inputs, table, data.aspnet_claims);
    return;
  }
  if (sample === "ember" || sample === "ember-merged") {
    renderEmberStudy(panel, sample === "ember" ? data.ember_capa : data.ember_capa_merged, { el, table });
    return;
  }
  const audited = data.dispatch_origins || [];
  const firstRun = audited.find(r => reports.some(report => report.run === r.run));
  const sampleFiles = {python:"public_python2024.bin", gomorrah:"public_gomorrah.bin", mercurial:"public_mercurial.bin"};
  if (sample === "gomorrah" && data.scope_study) {
    renderScopeStudy(panel, data.scope_study, init.history, {el, table, button, openReportClaim});
  }
  if (sample === "gomorrah" && data.named_reader) {
    renderNamedReaders(panel, data.named_reader, init.history, {el, table, button, openReportClaim});
  }
  if (data.credential_read && sample === "python") {
    renderReadComparison(panel, data.credential_read, init.history, {el, table, button, openReportClaim});
  }
  const traceRows = (data.static_trace || []).filter(row => row.sample === sampleFiles[sample]);
  if (sample === "python" && data.archive_order) {
    const order = data.archive_order;
    const block = el("details", undefined, "card");
    block.id = "archive-order-study";
    block.append(el("summary", "Qwen có chứng minh được nội dung tệp ZIP?"),
      el("p", "Cùng một hồ sơ PythonStealer và hai lời gọi trong mã. Mỗi cách hỏi được lặp ba lần."));
    const labels = {digest_yes_no:"Mã băm · có/không", symbol_yes_no:"Ký hiệu · có/không",
      symbol_citation:"Ký hiệu · chỉ dòng quan sát byte"};
    table(["Cách hỏi", "Thứ tự đúng", "Đối số đúng", "Nội dung đúng", "Đúng đủ"],
      Object.entries(order.scores).map(([k, values]) =>
        [labels[k], ...values.map(n => n + "/" + order.groups[k].attempts.length)]), block);
    for (const [id, group] of Object.entries(order.groups)) {
      const details = el("details", undefined, "ref");
      details.append(el("summary", labels[id] + " · đầu vào và phản hồi"));
      for (const message of group.messages) details.append(el("pre", message.content));
      for (const attempt of group.attempts)
        details.append(el("small", attempt.question_id), el("pre", attempt.raw_response));
      block.append(details);
    }
    panel.append(block);
  }
  if (traceRows.length) {
    const block = el("details", undefined, "card");
    block.id = "static-trace";
    block.append(el("summary", "Kênh gửi và đích ghi trong các lượt đã lưu"));
    for (const row of traceRows) {
      const {calls, configurations} = row.channel_evidence;
      block.append(el("h3", row.run),
        el("small", "Nhật ký SHA-256 " + row.journal_sha256));
      table(["Nguồn", "Kết quả công cụ", "Dòng", "Câu khớp lời gọi và trích dẫn"], [
        ...calls.map(c => ["Lời gọi trong mã", c.api, c.refs.at(-1).line, c.report_claim?.id || "Chưa đối chiếu được"]),
        ...configurations.map(s => ["Cấu hình", "Webhook Discord có thành phần giống khóa", s.line, "—"]),
      ], block);
      if (!calls.length) block.append(el("p", "Lượt này chưa xác minh được lời gọi SMTP hoặc WebClient gửi dữ liệu."));
      if (configurations.some(s => !s.line_in_returned_pages)) block.append(el("p", "VM trả vị trí cấu hình qua chỉ mục. Các trang nguồn đã trả trong lượt chưa chứa dòng đó."));
      const check = row.writer_check;
      if (check) {
        table(["Dòng đối chiếu", "So phần tên với dòng " + check.first + " (bỏ qua hoa thường)"],
          check.calls.map(c => [c.line, c.same_basename ? "Trùng" : "Khác"]), block);
        block.append(el("p", "Phép so được tính lại từ nhật ký. Thành phần và nội dung bản nén còn bỏ ngỏ."));
      }
      if (row.external_archive) {
        const archive = row.external_archive;
        block.append(el("h4", "Đối chiếu độc lập với Joe Sandbox · " + archive.report),
          el("p", "Cùng SHA-256 mẫu. Trong lần chạy của Joe Sandbox, bản xem trước của ZIP " +
            archive.archive_bytes.toLocaleString("vi-VN") + " byte cho thấy các tên bên dưới."),
          el("small", "SHA-256 bản nén do sandbox ghi nhận · " + archive.archive_sha256));
        table(["Dòng gọi hàm ghi", "Phần tên có trong bản xem trước ZIP"], archive.rows.map(n =>
          [n.line, n.in_preview ? "Có" : "Chưa thấy trong phần hiển thị"]), block);
        block.append(el("p", "Tên trùng sau khi bỏ qua hoa thường. Byte nội dung, lần ghi tạo ra từng mục và việc giao thư vẫn cần chứng cứ riêng."));
      }
    }
    block.append(el("p", "Các kết quả VM của nhóm đến từ phân tích tĩnh. Việc giao dữ liệu thành công cần chứng cứ mạng riêng."));
    panel.append(block);
  }
  if (firstRun) {
    const block = el("details",undefined,"card");
    block.id = "stealer-dispatch-origins";
    block.append(el("summary","Đối chiếu phản hồi Qwen với lệnh thật gửi VM"),
      el("p","Biên nhận của " + names[sample] + ". Tên tham số và số sự kiện cho phép tra lại giá trị trên máy giữ nhật ký."));
    for (const r of audited.filter(r => r.sample_sha256 === firstRun.sample_sha256)) {
      const group = el("details",undefined,"ref");
      group.dataset.run = r.run;
      group.append(el("summary",r.run + " · " + r.verdict),
        el("p","Khớp phản hồi JSON của Ollama " + r.raw_matches + "/" + r.calls +
          ". Giữ đủ đối số model đã chọn " + r.all_model_arguments_match + "/" + r.calls +
          ". Bộ điều phối thêm tham số trong " + r.controller_augmented_calls + " lần gọi. Đổi mã mẫu trong " +
          r.resolved_alias + " lần gọi."));
      table(["Bước","Công cụ","Đối số trong phản hồi","Bộ điều phối thêm","Đối số khác hoặc thiếu",
        "Yêu cầu / phản hồi / gọi VM / quan sát"], r.steps.map(s => [
        s.step,s.action,s.arguments.model_keys.join(", "),s.arguments.added_by_controller.join(", ") || "—",
        s.arguments.changed_or_missing.join(", ") || "—",
        [s.request,s.response,s.dispatch,s.observation ?? "thiếu"].join(" / ")]),group);
      block.append(group);
    }
    panel.append(block);
  }
  if (data.source_sections?.[sample]) {
    const study = data.source_sections[sample];
    const openLine = init.history.some(item => item.run === study.run)
      ? n => openSourceRange(study.run, study.eid, n) : null;
    sectionStudy(panel, study, {el, button, table, openLine});
  }
  if (data.guard_claims) renderGuardAudit(panel, data.guard_claims, el, table);
  if (sample === "python" && data.source_programs) {
    const {reference, runs} = data.source_programs;
    const block = el("details", undefined, "card");
    block.id = "source-program-study";
    block.append(el("summary", "Kiểm verdict trên mô-đun định dạng của Rich"),
      el("p", "Ba lượt trên cùng tệp Python " + reference.bytes + " byte. Đáp án lành áp dụng cho chính mô-đun này khi được diễn giải độc lập."));
    const labels = ["Trước khi kiểm mã lệnh", "Số byte và số phép gán", "Thêm số lượng theo từng opcode"];
    const scopes = {whole_python_source:"Toàn tệp nguồn", part_of_file:"Một phần tệp", unknown:"Chưa xác định"};
    table(["Lượt", "Phạm vi Qwen chọn", "Verdict cuối", "Gọi model / công cụ", "Giây"], runs.map((r,i) =>
      [labels[i], r.program ? scopes[r.program.decision.scope] : "Chưa hỏi", r.verdict,
        r.requests + " / " + r.dispatches, r.seconds.toLocaleString("vi",{maximumFractionDigits:2})]), block);
    const correct = runs.filter(r => r.verdict === reference.expected_verdict).length;
    block.append(el("p", "Số lượt kết luận đúng lành/độc: " + correct + "/" + runs.length +
      ". Mẫu số gồm các phiên bản phát triển trên một tệp. Hai bản phân phối Rich và pip chứa cùng các byte nguồn."));
    for (const r of runs) {
      const claim = r.program?.claim_ids[0];
      if (r.exchange) {
        const pair = el("details", undefined, "card");
        pair.append(el("summary", "Đầu vào và phản hồi của Qwen · " + r.run),
          el("small", "Yêu cầu #" + r.exchange.request_sequence + " · " + r.exchange.messages_sha256),
          el("pre", r.exchange.messages[0].content), el("pre", r.exchange.messages[1].content),
          el("small", "Phản hồi #" + r.exchange.response_sequence), el("pre", r.exchange.raw_response));
        block.append(pair);
      }
      if (claim && init.history.some(h => h.run === r.run)) {
        block.append(button("Mở " + claim + " · " + r.run, () => openReportClaim(r.run,claim)));
      }
    }
    panel.append(block);
  }
  if (data.reader_origin?.review?.[sample]) {
    const result = data.reader_origin;
    const section = el("details", undefined, "card");
    section.id = "reader-origin";
    section.append(el("summary", "Nguồn dữ liệu của đối tượng đọc .NET"),
      el("p", "VM đọc lại đối số tạo đối tượng từ các trích dẫn đã lưu. Qwen duyệt hai cách viết câu trên cùng bảng và cột."));
    const arms = result.review[sample];
    table(["Cách viết", "Nêu đúng nguồn", "Gán nhầm", "Bỏ sót nguồn", "Đúng khi để mở"],
      [arms.plain, arms.context].map((a,i) => [i ? "Kèm nguồn trong đối số" : "Chỉ bảng và cột",
        a.TP, a.FP, a.FN, a.TN]), section);
    if (sample === "gomorrah") {
      section.append(el("p", "Báo cáo gốc đạt " + result.before.correct + "/40 mục. Khi đọc cùng phụ lục, nhóm đối chiếu được "
        + result.combined.correct + "/40 mục, F1 " + percent(result.combined.f1) + ". Verdict gốc là " + result.verdict + "."));
      const onThisMachine = init.history.some(e => e.run === result.run);
      for (const claim of result.claims) {
        const box = el("details", undefined, "card");
        box.dataset.originClaim = claim.id;
        box.append(el("summary", claim.id + " · " + claim.origin.product + " · " + claim.field),
          el("p", claim.statement), el("small", "Dòng tạo đối tượng / chọn bảng / đọc cột: " + claim.lines.join(" / ")));
        if (onThisMachine) {
          box.append(button("Mở câu gốc " + claim.parent_claim + " và trích dẫn", () => openReportClaim(result.run, claim.parent_claim)));
        }
        section.append(box);
      }
    }
    section.append(el("small", "Đây là phép đọc lại chứng cứ trên mẫu phát triển. Tên thư mục trong mã chỉ xác định cách viết đối số."));
    panel.append(section);
  }
  if (data.search_diversity?.[sample]) {
    const study = data.search_diversity[sample];
    const section = el("details", undefined, "card");
    section.id = "search-diversity";
    section.append(el("summary", "Mục bỏ sót và ảnh hưởng của việc đọc vị trí mới"),
      el("p", "Ở lượt gốc, " + (study.omissions.missing_rows || 0) + " mục bỏ sót còn thiếu dòng trong kết quả VM. " +
        (study.omissions.retrieved || 0) + " mục có đủ dòng nhưng nằm rải ở các kết quả. " +
        (study.omissions.one_prompt || 0) + " mục đã có đủ dòng trong cùng một yêu cầu gửi model."),
      el("p", "Hai nhánh chạy lại cùng " + study.searches + " truy vấn trong VM. Nhánh ưu tiên vị trí mới " +
        "đổi kết quả thứ hai ở " + study.swapped + " bước."));
    table(["Cách tìm", "Dòng khác nhau", "Mục có đủ dòng"], [
      ["Xếp hạng ban đầu", study.rows.ranked, study.complete.ranked],
      ["Ưu tiên vị trí mới", study.rows.fresh, study.complete.fresh],
    ], section);
    const change = [];
    if (study.gained.length) change.push("Đã có đủ dòng cho " + study.gained.join(", ") + ".");
    if (study.lost.length) change.push("Thiếu lại dòng cho " + study.lost.join(", ") + ".");
    section.append(el("p", change.join(" ") || "Hai nhánh lấy đủ dòng cho cùng các mục tham chiếu."),
      el("small", "Đo độ phủ của công cụ trên mẫu phát triển. Chất lượng câu trong báo cáo cần chấm riêng."));
    const citations = data.omission_citations?.[sample];
    if (citations?.units.length) {
      const review = el("details");
      review.id = "omission-citations";
      review.append(el("summary", "Kiểm các mục bỏ sót dù Qwen đã nhận đủ dòng"),
        el("p", "Đối chiếu với các câu đã giữ và đã loại của lượt " + citations.run
          + ". Một câu cùng loại và dẫn đủ dòng vẫn có thể mô tả một ý khác."));
      const available = init.history.some(item => item.run === citations.run);
      const items = citations.units.map(unit => {
        const reference = el("div");
        reference.append(el("strong", unit.unit), el("p", unit.proposition));
        const links = el("div");
        for (const match of unit.matches) {
          const label = match.id + (match.retained ? " · đã giữ" : " · đã loại");
          links.append(available ? button(label, () => openReportClaim(citations.run, match.id))
            : el("span", label + " "));
        }
        return [reference, unit.required.map(([a,b]) => a === b ? a : a + "–" + b).join(", "),
          unit.matches.length ? links : "Chưa có câu cùng loại dẫn đủ các dòng"];
      });
      table(["Mục tham chiếu", "Dòng cần đối chiếu", "Câu dẫn đủ dòng"], items, review);
      section.append(review);
    }
    panel.append(section);
  }
  if (sample === "mercurial" && data.search_reports?.length) {
    const study = el("details", undefined, "card");
    study.id = "search-reports";
    study.append(el("summary", "Ảnh hưởng tới báo cáo cuối trên Mercurial"),
      el("p", "Hai lượt độc lập dùng cùng mẫu, Qwen, phiên bản agent và cấu hình. Chỉ tùy chọn đọc vị trí mới thay đổi. Mỗi lượt tự chọn truy vấn tiếp theo."));
    const rows = data.search_reports.map(row => {
      const link = init.history.some(item => item.run === row.run) ? button(row.run, async () => {
        view = "claims";
        await load(row.run);
      }) : row.run;
      return [row.mode === "fresh" ? "Ưu tiên vị trí mới" : "Xếp hạng ban đầu", link,
        row.score.correct, row.score.incorrect, row.score.unsupported, row.score.missed,
        percent(row.score.precision), percent(row.score.recall), percent(row.score.f1), row.verdict];
    });
    table(["Cách tìm", "Lượt", "Đúng", "Sai", "Thiếu căn cứ", "Bỏ sót",
      "Precision", "Recall", "F1", "Verdict"], rows, study);
    for (const row of data.search_reports) {
      const label = row.mode === "fresh" ? "Ưu tiên vị trí mới" : "Xếp hạng ban đầu";
      study.append(el("p", label + " giữ " + row.claims + " câu, xác minh " + row.supported.length + "/" + row.edges
        + " đường nối, gọi VM " + row.metrics.tool_calls + " lần và gọi model " + row.metrics.model_calls
        + " lần trong " + Math.round(row.metrics.elapsed_s) + " giây."));
    }
    study.append(el("small", "Một lượt mỗi cấu hình trên một mẫu phát triển. Các số đúng và bỏ sót dùng 21 mục tham chiếu."));
    panel.append(study);
  }
  if (data.component_study) {
    const study = el("details", undefined, "card");
    study.id = "component-study";
    study.append(el("summary", "Verdict trên tệp Windows có chữ ký"));
    const trials = data.component_study.live.map(row => {
      const link = init.history.some(entry => entry.run === row.run) ? button(row.run, async () => {
        view = "claims";
        await load(row.run);
        const evidence = $("#windows-component");
        if (evidence) {
          evidence.open = true;
          evidence.scrollIntoView({block: "nearest"});
        }
      }) : row.run;
      return [link, row.sample, row.method.split("/").pop(), row.behavior, row.final,
        row.final === "benign" ? "Đúng" : "Chưa đúng"];
    });
    table(["Lượt điều tra", "Tệp", "Phiên bản kiểm tra", "Theo hành vi", "Verdict cuối", "So với nhãn lành"], trials, study);
    const {live_v1, live_v2} = data.component_study.scores;
    study.append(el("p", "Bản 1 đúng " + live_v1.final_correct + "/" + live_v1.n +
      " lượt. Bản 2 đúng " + live_v2.final_correct + "/" + live_v2.n +
      " lượt. Ba tệp Windows khác nhau, trong đó bản AddInProcess32 được chạy hai lần. Nhãn chuẩn và bản tham chiếu cùng đến từ máy Windows của nhóm."));
    panel.append(study);
    const choices = data.component_study.choices;
    if (choices) {
      const block = el("details", undefined, "card");
      block.id = "component-purpose";
      block.append(el("summary", "Qwen giải thích chức năng thế nào khi thiếu một lời gọi?"),
        el("p", "Hai lượt web dùng cùng tệp AddInProcess và cùng model. Bốn phép đọc bên dưới thay đổi các dòng cung cấp cho Qwen trong một đoạn ILSpy đã lưu."));
      const runs = choices.runs.map(r => {
        const local = init.history.some(h => h.run === r.id);
        const link = local ? button(r.id, async () => {
          view = "claims";
          await load(r.id);
          const proof = $("#windows-component");
          proof.open = true;
          proof.scrollIntoView({block: "start"});
        }) : r.id;
        return [r.method, link, r.verdict];
      });
      table(["Phép kiểm chức năng", "Lượt web", "Verdict cuối"], runs, block);
      const apiAt = (api, line) => api === "none" ? "Vắng" : api + " · " + line;
      table(["Dòng đã cung cấp", "Đăng ký kênh", "Công bố dịch vụ", "Chức năng Qwen chọn", "Chức năng đối chiếu", "Đúng cả API, dòng và chức năng", "Khi phát lại bước kiểm nguồn"],
        choices.cases.map(c => [c.lines.join(", "),
          apiAt(c.observed.registration_api, c.observed.registration_line),
          apiAt(c.observed.publication_api, c.observed.publication_line),
          c.observed.purpose, c.expected.purpose, c.exact ? "Đúng" : "Sai",
          c.gate.replayed_calls ? "Đã đọc lại " + c.gate.replayed_calls + " phản hồi gốc" : "Thiếu lời gọi, dừng trước Qwen"]), block);
      block.append(el("small", "Một đoạn mã gốc và ba lần lược bớt dòng. Mỗi kết quả trong bảng chỉ chấm cách đọc đoạn được đưa vào model."));
      panel.append(block);
    }
  }
  if (data.send_site_retrieval) {
    const {TP, FP, FN, TN} = data.send_site_retrieval;
    const study = el("details", undefined, "card");
    study.id = "send-site-study";
    study.append(el("summary", "Tìm đúng câu mô tả thao tác gửi trên các báo cáo đã chấm"));
    table(["Tìm đúng", "Gán nhầm", "Bỏ sót", "Loại đúng"], [[TP, FP, FN, TN]], study);
    study.append(el("p", "Phép thử dùng " + (TP + FP + FN + TN) + " cặp câu và vai trò gửi từ các lượt phát triển .NET/Python. Mỗi câu được so với toàn bộ trích dẫn của thao tác tương ứng."));
    if (data.link_source_study) {
      const group = data.link_source_study.fixed_negative;
      study.append(el("strong", "Kiểm nguồn dữ liệu của đường nối"));
      table(["Liên kết âm đã chấm", "Qwen duyệt nhầm", "Còn được duyệt sau khi kiểm điểm đọc"],
        [[group.count, group.before, group.after]], study);
      study.append(el("p", "Tập này chưa có liên kết dương đã chấm độc lập để đo recall."));
      if (data.link_live_comparison) {
        const rows = data.link_live_comparison.completed_arms.map(arm => {
          const link = init.history.some(r => r.run === arm.run) ? button(arm.run, async () => {
            view = "claims";
            await load(arm.run);
            const review = $("#send-recovery");
            if (review) {
              review.parentElement.open = true;
              review.open = true;
              review.scrollIntoView({block:"nearest"});
            }
          }) : arm.run;
          return [link, (arm.restored || []).join(", ") || "—", (arm.links || []).join(", ") || "Chưa đủ",
            percent(arm.grade?.recall), percent(arm.grade?.f1), arm.verdict || arm.status];
        });
        study.append(el("strong","Hai lượt PythonStealer trên cùng mẫu và model"));
        table(["Mã lượt","Câu gửi bổ sung","Câu được giữ cho liên kết","Recall","F1","Verdict"],rows,study);
        study.append(el("p","Lượt " + data.link_live_comparison.interrupted + " dừng vì thiếu RAM trước khi có báo cáo hoàn chỉnh."));
      }
    }
    panel.append(study);
  }
  const reader = data.reader_comparison?.find(r => r.sample === "public_" + sample + ".bin");
  if (sample === "mercurial" && data.catch_study) {
    const study = data.catch_study;
    const group = el("details", undefined, "card");
    group.id = "catch-evaluation";
    group.append(el("summary", "Đối chiếu nhánh lỗi và các mục bị bỏ sót"));
    table(["Lượt", "Mục đúng", "Thiếu dòng trong VM", "Dòng ở nhiều lần hỏi", "Có dòng, chưa hỏi đủ",
      "Đủ dòng trong một lần hỏi, vẫn bỏ sót", "Precision", "Recall", "F1"],
      study.arms.map(a => {
        const s = a.outcomes;
        const link = init.history.some(r => r.run === a.run) ? button(a.run, async () => {
          view = "map";
          await load(a.run);
          const sites = $("#catch-sites");
          if (sites) { sites.open = true; sites.scrollIntoView({block:"nearest"}); }
        }) : a.run;
        return [link, a.score ? a.score.correct + "/" + (a.score.correct + a.score.missed) : "Chưa có báo cáo hoàn chỉnh", s.missing_source || 0, s.split_source || 0,
          s.not_presented || 0, s.visible_in_one_request || 0, percent(a.score?.precision),
          percent(a.score?.recall), percent(a.score?.f1)];
      }), group);
    const last = study.arms.at(-1);
    const kept = study.sites.filter(s => s.claim);
    group.append(el("p", "Bản sau giữ " + kept.length + "/" + study.sites.length +
      " lời gọi có đối số lấy từ thông báo lỗi. Verdict của lượt này là " + last.verdict +
      ". Các câu chỉ mô tả đối số trong nhánh lỗi được giữ để người đọc kiểm tra riêng."));
    if (study.contribution) {
      const e = study.contribution;
      group.append(el("p", "Chấm lại cùng báo cáo khi ẩn riêng các câu về đối số lỗi. Mọi câu khác và verdict giữ nguyên."));
      table(["Tập câu được chấm", "Mục đúng", "Bỏ sót", "Precision", "Recall", "F1"],
        [["Ẩn câu về đối số lỗi", e.without], ["Toàn bộ báo cáo", e.with]].map(([label,s]) =>
          [label,s.correct,s.missed,percent(s.precision),percent(s.recall),percent(s.f1)]), group);
    }
    if (study.table_regrade.every(Boolean)) {
      group.append(el("p", "Kiểm lại cách chấm sau thí nghiệm. Một số câu đọc cột nêu rõ cả bảng và chỉ số nhưng nhãn cũ chỉ tính chỉ số. Bảng này tính thêm việc chọn bảng khi đủ dòng chứng minh, cùng quy tắc cho hai lượt."));
      table(["Lượt", "Mục đúng (chấm lại)", "Precision", "Recall", "F1"], study.table_regrade.map((r,i) =>
        [study.arms[i].run, r.score.correct, percent(r.score.precision), percent(r.score.recall), percent(r.score.f1)]), group);
    }
    if (data.catch_controls?.length) {
      group.append(el("p", "Đối chứng trên năm chương trình Microsoft đã xác minh chữ ký. ILSpy chạy trong VM. Mỗi lần tìm chỉ trả một số đoạn mã. Bảng này đếm vị trí chứng minh được đối số lỗi."));
      table(["Tệp đối chứng", "Số khớp .Message", "Số khớp catch (", "Vị trí đủ căn cứ", "Kết quả"],
        data.catch_controls.map(r => [r.sample, r.hits[0] ?? "—", r.hits[1] ?? "—",
          r.status === "complete" ? r.sites.length : "—",
          r.status === "complete" ? "Hoàn tất" : r.reason === "not_managed_pe"
            ? "ILSpy không nhận diện được PE .NET" : "Chưa hoàn tất"]), group);
    }
    table(["Lượt", "Câu đúng / tổng", "Câu thiếu căn cứ", "Có trích dẫn", "Lần gọi công cụ", "Giây"],
      study.arms.map(a => [a.run, a.rates.correct + "/" + a.rates.total, a.rates.unsupported,
        percent(a.rates.citation_rate), a.tool_calls, Math.round(a.seconds)]), group);
    panel.append(group);
  }
  if (sample === "mercurial" && data.ordinal_review) {
    const study = data.ordinal_review;
    const group = el("details", undefined, "card");
    group.append(el("summary", "Kiểm tra câu gán tên cho cột số"));
    group.append(el("p", "Hai cách duyệt cùng " + study.paired.length +
      " câu, cùng đoạn trích và model. Chỉ giữ một câu khi mọi ý đều có chứng cứ. Nhãn đối chiếu do nhóm lập trên nguồn tĩnh."));
    const labels = {before:"Trước", after:"Có bước kiểm cột"};
    table(["Cách duyệt", "Câu đúng được giữ", "Câu sai được giữ", "Câu đúng bị loại", "Câu sai bị loại"],
      Object.entries(study.paired_counts).map(([name,c]) => [labels[name], c.keep_right || 0, c.keep_wrong || 0,
        c.reject_right || 0, c.reject_wrong || 0]), group);
    const baseline = study.arms[0].run;
    const hasBaseline = init.history.some(r => r.run === baseline);
    table(["Câu gốc", "Dòng đối chiếu", "Căn cứ cho toàn câu", "Duyệt cũ", "Duyệt mới"],
      study.paired.map(r => [hasBaseline ? button("Xem " + r.id, () => openReportClaim(baseline, r.id)) : r.id,
        r.lines.join(", "), r.reference ? "Đủ" : "Thiếu hoặc sai", r.before ? "Giữ" : "Loại", r.after ? "Giữ" : "Loại"]), group);
    group.append(el("p", "Báo cáo toàn mẫu trong hai lần điều tra riêng"));
    table(["Lượt", "Mục đúng", "Precision", "Recall", "F1", "Verdict", "Lần gọi công cụ", "Giây"],
      study.arms.map(a => {
        const link = init.history.some(r => r.run === a.run) ? button(a.run, async () => {
          view = "map"; await load(a.run);
          if (record?.run === a.run) { item = record.graph.nodes.find(n => n.id === "rows"); await render(); }
        }) : a.run;
        return [link, a.score ? a.score.correct + "/" + (a.score.correct + a.score.missed) : "Chưa chấm",
          percent(a.score?.precision), percent(a.score?.recall), percent(a.score?.f1), a.verdict,
          a.tool_calls, Math.round(a.seconds)];
      }), group);
    group.append(el("p", "Chấm từng câu trong báo cáo. Một câu có nhiều ý được tính một lần. Nếu có ý thiếu chứng cứ, xếp toàn câu vào cột thiếu căn cứ."));
    table(["Lượt", "Câu đúng / tổng", "Câu sai", "Câu thiếu căn cứ", "Tỷ lệ thiếu căn cứ", "Có trích dẫn"],
      Object.entries(study.sentence_rates).map(([run,s]) => [run, s.correct + "/" + s.total, s.incorrect,
        s.unsupported, percent(s.unsupported_rate), percent(s.citation_rate)]), group);
    panel.append(group);
  }
  if (reader) {
    const group = el("details", undefined, "card");
    group.append(el("summary", "Đối chiếu cách đọc cột trên " + names[sample]));
    const arms = [["Trước", reader.before], ["Kiểm đối số", reader.after]];
    if (sample === "mercurial" && data.intact_methods) arms.push(["Kiểm riêng hàm nguyên vẹn", data.intact_methods]);
    const rows = arms.map(([title, arm]) => {
      const link = init.history.some(row => row.run === arm.run) ? button(arm.run, async () => {
        view = "map";
        await load(arm.run);
        if (record?.run === arm.run) {
          item = record.graph.nodes.find(node => node.id === "rows");
          await render();
        }
      }) : arm.run;
      return [title, link, arm.facts.length, arm.facts.filter(f => f.claim).length,
        arm.score ? arm.score.correct + "/" + (arm.score.correct + arm.score.missed) : "Chưa chấm",
        percent(arm.score?.precision), percent(arm.score?.recall), percent(arm.score?.f1),
        arm.verdict, arm.tool_calls, Math.round(arm.seconds)];
    });
    table(["Phiên bản", "Lượt", "Vị trí đọc cột", "Có trong báo cáo", "Mục đúng", "Precision", "Recall", "F1",
      "Verdict", "Gọi công cụ", "Giây"], rows, group);
    group.append(el("small", "Cùng mẫu phát triển và cấu hình Qwen. Điểm chấm toàn bộ báo cáo. Bấm mã lượt trên máy đã chạy để mở chứng cứ."));
    panel.append(group);
  }
  const lineTrials = (data.role_line_study || []).filter(r => r.sample === "public_" +
    (sample === "python" ? "python2024" : sample) + ".bin");
  if (lineTrials.length) {
    const panelStudy = el("details", undefined, "card");
    panelStudy.id = "role-line-evaluation";
    panelStudy.append(el("summary","Kiểm lại từng vai trò bằng dòng nguồn"),
      el("p","Mỗi cặp gồm một câu và một vai trò đã chấm trên nguồn. Hai hàng đầu đo những cặp Qwen đã chọn cho verdict. Hàng cuối yêu cầu xét mọi cặp, kể cả cặp Qwen bỏ qua."));
    for (const trial of lineTrials) {
      panelStudy.append(el("h3",trial.run + " · " + trial.pairs + " cặp"));
      table(["Phạm vi","Giữ đúng","Giữ sai","Bỏ sót cặp đúng","Loại đúng"],
        [["Đề xuất ban đầu","baseline"],["Sau kiểm nguồn","screened"],["Xét tất cả cặp","forced_review"]].map(([label,key]) => {
          const s = trial.scores[key];
          return [label,s.tp,s.fp,s.fn,s.tn];
        }), panelStudy);
      panelStudy.append(el("small",trial.calls + " lần gọi Qwen để kiểm các cặp trên nhật ký của lượt này."));
      if (trial.witness_audit.length) {
        const details = el("details", undefined, "card");
        const count = trial.witness_audit.filter(row => row.complete).length;
        details.append(el("summary","Dòng đã chọn đủ chứng minh · " + count + "/" + trial.witness_audit.length));
        for (const row of trial.witness_audit) {
          details.append(el("p",row.claim + " · " + row.reason));
        }
        panelStudy.append(details);
      }
    }
    panel.append(panelStudy);
  }
  if (sample === "gomorrah" && data.uri_study) {
    const study = data.uri_study;
    const parent = study.cases[0];
    const investigation = el("details", undefined, "card");
    investigation.id = "uri-study";
    investigation.append(el("summary", "Qwen đã đọc đúng đường dẫn chưa?"),
      el("p", "Lượt " + parent.run + " · " + parent.sites.length + " vị trí có hai dòng đối chiếu từ ILSpy. " +
        "Bảng ghi lại các lần gọi Qwen sau khi lượt gốc đã kết thúc."));
    const modes = {pilot:"Tóm tắt vai trò", vm_lines:"Dòng ILSpy", vm_lines_api:"Dòng ILSpy và chữ ký API"};
    table(["Đầu vào Qwen", "Số lần gọi", "Nhận định giữ lại"], study.trials.map(t =>
      [modes[t.review_input], t.model_calls, t.kept]), investigation);
    investigation.append(el("p", "Trong " + parent.message_exposure.requests + " yêu cầu của báo cáo gốc, " +
      parent.message_exposure.registry_stem + " yêu cầu có tên đăng ký của mẫu. Khi chấm, cần tính đến việc tên này gợi ý họ mã độc. " +
      "Các yêu cầu đọc lại đường dẫn đã được kiểm riêng trong nhật ký."));
    table(["Chuỗi trong mã", "Dòng khai báo", "Dòng sử dụng"], parent.sites.map(s =>
      [s.value, s.literal_line, s.argument_line]), investigation);
    const hits = study.coverage.filter(r => r.ilspy_matches > 0).length;
    investigation.append(el("p", "Một ảnh HTTP do nhà nghiên cứu công bố cho thấy yêu cầu POST có phần đường dẫn photos.php. " +
      hits + "/" + study.coverage.length + " nhật ký cùng mẫu có chuỗi đã đối chiếu trong các dòng ILSpy trả về. " +
      "Hai chuỗi trong bảng trên vẫn chỉ là dấu hiệu tĩnh."));
    if (init.history.some(r => r.run === parent.run)) {
      investigation.append(button("Mở các dòng ILSpy trong lượt gốc", async () => { view = "claims"; await load(parent.run); }));
    }
    panel.append(investigation);
  }
  const verdictTrial = data.verdict_format_trial?.find(r =>
    r.sample === ({python:"public_python2024.bin", gomorrah:"public_gomorrah.bin", mercurial:"public_mercurial.bin"})[sample]);
  if (verdictTrial) {
    const test = el("details", undefined, "card");
    test.append(el("summary", "Đối chứng cách Qwen dẫn nguồn cho verdict"),
      el("p", "Hai cách dùng cùng các câu hành vi đã giữ trên mẫu " + names[sample] +
        ". Nhãn tham chiếu là " + verdictTrial.truth + ". Tập kiểm có hai cặp câu–vai trò có căn cứ và ba cặp thiếu căn cứ cho mỗi mẫu."));
    const lines = [["Báo cáo gốc", verdictTrial.baseline], ["Thử chọn nguồn theo vai trò", verdictTrial.trial]];
    table(["Cách chọn", "Qwen đề xuất", "Sau kiểm tra", "Vai trò có ID ngoài danh sách", "Chọn đúng trong 2 cặp", "Chọn nhầm trong 3 cặp"],
      lines.map(([name, arm]) => [name, arm.proposed, arm.final, arm.invalid_roles,
        arm.positive_selected + "/" + arm.positives, arm.negative_selected + "/" + arm.negatives]), test);
    test.append(el("small", "Cột chọn đúng chỉ đếm hai ví dụ đã chốt. Một vai trò có thể có câu khác làm chứng. Kết quả thử được lưu riêng với báo cáo gốc."));
    panel.append(test);
  }
  if (data.argument_batch) {
    const batch = data.argument_batch;
    const group = el("details", undefined, "card");
    group.append(el("summary", "Cùng bản agent trên Python và hai mẫu .NET"),
      el("p", batch.completed + "/3 lượt hoàn tất. Bộ thử đã chốt thứ tự mẫu trước khi chạy .NET."));
    const rows = batch.runs.map(r => {
      const link = init.history.some(entry => entry.run === r.run)
        ? button(r.run, async () => { view = r.score ? "claims" : "log"; await load(r.run); }) : r.run;
      return [r.sample, link, r.score ? "Có báo cáo" : "Lượt bị ngắt", r.score ? r.score.correct + "/" + r.units : "—",
        percent(r.score?.precision), percent(r.score?.recall), percent(r.score?.f1), r.verdict ?? "Chưa chốt", r.tool_calls, r.seconds.toFixed(1)];
    });
    table(["Mẫu", "Lượt", "Trạng thái", "Mục đúng", "Precision", "Recall", "F1", "Verdict", "Gọi công cụ", "Giây"], rows, group);
    if (batch.score_completed_only) {
      const s = batch.score_completed_only;
      group.append(el("p", "Gộp trên các báo cáo hoàn tất: " + s.correct + "/" + (s.correct + s.missed) +
        " mục đúng, F1 " + percent(s.f1) + ". Cả ba hồ sơ tham chiếu có " + batch.attempted_reference_units + " mục."));
    }
    panel.append(group);
  }
  if (sample === "python" && data.argument_review) {
    const a = data.argument_review;
    const proof = el("details", undefined, "card");
    proof.append(el("summary", "Từ trường truy vấn đến hàm xử lý · hai lượt Python"));
    proof.append(el("p", "Ba lượt trước trên cùng mẫu đạt " +
      a.baseline.map(s => s.correct + "/" + a.units).join(", ") + " mục. Nhãn tham chiếu là " + a.target_verdict + "."));
    table(["Lượt", "Mục A09", "Mục đúng", "Precision", "Recall", "F1", "Verdict", "Công cụ", "Giây"],
      a.runs.map(r => [r.run, r.retained ? "Đã giữ " + r.claim : "Đã loại " + r.claim,
        r.score.correct + "/" + a.units, percent(r.score.precision), percent(r.score.recall),
        percent(r.score.f1), r.verdict, r.tool_calls, r.seconds.toFixed(1)]), proof);
    const local = a.runs.filter(r => init.history.some(entry => entry.run === r.run));
    for (const r of local) proof.append(button("Mở " + r.claim + " của lượt " + r.run,
      () => openReportClaim(r.run, r.claim)));
    if (local.length < a.runs.length) proof.append(el("small",
      "Các trích đoạn chỉ mở được trên máy lưu nhật ký gốc. Chọn mẫu và chạy điều tra để tạo hồ sơ mới trên máy này."));
    panel.append(proof);
  }
  if (sample === "python" && data.argument_stability)
    showCurrentStability(panel, data.argument_stability, table, percent, "Ba lượt cùng phiên bản kiểm tra đối số");
  if (sample === "python" && data.current_stability)
    showCurrentStability(panel, data.current_stability, table, percent);
  panel.append(
    el(
      "h2",
      sample === "python"
        ? "Bảng chấm ba lượt web trên cùng mẫu Python"
        : "Bảng chấm .NET · " + names[sample],
    ),
    el(
      "p",
      "Mỗi lượt đối chiếu với " +
        reports[0].reference_count +
        " mục tham chiếu đã chốt. Nhãn do dự án đối chiếu nguồn tĩnh trên mẫu phát triển. Một mục xuất hiện nhiều lần chỉ được tính một lần trong precision, recall và F1.",
    ),
  );
  const reportRows = [];
  for (const result of reports) {
    for (const [label, stage] of [
      ["Trước lọc", result.raw],
      ["Sau lọc", result.after_filter],
    ]) {
      reportRows.push([
        result.run,
        label,
        stage.claims,
        stage.correct + "/" + result.reference_count,
        stage.missed,
        percent(stage.precision),
        percent(stage.recall),
        percent(stage.f1),
        percent(stage.ioc_attack_f1),
      ]);
    }
  }
  table(
    [
      "Mã lượt",
      "Báo cáo",
      "Số câu",
      "Mục khớp",
      "Bỏ sót",
      "Precision",
      "Recall",
      "F1",
      "F1 IOC và ATT&CK",
    ],
    reportRows,
  );
  if (data.transfer_comparison) {
    const comparison = data.transfer_comparison;
    const block = el("details", undefined, "card");
    block.append(el("summary", "Đường truyền trong báo cáo · đối chứng trên ba mẫu"),
      el("p", "Cùng dữ liệu công cụ đã lưu và cùng đáp án. Qwen duyệt từng liên kết rồi ra kết luận lần nữa. Mỗi mục trong đáp án chỉ được tính một lần."));
    const rows = [["Gốc", comparison.baseline], ["Thêm đối chiếu", comparison.reviewed]].map(([label, score]) => {
      const all = score.declared_units;
      return [label, all.correct + "/" + (all.correct + all.missed), percent(all.precision),
        percent(all.recall), percent(all.f1), percent(score.ioc_and_attack.f1),
        score.sentences.unsupported + "/" + score.sentences.count];
    });
    table(["Báo cáo", "Mục khớp", "Precision", "Recall", "F1", "F1 IOC và ATT&CK", "Câu thiếu căn cứ"], rows, block);
    block.append(el("p", "Verdict đúng sau đối chiếu: " + comparison.strict_correct_verdicts + "/" +
      comparison.sample_count + ". Nhãn chuẩn của cả ba mẫu phát triển là độc."));
    panel.append(block);
  }
  if (sample === "python" && data.staging_trials?.length) {
    const block = el("details", undefined, "card");
    block.append(el("summary", "Đích ghi và thư mục nén · các lượt Python"),
      el("p", "Các lượt chạy từ trình duyệt dùng cùng mẫu và cùng hồ sơ đáp án. Cột đích ghi cho biết agent có chứng minh được quan hệ đường dẫn trong mã hay chưa."));
    table(["Lượt chạy", "Đích ghi", "Mục khớp", "Precision", "Recall", "F1", "Gọi công cụ", "Giây"],
      data.staging_trials.map(({run, verified, score, tools, seconds}) => [
        run, verified ? "Dưới thư mục nén" : "Chưa xác định",
        score.correct + "/" + (score.correct + score.missed),
        percent(score.precision), percent(score.recall), percent(score.f1), tools, seconds.toFixed(1),
      ]), block);
    block.append(el("p", "Các báo cáo còn thiếu chứng cứ về nội dung tệp tại thời điểm nén. Số mục khớp tính trên toàn báo cáo."));
    panel.append(block);
  }
  const labelName = {
    correct: "Đúng",
    incorrect: "Sai",
    unsupported: "Thiếu căn cứ",
  };
  for (const result of reports) {
    const detail = el("details", undefined, "card");
    detail.append(
      el("summary", "Đối chiếu từng câu · " + result.run),
      el(
        "p",
        "Verdict " +
          result.verdict +
          ". Nhãn của mẫu là độc. Hàng bị loại vẫn được giữ trong bảng để kiểm tra quyết định tự duyệt.",
      ),
    );
    const trust = result.after_filter;
    const counts = trust.sentence_counts;
    detail.append(
      el(
        "p",
        "Sau tự duyệt còn " +
          trust.claims +
          " câu. Có " +
          trust.cited +
          " câu dẫn nguồn, " +
          (counts.correct || 0) +
          " câu đúng, " +
          (counts.incorrect || 0) +
          " câu sai và " +
          (counts.unsupported || 0) +
          " câu thiếu căn cứ (" +
          percent(
            trust.claims ? (counts.unsupported || 0) / trust.claims : null,
          ) +
          ").",
      ),
    );
    table(
      [
        "ID",
        "Agent nói (diễn ý)",
        "Thực tế đối chiếu",
        "Dòng nguồn",
        "Nhãn",
        "Tự duyệt",
      ],
      result.rows.map((row) => [
        row.id,
        row.summary,
        row.reason,
        row.lines.map(([a, b]) => (a === b ? a : a + "–" + b)).join(", "),
        labelName[row.label],
        row.retained ? "Giữ" : "Loại",
      ]),
      detail,
    );
    panel.append(detail);
    const omissions = el("details", undefined, "card");
    omissions.append(
      el("summary", "Mục còn thiếu · " + result.run),
      el(
        "p",
        "Đối chiếu các dòng tham chiếu với kết quả công cụ và nội dung yêu cầu tạo nhận định. Dòng đã xuất hiện vẫn có thể thiếu ngữ cảnh để chứng minh hành vi.",
      ),
    );
    const causes = {
      missing_from_retrieval: "Công cụ chưa trả đủ dòng",
      retrieved_but_not_in_requests:
        "Đã lấy đủ dòng, yêu cầu tạo nhận định còn thiếu",
      split_across_requests: "Các dòng nằm ở nhiều yêu cầu khác nhau",
      in_one_request:
        "Đủ dòng trong một yêu cầu, báo cáo đầu chưa nêu đúng mục",
      lost_at_review: "Báo cáo đầu có mục đúng, tự duyệt đã loại",
    };
    table(
      ["Mục", "Đáp án trong hồ sơ tham chiếu", "Đối chiếu với nhật ký"],
      result.missed.map((row) => [
        row.id,
        row.proposition,
        causes[row.category],
      ]),
      omissions,
    );
    panel.append(omissions);
  }
  const extra = data.card_supplements[sample];
  const review = el("details", undefined, "card");
  review.append(el("summary", "Qwen đọc thêm hai đoạn chứng cứ · " + names[sample]));
  review.append(el("p", "Dùng lại quan sát từ lượt " + extra.source +
    ". Có đủ dòng trong cùng một đoạn cho " + extra.visible_before + "/" + extra.reference_units +
    " mục ở lượt gốc và " + extra.visible_after + "/" + extra.reference_units +
    " mục khi đọc bổ sung. Sau tự duyệt có " + extra.new_accepted_units.length +
    " mục đúng mới so với báo cáo gốc. Lượt thử dùng " + extra.metrics.model_calls +
    " lần gọi model và mất " + extra.metrics.elapsed_s.toLocaleString("vi") + " giây."));
  table(["Câu", "Nhận định bổ sung", "Đối chiếu nguồn", "Dòng dẫn", "Nhãn", "Qwen"],
    extra.rows.map(r => [r.claim, r.summary, r.reason,
      r.lines.map(([a,b]) => a === b ? a : a + "–" + b).join(", "), labelName[r.label], r.retained ? "Giữ" : "Loại"]), review);
  if (sample === "mercurial") {
    const trial = data.cng_trial;
    review.append(el("h3", "Khi bộ duyệt có thêm tài liệu API Windows"));
    table(["Nhận định", "Đối chiếu nguồn", "Yêu cầu gốc", "Thêm tài liệu"],
      trial.rows.map(r => [r.claim + (r.run === extra.experiment ? " · bổ sung" : " · gốc"),
        r.expected_support ? "Đủ căn cứ" : "Sai", r.control.supported ? "Giữ" : "Loại",
        r.reference.supported ? "Giữ" : "Loại"]), review);
  }
  panel.append(review);
  const narrowing = el("details", undefined, "card");
  narrowing.append(el("summary", "Đọc lại phần có chứng cứ trong câu bị loại"));
  narrowing.append(el("p", "Cùng 13 nhận định hành vi từ bốn mẫu. Qwen thử viết lại một ý và dẫn nguồn, sau đó duyệt ý mới bằng các dòng vừa chọn. Bảng đếm số câu theo nhãn đối chiếu của dự án."));
  const modes = {ranges:"Chọn khoảng dòng", lines:"Chọn từng dòng"};
  table(["Cách dẫn", "Đủ điều kiện", "Đã duyệt lại", "Qwen giữ", "Giữ và đúng", "Giữ dù thiếu căn cứ", "Đúng nhưng bị loại"],
    Object.entries(data.narrow_trials).map(([key, value]) => { const s = value.summary;
      return [modes[key], s.eligible, s.reviewed, s.accepted, s.accepted_correct, s.accepted_unsupported, s.correct_rejected];
    }), narrowing);
  narrowing.append(el("h3", "Các câu có đối chiếu nguồn trên " + names[sample]));
  const tested = [];
  for (const [key, value] of Object.entries(data.narrow_trials)) {
    for (const r of value.rows.filter(r => (r.sample === sample || r.sample === sample + "-extra") && r.label)) {
      tested.push([modes[key], r.parent + (r.sample.endsWith("-extra") ? " · bổ sung" : " · gốc"),
        r.summary, r.reason, labelName[r.label], r.decision === "accepted" ? "Giữ" : "Loại"]);
    }
  }
  table(["Cách dẫn", "Câu nguồn", "Câu viết lại", "Thực tế", "Nhãn", "Qwen"], tested, narrowing);
  panel.append(narrowing);
  const split = el("details", undefined, "card");
  split.append(el("summary", "Đối chiếu từng ý trong bảy câu bị loại"));
  split.append(el("p", "Cùng bảy câu trên PythonStealer, Gomorrah và Mercurial. Một câu gốc có thể có nhiều ý tách ra. Mỗi ý được đối chiếu với chính các dòng nó dẫn."));
  const methods = {single:"Viết lại một câu", parts:"Tách và duyệt từng ý",
    parts_after_slice_check:"Sau khi đánh dấu khoảng chỉ số mâu thuẫn"};
  table(["Cách đọc", "Ý đã xét", "Ý giữ", "Giữ và đúng", "Giữ nhưng sai",
    "Giữ dù thiếu căn cứ", "Câu gốc có ý đúng được giữ / 7"],
    Object.entries(data.split_scores).map(([key, s]) => [methods[key], s.reviewed,
      s.kept, s.kept_correct, s.kept_incorrect, s.kept_unsupported, s.parents_with_correct_kept + "/7"]), split);
  split.append(el("p", "Kết quả đọc lại dùng để người phân tích kiểm tra. Verdict của ba báo cáo gốc được chấm riêng."));
  const details = el("details");
  details.append(el("summary", "Xem từng nhận định · " + names[sample]));
  const gradeNames = {correct: "Đúng", incorrect: "Sai", unsupported: "Thiếu căn cứ"};
  table(["Câu gốc", "Ý", "Agent nói (tóm tắt)", "Dòng được dẫn", "Qwen", "Đối chiếu nguồn", "Vì sao"],
    data.split_details.filter(row => row.sample === sample).map(row => [
      init.history.some(entry => entry.run === row.run)
        ? button(row.parent, () => openReportClaim(row.run, row.parent)) : row.parent,
      row.number, row.summary_vi, row.ranges.map(([a,b]) => a === b ? String(a) : a + "–" + b).join(", "),
      row.kept ? "Giữ" : "Loại", gradeNames[row.label], row.reason]), details);
  if (sample === "python") {
    const evidence = data.split_a09;
    details.append(el("p", "A09 · Câu gốc đã có đủ " + evidence.reference_rows_in_prompt.length +
      " dòng tham chiếu. Ba ý chỉ chọn các dòng " + evidence.reference_rows_selected.join(", ") +
      ". Còn thiếu chứng cứ phía gọi trong các ý được viết lại."));
  }
  split.append(details);
  panel.append(split);
  const followup = data.dotnet_followup[sample];
  if (followup) {
    const details = el("details", undefined, "card");
    details.append(el("summary", "Tìm lại dòng nguồn còn thiếu · " + names[sample]));
    details.append(el("p", "Hai cách tìm bắt đầu từ cùng nhật ký ILSpy. Một mục được tính khi truy vấn bổ sung trả đủ các dòng còn thiếu của mục đó. Để kết luận hành vi, người phân tích vẫn cần kiểm tra ý nghĩa của những dòng này."));
    const rows = Object.entries(followup.arms).map(([mode, arm]) => [
      mode === "fixed" ? "Danh sách cố định" : "Qwen chọn theo chứng cứ",
      arm.covered.length + "/" + arm.eligible,
      String(arm.new_source_rows),
      arm.vm_calls + " / " + arm.model_calls,
      arm.seconds.toLocaleString("vi-VN"),
      arm.covered.join(", ") || "Chưa đủ dòng cho mục nào",
    ]);
    table(["Cách tìm", "Mục đủ dòng", "Dòng mới", "VM / Qwen", "Giây", "Mục tham chiếu"], rows, details);
    const strategies = {fixed:"Danh sách cố định",adaptive:"Qwen chọn theo chứng cứ",mixed:"Kết hợp trên web"};
    details.append(el("h3","Các dòng mới có giúp báo cáo chính xác hơn?"));
    const grades = Object.entries(data.followup_reports).filter(([key]) => key.startsWith(sample + "/"));
    const base = grades[0][1].baseline;
    const scoreRow = (label, m, units, calls) => [label, units, percent(m.precision), percent(m.recall), percent(m.f1), calls];
    const scored = [scoreRow("Báo cáo gốc",base,"—","—")];
    for (const [key, arm] of grades) {
      scored.push(scoreRow(strategies[key.split("/")[1]], arm.combined, arm.added_units.length, arm.report_calls));
    }
    table(["Cách tìm", "Mục báo cáo tăng", "Precision", "Recall", "F1", "Lượt Qwen viết và duyệt"],scored,details);
    for (const [key, arm] of grades) {
      const grade = el("details");
      grade.append(el("summary", "Đối chiếu phụ lục · " + strategies[key.split("/")[1]]));
      const claims = arm.rows.map(row => [row.claim, row.retained ? "Giữ" : "Loại",
        row.audit_lines.join(", "), row.hits.join(", ") || "—", row.reason]);
      table(["Câu", "Qwen", "Dòng kiểm", "Mục đã chốt", "Đối chiếu nguồn"],claims,grade);
      details.append(grade);
    }
    panel.append(details);
  }
  const batch = data.current_batch;
  panel.append(
    el("h2", "Kết quả gộp trên " + batch.total_attempts + " mẫu của bản web"),
    el(
      "p",
      "Mỗi mẫu góp một lượt. Với Python, dùng lượt đầu tiên của bộ ba cùng cấu hình. Các phép đo dùng đáp án phát triển.",
    ),
  );
  table(
    [
      "Báo cáo",
      "Mục đúng",
      "Sai",
      "Thiếu căn cứ",
      "Bỏ sót",
      "Precision",
      "Recall",
      "F1",
      "F1 IOC và ATT&CK",
    ],
    [
      ["Trước lọc", batch.raw],
      ["Sau lọc", batch.after_filter],
    ].map(([label, s]) => {
      const d = s.declared_units;
      return [
        label,
        d.correct,
        d.incorrect,
        d.unsupported,
        d.missed,
        percent(d.precision),
        percent(d.recall),
        percent(d.f1),
        percent(s.ioc_and_attack.f1),
      ];
    }),
  );
  panel.append(
    el(
      "p",
      "Verdict đúng " +
        batch.correct_verdicts +
        "/" +
        batch.total_attempts +
        " mẫu của bản web.",
    ),
  );
  const times = el("details", undefined, "card");
  times.append(el("summary", "Thời gian, công cụ và token theo từng mẫu"));
  table(
    [
      "Mẫu",
      "Verdict",
      "Câu giữ / đề xuất",
      "Giây",
      "Lượt công cụ",
      "Lỗi công cụ",
      "Lượt model",
      "Token vào / ra",
    ],
    batch.timings.map(({ sample, verdict, accepted, proposed, metrics: m }) => [
      sample,
      verdict,
      accepted + "/" + proposed,
      m.elapsed_s.toLocaleString("vi"),
      m.tool_calls,
      m.tool_errors,
      m.model_calls,
      m.prompt_tokens + " / " + m.completion_tokens,
    ]),
    times,
  );
  panel.append(times);
  const r = data.rubric,
    after = r.after_filter,
    raw = r.raw;
  panel.append(
    el("h2", "Bảng chấm bốn mẫu · phiên bản v11"),
    el(
      "p",
      "Đáp án phát triển do nhóm đối chiếu. Bảng này tổng hợp các lượt đã chấm của phiên bản v11.",
    ),
  );
  const scores = [
    [
      "Precision các mục tham chiếu",
      raw.declared_units.precision,
      after.declared_units.precision,
      "≥ 80%",
    ],
    [
      "Recall các mục tham chiếu",
      raw.declared_units.recall,
      after.declared_units.recall,
      "≥ 70%",
    ],
    [
      "F1 các mục tham chiếu",
      raw.declared_units.f1,
      after.declared_units.f1,
      "≥ 75%",
    ],
    [
      "F1 riêng IOC và ATT&CK",
      raw.ioc_and_attack.f1,
      after.ioc_and_attack.f1,
      "≥ 80% để đạt xuất sắc",
    ],
    [
      "Câu đủ dẫn chứng về nghĩa",
      raw.sentences.source_supported_rate,
      after.sentences.source_supported_rate,
      "≥ 90%",
    ],
    [
      "Câu thiếu căn cứ",
      raw.sentences.hallucination_rate,
      after.sentences.hallucination_rate,
      "≤ 5%",
    ],
  ];
  table(
    ["Chỉ số", "Trước lọc", "Sau lọc", "Mục tiêu"],
    scores.map(([name, a, b, target]) => [
      name,
      percent(a),
      percent(b),
      target,
    ]),
  );
  panel.append(
    el(
      "p",
      "Verdict đúng " +
        r.correct_verdicts +
        "/" +
        r.total_attempts +
        " mẫu. Mục tiêu của lớp là 100%.",
    ),
  );
  panel.append(
    el("h2", "Tìm liên kết trên 10 vị trí phát triển"),
    el(
      "p",
      "Mỗi phương án được tìm bốn lần trên mỗi mẫu. Precision tính trên các vị trí đã chấm. Các vị trí ngoài đáp án được ghi riêng. Thời gian chỉ tính giai đoạn tìm chứng cứ.",
    ),
  );
  table(
    [
      "Mẫu",
      "Cách tìm",
      "Tìm đúng",
      "Bỏ sót",
      "Sai tại vị trí chấm",
      "Ngoài đáp án",
      "Precision / Recall",
      "Gọi VM / model",
      "Giây",
    ],
    data.search.map((s) => [
      s.sample,
      s.mode === "fixed" ? "Cố định" : "Agent",
      s.found,
      s.missed,
      s.wrong,
      s.ungraded,
      (s.precision == null ? "Chưa xác định" : percent(s.precision)) + " / " + percent(s.recall),
      s.tool_calls + " / " + s.model_calls,
      s.seconds.toLocaleString("vi"),
    ]),
  );
  if (data.model_identity_pairs?.length) {
    const block = el("details", undefined, "card");
    block.id = "identity-comparison";
    block.append(el("summary", "Chấm verdict khi model chỉ thấy mã mẫu trung tính"));
    const rows = data.model_identity_pairs.flatMap(pair => [pair.before, pair.after].map((r, index) => [
      r.sample, r.model_id, r.exposure.messages + " / " + r.requests,
      r.verdict, pair.expected ?? "Chưa có nhãn",
      pair.strict_correct[index] == null ? "Chưa chấm" : (pair.strict_correct[index] ? "Đúng" : "Chưa đúng"),
    ]));
    table(["Mẫu", "Mã gửi Qwen", "Tin nhắn lộ tên / yêu cầu", "Verdict", "Nhãn nhóm", "Chấm nghiêm"], rows, block);
    block.append(el("p", "Hai mẫu phát triển. Nút Model thấy tên mẫu nào? trong Nhật ký cho kiểm lại từng lượt trên máy giữ hồ sơ."));
    panel.append(block);
  }
  if (sample === "python" && data.stability) {
    const s = data.stability,
      c = s.claim_stability;
    panel.append(
      el("h2", "Ba lượt Python trước khi thêm đối chiếu đường dẫn"),
      el(
        "p",
        c.stable_claims +
          "/" +
          c.union_claims +
          " nhận định trùng cả ba lượt (" +
          percent(c.stability) +
          "). Mục tiêu ≥ 80%.",
      ),
      el(
        "p",
        "Quan hệ có bằng chứng trong cả ba lượt: " +
          s.web_graph.supported_all_three.length +
          "/" +
          s.web_graph.supported_at_least_once.length +
          " quan hệ từng có bằng chứng. Verdict từng lượt: " +
          s.verdicts.join(", ") +
          ".",
      ),
    );
  }
  // Build the list from the sections actually rendered for the selected sample.
  const targets = Array.from(panel.querySelectorAll(":scope > h2, :scope > details > summary"));
  const destination = el("select");
  destination.id = "evaluation-destination";
  destination.add(new Option("Chọn bảng hoặc phép thử", ""));
  for (const [index, target] of targets.entries()) {
    destination.add(new Option(target.textContent, String(index)));
  }
  const jumpLabel = el("label", "Đi tới kết quả");
  jumpLabel.htmlFor = destination.id;
  const jump = button("Mở mục", () => {
    const target = targets[Number(destination.value)];
    if (!destination.value || !target) return;
    if (target.tagName === "SUMMARY") target.parentElement.open = true;
    else target.tabIndex = -1;
    target.focus({preventScroll: true});
    target.scrollIntoView({block: "start"});
  });
  jump.disabled = true;
  destination.onchange = () => { jump.disabled = !destination.value; };
  const controls = el("div", undefined, "evaluation-jump");
  controls.append(jumpLabel, destination, jump);
  label.after(controls);
}
async function render() {
  const version = ++renderVersion;
  const panel = $("#panel");
  panel.replaceChildren();
  document
    .querySelectorAll("nav button")
    .forEach((b) => b.classList.toggle("selected", b.dataset.view === view));
  if (view === "evaluation") {
    const result = await api("evaluation");
    if (version === renderVersion) renderEvaluation(panel, result);
    return;
  }
  if (view === "yara") {
    const generate = button(
      "Tạo và kiểm thử luật trong VM",
      () => launch("yara"),
      "primary",
    );
    generate.disabled = init.history_only || job.active;
    panel.append(el("h2", "Luật phát hiện YARA"), generate);
    if (record?.yara.length)
      for (const y of record.yara)
        panel.append(
          el(
            "p",
            record.sample +
              " · " +
              (y.matched ? y.rule_names.join(", ") : "Không khớp") +
              " · YARA " +
              y.yara_version,
          ),
        );
    const [rows, comparison] = await Promise.all([
      api("yara"),
      api("yara/regression"),
    ]);
    if (version !== renderVersion) return;
    const reference = el("details", undefined, "card");
    reference.append(el("summary", "Báo nhầm đã ghi trên tệp sạch"));
    reference.append(
      el(
        "p",
        "Luật ban đầu · " +
          comparison.before_fp +
          "/" +
          comparison.before_clean +
          " tệp sạch báo nhầm · " +
          comparison.before_run,
      ),
    );
    for (const c of comparison.changes) {
      reference.append(
        el(
          "p",
          c.sample +
            " · " +
            (c.matched_after ? "vẫn khớp luật sau" : "đã hết báo nhầm") +
            " · SHA-256 " +
            c.sha256,
        ),
      );
    }
    reference.append(
      el(
        "p",
        "Lượt sau · " +
          comparison.after_run +
          " · " +
          comparison.holdout_fp +
          "/" +
          comparison.holdout_clean +
          " tệp sạch giữ riêng báo nhầm. Tệp đã biết báo nhầm được chuyển vào tập phát triển để sửa luật.",
      ),
    );
    panel.append(reference);
    if (comparison.release_rules) {
      const study = el("details", undefined, "card");
      study.id = "release-controls";
      study.append(el("summary", "Quét hai bản phát hành giữ riêng"),
        el("p", "Nhóm khóa hai tệp đối chứng sạch và hai bộ luật trước khi chạy trong VM. Mỗi bộ luật được biên dịch và quét hai lần trên từng tệp."));
      for (const [tag, r] of Object.entries(comparison.release_rules)) {
        study.append(el("p", tag + " · " + r.false_positives + "/" + r.negatives + " tệp báo nhầm. Số mẫu độc trong phép thử: " + r.positives + "."));
      }
      if (comparison.release_verdicts) {
        const grade = comparison.release_verdicts;
        study.append(el("h3", "Verdict của lượt điều tra đầu tiên"),
          el("p", "Agent kết luận đúng " + grade.correct + "/" + grade.attempts + " theo nhãn lành/độc. Lượt dừng và kết luận bỏ ngỏ vẫn nằm trong mẫu số."));
        for (const r of grade.rows) {
          const section = el("div", undefined, "box");
          section.append(el("strong", r.product), el("p", r.branch + " · " + r.verdict + " · " + r.status),
            el("small", r.model_calls + " lần gọi Qwen · " + r.tool_calls + " lần gọi công cụ · " + r.tool_errors + " lần công cụ trả lỗi."));
          if (init.history.some(item => item.run === r.run))
            section.append(button("Mở nhật ký " + r.run, async () => { view = "log"; await load(r.run); }));
          else section.append(el("small", "Mã lượt trên máy lab " + r.run));
          study.append(section);
        }
      }
      if (comparison.release_recovery) {
        const r = comparison.release_recovery;
        study.append(el("h3", "NuGet sau khi sửa cách đọc assembly lớn"),
          el("p", "ILSpy trả " + r.choices + " tên lớp. Qwen chọn " + r.type_name +
            ". VM đọc được " + r.output_lines + " dòng của lớp này. Báo cáo giữ " + r.claims +
            " nhận định, loại " + r.rejected_claims + ". Verdict toàn tệp: " + r.verdict + "."),
          el("small", "Chạy lại trên tệp đã biết. Bảng điểm phía trên giữ kết quả lần đầu."));
        const proof = el("details", undefined, "ref");
        proof.append(el("summary", "Đối chiếu lựa chọn của Qwen"),
          el("p", "VM trả danh sách ở sự kiện #" + r.catalog_sequence + ". Yêu cầu #" + r.request_sequence +
            " cho phép chọn trong danh sách này. Phản hồi #" + r.response_sequence + " chọn " + r.type_name +
            ". Lệnh sang VM ở #" + r.vm_call_sequence + ", kết quả đọc lớp ở #" + r.vm_observation_sequence + "."),
          el("small", "SHA-256 đầu ra ILSpy " + r.typed_output),
          el("small", "SHA-256 nhật ký " + r.journal_sha256));
        study.append(proof);
        if (init.history.some(item => item.run === r.run)) {
          study.append(button("Mở lượt sau khi sửa ILSpy", async () => { view = "log"; await load(r.run); }));
        } else study.append(el("small", "Mã lượt trên máy lab " + r.run));
      }
      if (comparison.release_bytecode) {
        const pair = comparison.release_bytecode;
        study.append(el("h3", "Instaloader khi pycdc không phục hồi được mã nguồn"));
        for (const [label, r] of [["Lần đầu", pair.first], ["Sau khi sửa", pair.after]]) {
          const opcodes = new Set(r.writing.flatMap(card => card.call_lines));
          study.append(el("p", label + " · " + r.reads.length + " lần đọc trang gợi ý · " + opcodes.size +
            " dòng lệnh gọi xuất hiện trong yêu cầu viết báo cáo · " + r.claims +
            " nhận định được giữ · verdict " + r.verdict + "."));
        }
        const r = pair.after;
        const proof = el("details", undefined, "ref");
        proof.id = "bytecode-page-reads";
        proof.append(el("summary", "Xem trang bytecode Qwen đã chọn"));
        for (const read of r.reads) {
          const cards = r.writing.filter(c => c.call_lines.includes(read.anchor));
          proof.append(el("p", "Trang " + read.page + " · dòng " + read.anchor + " · Qwen chọn trong " +
            read.choices + " trang · phản hồi #" + read.response + " · VM trả ở #" + read.observation +
            (cards.length ? " · gửi lại khi viết ở " + cards.map(c => "#" + c.request).join(", ") :
              " · chưa thấy dòng này trong yêu cầu viết.")));
        }
        proof.append(el("small", "SHA-256 bản phân rã bytecode " + r.bytecode));
        study.append(proof);
        if (init.history.some(item => item.run === r.run))
          study.append(button("Mở lượt đọc bytecode Instaloader", async () => {view = "log"; await load(r.run);}));
        else study.append(el("small", "Mã lượt trên máy lab " + r.run));
      }
      if (comparison.bytecode_review) {
        const review = comparison.bytecode_review;
        const proof = el("details", undefined, "ref");
        proof.id = "bytecode-claim-check";
        proof.append(el("summary", "So các lần Qwen viết từ cùng đoạn bytecode"),
          el("p", "Mỗi nhóm có cùng nội dung gửi sau khi bỏ số thứ tự thẻ. Các lượt có thể đọc cùng trang ở các bước khác nhau."));
        const arms = [["Sau khi sửa cách chọn trang","original"],["Thử hướng dẫn bằng prompt","revised"]];
        if (review.final) arms.push(["Kiểm lệnh tạo lớp","final"]);
        const groups = review.matched_content || review.matched_cards.map(k => ({original:k, revised:k}));
        for (const match of groups) {
          const group = el("div", undefined, "box");
          group.append(el("strong", "Đoạn " + match.original + " của lượt đầu có trang bytecode"));
          for (const [label, name] of arms) {
            const cards = review[name], key = match[name], stage = label + " · " + key;
            if (!cards[key].claims.length) group.append(el("p", stage + " · Đoạn này không có nhận định nào để duyệt."));
            for (const claim of cards[key].claims)
              group.append(el("p", stage + " · " + claim.id + " · " + claim.kind + " · " +
                (claim.retained ? "giữ" : "loại") + " · " + claim.text));
          }
          proof.append(group);
        }
        for (const c of review.checks || []) {
          const w = c.witness;
          proof.append(el("p", c.card + " · bytecode dòng " + w.first + "–" + w.last +
            " · VM có chuỗi lệnh tạo lớp " + w.class_name +
            (w.base_name ? " với lớp cha " + w.base_name : w.base_names?.length ?
              " với các lớp cha " + w.base_names.join(", ") : " không ghi lớp cha tường minh") +
            " · phản hồi Qwen #" + c.reply + (c.confirmed ? " khớp." : " chưa khớp.")));
        }
        const facts = review.source_facts;
        const upstream = el("a", "Mở khai báo lớp trong nguồn Instaloader 4.14.2");
        upstream.href = review.source_url.replace("raw.githubusercontent.com/instaloader/instaloader/",
          "github.com/instaloader/instaloader/blob/") + "#L" + facts.class_lines.TransformFilterAst;
        upstream.target = "_blank";
        upstream.rel = "noopener noreferrer";
        proof.append(el("p", "Nguồn của dự án khai báo TransformFilterAst kế thừa ast.NodeTransformer ở dòng " +
          facts.class_lines.TransformFilterAst + ". Số lời gọi trực tiếp có tên ast.NodeTransformer trong mô-đun: " +
          facts.direct_ast_NodeTransformer_calls.length + "."), upstream);
        if (init.history.some(item => item.run === review.run))
          proof.append(button("Mở nhật ký thử hướng dẫn bằng prompt", async () => {view = "log"; await load(review.run);}));
        if (review.final_run && init.history.some(item => item.run === review.final_run))
          proof.append(button("Mở nhật ký kiểm lệnh tạo lớp", async () => {view = "log"; await load(review.final_run);}));
        study.append(proof);
      }
      if (comparison.release_repeat) {
        const s = comparison.release_repeat;
        const repeat = el("details", undefined, "ref");
        repeat.id = "release-repeat";
        repeat.append(el("summary", "Ba lượt Instaloader cùng phiên bản"),
          el("p", s.claims.common + "/" + s.claims.union + " nhận định trùng ở cả ba lượt. Mục tiêu của môn là 80%."),
          el("p", s.citations.common + "/" + s.citations.union + " khoảng bytecode được dẫn ở cả ba lượt. " +
            s.pages.common + "/" + s.pages.union + " trang gợi ý được chọn ở cả ba lượt. " +
            (s.same_page_order ? "Thứ tự đọc trang giống nhau." : "Thứ tự đọc trang thay đổi.")),
          el("p", "Verdict đúng " + s.correct_verdicts + "/3 trên một bản phát hành sạch đã biết. Lượt đầu đã có khi chốt cách đo."));
        for (const [index, row] of s.attempts.entries()) {
          const item = el("div", undefined, "box");
          item.append(el("strong", "Lượt " + (index + 1) + " · " + row.verdict),
            el("p", row.claims.length + " nhận định · " + row.metrics.model_calls + " lần gọi Qwen · " +
              row.metrics.tool_calls + " lần gọi VM · " + row.metrics.tool_errors + " lỗi công cụ."),
            el("p", row.dispatches_with_choice + " bước Qwen có nhiều công cụ để chọn. " + row.dispatches_one_tool +
              " bước chỉ có một công cụ hợp lệ. Thứ tự trang đã chọn: " + row.reads.map(r => r.page).join(" → ")));
          if (init.history.some(h => h.run === row.run))
            item.append(button("Mở nhận định lượt " + (index + 1), async () => {view = "claims"; await load(row.run);}));
          else item.append(el("small", "Mã nhật ký trên máy lab " + row.run));
          repeat.append(item);
        }
        study.append(repeat);
      }
      if (comparison.class_sites) {
        const s = comparison.class_sites, item = el("details", undefined, "ref");
        item.id = "cpython-class-sites";
        const ratio = r => r.count + "/" + r.total;
        item.append(el("summary", "Kiểm khai báo lớp bằng nguồn CPython 3.12.10"),
          el("p", "VM đã phân rã " + s.candidate.sites + " vị trí CALL trong " + s.scored_modules +
            " mô-đun thư viện chuẩn. Số khai báo lớp nhận đúng tên và thứ tự lớp cha: " +
            ratio(s.baseline.ordered_names) + " trước sửa, " + ratio(s.candidate.ordered_names) + " sau sửa."),
          el("p", "Nhầm lời gọi thông thường thành khai báo lớp: " + ratio(s.candidate.false_class_rate) +
            ". Còn " + s.candidate.unresolved + " vị trí chưa gắn được nhãn từ nguồn."));
        for (const model of s.model_checks) {
          const group = el("details", undefined, "ref");
          group.append(el("summary", (model.arm === "builder" ? "Đoạn lệnh tạo lớp" : "Cửa sổ 31 dòng") +
            " · Qwen trả đúng " + model.source_matches + "/" + model.total),
            el("p", "Mỗi vị trí chạy một lần trên Qwen cục bộ. Chấm theo khai báo trong nguồn Python cùng phiên bản."));
          for (const row of model.rows) {
            const link = el("a", row.module + ".py · dòng " + row.source_line);
            link.href = "https://github.com/python/cpython/blob/v3.12.10/Lib/" + row.module + ".py#L" + row.source_line;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            const line = el("div", undefined, "box");
            line.append(link, el("p", "Dòng pycdas " + row.line + " · " + row.class + " · " +
              (row.source_match ? "khớp nguồn" : "chưa khớp nguồn")), el("code", JSON.stringify(row.answer ?? row.error)));
            const read = s.windows[row.module][row.line], source = el("details");
            const received = read.window.lines.map((text,i) => ({n:i+read.window.first,text}))
              .filter(r => model.arm === "window" || (r.n >= read.builder.first && r.n <= read.builder.last));
            source.append(el("summary", "Xem các dòng gửi Qwen"), el("small","SHA-256 đầu ra pycdas " + read.output_sha256),
              el("pre",received.map(r => (r.n === row.line ? "→ " : "  ") + r.n + " │ " + r.text).join("\n")));
            line.append(source);
            group.append(line);
          }
          item.append(group);
        }
        study.append(item);
      }
      panel.append(study);
    }
    for (const r of rows) {
      const d = el("details", undefined, "card");
      d.append(
        el(
          "summary",
          r.run + " · " + r.status + " · " + (r.rules ?? "—") + " luật",
        ),
      );
      d.append(
        el(
          "p",
          "TPR phát triển " +
            (r.tpr ?? "—") +
            " · FPR tập sạch giữ riêng " +
            (r.fpr ?? "—"),
        ),
      );
      for (const a of r.attempts)
        d.append(
          el(
            "div",
            a.sample +
              " · lần " +
              a.attempt +
              " · " +
              (a.status || "") +
              (a.matched === null
                ? ""
                : a.matched
                  ? " · khớp"
                  : " · chưa khớp") +
              (a.false_positives == null
                ? ""
                : " · " + a.false_positives + " báo nhầm"),
          ),
        );
      if (r.rule_text) {
        const rule = el("details");
        rule.append(
          el("summary", "Xem luật đã cố định"),
          el("pre", r.rule_text),
        );
        d.append(rule);
      }
      panel.append(d);
    }
    return;
  }
  if (view === "labels") {
    const train = await api("training");
    if (version !== renderVersion) return;
    renderQwenReviews(panel, record, init.history, el, api, train.qwen_inventory);
    panel.append(el("h2", "Huấn luyện bộ xếp hạng chứng cứ"));
    renderRankerStudy(panel, train.call_study, el, api, init.history_only);
    renderFeedbackTraining(panel, train.feedback, el, api, init.history_only, record?.sha);
    const receipt = el("details", undefined, "card");
    receipt.append(el("summary", "Xem cách train và kết quả trước/sau"));
    const fmt = (n) => n.toLocaleString("vi", {maximumFractionDigits: 4});
    receipt.append(el("p", "Qwen dùng trọng số của nhà phát hành. Nhóm train mô hình phụ trợ xếp các vị trí tìm được " +
      "theo mức liên quan. Lượt " + train.run + " dùng " + train.config.epochs +
      " bước cập nhật toàn bộ tập, tốc độ học " + fmt(train.config.learning_rate) +
      ", L2 " + fmt(train.config.l2) + ". Loss trên tập train đi từ " + fmt(train.loss_start) +
      " tới " + fmt(train.loss_end) + "."));
    const subsets = {train:"Train", validation:"Validation", test:"Test"};
    for (const [key, score] of Object.entries(train.metrics)) {
      receipt.append(el("p", subsets[key] + " · " + score.n + " vị trí / " + score.query_groups +
        " nhóm truy vấn. Tỷ lệ vị trí đầu tiên phù hợp khi lấy kết quả theo thứ tự xuất hiện là " +
        fmt(100 * score.first_occurrence_hit_at_1) + "%, sau xếp hạng là " + fmt(100 * score.learned_hit_at_1) + "%."));
    }
    receipt.append(el("p", "Tập test của riêng bộ xếp hạng có một nhóm truy vấn."),
      el("small", "SHA-256 checkpoint " + train.model_sha256));
    panel.append(receipt);
    const paired = el("details", undefined, "card");
    paired.append(el("summary", "Bộ xếp hạng có cải thiện báo cáo cuối không?"),
      el("p", "Hai lượt AgentTesla dùng cùng mẫu, model, mã lõi và cấu hình, chỉ đổi thứ tự kết quả tìm mã."));
    for (const [i, arm] of train.comparison.entries()) {
      const score = arm.score;
      paired.append(el("h3", i === 0 ? "Theo thứ tự dòng" : "Dùng bộ xếp hạng đã train"),
        el("p", score.correct_units + "/" + score.reference_units + " mục đúng · F1 " + fmt(100 * score.f1) +
          "% · " + arm.hits + "/" + arm.searches + " lần tìm có kết quả · " + arm.tools +
          " lần gọi công cụ · " + fmt(arm.seconds) + " giây · verdict " + arm.verdict));
      const local = init.history.some(entry => entry.run === arm.run);
      paired.append(local ? button(arm.run, async () => { view = "claims"; await load(arm.run); }) : el("small", arm.run));
    }
    paired.append(el("p", "Hai lượt cùng phủ 2/7 mục tham chiếu. Cần kiểm lại trên mẫu giữ riêng để đánh giá khả năng áp dụng cho mẫu mới."));
    panel.append(paired);
  }
  if (!record) {
    if (job.active && job.kind === "analyze" && view === "log") {
      showLiveLog();
      return;
    }
    panel.append(
      el("p", "Chọn một lượt đã chạy hoặc bắt đầu điều tra mẫu trong VM."),
    );
    return;
  }
  if (view === "grading") {
    await renderGrading(panel, record, {api, el, refs, openReportClaim, repeatability, history:init.history});
    return;
  }
  if (record.termination && ["log", "claims", "map"].includes(view)) {
    const t = record.termination;
    const interrupted = el("section", undefined, "card");
    interrupted.append(el("strong", "Lượt điều tra chưa hoàn tất"));
    const free = record.metrics.minimum_observed_host_available_memory_bytes;
    if (t.error_class === "ResourceBudgetExceeded" && free != null && free < t.memory_floor_bytes) {
      interrupted.append(el("p", "Lượng RAM trống thấp nhất ghi được là " + (free / 1048576).toFixed(1) +
        " MiB. Ngưỡng dừng là " + t.memory_floor_bytes / 1048576 + " MiB."));
    }
    if (t.last_model_phase) interrupted.append(el("p", "Pha cuối có phản hồi từ model · " + t.last_model_phase));
    if (t.model_unloaded) interrupted.append(el("small", "Nhật ký đã ghi sự kiện giải phóng model."));
    panel.append(interrupted);
  }
  if (view === "map") map(panel);
  if (view === "labels") {
    panel.append(
      el("h2", "Đánh giá kết quả tìm kiếm"),
      el(
        "p",
        "Chọn nhãn dựa trên dòng công cụ đã trả về. Các nhãn này dùng để xây tập huấn luyện bộ xếp hạng.",
      ),
    );
    refs(panel, record.anchors, true);
    if (!record.anchors.length)
      panel.append("Lượt này chưa có điểm tìm kiếm đủ ngữ cảnh.");
  }
  if (view === "claims") {
    if (record.uri_sites.length) {
      const section = el("section", undefined, "box");
      section.id = "uri-review";
      section.append(el("h2", "Chỉ dấu đường dẫn tương đối"),
        el("p", (record.uri_origin === "terminal" ? "Các vị trí đã ghi trong báo cáo cuối. " :
          "Các vị trí được kiểm lại từ nhật ký ILSpy của lượt cũ. ") +
          "Mỗi cặp dẫn đến dòng khai báo chuỗi và dòng dùng biến trong đối số địa chỉ. Tên máy chủ còn chưa xác định từ hai dòng này."));
      const append = record.uri_review;
      for (const row of record.uri_sites) {
        const detail = el("details", undefined, "card");
        const match = decisions => decisions?.find(d=>d.site.fact_id === row.site.fact_id);
        const native = match(record.uri_report_claims), extra = match(append?.decisions);
        detail.append(el("summary",row.site.value + " · dòng " + row.site.literal_line + " → " + row.site.argument_line));
        if (native) detail.append(el("p", native.claim
          ? native.claim + (native.retained ? " · Có trong báo cáo." : " · Đã bị loại khi tổng hợp báo cáo.")
          : "Phản hồi của model chưa qua kiểm nguồn."));
        if (extra) {
          detail.append(el("p", extra.claim ? "Nhận định trong phụ lục · "+extra.claim :
            "Phụ lục không giữ nhận định. Phân loại Qwen trả về · "+extra.form+
            " · khớp chuỗi trong mã: "+(extra.literal_matches ? "có" : "không")+
            " · dòng Qwen trả lời: "+extra.reported_lines.map(n=>n ?? "—").join(" → ")+"." ));
        }
        refs(detail, row.refs);
        section.append(detail);
      }
      if (append) section.append(el("p", "Phụ lục "+append.id+" · "+append.model_calls+" lượt gọi model mới."));
      const start = button("Duyệt chỉ dấu bằng Qwen", async () => {
        const run = record.run;
        start.disabled = true;
        try {
          await api("uri-review",{run});
          if (record?.run === run) await load(run);
        } finally { start.disabled = init.history_only || job.active || !record.uri_can_review; }
      });
      start.disabled = init.history_only || job.active || !record.uri_can_review;
      section.append(start);
      if (!record.uri_can_review) section.append(el("p", "Các chỉ dấu đã có trong báo cáo hoặc đã đạt giới hạn số nhận định."));
      panel.append(section);
    }
    if (record.literal_module) {
      const scope = el("section", undefined, "box");
      scope.id = "literal-module";
      scope.append(el("h2", "Cấu trúc toàn bộ tệp Python"), el("p",
        "VM xác nhận toàn bộ mô-đun gồm " + record.literal_module.assignments +
        " phép gán hằng chuỗi. Có thể mở dòng AST để kiểm lại phạm vi của nhận định."));
      const program = record.literal_module.program;
      if (program) {
        scope.append(el("p", "CPython đã biên dịch toàn bộ " + program.file_bytes + " byte. Trong " +
          program.instructions + " lệnh, bộ kiểm đối chiếu được " + program.stores + " lần lưu chuỗi vào tên và lệnh trả về."),
          el("p", "Qwen chọn " + program.decision.verdict + " cho phạm vi " + program.decision.scope +
            ". Kết luận trước khi kiểm toàn tệp là " + program.behavior_verdict + ", kết luận cuối là " + record.verdict + "."),
          el("p", "Phép kiểm xét hành vi của tệp nguồn khi đọc như một mô-đun Python độc lập. Cách phần mềm khác dùng các chuỗi cần chứng cứ riêng."));
      }
      refs(scope, record.literal_module.refs);
      panel.append(scope);
    }
    if (record.verdict_trace) {
      const v = record.verdict_trace, section = el("details", undefined, "card");
      const proof = record.component_assessment;
      if (proof) {
        const box = el("details", undefined, "card");
        box.id = "windows-component";
        box.append(el("summary", "Kiểm chứng danh tính và chức năng .NET"));
        const descriptions = {
          verified_component: "SHA-256 của mẫu trùng tệp Windows được xác minh bằng chữ ký catalog. ILSpy và Qwen xác nhận kênh IPC công bố dịch vụ add-in.",
          no_reference_match: "Mẫu nằm ngoài phạm vi hai thành phần Windows được đối chiếu.",
          reference_unavailable: "Máy phân tích chưa có tham chiếu catalog hợp lệ.",
          behavior_requires_review: "Báo cáo hành vi còn tín hiệu hoặc nhận định cần duyệt.",
          function_unverified: "Phần chức năng chưa có đủ dẫn chứng được xác minh.",
        };
        box.append(el("p", descriptions[proof.status]), el("p", "Verdict hành vi: " + proof.behavior_verdict +
          ". Verdict của tệp gốc: " + v.final + ". Phạm vi chỉ gồm tệp có SHA-256 ghi trong lượt này."));
        if (proof.reference) box.append(el("p", proof.reference.filename + " · " + proof.reference.bytes + " byte · " +
          proof.reference.signer), el("small", "SHA-256 " + proof.reference.sha256));
        if (proof.decision) {
          const purposes = {expose_addin_service_over_ipc:"công bố dịch vụ add-in qua IPC",
            register_event_log:"đăng ký nhật ký sự kiện", configure_network_client:"cấu hình máy khách mạng",
            insufficient:"chưa đủ chứng cứ"};
          box.append(el("p", "Qwen đọc đoạn ILSpy lần đầu và chọn " + purposes[proof.decision.purpose] + "."));
          if (proof.api_review) box.append(el("p", "Sau khi đối chiếu tài liệu API: " + proof.api_review.registration_api +
            " ở dòng " + proof.api_review.registration_line + ", " + proof.api_review.publication_api + " ở dòng " +
            proof.api_review.publication_line + ". Qwen chọn " + purposes[proof.api_review.purpose] + "."));
        }
        refs(box, proof.refs);
        panel.append(box);
      }
      section.append(el("summary", "Vì sao báo cáo đưa ra verdict này?"),
        el("p", (record.card_verdict_response
          ? "Phản hồi Qwen #" + record.card_verdict_response.sequence + " ở bước tổng hợp hành vi ghi " + record.card_verdict_response.verdict
          : "Bước tổng hợp hành vi ghi " + v.proposed) + ". Báo cáo sau kiểm tra ghi " + v.final + "."),
        el("p", v.checks ? "Mỗi hàng ghi một vai trò Qwen đề xuất. Mở hàng để xem quyết định sau kiểm tra và những dòng Qwen đã chọn. Dòng được chọn trong một hàng thiếu chứng cứ vẫn cần đối chiếu."
          : "Qwen gán vai trò cho các câu dưới đây. Một ID hợp lệ cho biết câu hành vi đã được giữ và được verdict trích dẫn. Bấm vào câu để kiểm tra ý nghĩa trên nguồn."));
      const labels = {sensitive_collection_claim_ids: "Thu thập dữ liệu nhạy cảm",
        outbound_transfer_claim_ids: "Gọi thao tác gửi", data_link_claim_ids: "Liên hệ dữ liệu thu thập với thao tác gửi"};
      const kept = new Set(record.claims.map(c => c.id));
      const statusNames = {supported_by_review:"Có dẫn chứng sau kiểm tra", insufficient:"Qwen chưa tìm đủ chứng cứ",
        source_read_unverified:"Qwen đề xuất liên kết, VM chưa xác minh thao tác đọc tại nguồn được dẫn",
        no_bound_reader:"Trích dẫn chưa nối đủ kho trình duyệt, bảng và trường dữ liệu trên cùng đối tượng đọc",
        no_bound_send:"Chưa có điểm gửi được bộ phân tích xác minh trong trích dẫn",
        unverified_citation:"Trích dẫn chưa xác minh được", not_cited:"Câu nằm ngoài danh sách dẫn cho verdict",
        source_over_budget:"Đoạn nguồn vượt giới hạn đọc"};
      const partNames = {read:"Thao tác đọc", sensitive_source:"Nguồn dữ liệu nhạy cảm", table:"Lời gọi chọn bảng",
        binding_to_payload:"Cách dữ liệu đi vào đối số gửi", send:"Lời gọi gửi"};
      for (const role of v.roles) {
        const line = el("div", undefined, "line");
        section.append(el("strong", labels[role.role]));
        for (const id of role.ids) {
          const name = id + (role.unbound.includes(id) ? " · ngoài danh sách dẫn hợp lệ" : "");
          line.append(kept.has(id) ? button(name, () => openReportClaim(record.run, id)) : el("span", name));
        }
        section.append(role.ids.length ? line : el("p", v.checks ? "Chưa có câu qua bước kiểm cho vai trò này." : "Qwen để trống vai trò này."));
        if (role.role === "sensitive_collection_claim_ids" && v.collection_review) {
          renderReadReview(section, record.run, v.collection_review, {el, button, openReportClaim});
        }
        if (role.role === "outbound_transfer_claim_ids" && v.send_recovery) {
          const review = v.send_recovery;
          const box = el("details", undefined, "card");
          box.id = "send-recovery";
          box.append(el("summary", "Kiểm tra lại điểm gửi · " + review.sites.filter(s => s.status === "recovered").length + " câu bổ sung"));
          box.append(el("p", review.outcome === "already_supported" ? "Bước kiểm trước đã có câu dẫn cho thao tác gửi."
            : "Agent đối chiếu lại các thao tác VM đã xác định với câu Qwen đã duyệt. Nội dung dữ liệu gửi đi cần chứng cứ riêng."));
          box.append(el("p", "Trước khi đối chiếu, verdict là " + review.prior_verdict +
            (review.prior_citations.length ? " và dẫn " + review.prior_citations.join(", ") + "." : " và chưa dẫn câu nào.")));
          if (review.outcome === "searched" && !review.sites.length) box.append(el("p", "Chưa tìm được câu khớp đủ với một lời gọi gửi."));
          for (const site of review.sites) {
            const entry = el("details", undefined, "card");
            entry.dataset.recoveredFact = site.fact;
            entry.append(el("summary", site.claim + " · dòng " + site.refs.at(-1).line +
              (site.status === "citation_limit" ? " · đã đủ số câu dẫn" : " · đã bổ sung")));
            refs(entry, site.refs);
            entry.append(button("Mở câu " + site.claim, () => openReportClaim(record.run, site.claim)));
            box.append(entry);
          }
          section.append(box);
        }
        if (role.role === "outbound_transfer_claim_ids" && record.other_send_sites?.length) {
          const omitted = el("details", undefined, "card");
          omitted.id = "other-send-sites";
          omitted.append(el("summary", "Điểm gọi gửi có trong báo cáo nhưng chưa làm căn cứ · " + record.other_send_sites.length),
            el("p", "VM đã ràng buộc thao tác và đối số với những dòng dưới đây. Báo cáo có câu mô tả đúng thao tác đó. Muốn xác định nội dung gửi đi cần lần ngược đối số."));
          for (const site of record.other_send_sites) {
            const box = el("details", undefined, "card");
            box.dataset.sendFact = site.fact;
            box.append(el("summary",site.claim + " · dòng " + site.refs.at(-1).line));
            refs(box, site.refs);
            box.append(button("Mở câu " + site.claim, () => openReportClaim(record.run, site.claim)));
            omitted.append(box);
          }
          section.append(omitted);
        }
        for (const decision of (v.checks || []).filter(d => d.role === role.role)) {
          const entry = el("details", undefined, "card");
          entry.dataset.roleCheck = role.role + "/" + decision.claim;
          entry.append(el("summary", decision.claim + " · " + statusNames[decision.status]));
          if (decision.basis === "named_reader_review") {
            const sent = ["supported_by_review", "insufficient"].includes(decision.status);
            entry.append(el("p", sent
              ? "Qwen đã xem các ứng viên có đủ ba vị trí trong trích dẫn của câu này. Mỗi bộ ba thuộc cùng một đối tượng đọc."
              : "Bộ kiểm dừng trước khi hỏi Qwen ở bước này. " +
                (decision.status === "source_over_budget" ? "Các đoạn trích vượt giới hạn đầu vào."
                  : "Trích dẫn chưa xác lập đủ nguồn, bảng và trường trên cùng một đối tượng đọc.")));
          }
          if (kept.has(decision.claim))
            entry.append(button("Đọc nhận định " + decision.claim, () => openReportClaim(record.run, decision.claim)));
          for (const w of decision.witnesses) {
            entry.append(el("strong", partNames[w.part]));
            refs(entry, [{...w, end:w.line}]);
          }
          if (role.role === "data_link_claim_ids") {
            const audit = record.link_sources?.find(s => s.claim === decision.claim);
            if (audit) {
              entry.dataset.linkSource = decision.claim;
              entry.append(el("p", audit.read ? "VM đối chiếu được thao tác đọc tại nguồn được dẫn."
                : "Qwen chọn đủ ba vị trí. VM chưa tìm được thao tác đọc ở nguồn đã chọn hoặc trong một câu thu thập trùng nguồn. Liên kết vẫn còn thiếu."));
              if (audit.read) refs(entry, [{...audit.read,end:audit.read.line}]);
            }
          }
          section.append(entry);
        }
        if (role.role === "data_link_claim_ids" && record.graph_origin === "terminal") {
          const send = record.graph.edges.findIndex(edge => edge.id === "message-send");
          if (send >= 0) {
            const route = record.graph.edges.slice(0, send + 1);
            const gaps = route.filter(edge => edge.status !== "supported");
            const target = gaps[0] || route[send];
            section.append(el("p", "Trên tuyến điều tra đã lưu, VM cung cấp chứng cứ cho " +
              (route.length - gaps.length) + "/" + route.length + " đường nối tới bước gửi. " +
              (gaps.length ? "Có thể mở mắt xích còn thiếu và yêu cầu agent tìm thêm." :
                "Kiểm tra các điểm tạo và sử dụng dữ liệu trước khi kết luận.")));
            section.append(button("Kiểm tra trên bản đồ · " + target.label, async () => {
              item = target;
              view = "map";
              await render();
              $("#panel .split h2")?.scrollIntoView({block:"nearest"});
            }));
          }
        }
      }
      section.append(el("small", "Danh sách nhận định dùng cho verdict · " + (v.citations.join(", ") || "trống")));
      panel.append(section);
    }
    if (record.can_supplement) {
      const block = el("details", undefined, "card");
      block.append(el("summary", "Điều tra bổ sung trên mã .NET"));
      block.append(el("p", "VM dịch ngược lại mẫu và đối chiếu hash với hồ sơ. Agent tìm thêm tối đa bốn lần rồi lập phụ lục có trích dẫn riêng."));
      const result = el("div");
      const selectedRun = record.run;
      const generate = button("Tìm thêm và lập phụ lục", async () => {
        generate.dataset.pending = "1";
        generate.disabled = true;
        result.textContent = "Đang tìm trong VM và đọc chứng cứ với Qwen…";
        try {
          const data = await api("dotnet-supplement", {run:selectedRun});
          if (record?.run === selectedRun) {
            record.supplement = data;
            showSupplement(result, data);
          }
        } catch (err) {
          result.textContent = err.message;
        } finally {
          delete generate.dataset.pending;
          generate.disabled = init.history_only;
        }
      });
      generate.disabled = init.history_only || job.active;
      generate.dataset.claimReview = "";
      showSupplement(result, record.supplement);
      block.append(generate, result);
      panel.append(block);
    }
    function showAuthorship(container, claim) {
      const a = claim.authorship;
      if (!a) return;
      const descriptions = {
        checked_relation: "Qwen chọn quan hệ và tên lớp ở phản hồi #" + a.reply +
          ". Bộ điều phối đối chiếu với lệnh dựng lớp ở sự kiện #" + a.check + " và viết câu theo mẫu.",
        model_text: "Nội dung câu xuất hiện trong phản hồi Qwen #" + a.reply + ".",
        operation_choice: "Bộ phân tích trích thao tác và đề xuất sẵn câu này. Qwen chọn câu ở phản hồi #" + a.reply + ".",
        technique_choice: "Qwen đối chiếu kỹ thuật ATT&CK với mã nguồn ở phản hồi #" + a.reply + ". Bộ điều phối điền tên kỹ thuật vào câu.",
        flow_candidate: "Câu về đường truyền đã có trong yêu cầu #" + a.request + ". Qwen kiểm câu với nguồn ở phản hồi #" + a.reply + ".",
      };
      const explanation = descriptions[a.origin];
      if (!explanation) return;
      container.append(el("p", explanation + " Đề xuất được ghi ở sự kiện #" + a.proposal + "."));
    }
    for (const c of record.claims) {
      const d = el("details", undefined, "card");
      d.id = "report-" + c.id;
      const origin = record.transfer_evidence_claim_ids?.includes(c.id) ? "Đối chiếu đường truyền · " : "";
      d.append(el("summary", c.id + " · " + origin + c.text));
      showAuthorship(d, c);
      refs(d, c.refs);
      panel.append(d);
    }
    if (!record.claims.length) panel.append("Không có nhận định được giữ.");
    if (record.rejected_claims?.length) {
      const group = el("details", undefined, "card");
      group.append(el("summary", "Nhận định bị loại (" + record.rejected_claims.length + ")"));
      for (const c of record.rejected_claims) {
        const d = el("details", undefined, "card");
        d.id = "report-" + c.id;
        d.append(el("summary", c.id + " · " + c.text));
        showAuthorship(d, c);
        if (c.reasons.length) d.append(el("small", "Mã lý do · " + c.reasons.join(", ")));
        if (c.review_note) d.append(el("p", "Nhận xét của bộ duyệt · " + c.review_note));
        if (c.unverified_refs) d.append(el("p", c.unverified_refs +
          " trích dẫn chưa đối chiếu được với các dòng đã lưu."));
        refs(d, c.refs);
        if (c.can_revisit) {
          const focusRun = record.run;
          d.append(el("p", "Lần đọc bổ sung dùng các dòng VM đã trả cho câu này. Người phân tích đối chiếu kết quả trước khi dùng. Báo cáo đã chấm giữ verdict gốc."));
          for (const [mode, key, label] of [
            ["lines", "revisit", "Đọc lại phần có chứng cứ"],
            ["parts", "parts_review", "Tách và kiểm từng ý"],
          ]) {
            const result = el("div");
            const retry = button(label, async () => {
              retry.disabled = true;
              retry.dataset.pending = "1";
              result.textContent = "Qwen đang đối chiếu các dòng đã lưu…";
              try {
                c[key] = await api("claim-review", {run:focusRun, claim:c.id, mode});
                if (record?.run === focusRun) showClaimReview(result, c[key]);
              } catch (err) {
                result.textContent = err.message;
              } finally {
                delete retry.dataset.pending;
                retry.disabled = init.history_only || job.active;
              }
            });
            retry.disabled = init.history_only || job.active;
            retry.dataset.claimReview = "";
            d.append(retry, result);
            showClaimReview(result, c[key]);
          }
        }
        group.append(d);
      }
      panel.append(group);
    }
  }
  if (view === "log") {
    const identity = el("details", undefined, "card");
    identity.id = "model-identity";
    identity.append(el("summary", "Model thấy tên mẫu nào?"));
    const identityResult = el("p", "Đang kiểm tra nhật ký…");
    identity.append(identityResult);
    const auditRun = record.run;
    identity.addEventListener("toggle", async () => {
      if (!identity.open || identity.dataset.loaded) return;
      try {
        const data = await api("model-identity/" + auditRun);
        identityResult.textContent = [
          "Mã mẫu trong yêu cầu của agent: " + data.model_id + ".",
          "Đã kiểm " + data.requests + " yêu cầu. Số yêu cầu chứa tên gốc hoặc nhãn danh mục trong tin nhắn: " +
            data.exposure.messages + ", trong schema: " + data.exposure.schema +
            ", trong trích đoạn: " + data.exposure.evidence + ".",
          "VM trả " + data.observations + "/" + data.dispatches + " quan sát khớp SHA-256 của mẫu.",
        ].join(" ");
        const picks = (data.react_choices || []).filter(row => row.dispatch !== null);
        const traces = el("details");
        traces.id = "react-choices";
        traces.append(el("summary", "Ai chọn hành động ở từng bước?"),
          el("p", "Trong " + picks.length + " lần gọi công cụ, " + picks.filter(r => r.allowed_actions === 1).length +
            " lần bộ điều phối chỉ cho một loại hành động. Các phương án trong schema có thể gồm cả kết thúc lượt."));
        for (const row of picks) {
          const line = el("div", undefined, "logrow");
          const query = row.query_options == null ? "" : " · " + row.query_options +
            " truy vấn cho nguồn này · " + (row.query_matched ? "truy vấn khớp phản hồi Qwen" : "chưa khớp truy vấn");
          const args = row.arguments;
          const origin = args ? " · Đối số trong phản hồi Qwen: " + args.model_keys.join(", ") +
            (args.sample_alias_resolved ? " · VM nhận tên thật thay mã trung tính" : "") +
            (args.query_trimmed ? " · bộ điều phối bỏ khoảng trắng ngoài truy vấn" : "") +
            (args.added_by_controller.length ? " · bộ điều phối thêm: " + args.added_by_controller.join(", ") : "") +
            (args.changed_or_missing.length ? " · thay đổi hoặc thiếu: " + args.changed_or_missing.join(", ") :
              " · giá trị đã đối chiếu khớp") + (row.ollama_json_matches === true ? " · khớp JSON Ollama gốc" :
              row.ollama_json_matches === false ? " · JSON Ollama gốc khác bản ghi" : " · thiếu JSON Ollama gốc") : "";
          line.append(el("code", "Bước " + row.step), el("span", row.action + " · " + (row.allowed_actions ?? "chưa rõ số") +
            " loại hành động được phép" + query + " · yêu cầu #" + row.request + ", phản hồi #" + row.response +
            ", gọi VM #" + row.dispatch + (row.observation == null ? ", thiếu quan sát" : ", quan sát #" + row.observation) +
            (row.gap_event ? " · kiểm liên kết #" + row.gap_event + " · " + (states[row.gap_result] || row.gap_result) : "") + origin));
          if (row.allowed_names?.length) {
            const options = el("details");
            options.append(el("summary", "Các hành động được phép"), el("p", row.allowed_names.join(", ")));
            line.lastChild.append(options);
          }
          if (row.target) {
            const target = row.target;
            const scopes = {per_source: "mục tiêu ghi theo mã nguồn chứng cứ",
              single_source: "một nguồn có truy vấn trong lời nhắc cũ", global: "mục tiêu chung của lời nhắc cũ"};
            const check = el("details", undefined, "search-target");
            check.append(el("summary", "Mục tiêu tìm kiếm và nguồn VM đã trả"),
              el("p", "Bộ điều phối gửi Qwen: " + (target.prompt_edge || "chưa ghi mục tiêu cho nguồn này") +
                (target.prompt_edge ? " · " + scopes[target.scope] : "") + "."),
              el("p", target.opened_event ? "Nhật ký mở liên kết " + target.opened_edge + " ở sự kiện #" + target.opened_event + "."
                : "Bước này chưa ghi sự kiện mở liên kết."),
              el("p", target.same_source == null ? "Thiếu quan sát để đối chiếu nguồn."
                : target.same_source ? "Mã nguồn Qwen chọn khớp lệnh gửi VM, kết quả VM và phần chuyển lại cho model."
                : "Mã nguồn chưa khớp giữa phản hồi Qwen, lệnh gửi VM và quan sát."));
            check.append(el("p", target.same_output == null ? "Thiếu đầu ra công cụ ban đầu để đối chiếu."
              : target.same_output ? "Tên công cụ và SHA-256 của đầu ra khớp lần đọc ban đầu."
              : "Kết quả tìm chưa xác nhận được đầu ra ban đầu của công cụ."));
            if (target.prompt_edge && target.opened_edge && target.prompt_edge !== target.opened_edge) {
              check.append(el("p", "Mục tiêu trong lời nhắc khác liên kết được kiểm ở bước này."));
            }
            line.lastChild.append(check);
          }
          traces.append(line);
        }
        identity.append(traces);
        identity.dataset.loaded = "true";
      } catch (error) {
        identityResult.textContent = "Chưa kiểm được nhật ký lượt này. " + error.message;
      }
    });
    panel.append(identity);
    const m = record.metrics;
    const number = (n) => (n == null ? "chưa đo" : n.toLocaleString("vi"));
    const mib = (n) =>
      n == null ? "chưa đo" : number(Math.round(n / 1048576)) + " MiB";
    const cost = el("details", undefined, "card");
    cost.append(
      el("summary", "Token, bộ nhớ và chi phí của lượt này"),
      el(
        "p",
        "Token đầu vào / đầu ra · " +
          number(m.prompt_tokens) +
          " / " +
          number(m.completion_tokens) +
          " · phí API " +
          number(m.api_cost_usd) +
          " USD",
      ),
      el(
        "p",
        "RAM đỉnh tiến trình điều phối · " +
          mib(m.host_peak_rss_bytes) +
          " · RAM còn trống thấp nhất quan sát trên máy · " +
          mib(m.minimum_observed_host_available_memory_bytes),
      ),
      el(
        "p",
        "VRAM Ollama ghi nhận ở cuối lượt · " +
          mib(m.model_vram_bytes_after_run) +
          " · số lần công cụ trả lỗi · " +
          number(m.tool_errors),
      ),
    );
    panel.append(cost);
    for (const e of record.timeline) {
      const d = el("div", undefined, "logrow");
      d.append(
        el("code", e.time.slice(11, 19) + "Z"),
        el("span", (e.step ? "#" + e.step + " · " : "") + e.detail),
      );
      panel.append(d);
    }
  }
  if (view === "qa") {
    panel.append(el("h2", "Hỏi trên hồ sơ này"));
    if (record.code_sources?.length) panel.append(sourceWindow(record, {el, api, button}));
    const saved = record.questions ?? [];
    if (saved.length > 1) {
      const select = el("select");
      select.setAttribute("aria-label", "Câu hỏi đã lưu trong lượt này");
      for (const previous of saved) {
        const label = previous.cleanup_decision ? previous.question + " · " + previous.journal : previous.question;
        select.add(new Option(label, previous.journal));
      }
      select.value = answerResult?.journal ?? saved.at(-1).journal;
      select.onchange = () => {
        answerResult = saved.find((a) => a.journal === select.value);
        render();
      };
      panel.append(select);
    }
    const q = el("textarea");
    q.placeholder =
      "Ví dụ: Có chứng cứ cho thấy dữ liệu truy vấn được đọc lại không?";
    q.maxLength = 300;
    if (questionDraft) q.value = questionDraft.text;
    const act = button("Tra cứu chứng cứ", async () => {
      const run = record.run;
      act.disabled = true;
      try {
        const focused = q.value === questionDraft?.text
          ? {focus_edge: questionDraft.edge, focus_field: questionDraft.field} : {};
        const a = await api("question", { run, question: q.value, ...focused });
        if (record.run === run) {
          if (
            !record.questions.some((existing) => existing.journal === a.journal)
          )
            record.questions.push(a);
          answerResult = a;
          questionDraft = null;
          if (view === "qa") render();
        }
      } finally {
        act.disabled = false;
      }
    });
    act.disabled = init.history_only || job.active;
    panel.append(q, act);
    if (answerResult) {
      const d = el("div", undefined, "box");
      d.append(
        el("p", answerResult.question),
        el("p", answerResult.text),
        el("small", answerResult.note),
      );
      if (answerResult.verdict_claim_ids?.length) {
        const group = el("div", undefined, "actions");
        group.append(el("span", "Câu được báo cáo dẫn cho verdict "));
        for (const id of answerResult.verdict_claim_ids)
          group.append(button(id, () => openReportClaim(record.run, id)));
        d.append(group);
      }
      if (answerResult.cleanup_decision) {
        const decision = answerResult.cleanup_decision;
        const check = el("details", undefined, "card");
        check.append(el("summary", "Phản hồi Qwen trước khi đối chiếu"),
          el("pre", JSON.stringify(decision.model_answer, null, 2)));
        if (decision.matched_fields) {
          const labels = {order_of_remove:"Thứ tự hai lời gọi", remove_operand:"Đối số đường dẫn",
            member_bytes_verified:"Chứng cứ về nội dung tệp", member_content_evidence_line:"Dòng quan sát nội dung tệp"};
          for (const key of Object.keys(decision.matched_fields)) {
            const label = labels[key];
            check.append(el("p", label + " · " + (decision.matched_fields[key] ? "Khớp" : "Chưa khớp")));
          }
        }
        d.append(check);
      }
        refs(d, answerResult.refs, false, answerResult.windows || record.cited_windows);
        if (answerResult.search?.refs?.length) {
          const results = el("details", undefined, "card");
          results.append(el("summary", "Vị trí VM vừa tìm"),
            el("p", "Công cụ trả về " + answerResult.search.refs.length + " vị trí có trích dẫn trong " +
              answerResult.search.hit_count + " kết quả khớp. Mỗi vị trí là một đầu mối để kiểm tra câu hỏi."));
          refs(results, answerResult.search.refs, false, answerResult.search.windows);
          d.append(results);
        }
      if (answerResult.related_locations?.length) {
        d.append(
          el(
            "p",
            "Vị trí liên quan đã quan sát. Mối liên hệ vẫn cần kiểm tra.",
          ),
        );
        refs(d, answerResult.related_locations);
      }
      if (answerResult.search?.status === "ok")
        d.append(
          el(
            "p",
            "Nguồn VM · " +
              answerResult.search.evidence_id +
              " · SHA-256 " +
              answerResult.search.output_sha256,
          ),
        );
      d.append(
        el(
          "small",
          "Hồ sơ " + record.run + " · nhật ký hỏi đáp " + answerResult.journal,
        ),
      );
      panel.append(d);
    }
  }
}
async function launch(kind) {
  $("#banner").textContent = "";
  const options = {sample: $("#sample").value};
  if (kind === "analyze" && $("#search-mode").value === "fresh") options.fresh_context = true;
  if (kind === "analyze" && $("#search-mode").value === "consensus") options.consensus_ranker = true;
  await api(kind, options);
  if (kind === "analyze") {
    followInvestigation();
    job = {active: true, kind, sample: options.sample, lines: []};
    $("#start").disabled = true;
  }
  await poll();
}
async function poll() {
  if (busy || closing) return;
  busy = true;
  try {
    const old = job;
    job = await api("job");
    if (job.active && job.kind === "analyze" &&
        (!old.active || old.kind !== "analyze" || (old.run && old.run !== job.run))) {
      followInvestigation();
    }
    $("#close-lab").disabled = job.active;
    if (job.active && job.kind === "analyze") $("#sample").value = job.sample;
    $("#sample").disabled = job.active;
    $("#search-mode").disabled = init.history_only || job.active;
    const canStart = !job.active && !init.history_only && Boolean($("#sample").value);
    $("#start").disabled = !canStart;
    $("#vm-check").disabled = !canStart || $("#vm-check").dataset.pending === "1";
    for (const control of document.querySelectorAll("button[data-claim-review]")) {
      control.disabled = job.active || init.history_only || control.dataset.pending === "1";
    }
    $("#live").textContent = job.active
      ? "Đang chạy · " +
        (job.sample || job.kind) +
        " · " +
        (job.lines.at(-1) || job.kind)
      : job.error || (job.yara_run ? "Đã ghi lượt YARA " + job.yara_run : "");
    if (!job.active && old.active && !["vm-check", "question", "claim-review", "dotnet-supplement", "field-review"].includes(old.kind)) {
      await bootstrap();
      if (job.run && init.history.some(entry => entry.run === job.run)) {
        if (job.kind === "analyze") history.replaceState(null, "", "#run=" + job.run);
        await load(job.run);
      } else if (old.kind === "analyze") {
        followInvestigation();
        $("#title").textContent = "Lượt điều tra đã dừng";
        $("#run").textContent = job.run || "";
        $("#meta").textContent = job.sample || "";
        $("#banner").textContent = job.error || "Chưa có báo cáo của lượt này.";
        const panel = $("#panel");
        if (job.run && init.unfinished.some(entry => entry.run === job.run)) {
          const run = job.run;
          panel.append(button("Xem tiến độ đã ghi", () => openJournal(run)));
        }
        for (const line of [...job.lines].reverse()) panel.append(el("div", line, "card"));
      } else await render();
    }
    if (job.active && view === "log" && job.kind === "analyze") {
      if (!record) showLiveLog();
    } else if (job.active && view === "log") {
      const p = $("#panel");
      p.replaceChildren(el("h2", "Nhật ký trực tiếp · " + (job.sample || job.kind)));
      if (job.run) p.append(el("small", job.run));
      for (const line of job.lines) p.append(el("div", line, "card"));
    }
  } finally {
    busy = false;
  }
}
$("#health").onclick = () => check().catch(fail);
$("#close-lab").onclick = async () => {
  if (closing) return;
  closing = true;
  try {
    await api("close", {});
    $("#start").disabled = true;
    $("#close-lab").disabled = true;
    $("#health").textContent = "Đang tắt lab";
    $("#banner").textContent = init.win10_guest
      ? "Đang đóng web và Ollama. Trong Win10 ảo, nhấn Ctrl+C ở cửa sổ công cụ rồi tắt máy ảo."
      : "Đã gửi yêu cầu tắt. PowerShell sẽ xác nhận khi VM và Ollama đã dừng.";
  } catch (error) {
    closing = false;
    fail(error);
  }
};
async function liveCheck() {
  const button = $("#vm-check");
  const output = $("#vm-result");
  const sample = $("#sample").value;
  button.disabled = true;
  button.dataset.pending = "1";
  output.hidden = false;
  output.replaceChildren(el("strong", "VM đang kiểm tra " + sample), el("p", "Xem START và OK trong VMware."));
  try {
    const receipt = await api("vm-check", {sample});
    const time = new Date(receipt.started).toLocaleTimeString("vi");
    output.replaceChildren(
      el("strong", "Kiểm tra tĩnh · " + time),
      el("p", receipt.sample + " · " + receipt.branch + " · " + receipt.size.toLocaleString("vi") + " byte"),
    );
    for (const row of receipt.observations) {
      output.append(el("div", "✓ " + row.tool + " · " + row.duration_s.toFixed(2) + " s"));
    }
    output.append(el("small", "SHA-256 · " + receipt.sha256.slice(0, 12) + "… · " + receipt.run));
  } catch (error) {
    output.replaceChildren(el("p", error.message));
  } finally {
    button.dataset.pending = "0";
    button.disabled = init.history_only || job.active;
  }
}
$("#vm-check").onclick = liveCheck;
$("#start").onclick = () => launch("analyze").catch(fail);
$("#register-input").onclick = async () => {
  const control = $("#register-input");
  control.disabled = true;
  const status = $("#intake-status");
  status.textContent = "VM đang kiểm định dạng và SHA-256…";
  try {
    const entry = await api("register-input", {
      sample: $("#input-name").value.trim(), sha256: $("#input-digest").value.trim()
    });
    await bootstrap();
    $("#sample").value = entry.sample;
    updateMeta();
    status.textContent = "Đã khớp SHA-256. Bấm Chạy điều tra để bắt đầu.";
  } catch (err) {
    status.textContent = err.message;
  } finally {
    control.disabled = false;
  }
};
document.querySelectorAll("nav button").forEach(b => {
  b.onclick = () => {
    view = b.dataset.view;
    render().catch(fail);
  };
});
try {
  await bootstrap();
  if (!request && !renderVersion) {
    const runId = new URLSearchParams(location.hash.slice(1)).get("run");
    const match = init.history.find(entry => entry.run === runId);
    if (location.hash === "#demo-review") {
      $("#title").textContent = "Đối chiếu báo cáo demo";
      evaluationSample = "demo-review";
      view = "evaluation";
      await render();
    } else if (location.hash === "#new" && !init.history_only) {
      $("#history-group").open = false;
      $("#title").textContent = "Điều tra mới";
      $("#meta").textContent = "Chọn mẫu trong VM rồi bấm Chạy điều tra để bắt đầu.";
      showMetrics("Chưa chạy", {tool_calls: 0, model_calls: 0, elapsed_s: 0});
      const selection = el("strong");
      selection.id = "selected-file";
      $("#panel").replaceChildren(selection);
      const control = "rich_export_format.py";
      if (Object.hasOwn(init.samples, control)) {
        $("#sample").value = control;
      } else {
        const placeholder = new Option("Chọn mẫu…", "", true, true);
        placeholder.disabled = true;
        $("#sample").prepend(placeholder);
        $("#sample").value = "";
      }
      updateMeta();
    } else if (match) {
      $("#history-filter").value = match.run;
      if (Object.hasOwn(init.samples, match.sample)) {
        $("#sample").value = match.sample;
        updateMeta();
      }
      await load(match.run, true);
    } else if (init.unfinished.some(entry => entry.run === runId)) {
      $("#history-filter").value = runId;
      historyView();
      await render();
      await openJournal(runId);
    } else if (runId) {
      await render();
      $("#banner").textContent = "Máy này thiếu nhật ký của lượt được liên kết. Chọn một lượt trong Lịch sử.";
    } else if (init.history.length) await load(init.history[0].run, true);
    else await render();
  }
  await check();
  await poll();
  setInterval(() => poll().catch(fail), 2000);
} catch (e) {
  fail(e);
}
