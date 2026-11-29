import {canonical, digest, kinds} from "./reference.js";

const get = id => document.getElementById(id);
const units = get("units"), form = get("reference-entry"), output = get("exported");
if (/^#[a-f0-9]{64}$/i.test(location.hash)) get("sample-hash").value = location.hash.slice(1).toLowerCase();
let fileUrl = null, changed = false, version = 0;

function invalidate() {
  if (fileUrl) URL.revokeObjectURL(fileUrl);
  fileUrl = null;
  output.replaceChildren();
  changed = true;
  version++;
}
form.addEventListener("input", invalidate);
window.addEventListener("hashchange", event => {
  const next = location.hash.slice(1).toLowerCase();
  if (!/^[0-9a-f]{64}$/.test(next) || next === get("sample-hash").value.toLowerCase()) return;
  if (changed && !window.confirm("Bỏ bản đang soạn và mở phiếu trống cho mẫu vừa chọn?")) {
    history.replaceState(null,"",event.oldURL);
    return;
  }
  invalidate(); form.reset(); units.replaceChildren();
  get("sample-hash").value = next; changed = false;
});
window.addEventListener("beforeunload", e => {
  if (changed) { e.preventDefault(); e.returnValue = ""; }
});
get("add-unit").onclick = () => {
  invalidate();
  const row = document.createElement("fieldset");
  const kind = document.createElement("select");
  for (const [value,title] of Object.entries(kinds)) kind.add(new Option(title,value));
  for (const [name,control] of [["Loại mục",kind],["Nội dung cần tìm",document.createElement("textarea")],
      ["Nguồn và vị trí đối chiếu",document.createElement("textarea")]]) {
    const label = document.createElement("label");
    label.textContent = name;
    control.required = true;
    if (control.tagName === "TEXTAREA") control.maxLength = 600;
    label.append(control); row.append(label);
  }
  const remove = document.createElement("button");
  remove.type = "button"; remove.textContent = "Bỏ mục này";
  remove.onclick = () => { row.remove(); invalidate(); };
  row.append(remove); units.append(row); kind.focus();
};
form.onsubmit = async e => {
  e.preventDefault();
  invalidate();
  try {
    const entries = [...units.children].map((row,index) => {
      const [statement,source] = row.querySelectorAll("textarea");
      return {id:"U"+(index+1), kind:row.querySelector("select").value,
        proposition:statement.value.trim(), source:source.value.trim()};
    });
    const doc = {format:"stealerlab-reference/1", sample_sha256:get("sample-hash").value.toLowerCase(),
      reviewer:get("author").value.trim(), expected_verdict:get("expected").value,
      verdict_source:get("verdict-source").value.trim(), scope:get("scope").value.trim(), units:entries};
    if (!doc.scope || !doc.reviewer || !doc.verdict_source || entries.length > 200 ||
        entries.some(u => !u.proposition || !u.source))
      throw Error("Cần điền đủ nguồn và nội dung, tối đa 200 mục.");
    if (new Set(entries.map(u => u.kind + "|" + u.proposition.toLowerCase())).size !== entries.length)
      throw Error("Có hai mục trùng nội dung.");
    const contents = canonical(doc);
    const snapshot = version;
    const hash = await digest(doc);
    if (snapshot !== version) return;
    fileUrl = URL.createObjectURL(new Blob([contents],{type:"application/json"}));
    const link = document.createElement("a");
    link.href=fileUrl; link.download="dap-an-"+doc.sample_sha256.slice(0,12)+".json";
    link.textContent="Tải tệp đáp án";
    link.onclick = () => { changed = false; };
    const code = document.createElement("code"); code.id="reference-digest"; code.textContent=hash;
    const note = document.createElement("p");
    note.textContent="Ghi SHA-256 vào biên bản có ngày trước khi mở kết quả. Gửi riêng tệp cho người chấm.";
    output.replaceChildren(link,note,code);
  } catch (err) { output.textContent=err.message; }
};
