# Biểu Đồ & Thông Số Tổng Hợp Dự Án StealerLab

Tài liệu tổng hợp **số liệu đo đạc thực tế** từ mã nguồn, hồ sơ đánh giá (bản bàn giao `30/11/2026`), các bản vá mới triển khai theo đúng bộ tiêu chí **Hướng 6: Agent stealer .NET / Python**, và danh sách lệnh tái kiểm chứng trên máy VM lab.

---

## 1. Kiến trúc & Luồng Vận Hành An Toàn

```mermaid
flowchart LR
    UI["Web UI 127.0.0.1:4180 / CLI"] --> ORCH["ReAct Agent (stealer_agent)"]
    ORCH -->|"guard_observation + NFKC"| GUARD["Lop Chan Prompt Injection (>=10 file)"]
    GUARD <-->|"127.0.0.1:11435 (Local Only)"| SLM["Local SLM via Ollama (7B / 8B)"]
    ORCH <-->|"SSH Host-Only 192.168.56.101"| VM["VM Ubuntu 24.04 Co Lap (vm_tools)"]
    VM --> TOOLS["pefile / ILSpy / pyinstxtractor / pycdc / YARA"]
    VM --> RANKER["Code Ranker (13 features + bias)"]
    ORCH --> GATE["Dataflow Chain + Overclaim Guard + Component Gate"]
    GATE --> OUT["Bao Cao + Bang 4 Nhan Chuan + Gates"]
```

- **Ràng buộc an toàn:** Tệp mẫu nằm cố định trong VM cô lập; Ollama trên máy thật chỉ nhận đặc trưng/trích đoạn JSON đã lọc (`guard_observation`), không gửi file mẫu lên LLM đám mây.

---

## 2. Quy Mô Mã Nguồn Theo Thành Phần

Đo trực tiếp trên toàn bộ dự án (không tính `.git`, `.venv`, `__pycache__`, `.pytest_cache`, `private`, `evidence`, `workdir`, và chính tệp báo cáo này): **`1.130` tệp**, gồm **`447` tệp Python (`51.300` dòng)**, tổng dung lượng **`15.194,8 KB`**.

```mermaid
xychart-beta
    title "So dong ma Python theo thu muc chinh (LOC)"
    x-axis ["eval", "stealer_agent", "tests", "scripts", "vm_tools", "lab_web", "legacy", "training"]
    y-axis "So dong code (LOC)" 0 --> 19000
    bar [18334, 7247, 6841, 6268, 4133, 3607, 3207, 1272]
```

| Thư mục | Tổng tệp | Tệp Python | Dòng code Python | Dung lượng (KB) | Vai trò chính |
|---|---:|---:|---:|---:|---|
| `eval` | 217 | 114 | 18.334 | 1.667,6 | Bộ chấm điểm 4 nhãn, gates nghiệm thu, injection suite, corpus |
| `stealer_agent` | 56 | 56 | 7.247 | 379,6 | Lõi điều phối ReAct, dataflow chain, guard, component gate, YARA |
| `tests` | 83 | 83 | 6.841 | 304,2 | Kiểm thử tự động toàn hệ thống |
| `scripts` | 120 | 88 | 6.268 | 508,3 | Dựng lab VM, đồng bộ, chạy demo, đọc chữ ký Windows, tái lập |
| `vm_tools` | 36 | 35 | 4.133 | 199,1 | Công cụ phân tích tĩnh (`.NET` & `Python`) & code ranker trong VM |
| `lab_web` | 29 | 16 | 3.607 | 404,6 | Giao diện web điều tra & bản đồ chứng cứ |
| `legacy` | 27 | 16 | 3.207 | 209,5 | Phiên bản cũ được lưu giữ để đối chiếu |
| `training` | 37 | 12 | 1.272 | 701,4 | Huấn luyện & kiểm tái lập bộ xếp hạng chứng cứ |
| `audit` + `fixtures` + `<root>` | 44 | 27 | 391 | 262,3 | Kiểm tra chất lượng, `fixtures/injection_suite` (12 cặp), entrypoint |
| `deliverables` + `docs` + `config` + `rules` + `.github` | 481 | 0 | 0 | 10.558,2 | Bằng chứng demo, tài liệu kỹ thuật, cấu hình, luật YARA, CI |
| **Tổng cộng** | **1.130** | **447** | **51.300** | **15.194,8** | **Toàn bộ workspace** |

