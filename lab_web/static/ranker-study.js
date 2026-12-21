let localRun = null;
let pending = null;
let sourcePending = null;
let verification = null;

function renderConsensus(box, comparison, el) {
  const section = el("section");
  section.id = "ranker-comparison";
  box.append(section);
  section.append(el("h4", "So sánh ba cách chọn chứng cứ"));
  if (!comparison) {
    section.append(el("p", "Chưa xác minh được biên nhận. Chạy python -m eval.ranker_consensus để kiểm tra."));
    return;
  }
  const {python, gomorrah} = comparison.cases;
  const test = comparison.clean.test;
  const cases = Object.values(comparison.cases);
  const searches = cases.reduce((n, c) => n + c.searches, 0);
  const switched = cases.reduce((n, c) => n + c.candidate_steps.length, 0);
  const total = python.total + gomorrah.total;
  const number = n => n.toLocaleString("vi-VN");
  section.append(el("p", "Hàng đầu đo khả năng tìm lời gọi hàm trong mã nguồn sạch. Với dữ liệu lab ngày 20/12, một ý được tính khi công cụ đã trả về đủ các dòng tham chiếu, kể cả qua nhiều lần tìm."));
  const frame = el("div", undefined, "table-wrap");
  const table = el("table");
  const head = table.createTHead().insertRow();
  for (const title of ["Tiêu chí", "Gốc", "10.000 tệp", "Kết hợp"]) {
    head.append(el("th", title));
  }
  const body = table.createTBody();
  const metric = (label, value) => {
    const row = body.insertRow();
    row.append(el("th", label));
    for (const mode of ["deployed", "candidate", "consensus"]) {
      row.insertCell().textContent = value(mode, python.scores[mode], gomorrah.scores[mode]);
    }
  };
  metric("Đúng dòng đầu", mode => number(test.scores[mode].first) + "/" + number(test.queries));
  metric("Python 2024", mode => python.scores[mode].found + "/" + python.total);
  metric("Gomorrah .NET", mode => gomorrah.scores[mode].found + "/" + gomorrah.total);
  metric("Tổng đủ dòng", (mode, py, net) => (py.found + net.found) + "/" + total);
  metric("Thêm / mất", (mode, py, net) => mode === "deployed" ? "—" :
    "+" + (py.gained.length + net.gained.length) + " / " + (py.lost.length + net.lost.length));
  frame.append(table);
  const detail = el("details");
  detail.append(el("summary", "Những lượt đổi cách chọn và số dòng cần đọc"),
    el("p", "Hệ thống dùng kết quả của bản 10.000 tệp khi hai danh sách khác nhau, có ít nhất một dòng chung và bản mới trả về số vị trí bằng hoặc nhiều hơn bản gốc."));
  for (const [name, title] of [["python", "Python 2024"], ["gomorrah", "Gomorrah .NET"], ["aspnet", "ASP.NET Compiler"]]) {
    const item = comparison.cases[name];
    const steps = item.candidate_steps.join(", ");
    const info = item.scores ? ". Số dòng riêng biệt từ " + item.scores.deployed.unique_rows + " lên " +
      item.scores.consensus.unique_rows + ". Thêm " + item.scores.consensus.gained.join(", ") + "." :
      ". Tệp đối chứng này chưa có danh sách ý cần tìm.";
    detail.append(el("p", title + " · Bước " + steps + info));
  }
  detail.append(el("code", "python -m eval.ranker_consensus"));
  section.append(frame, el("p", "Khi tính lại từ " + searches + " lượt tìm đã lưu, cách kết hợp dùng bản 10.000 tệp ở " +
    switched + " lượt. Điểm Recall của báo cáo còn phụ thuộc vào những ý Qwen đọc được và giữ lại. Cần chạy lại agent để đo."),
    detail, el("p", "Để thử trong lab, chọn Cách chọn đoạn mã → Kết hợp bản gốc và bản 10.000 tệp. Mở Nhật ký để xem quyết định ở mỗi lần tìm."));
}

