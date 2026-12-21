// Use the exact verified prompt. Only people provide the answer and the review.
const statuses = {pending: "Chờ người thứ hai", approved: "Đã duyệt", disputed: "Cần xem lại"};

export function renderQwenReviews(panel, record, history, el, api, published) {
  const root = el("details", undefined, "card");
  root.id = "qwen-reviews";
  root.append(el("summary", "Duyệt bằng chứng cho Qwen3 8B"));
  panel.append(root);
  if (published) {
    const counts = published.counts;
    const score = Object.values(published.decisions);
    const total = key => score.reduce((sum, row) => sum + row[key], 0);
    const inventory = el("details", undefined, "card");
    inventory.append(el("summary", "Kiểm kê ngày 21/12 · " + counts.distinct_visible_prompts + " yêu cầu khác nhau"),
      el("p", counts.runs + " lượt Qwen3 đã hoàn tất. Có " + counts.requests.toLocaleString("vi-VN") +
        " yêu cầu kiểm chứng, " + counts.withheld + " lượt bị ẩn để rà dữ liệu. Sau gộp trùng còn " +
        counts.distinct_visible_prompts + " yêu cầu từ " + counts.visible_samples + " tệp để nhóm xem xét."),
      el("p", "Đợt web 20/12 · Trong " + total("requests") + " câu qua bước này, Qwen giữ " +
        total("accepted_incorrect") + " câu sai và " + total("accepted_unsupported") + " câu thiếu căn cứ, loại " +
        total("rejected_correct") + " câu đúng theo phiếu kỹ thuật của nhóm."),
      el("small", "Đã kiểm tra định dạng đến " + counts.max_tokens.toLocaleString("vi-VN") +
        " token mỗi cặp. Qwen3 vẫn dùng trọng số gốc."));
    root.append(inventory);
  }
  const runs = history.filter(row => row.model === "qwen3:8b" && row.status.startsWith("completed"));
  if (!runs.length) {
    root.append(el("p", "Cần một lượt Qwen3 8B hoàn tất có nhật ký VM trên máy này."));
    return;
  }
  const picker = el("select");
  picker.setAttribute("aria-label", "Lượt duyệt Qwen");
  for (const row of runs) picker.add(new Option(row.sample + " · " + row.run, row.run));
  if (runs.some(row => row.run === record?.run)) picker.value = record.run;
  const reviewer = el("input");
  reviewer.maxLength = 48;
  reviewer.placeholder = "Mã thành viên";
  reviewer.setAttribute("aria-label", "Mã thành viên");
  const message = el("div");
  message.setAttribute("role", "status");
  const section = el("div");
  root.append(el("p", "Mỗi phiếu dùng đúng những dòng đã gửi cho Qwen. Một người viết đáp án, người khác kiểm tra và xác nhận. Phiếu được lưu trên máy này."), picker, message, section);

  let queue;
  let loading = false;
  function form(card, container) {
    const prior = card.decision;
    const trace = el("div", undefined, "ref");
    trace.append(el("strong", card.claim + " · " + card.text), el("pre", card.code));
    const extra = el("details");
    extra.append(el("summary", "Hướng dẫn và dữ liệu cú pháp trong yêu cầu gốc"),
      el("pre", card.system), el("pre", JSON.stringify({...card.fields, parser_operations: card.operations}, null, 2)));
    trace.append(extra);
    const outcome = el("select");
    outcome.setAttribute("aria-label", "Đánh giá dẫn chứng");
    outcome.add(new Option("Chọn kết quả", ""));
    outcome.add(new Option("Đủ căn cứ cho toàn bộ câu", "yes"));
    outcome.add(new Option("Sai hoặc thiếu căn cứ", "no"));
    const reason = el("textarea");
    reason.rows = 3;
    reason.maxLength = 400;
    reason.placeholder = "Ghi dòng chứng minh nhận định hoặc chi tiết còn thiếu (tối đa 400 ký tự).";
    reason.setAttribute("aria-label", "Giải thích căn cứ");
    const identity = el("div", undefined, "line");
    identity.append(reviewer, outcome);
    const confirmed = el("input");
    confirmed.type = "checkbox";
    const confirmation = el("label");
    confirmation.append(confirmed, " Tôi đã kiểm tra dẫn chứng và dữ liệu nhạy cảm trên phiếu.");
    const actions = el("div", undefined, "line");
    const response = el("div");
    response.setAttribute("role", "status");
    container.replaceChildren(trace);
    if (prior) {
      container.append(el("small", statuses[prior.state] + " · Bản " + prior.revision + " · " + prior.reviewers.join(", ")));
      outcome.value = prior.answer.supported ? "yes" : "no";
      reason.value = prior.answer.reason;
    }
    container.append(identity, reason, confirmation, actions, response);
    const save = async operation => {
      if (!outcome.value || !reason.value.trim() || !reviewer.value.trim() || !confirmed.checked) {
        response.textContent = "Cần mã thành viên, kết quả, giải thích và xác nhận.";
        return;
      }
      const data = {run: picker.value, id: card.id, reviewer: reviewer.value.trim(),
        revision: card.revision, operation, checked: confirmed.checked,
        answer: {reason: reason.value.trim(), supported: outcome.value === "yes"}};
      const inputs = root.querySelectorAll("input, select, button, textarea");
      inputs.forEach(input => {input.disabled = true;});
      try {
        queue = await api("qwen-reviews", data);
        display(card.id);
        message.textContent = "Đã lưu " + card.claim + " · " + statuses[queue.cards.find(c => c.id === card.id).decision.state];
      } catch (error) {
        response.textContent = error.message;
      } finally {
        inputs.forEach(input => {input.disabled = false;});
      }
    };
    const add = (text, operation, primary) => {
      const button = el("button", text, primary ? "primary" : undefined);
      button.onclick = () => save(operation);
      actions.append(button);
    };
    if (prior?.state === "pending") {
      add("Xác nhận bản này", "approve", true);
      add("Chưa đồng ý", "dispute");
    }
    add(prior ? "Đề xuất bản sửa" : "Lưu đề xuất", "propose", prior?.state !== "pending");
    if (prior) actions.after(el("small", "Sửa đáp án sẽ tạo một bản mới và cần người thứ hai duyệt lại."));
  }
  function display(id) {
    const cards = queue.cards;
    const approved = cards.filter(c => c.decision?.state === "approved").length;
    section.replaceChildren(el("p", approved + "/" + cards.length + " phiếu đã duyệt · " +
      queue.total + " yêu cầu đối chiếu · " + queue.excluded + " phiếu bị ẩn do cần rà dữ liệu."));
    if (!cards.length) {
      section.append(el("small", "Chọn lượt khác có yêu cầu duyệt chuẩn, dẫn chứng đầy đủ và dữ liệu đã che."));
      return;
    }
    const choose = el("select");
    choose.setAttribute("aria-label", "Chọn nhận định để duyệt");
    for (const c of cards) choose.add(new Option(c.claim + " · " + (statuses[c.decision?.state] ?? "Chưa duyệt"), c.id));
    const body = el("div");
    if (id) choose.value = id;
    choose.onchange = () => {
      message.textContent = "";
      form(cards.find(c => c.id === choose.value), body);
    };
    section.append(choose, body);
    choose.onchange();
  }
  async function loadQueue() {
    if (loading) return;
    loading = picker.disabled = true;
    section.replaceChildren();
    message.textContent = "Đang đối chiếu nhật ký với các dòng trích dẫn…";
    try {
      queue = await api("qwen-reviews/" + picker.value);
      message.textContent = "";
      display();
    } catch (error) {
      queue = null;
      message.textContent = error.message;
    } finally {
      loading = picker.disabled = false;
    }
  }
  picker.onchange = loadQueue;
  root.ontoggle = () => { if (root.open && !queue) loadQueue(); };
}