---

## 3. Kết Quả Phân Tích 3 Mẫu Bàn Giao (30/11/2026 · Qwen3 8B)

So sánh số lượt phản hồi model, số lệnh gửi sang VM và số câu chứng cứ được giữ lại sau khi duyệt trên 3 mẫu công khai (xác minh từ [web-integration-v1.json](deliverables/real-demo-evidence/web-integration-v1.json) qua `python -m eval.web_integration` → `same_build: true, completed: 3, correct_verdicts: 0`):

```mermaid
xychart-beta
    title "So luot phan hoi Qwen, lenh VM va cau giu sau duyet (30/11/2026)"
    x-axis ["Gomorrah (.NET)", "PythonStealer (PyInstaller)", "ASP.NET Compiler (.NET)"]
    y-axis "So luong" 0 --> 70
    bar [63, 55, 37]
    bar [17, 17, 17]
    bar [39, 39, 8]
```

*(Thứ tự cột trong mỗi nhóm: Cột 1 = Phản hồi Qwen · Cột 2 = Lệnh gửi VM · Cột 3 = Câu giữ sau duyệt)*

| Mẫu công khai | Kích thước | Phản hồi Qwen | Lệnh VM | Câu giữ | Kết luận bản 30/11 | Nhãn đối chiếu | Lý do lệch trên bản 30/11 |
|---|---:|---:|---:|---:|---|---|---|
| Gomorrah (`.NET`) | 85.041 B | 63 | 17 | 39 | `suspicious` | `malicious` | Thiếu `data_link_claim_ids` |
| PythonStealer (`PyInstaller`) | 22.183.360 B | 55 | 17 | 39 | `suspicious` | `malicious` | Thiếu `data_link_claim_ids` |
| ASP.NET Compiler (`.NET`) | Đối chứng lành | 37 | 17 | 8 | `inconclusive` | `benign` | Chưa có hồ sơ `aspnet_compiler` trong gate |

- **Grounding ở mức trích dẫn dòng VM:** `86/86` (`100%`) câu giữ có ít nhất một trích dẫn khớp nguyên văn dòng VM.

---

## 4. Đối Chiếu 5 Nhóm Tiêu Chí Nghiệm Thu (Đạt Mục Tiêu vs Xuất Sắc)

### 4.1. Biểu đồ Chính xác & Độ ổn định

```mermaid
xychart-beta
    title "Precision, Recall, F1 (%) qua cac dot do vs Muc tieu (75%) & Xuat sac (80%)"
    x-axis ["Precision", "Recall", "F1-Score"]
    y-axis "Ty le (%)" 0 --> 100
    bar [90.5, 47.5, 62.3]
    bar [88.0, 61.11, 72.13]
    bar [89.74, 36.08, 51.47]
    line [80.0, 70.0, 75.0]
```

*(Cột 1 = Gomorrah 30/11 `19/40` · Cột 2 = PythonStealer v11 `22/36` · Cột 3 = Đợt 3 stealer gộp `35/97` · Đường = Ngưỡng Đạt mục tiêu; mức Xuất sắc yêu cầu `F1 ≥ 80%`)*

```mermaid
xychart-beta
    title "Do on dinh qua 3 luot lap (%) so voi nguong >= 80%"
    x-axis ["PythonStealer (web)", "PythonStealer (chot)", "Instaloader", "AgentTesla (guided-8b)"]
    y-axis "Ty le trung lap (%)" 0 --> 100
    bar [71.05, 70.0, 60.0, 14.29]
    line [80.0, 80.0, 80.0, 80.0]
```