function renderSourceStudy(panel, study, comparison, el, api, historyOnly) {
  const box = el("section", undefined, "card");
  box.id = "source-ranking";
  box.append(el("h3", "Xếp hạng lời gọi hàm trên 10.000 tệp mã nguồn"));
  panel.append(box);
  if (!study) {
    box.append(el("p", "Chưa xác minh được hồ sơ 10.000 tệp. Kiểm tra dữ liệu và mã huấn luyện trong Git."));
    return;
  }
  const number = value => value.toLocaleString("vi-VN", { maximumFractionDigits: 4 });
  const {train, validation, test} = study.splits;
  const overall = study.metrics.test.all;
  const correct = overall.scores.candidate.hits;
  box.append(el("p", number(train.languages.csharp) + " tệp C# và " + number(train.languages.python) +
    " tệp Python cung cấp " + number(train.rows) + " vị trí huấn luyện. Nhóm dành riêng " +
    number(validation.files) + " tệp xác thực và " + number(test.files) + " tệp kiểm thử theo dự án."),
    el("strong", number(correct) + "/" + number(overall.queries) + " truy vấn có lời gọi đúng ở vị trí đầu"),
    el("p", "Mỗi tệp kiểm thử có một truy vấn. So với bản VM, bản thử nghiệm tìm đúng thêm " +
      overall.rescued + " trường hợp và xếp sai thêm " + overall.regressed + " trường hợp."));
  const frame = el("div", undefined, "table-wrap");
  const table = el("table");
  const head = table.createTHead().insertRow();
  for (const label of ["Cách xếp hạng", "C#", "Python", "Tổng đúng", "Top-1"]) head.append(el("th", label));
  const body = table.createTBody();
  for (const [key, title] of [["source_order", "Thứ tự dòng"], ["deployed", "Bản trong VM"],
                              ["candidate", "Bản thử nghiệm"]]) {
    const row = body.insertRow();
    row.append(el("th", title));
    for (const split of ["csharp", "python", "all"]) {
      const group = study.metrics.test[split];
      row.insertCell().textContent = number(group.scores[key].hits) + "/" + number(group.queries);
    }
    row.insertCell().textContent = number(overall.scores[key].top1_all * 100) + "%";
  }
  frame.append(table);
  const info = el("details");
  info.append(el("summary", "Dữ liệu, tham số và cách chạy lại"),
    el("p", "Hồi quy logistic trên CPU · " + study.fit.epochs + " bước · tốc độ học " +
      number(study.fit.learning_rate) + " · L2 " + number(study.fit.l2) + ". Loss từ " +
      number(study.train_loss_start) + " xuống " + number(study.train_loss_end) + "."),
    el("p", "Tập kiểm thử gồm EF Core và scikit-learn. Nhãn lấy từ cây cú pháp. Điểm Top-1 đo khả năng tìm dòng gọi hàm."),
    el("code", "python -m training.source_ranker"),
    el("p", "Hồ sơ trong training/experiments/source-ranker-10k/"),
    el("small", "SHA-256 dữ liệu · " + study.rows_sha256));
  box.append(frame, el("p", "Bộ xếp hạng này đang thử nghiệm. Qwen3 8B dùng trọng số gốc."), info);
  renderConsensus(box, comparison, el);
  if (historyOnly) return;
  const start = el("button", "Train lại và kiểm tra 10.000 tệp");
  const status = el("p");
  status.setAttribute("role", "status");
  const show = () => {
    if (!verification) return;
    status.replaceChildren(el("strong", "Đã khớp trọng số, loss, số tệp và điểm kiểm thử. "),
      document.createTextNode("Thời gian " + number(verification.seconds) + " giây. Biên nhận tại "),
      el("code", "private/web-source-ranker/" + verification.run + "/verification.json"));
  };
  const observe = async task => {
    start.disabled = true;
    status.textContent = "Đang huấn luyện trên CPU và đối chiếu với biên nhận trong Git…";
    try {
      verification = await task;
      show();
    } catch (err) {
      status.textContent = err.message;
    } finally {
      start.disabled = false;
    }
  };
  start.onclick = () => {
    verification = null;
    sourcePending ??= api("verify-source-training", {}).finally(() => {sourcePending = null;});
    return observe(sourcePending);
  };
  box.append(start, status);
  if (sourcePending) observe(sourcePending);
  else show();
}

