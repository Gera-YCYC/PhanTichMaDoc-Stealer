import {referencePanel} from "./reference.js";
// Keep unfinished annotations in memory when switching tabs. Only explicit saves reach disk.
const drafts = new Map();
const stages = new Map();
window.addEventListener("beforeunload", event => {
  if ([...drafts.values()].some(d => d.dirty)) {
    event.preventDefault();
    event.returnValue = "";
  }
});

function annotations(form) {
  const claims = {};
  for (const row of form.claims) {
    claims[row.claim_key] = {label:row.label, grounded:row.grounded, actual:row.actual || "",
      reviewer:row.reviewer, truth_reference:row.truth_reference};
  }
  return {claims, reference:{...form.reference_review},
    verdict:{expected:form.verdicts[0].expected, truth_reference:form.verdicts[0].truth_reference},
    ...(form.reference_set ? {reference_set:structuredClone(form.reference_set)} : {}),
    missed:form.reference_set ? [] : form.missed_ground_truth_items.map(({claim_key, kind, actual, reviewer, truth_reference}) =>
      ({claim_key, kind, actual, reviewer, truth_reference}))};
}

function reviewPanel(parent, form, {api, el}, openDraft) {
  const run = form.run_id;
  const box = el("details", undefined, "card");
  box.id = "review-effect";
  const check = el("button", "Đối chiếu hai báo cáo");
  check.type = "button";
  const output = el("div");
  output.setAttribute("aria-live", "polite");
  box.append(el("summary", "Câu nào bị loại khi tự duyệt?"), check, output);
  parent.append(box);

  function claimButton(key, label) {
    const button = el("button", label ? key + " · " + label : key);
    button.type = "button";
    button.onclick = () => openDraft(key);
    output.append(button);
  }

  function display(data) {
    if (data.journal_tip !== form.journal_tip || data.run !== run) {
      throw Error("Nhật ký đã thay đổi. Hãy mở lại báo cáo.");
    }
    output.replaceChildren(el("h3", data.draft + " câu nháp · Giữ " + data.kept + " · Loại " + data.removed.length),
      el("p", "Kết luận trước và sau duyệt · " + data.verdicts.join(" → ")));
    if (data.missing_link) {
      output.append(el("p", "Báo cáo thiếu chứng cứ nối dữ liệu thu thập với thao tác gửi." +
        (data.verdict_limited ? " Hệ thống đã hạ mức kết luận khi kiểm tra chuỗi chứng cứ." : "")));
    }
    const dirty = ["raw", "final"].some(stage => drafts.get(run + "/" + stage)?.dirty);
    const comparison = dirty ? null : data.comparison;
    if (data.removed.length) {
      output.append(el("p", "Chọn mã câu để mở bản nháp và xem trích dẫn."));
      const labels = {correct:"Đúng", incorrect:"Sai", unsupported:"Thiếu căn cứ"};
      for (const key of data.removed) claimButton(key, labels[comparison?.labels[key]]);
    }
    if (dirty) {
      output.append(el("p", "Còn chỉnh sửa chưa lưu. Lưu cả hai phiếu rồi đối chiếu lại để xem điểm."));
      return;
    }
    if (data.pending) {
      output.append(el("p", data.pending));
      for (const key of data.conflicts) claimButton(key, "Rà lại");
      return;
    }
    const table = el("table");
    const head = table.createTHead().insertRow();
    for (const title of ["Theo phiếu", "Trước", "Sau"]) head.append(el("th", title));
    const body = table.createTBody();
    const row = (title, values) => {
      const line = body.insertRow();
      line.append(el("th", title));
      for (const value of values) line.insertCell().textContent = value;
    };
    const percent = value => value == null ? "—" : value.toLocaleString("vi-VN", {style:"percent", maximumFractionDigits:2});
    for (const [key, name] of [["precision","Precision"], ["recall","Recall"], ["f1","F1"],
      ["hallucination_rate","Tỉ lệ bịa"], ["grounding_rate","Có dẫn chứng"]]) {
      row(name, comparison.metrics.map(metrics => percent(metrics[key])));
    }
    row("Mục có trong báo cáo", comparison.covered.map(n => n + "/" + comparison.total));
    const frame = el("div", undefined, "table-wrap");
    frame.append(table);
    output.append(frame, el("small", "Bản phiếu trước / sau · " + data.revisions.join(" / ") +
      " · SHA-256 đáp án " + comparison.reference));
    const lost = Object.entries(comparison.lost);
    output.append(el("p", "Số mục đáp án bị mất sau duyệt · " + lost.length));
    for (const [unit, key] of lost) claimButton(key, "Mất " + unit);
  }
  check.onclick = async () => {
    check.disabled = true;
    output.textContent = "Đang kiểm tra nhật ký và hai phiếu đã lưu…";
    try { display(await api("review-effect/" + run)); }
    catch (err) { output.textContent = err.message; }
    finally { check.disabled = false; }
  };
  return () => output.replaceChildren();
}