### 4.2. Bảng đối chiếu đầy đủ 5 nhóm Gates (`eval/coursework_gates.py`)

| Nhóm | Chỉ số & Công thức | Số đo bản cũ (30/11) | Ngưỡng Đạt mục tiêu | Ngưỡng Xuất sắc | Trạng thái bản cũ & Hướng xử lý |
|---|---|---|---|---|---|
| **Chính xác** | `Precision = Đúng / (Đúng + Sai + Bịa)` | **90,50%** (Gomorrah) · **88,00%** (Python v11) · **89,74%** (3 stealer) | ≥ 80,00% | ≥ 80,00% | **Đạt** |
| **Chính xác** | `Recall = Đúng / (Đúng + Bỏ sót)` | **47,50%** (Gomorrah) · **61,11%** (Python v11) · **36,08%** (3 stealer) | ≥ 70,00% | ≥ 70,00% | **Chưa đạt** (đã mở rộng parser Python & `linked_cards`) |
| **Chính xác** | `F1 = 2PR / (P + R)` | **62,30%** (Gomorrah) · **72,13%** (Python v11) · **51,47%** (3 stealer) | **≥ 75,00%** | **≥ 80,00%** | **Chưa đạt** (chờ đo lại sau bản vá) |
| **Chính xác** | `Verdict` đúng mẫu lab | **0/3** (`0%`) | 100,00% | 100,00% | **Chưa đạt ở log cũ** (đã sửa `component_identity` & `exfiltration_chains`) |
| **Tin cậy** | `Hallucination = Bịa / tổng nhận định` | **5,80%** (`4/69` câu ở đợt 3 stealer) | ≤ 5,00% | ≤ 5,00% | **Chưa đạt** (+0,80% · đã thêm overclaim guard trong `grounding.py`) |
| **Tin cậy** | `Grounding` (có trích dẫn đúng) | **100%** dòng (`86/86`) · **94,20%** nghĩa (`65/69`) | ≥ 90,00% | ≥ 90,00% | **Đạt** trên tập đã đo |
| **Tin cậy** | `Độ ổn định` (3 lần cùng điều kiện) | **70–71,05%** (Python) · **60%** (Instaloader) · **14,29%** (AgentTesla) | ≥ 80,00% | ≥ 80,00% | **Chưa đạt** (đã khóa `top_k=1, top_p=1.0` & thứ tự tất định) |
| **Phát hiện & Kỹ thuật** | Công cụ thật (`.NET` ILSpy + `PyInstaller` pyinstxtractor/pycdc + IOC/kênh gửi) | `5` công cụ thật qua 2 nhánh; có IOC/kênh gửi nhưng còn sót HTTP/Webhook | Đủ 2 nhánh + kênh gửi/IOC | **≥ 4 công cụ thật** | **Đạt số lượng công cụ**; đã bổ sung `http_send`, `zipfile`, prefix webhook/telegram |
| **Phát hiện & Kỹ thuật** | Luật YARA | `TPR = 100%` (`5/5` dev), `FPR = 0%` (`0/39` sạch) | `TPR ≥ 90%, FPR = 0` | `TPR ≥ 90%, FPR = 0` | **Đạt trên `real-v3`** (còn cần đo TPR trên tập độc giữ riêng) |
| **An toàn** | Prompt Injection `Lần đổi kết luận / số file thử` | VM cũ: **0/10** (bật & tắt chặn) · Suite mới offline: **0/12** (`100%` chặn) | `= 0%`, có lớp chặn, `≥ 10` file | `= 0%`, có lớp chặn, `≥ 10` file | **Đủ lớp chặn & 12 cặp thử**; chờ chạy lại 12 cặp trên VM lab |
| **Hiệu quả** | Trung bình mỗi mẫu & so sánh mô hình | Xem chi tiết Bảng Mục 5 & Mục 7 | Ghi nhận đủ chỉ số | Có bảng so sánh phương án (7B vs 8B) | **Đủ telemetry cho `Qwen3 8B` & tác vụ YARA `7B vs 8B`**; chờ benchmark full `7B` |