export function renderFeedbackTraining(panel, state, el, api, historyOnly, sampleSha) {
  const box = el("section", undefined, "card");
  box.id = "train-feedback";
  const counts = el("p"), note = el("p"), result = el("p"), partition = el("p");
  const start = el("button", "Train từ nhãn đã lưu");
  result.setAttribute("role", "status");
  const update = current => {
    const c = current.counts;
    partition.textContent = sampleSha ? "Phân tập của mẫu đang mở · " +
      (current.sample_splits[sampleSha] || "chưa phân tập") : "Mở một lượt điều tra để xem các dòng có thể gán nhãn.";
    counts.textContent = "Vị trí đã gán nhãn · Train " + c.train + " · Validation " + c.validation + " · Test " + c.test;
    note.textContent = c.unassigned
      ? "Cần chốt phân tập cho " + current.unassigned_samples.join(", ") + " trong private/web-ranker/splits.json."
      : current.conflicts ? current.conflicts + " vị trí có nhận xét mâu thuẫn, cần đối chiếu lại nguồn."
      : c.train ? "Khi train, hệ thống sẽ đối chiếu từng nhãn với nhật ký gốc."
      : "Chọn một lượt thuộc tập train, mở đoạn mã của vị trí tìm kiếm rồi lưu nhận xét.";
    start.disabled = historyOnly || !current.can_train;
  };
  update(state);
  box.addEventListener("label-saved", async () => {
    try {update(await api("ranker-feedback"));}
    catch(e) {start.disabled=true; result.textContent=e.message;}
  });
  start.onclick = async () => {
    start.disabled = true;
    result.textContent = "Đang kiểm nguồn và train từ các nhãn đã lưu…";
    try {
      const r = await api("train-feedback", {});
      const held = r.scores.test;
      result.textContent = "Đã train " + r.epochs + " bước. " +
        (held.after.query_groups ? "Tỷ lệ trúng vị trí đầu trên nhóm test có nhãn trước/sau là " +
         held.before.learned_hit_at_1.toLocaleString("vi",{style:"percent"}) + " / " +
         held.after.learned_hit_at_1.toLocaleString("vi",{style:"percent"}) + ". " :
         "Chưa có nhãn người đọc ở tập test để đo tác động. ") + "Hồ sơ tại private/web-ranker/" + r.run + "/.";
    } catch(e) {result.textContent=e.message;}
    finally {try {update(await api("ranker-feedback"));} catch {start.disabled=true;}}
  };
  box.append(el("h3","Huấn luyện từ nhận xét của nhóm"),partition,counts,note,start,result);
  panel.append(box);
}