export async function renderGrading(panel, record, helpers, focusClaim = null) {
  const {api, el, refs, history} = helpers;
  const run = record.run;
  const root = el("section");
  root.id = "grading";
  panel.append(root);
  const stage = stages.get(run) || "final";
  const stageSelect = el("select");
  stageSelect.add(new Option("Báo cáo cuối", "final"));
  stageSelect.add(new Option("Câu thô trước duyệt", "raw"));
  stageSelect.value = stage;
  const stageLabel = el("label", "Giai đoạn cần chấm ");
  stageLabel.append(stageSelect);
  root.append(el("h2", "Chấm báo cáo"), stageLabel, el("p", "Mã lượt " + run));
  helpers.repeatability?.liveSeries(root, run, helpers);
  stageSelect.onchange = () => {
    stages.set(run, stageSelect.value);
    panel.replaceChildren();
    renderGrading(panel, record, helpers).catch(err => panel.append(el("p", err.message)));
  };
  const key = run + "/" + stage;
  let draft = drafts.get(key);
  if (!draft?.dirty) {
    try {
      const saved = await api("grade-sheet/" + key);
      if (!root.isConnected) return;
      draft = {saved, edits:annotations(saved.form), dirty:false};
      drafts.set(key, draft);
    } catch (err) { root.append(el("p",err.message)); return; }
  }
  const form = draft.saved.form, edits = draft.edits;
  const clearReview = reviewPanel(root, form, helpers, key => {
    if (stage === "raw") {
      select.value = key;
      showClaim();
      select.focus();
      select.scrollIntoView({block:"center"});
    } else {
      stages.set(run, "raw");
      panel.replaceChildren();
      renderGrading(panel, record, helpers, key).catch(err => panel.append(el("p", err.message)));
    }
  });
  const fields = el("fieldset"), status = el("p"), result = el("div");
  status.setAttribute("role","status");
  root.append(fields, status, result);
  function updateStatus() {
    const complete = Object.values(edits.claims).filter(x => x.label && x.grounded !== null &&
      x.actual.trim() && x.reviewer.trim() && x.truth_reference.trim()).length;
    status.textContent = complete + "/" + form.claims.length + " câu đã điền đủ · " +
      (draft.dirty ? "Có sửa đổi chưa lưu" : (draft.saved.revision ? "Đã lưu bản " + draft.saved.revision : "Phiếu mới"));
  }
  function changed() { draft.dirty = true; result.replaceChildren(); clearReview(); updateStatus(); }
  function field(parent, title, obj, name, options) {
    const label = el("label", title);
    const input = el(options ? "select" : "textarea");
    if (options) {
      for (const [value, text] of options) input.add(new Option(text,value));
      input.value = obj[name] == null ? "" : String(obj[name]);
    } else {
      input.rows = 2;
      input.maxLength = 1200;
      input.value = obj[name] || "";
    }
    input.oninput = () => {
      let value = input.value;
      if (options) value = value === "" ? null : value;
      if (name === "grounded" && value !== null) value = value === "true";
      obj[name] = value;
      changed();
    };
    label.append(input);
    parent.append(label);
  }
  function action(parent, title, fn) {
    const b = el("button",title);
    b.type = "button";
    b.onclick = () => Promise.resolve().then(fn).catch(e => { status.textContent = e.message; });
    parent.append(b);
    return b;
  }
  const select = el("select"), claim = el("div");
  select.setAttribute("aria-label","Chọn nhận định");
  for (const r of form.claims) select.add(new Option(r.claim_key + " · " + r.kind, r.claim_key));
  fields.append(el("legend", "Nhận định và đáp án"), select, claim);
  function showClaim() {
    claim.replaceChildren();
    const row = form.claims.find(r=>r.claim_key === select.value);
    if (!row) { claim.append(el("p","Lượt này không có câu ở giai đoạn đã chọn.")); return; }
    const a = edits.claims[row.claim_key];
    claim.append(el("h3","Agent nói"), el("p",row.agent_claim));
    const item = [...record.claims, ...record.rejected_claims].find(r=>r.id === row.claim_key);
    refs(claim, item?.refs || [], false, record.cited_windows);
    if (!item?.refs.length) claim.append(el("p","Chưa có đoạn nguồn khớp để mở cho câu này."));
    const shared = el("details", undefined, "ref");
    shared.append(el("summary", "Nhận định khác dẫn cùng dòng"));
    for (const other of form.claims) {
      if (row === other) continue;
      const common = new Set();
      for (const a of row.citations) for (const b of other.citations) {
        if (a.evidence_id !== b.evidence_id) continue;
        const start = Math.max(a.line, b.line), end = Math.min(a.end, b.end);
        if (start <= end) common.add(a.evidence_id + " · " + start + "–" + end);
      }
      if (common.size) action(shared, other.claim_key + " · " + [...common].join(", "), () => {
        select.value = other.claim_key;
        showClaim();
      });
    }
    if (shared.childElementCount > 1) claim.append(shared);
    field(claim,"Thực tế đối chiếu",a,"actual");
    field(claim,"Nguồn đáp án hoặc vị trí chứng cứ",a,"truth_reference");
    field(claim,"Người chấm",a,"reviewer");
    field(claim,"Nhãn",a,"label",[["","Chưa chấm"],["correct","Đúng"],["incorrect","Sai"],["unsupported","Bịa / thiếu bằng chứng"]]);
    field(claim,"Dẫn chứng hỗ trợ câu",a,"grounded",[["","Chưa kiểm"],["true","Có"],["false","Không"]]);
  }
  select.onchange = showClaim;
  if (focusClaim) select.value = focusClaim;
  showClaim();
  const manual = el("div"), omissions = el("div"), attach = el("div");
  fields.append(attach,manual);
  manual.append(el("h3","Mục đáp án bị bỏ sót"), omissions);
  function showMissed() {
    omissions.replaceChildren();
    for (const row of edits.missed) {
      const box = el("details",undefined,"card");
      box.append(el("summary",row.claim_key));
      field(box,"Loại mục",row,"kind",[["behavior","Hành vi"],["ioc","IOC"],["attack","ATT&CK"]]);
      field(box,"Hành vi hoặc chỉ dấu trong đáp án",row,"actual");
      field(box,"Nguồn của mục bỏ sót",row,"truth_reference");
      field(box,"Người đối chiếu",row,"reviewer");
      action(box,"Bỏ dòng này khỏi phiếu",()=>{ edits.missed.splice(edits.missed.indexOf(row),1); changed(); showMissed(); });
      omissions.append(box);
    }
  }
  showMissed();
  action(manual,"Thêm mục bỏ sót",()=>{
    let i=1;
    while (edits.missed.some(r=>r.claim_key === "M"+i)) i++;
    edits.missed.push({claim_key:"M"+i, kind:"behavior", actual:"", reviewer:"", truth_reference:""});
    changed(); showMissed(); omissions.lastElementChild.open = true;
  });
  fields.append(el("h3","Kết luận toàn mẫu"),el("p","Verdict của agent · " + form.verdicts[0].predicted));
  const manualVerdict = el("div"), manualSource = el("div");
  fields.append(manualVerdict);
  field(manualVerdict,"Nhãn của mẫu theo đáp án",edits.verdict,"expected",[["","Chưa chấm"],["benign","Lành"],["malicious","Độc"]]);
  field(manualVerdict,"Nguồn xác nhận nhãn mẫu",edits.verdict,"truth_reference");
  field(fields,"Người rà toàn bộ đáp án",edits.reference,"reviewer");
  fields.append(manualSource);
  field(manualSource,"Nguồn của bộ đáp án",edits.reference,"truth_reference");
  const checked = el("input"), checkLabel = el("label","Đã đối chiếu hết các mục trong đáp án ");
  checked.type = "checkbox"; checked.checked = edits.reference.complete;
  checked.onchange = () => { edits.reference.complete = checked.checked; changed(); };
  checkLabel.append(checked); fields.append(checkLabel);
  referencePanel(attach,form,edits,{el,changed,usingReference(bound) {
    manual.hidden = manualSource.hidden = manualVerdict.hidden = bound;
    checked.checked = edits.reference.complete;
  }});
  function showScore() {
    result.replaceChildren();
    if (draft.dirty) return;
    const score = draft.saved.score;
    if (!score) { result.append(el("p","Chưa tính điểm. " + draft.saved.pending)); return; }
    const names = {precision:"Precision", recall:"Recall", f1:"F1", grounding_rate:"Có dẫn chứng",
      hallucination_rate:"Tỉ lệ bịa", verdict_accuracy:"Verdict đúng"};
    const counts = score.counts;
    result.append(el("h3","Điểm trên phiếu này"), el("p", "Đúng " + counts.correct + " · Sai " + counts.incorrect +
      " · Bịa " + counts.unsupported + " · Bỏ sót " + counts.missed));
    if (score.reference_coverage) {
      const c = score.reference_coverage;
      result.append(el("p","Phủ mục trong đáp án đã chốt · " + (c.total ? c.covered+"/"+c.total : "Chưa xác định")));
    }
    for (const [k,title] of Object.entries(names)) {
      const val = score.metrics[k];
      result.append(el("p", title + " · " + (val == null ? "Chưa xác định" : (100*val).toFixed(2)+"%")));
    }
    if (score.by_kind) {
      const summary = el("table");
      const head = summary.createTHead().insertRow();
      for (const title of ["Nhóm","Đúng","Sai","Bịa","Bỏ sót","F1"]) head.append(el("th",title));
      const body = summary.createTBody(), kinds = {behavior:"Hành vi",ioc:"IOC",attack:"ATT&CK",observation:"Quan sát"};
      for (const [k,s] of Object.entries(score.by_kind)) {
        const row = body.insertRow(), c = s.counts;
        for (const v of [kinds[k],c.correct,c.incorrect,c.unsupported,c.missed,
          s.metrics.f1 == null ? "—" : (100*s.metrics.f1).toFixed(2)+"%"]) row.append(el("td",v));
      }
      result.append(summary);
    }
  }
  action(fields,"Lưu phiếu và kiểm điểm",async ()=>{
    fields.disabled = true;
    try {
      const saved = await api("grade-sheet", {run,stage,revision:draft.saved.revision,tip:form.journal_tip,edits});
      draft.saved = saved; draft.dirty = false; clearReview(); updateStatus(); showScore();
    } finally { fields.disabled = false; }
  });
  action(fields,"Đọc lại phiếu trên máy",async ()=>{
    if (draft.dirty && !window.confirm("Bỏ các sửa đổi chưa lưu trong cửa sổ này để đọc lại bản trên máy?")) return;
    drafts.delete(key); panel.replaceChildren();
    await renderGrading(panel,record,helpers);
  });
  action(fields,"Tải phiếu JSON đã lưu",()=>{
    if (draft.dirty || !draft.saved.revision) throw Error("Hãy lưu phiếu trước khi tải.");
    const url = URL.createObjectURL(new Blob([JSON.stringify(draft.saved.form,null,2)],{type:"application/json"}));
    const a = el("a"); a.href=url; a.download=run+"-"+stage+".json"; a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  updateStatus(); showScore();
  const batch = el("details",undefined,"card"), picks = el("div"), outcome = el("div");
  batch.id = "grading-batch";
  batch.append(el("summary","Gộp phiếu cuối theo mẫu"),el("p","Chọn một lượt cho mỗi mẫu cần đưa vào bảng điểm."),picks);
  const selects = [];
  for (const sample of new Set(history.map(h=>h.sample))) {
    const choose = el("select"), label = el("label",sample);
    choose.add(new Option("Bỏ qua",""));
    for (const h of history.filter(h=>h.sample===sample)) choose.add(new Option(h.run,h.run));
    choose.value = record.sample===sample ? run : "";
    choose.onchange = () => outcome.replaceChildren();
    selects.push(choose); label.append(choose); picks.append(label);
  }
  const gather = action(batch,"Đối chiếu các phiếu đã lưu",async ()=>{
    const runs = selects.map(s=>s.value).filter(Boolean);
    if (!runs.length) throw Error("Chọn ít nhất một lượt.");
    gather.disabled=true;
    for (const s of selects) s.disabled=true;
    try {
      const data = await api("grade-batch",{runs});
      outcome.replaceChildren(el("h3","Đã chấm đủ " + data.reviewed + "/" + data.cases.length + " mẫu"));
      for (const c of data.cases) outcome.append(el("p",c.run+" · "+c.claims+" câu · "+(c.ready?"Đã chấm đủ":"Chờ chấm")));
      if (data.reference_coverage) {
        const c = data.reference_coverage;
        outcome.append(el("p","Phủ mục trên các đáp án đã chốt · " + (c.total ? c.covered+"/"+c.total : "Chưa xác định")));
      }
      if (!data.same_model_source_config) outcome.append(el("p","Các lượt khác phiên bản mã, model hoặc cấu hình."));
      if (!data.score) { outcome.append(el("p","Chưa có điểm chung cho các lượt đã chọn.")); return; }
      const names = {precision:"Precision", recall:"Recall", f1:"F1", grounding_rate:"Có dẫn chứng",
        hallucination_rate:"Tỉ lệ bịa", verdict_accuracy:"Verdict đúng"};
      const table = el("table"), head = table.createTHead().insertRow(), body = table.createTBody();
      for (const col of ["Chỉ số","Kết quả","Mục tiêu","Trên các mẫu đã chọn"]) head.append(el("th",col));
      for (const [key,target] of Object.entries(data.targets)) {
        const row = body.insertRow(), value = data.score.metrics[key], met = data.meets_target_on_selected_samples[key];
        for (const v of [names[key], value==null?"—":(100*value).toFixed(2)+"%",
          (key==="hallucination_rate"?"≤ ":"≥ ")+100*target+"%", met==null?"Chưa xác định":met?"Đạt":"Chưa đạt"]) row.append(el("td",v));
      }
      outcome.append(table);
    } finally { gather.disabled=false; for (const s of selects) s.disabled=false; }
  });
  batch.append(outcome); root.append(batch);
  if (focusClaim) {
    select.focus();
    select.scrollIntoView({block:"center"});
  }
}