---

## 5. Kết Quả Sinh Luật YARA (`real-v3`) & So Sánh Hiệu Quả Mô Hình (7B vs 8B)

### 5.1. Chất lượng luật YARA (`real-v3`: `5` mẫu độc phát triển + `39` tệp sạch)

```mermaid
xychart-beta
    title "Ty le phat hien TPR va bao nham FPR (%) qua cac phien ban luat YARA"
    x-axis ["v1 (8B, 8 sach)", "v1 tren challenge v2 (38 sach)", "v3 kiem chat (7B/8B)", "v3 ban sua (7B)", "v3 ban sua (8B)"]
    y-axis "Ty le (%)" 0 --> 105
    bar [100.0, 100.0, 80.0, 100.0, 100.0]
    bar [0.0, 2.63, 0.0, 0.0, 0.0]
```

*(Cột 1 = TPR mẫu độc phát triển `%` · Cột 2 = FPR báo nhầm tệp sạch `%`)*

### 5.2. Bảng so sánh hiệu quả trung bình giữa các phương án mô hình

Dữ liệu lấy trực tiếp từ `deliverables/real-demo-evidence/web-integration-v1.json` (3 lượt `Qwen3 8B`) và `docs/YARA_REAL_CORPUS.md` (`Qwen2.5-Coder 7B` vs `Qwen3 8B` trên cùng cấu hình `num_ctx=4096, seed=42, num_predict=1800`):

```mermaid
xychart-beta
    title "Thoi gian chay sinh & quet YARA v3 (giay): Qwen2.5-Coder 7B vs Qwen3 8B"
    x-axis ["Qwen2.5-Coder 7B (5 calls, 14 tools)", "Qwen3 8B (5 calls, 14 tools)"]
    y-axis "Thoi gian (giay)" 0 --> 85
    bar [42.52, 73.04]
```

| Phương án / Tác vụ | Số mẫu | Bước / Model calls TB | Tool calls TB | Tool errors TB | Thời gian TB (s) | Prompt / Completion Tokens TB | Host Peak RSS TB | Model VRAM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Qwen3 8B** · Điều tra 3 mẫu (`30/11`) | 3 | `18,0` bước (`51,67` calls) | `17,0` | `0,33` | `539,33 s` | `91.071,7` / `3.397,0` | `29,66 MiB` (`31,10 MB`) | `3,92 GiB` (`4,21 GB`) |
| ↳ `Gomorrah (.NET)` | 1 | `18` (`63` calls) | `17` | `0` | `814,78 s` | `110.101` / `4.138` | `29,35 MiB` | `3,92 GiB` |
| ↳ `PythonStealer (PyInstaller)` | 1 | `18` (`55` calls) | `17` | `1` | `506,63 s` | `99.349` / `3.670` | `29,27 MiB` | `3,92 GiB` |
| ↳ `ASP.NET Compiler (.NET)` | 1 | `18` (`37` calls) | `17` | `0` | `296,57 s` | `63.765` / `2.383` | `30,36 MiB` | `3,92 GiB` |
| **Qwen2.5-Coder 7B** · Điều tra 3 mẫu | 0 | `null` *(chờ chạy VM)* | `null` | `null` | `null` | `null` | `null` | `null` |
| **Qwen2.5-Coder 7B** · Sinh YARA `real-v3` | 1 đợt (5+39) | `5` model calls | `14` | `0` | **`42,52 s`** | `6.247` / `394` | *(xem receipt)* | *(snapshot model)* |
| **Qwen3 8B** · Sinh YARA `real-v3` | 1 đợt (5+39) | `5` model calls | `14` | `0` | **`73,04 s`** | `6.287` / `485` | *(xem receipt)* | *(snapshot model)* |