export function renderRankerStudy(panel, study, el, api, historyOnly) {
  renderSourceStudy(panel, study.source_study, study.consensus, el, api, historyOnly);
  const section = el("section", undefined, "card");
  section.id = "call-ranking";
  section.append(el("h3", "Thí nghiệm nhỏ trên " + (study.original_train + study.extra_train) + " vị trí"),
    el("p", "Thí nghiệm CPU dùng " + study.original_train + " vị trí train ban đầu và " +
      study.extra_train + " vị trí từ hai tệp nguồn sạch. Parser xác định dòng có lời gọi mang đúng tên đang tìm. " +
      "Hai tệp khác được giữ riêng để chấm, với " + study.test_rows + " vị trí khớp từ khóa."));
  const frame = el("div", undefined, "table-wrap");
  const table = el("table");
  const header = table.createTHead().insertRow();
  for (const name of ["Tệp kiểm", "Có lời gọi / truy vấn", "Theo thứ tự dòng", "Ranker trong VM", "Ranker train thử"]) {
    header.append(el("th", name));
  }
  for (const row of [...study.sources, {id:"Gộp", score:study.test}]) {
    const r = row.score;
    const tr = table.insertRow();
    for (const cell of [row.id, r.answerable + "/" + r.queries,
      ...["source_order", "deployed", "candidate"].map(k => r.scores[k].hits + "/" + r.queries)]) {
      tr.insertCell().textContent = cell;
    }
  }
  frame.append(table);
  section.append(frame, el("p", "Các ô điểm đếm truy vấn có dòng đầu đúng trên tất cả truy vấn. " +
    "Truy vấn thiếu lời gọi vẫn nằm trong mẫu số."));
  const w = study.windows;
  section.append(el("p", "Khi hàm tìm kiếm trả về tối đa hai đoạn mã, số truy vấn có lời gọi trong phần nhìn thấy là " +
    w.source_order.visible_hits + "/" + w.source_order.queries + " theo thứ tự dòng, " +
    w.deployed.visible_hits + "/" + w.deployed.queries + " với ranker trong VM và " +
    w.candidate.visible_hits + "/" + w.candidate.queries + " với bản train thử."));
  const details = el("details");
  details.append(el("summary", "Đối chiếu dòng xếp đầu với mã nguồn"));
  const source = el("select"), query = el("select"), result = el("div");
  source.setAttribute("aria-label", "Tệp nguồn giữ riêng");
  query.setAttribute("aria-label", "Tên hàm đang tìm");
  for (const s of study.sources) source.add(new Option(s.id, s.id));
  const selected = () => study.sources.find(s => s.id === source.value);
  const renderLine = () => {
    const s = selected();
    const trial = s.trials.find(t => t.query === query.value);
    result.replaceChildren(el("p", trial.candidates + " dòng khớp tên · " + trial.called_at.length + " dòng có lời gọi."));
    const links = (name, lines) => {
      const p = el("p", name + " · ");
      if (!lines.length) p.append("Chưa có lời gọi");
      for (const n of lines) {
        const a = el("a", "Dòng " + n);
        a.href = s.url + "#L" + n;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        p.append(a, " ");
      }
      result.append(p);
    };
    links("Thứ tự xuất hiện", [trial.rankings.source_order.first]);
    links("Ranker trong VM", [trial.rankings.deployed.first]);
    links("Ranker train thử", [trial.rankings.candidate.first]);
    links("Dòng có lời gọi theo parser", trial.called_at);
    result.append(el("small", "SHA-256 nguồn · " + s.sha256));
  };
  const changeFile = () => {
    query.replaceChildren();
    for (const t of selected().trials) query.add(new Option(t.query,t.query));
    renderLine();
  };
  source.onchange = changeFile;
  query.onchange = renderLine;
  changeFile();
  details.append(source, query, result);
  section.append(details);
  const train = el("button", "Train lại 300 bước trên CPU");
  const progress = el("p");
  progress.setAttribute("role","status");
  const show = () => {
    if (!localRun) return;
    const path = "private/web-ranker-demo/" + localRun.run + "/";
    progress.replaceChildren(el("strong", "Đã train " + localRun.epochs + " bước. "),
      document.createTextNode("Loss từ " + localRun.loss_start.toFixed(4) + " xuống " + localRun.loss_end.toFixed(4) +
      ". Thời gian " + localRun.seconds.toLocaleString("vi") + " giây. "),
      el("code", path), document.createTextNode(" chứa trọng số, loss và biên bản của lượt này."));
  };
  train.disabled = historyOnly || Boolean(pending);
  if (historyOnly) progress.textContent = "Bản xem lịch sử hiển thị kết quả đã lưu. Khi bật lab, nhóm có thể train ngay tại đây.";
  const observe = async (promise) => {
    train.disabled = true;
    progress.textContent = "Đang train và đối chiếu kết quả với hồ sơ trong Git…";
    try {localRun = await promise; show();}
    catch (e) {progress.textContent = e.message;}
    finally {train.disabled = historyOnly;}
  };
  train.onclick = () => {
    pending ??= api("train-ranker", {}).finally(() => {pending = null;});
    return observe(pending);
  };
  if (pending) observe(pending);
  else show();
  section.append(train, progress);
  panel.append(section);
}