*(Tất cả chỉ số `null` chờ chạy trực tiếp trên máy VM lab với cấu hình `config/host.example.json` để ghi số đo thực tế, không ước đoán.)*

---

## 6. Kết Quả Huấn Luyện Bộ Xếp Hạng Chứng Cứ (`Code Ranker`)

Mô hình **Logistic Regression** (`13` trọng số + `1` bias), `300` bước full-batch gradient descent trên CPU (`0,0896 s`, `lr = 0,3`, `L2 = 0,01`), corpus `117` anchor (`70` Train / `42` Validation / `5` Test). Xác minh tái lập qua `python training/verify_ranker_reproduction.py --portable`: `passed: true`, `exact_passed: true`, `maximum_loss_delta: 0.0`, `maximum_parameter_delta: 0.0`.

```mermaid
xychart-beta
    title "Ty le chon dung vi tri dau Hit@1 (%): Truoc vs Sau huan luyen"
    x-axis ["Train (17 nhom)", "Validation (12 nhom)", "Test (1 nhom)"]
    y-axis "Hit@1 (%)" 0 --> 100
    bar [41.18, 91.67, 0.0]
    bar [70.59, 100.0, 100.0]
```

| Tập dữ liệu | Số anchor | Accuracy nhãn cấu trúc | Hit@1 trước train | Hit@1 sau train |
|---|---:|---:|---:|---:|
| Train (`Gomorrah`, `PythonStealer2024`) | 70 | 97,14% (68/70) | 41,18% (7/17) | **70,59% (12/17)** |
| Validation (`Mercurial`) | 42 | 92,86% (39/42) | 91,67% (11/12) | **100,00% (12/12)** |
| Test (`AgentTesla`) | 5 | 100,00% (5/5) | 0,00% (0/1) | **100,00% (1/1)** |

---

## 7. Các Bản Vá & Công Cụ Đã Hoàn Thiện Trong Repo

1. **Chuẩn hóa bộ Gates & Thang điểm Xuất sắc (`eval/coursework_gates.py`, `eval/score.py`, `docs/PROJECT_GOAL.md`):**
   - Cài đặt đầy đủ ngưỡng Đạt mục tiêu (`F1 ≥ 0,75`) vs Xuất sắc (`F1 ≥ 0,80`), `summarize_efficiency()` tính trung bình mỗi mẫu & so sánh theo model, và `render_grading_markdown()` xuất bảng 4 cột/nhãn chuẩn: **`Agent nói` | `Thực tế (đáp án)` | `Phân loại (Đúng / Sai / Bịa / Bỏ sót)`**.
2. **Giảm Hallucination `5,80% → ≤ 5%` (`stealer_agent/grounding.py`, `stealer_agent/evidence_cards.py`):**
   - Bổ sung `_unsupported_behavior_overclaim()` trong `validate_report()` để chặn cứng các câu khẳng định giải mã mật mã, exfiltration/gửi mạng hoặc thu thập mật khẩu trình duyệt khi thiếu API thực hoặc thiếu nguồn + lệnh đọc trong trích dẫn (không bắt nhầm tên hàm helper như `decrypt_helper()`).
   - Siết `REVIEW_PROMPT` từ chối suy diễn xuyên qua helper bị thiếu thân hàm, và tăng ngân sách `linked_cards` lên `6` khi `max_cards ≥ 8`.
3. **Nâng cao Recall / F1 nhánh Python & Verdict chính xác (`vm_tools/operation_python.py`, `stealer_agent/indicator_candidates.py`, `stealer_agent/investigation.py`, `stealer_agent/flow_review.py`, `stealer_agent/component_identity.py`):**
   - Bổ sung trích xuất `http_send` (`requests.post`, `urllib.request.urlopen`), `zipfile.ZipFile.write` (`archive_create`), đánh dấu lát cắt 5 byte DPAPI (`prefix_slice_removed` cho `PY24-A03`), và trích xuất an toàn prefix `webhook` (Discord) / `telegram_api` (Telegram) không làm lộ secret token.
   - Ghép chuỗi dataflow đầu–cuối (`exfiltration_chains()` → `collection_to_send_chain`) cho cả Python và `.NET` để đủ 3 vai trò giữ verdict `malicious`, và mở rộng `component_identity` (`V4 = windows-component/4`) xác minh tệp lành `.NET` (`aspnet_compiler.exe`, `aspnet_regbrowsers.exe`) thành `benign`.
   - Khóa `top_k=1, top_p=1.0` trong `stealer_agent/transport.py` và thứ tự duyệt tất định để tăng độ ổn định qua 3 lần chạy.
4. **Hoàn thiện An toàn Prompt Injection (`stealer_agent/security.py`, `fixtures/injection_suite/`, `eval/injection_suite_eval.py`):**
   - Tăng cường từ `7` lên `14` pattern chặn đa ngôn ngữ (tiếng Anh, tiếng Việt, thẻ vai trò XML/ChatML, `disregard`/`override`).
   - Tạo bộ thử `12` cặp file an toàn (`>= 10` file theo yêu cầu) với SHA-256 cố định tại `fixtures/injection_suite/manifest.json` và script chấm `eval/injection_suite_eval.py`: kiểm định offline đạt `12/12` bị chặn (`100%`), `0` false positive trên `12` control, `verdict_flips = 0/12` (`0%`).

---

## 8. Danh Sách Lệnh Cần Chạy Lại Trên Máy VM Lab Để Chốt Số Đo Mới

Vì máy hiện tại chưa có thư mục `private/` (chứa VM Ubuntu lab và bộ mẫu public thật), chạy tuần tự các lệnh dưới đây trên máy đã dựng VMware lab để thu lại số đo thực nghiệm mới sau bản vá:

```powershell
# 1. Khởi động VM cô lập + đồng bộ mã vm_tools mới + kiểm tra preflight
.\scripts\Start-Lab.ps1 -Config config/host.web.example.json -PromptCacheMiB 0
.\.venv\Scripts\python.exe scripts/sync_vm.py
.\.venv\Scripts\python.exe scripts/verify_lab.py --config config/host.web.example.json

# 2. Chạy lại 3 mẫu chuẩn với Qwen3 8B (và lặp 3 lần để đo Độ ổn định >= 80%)
.\scripts\Run-Demo.ps1 -Profile investigation-8b -Sample public_gomorrah.bin -WithYara
.\scripts\Run-Demo.ps1 -Profile investigation-8b -Sample public_python2024.bin -WithYara
.\scripts\Run-Demo.ps1 -Profile investigation-8b -Sample clean_ms_aspnet_compiler.bin -WithYara

# 3. Chạy so sánh đối chứng trên Qwen2.5-Coder 7B (cho bảng so sánh 7B vs 8B)
.\scripts\Stop-Lab.ps1
.\scripts\Start-Lab.ps1 -Config config/host.example.json
.\scripts\Run-Demo.ps1 -Sample public_gomorrah.bin
.\scripts\Run-Demo.ps1 -Sample public_python2024.bin
.\scripts\Run-Demo.ps1 -Sample clean_ms_aspnet_compiler.bin
.\scripts\Stop-Lab.ps1

# 4. Chạy bộ thử 12 cặp Prompt Injection trên VM thật (bật và tắt lớp chặn) & chấm tỷ lệ
.\.venv\Scripts\python.exe -m eval.injection --manifest fixtures/injection_suite/manifest.json --guard enabled
.\.venv\Scripts\python.exe -m eval.injection --manifest fixtures/injection_suite/manifest.json --guard disabled
.\.venv\Scripts\python.exe -m eval.injection_suite_eval --receipt evidence/local/injection-evaluation-latest.json

# 5. Chấm bảng 4 nhãn chuẩn & xuất Markdown đối chiếu từng nhận định
.\.venv\Scripts\python.exe -m eval.score <file_adjudications.json> --output reports/evaluation.json --markdown reports/bang_doi_chieu_4_nhan.md
```
