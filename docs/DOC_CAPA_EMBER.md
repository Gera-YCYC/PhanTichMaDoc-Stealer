# Qwen phân loại được gì khi chỉ thấy báo cáo capa của một tệp .NET?

Đây là phép đo một bước của sản phẩm. Capa đã đọc tệp và xuất danh sách khả năng tĩnh. Qwen cục bộ nhận tối đa tám mục từ danh sách đó rồi chọn verdict và dẫn ID. Nhãn lành hoặc stealer để chấm được lấy từ bộ dữ liệu EMBER2024 của Joyce và cộng sự. Trong demo điều tra chính, VM của nhóm tự đọc mẫu và agent có thể yêu cầu công cụ tìm thêm bằng chứng. [Bộ dữ liệu và mô tả capa ở phiên bản đã dùng](https://huggingface.co/datasets/joyce8/EMBER2024/blob/3d23efef7c0f0b702c5024400cfff4c3744a3832/README.md) · [Luồng điều tra trong VM](WEB_DIEU_TRA.md)

## Lần đầu lấy một dòng theo SHA

Danh sách 20 tệp đầu tiên và trọng số đã có trên Git trước khi gửi câu hỏi đầu tiên. Cả hai cách chọn đặc trưng cùng có **0/20 verdict đúng**, Qwen bỏ ngỏ cả 20 tệp ở mỗi nhánh. Ở mỗi nhánh, 6/20 câu trả lời dẫn ít nhất một ID. [Commit khóa danh sách lần đầu](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer/commit/0fd77656a9be88b6f197b8e8758a62b8597a17ff) · [40 lượt đã ghi nhận](../deliverables/real-demo-evidence/ember-capa-study.json)

| Quyết định | Cách tái lập |
|---|---|
| Đầu vào | Hai gói JSONL đặc trưng .NET của EMBER2024. Khóa phiên bản, dung lượng và SHA-256 cho cả hai ZIP. |
| Nhãn | Lành khi nhãn nguồn bằng 0. Stealer khi nhãn nguồn bằng 1 và danh sách hành vi chứa đúng `stealer` hoặc `passwordstealer`. Đây là nhãn cấp tệp của bộ dữ liệu. |
| Học | Lấy tám tuần đầu của tập train, bỏ các SHA từng có trong tập dự án đã liệt kê. Mỗi SHA chỉ tính một lần. |
| Chấm | Tuần 54 đến 63 của tập test. Mỗi tuần lấy SHA nhỏ nhất theo thứ tự từ điển ở mỗi lớp sau khi loại trùng. Tổng cộng 10 lành và 10 stealer. Tuần 52 dùng xem cấu trúc trước khi chốt nên nằm ngoài tập chấm. |
| Bản ghi lặp | Giữ dòng vật lý đầu tiên của một SHA trong phạm vi đang đọc, kể cả khi dòng đó thiếu đặc trưng. Lưu tên thành viên ZIP, số dòng đánh từ 1 và SHA-256 của dòng nguyên bản, gồm cả ký tự xuống dòng. |
| Qwen nhìn thấy | Số đặc trưng đủ điều kiện và các bộ ba ID, tên khả năng, namespace. Tên họ, SHA, nhãn lớp, thẻ hành vi và tỷ lệ phát hiện của phần mềm bảo mật nằm ngoài yêu cầu gửi model. |

Chọn tệp theo tuần và SHA giúp tái lập thí nghiệm. Hai lớp được lấy với số lượng bằng nhau. Tỷ lệ này do thiết kế phép đo và không thể dùng để ước tính tỷ lệ stealer ngoài thực tế. Chưa kiểm sự trùng lặp theo họ mã độc hoặc với dữ liệu tiền huấn luyện của Qwen. [Kế hoạch chấm và danh sách SHA cần loại](../eval/corpora/ember-capa-plan.json)

### Sai lệch do cách đọc dữ liệu

Đối chiếu ZIP gốc cho thấy mỗi SHA của tập đầu có hai dòng và cùng nhãn lớp. Với cả 10 stealer, danh sách capa ở dòng đầu rỗng. Dòng thứ hai có từ 5 đến 58 khả năng đủ điều kiện. Với 10 tệp lành, dòng sau không bổ sung khả năng nào. Ở tập train ban đầu, cả 270 trọng số được giữ đều có bộ đếm stealer bằng 0. Vì vậy, số điểm lần đầu phản ánh cả lỗi chọn dòng của nhóm. Tập hiện có đủ thông tin để kiểm lại phát hiện này bằng SHA của từng dòng. [Đối chiếu 20 SHA với mọi dòng nguồn](../training/experiments/ember-capa-merged/first-cohort-source-audit.json)

### Sửa bộ đọc, khóa 20 tệp khác để kiểm

Script gộp các dòng cùng SHA trong từng tuần, kiểm nhãn lớp nhất quán rồi lấy hợp các cặp namespace và capability có thật. Mỗi cặp chỉ được tính một lần trên một tệp. Sau khi gộp, gán ID liên tiếp cho Qwen; người chấm vẫn tra được dòng JSONL và vị trí capa gốc cho từng ID. Trên cùng tám tuần huấn luyện, 13.385/20.000 tệp lành và 615/633 stealer có đặc trưng đủ điều kiện. Bộ xếp hạng mới có 294 trọng số. [Mã gộp và train](../training/merge_capa_rows.py) · [Trọng số và số đếm theo lớp](../training/experiments/ember-capa-merged/model.json)

Tập kiểm thứ hai giữ quy tắc một SHA nhỏ nhất mỗi lớp, mỗi tuần, sau khi loại toàn bộ 20 SHA lần đầu. Đã chốt tập và trọng số trên Git trước khi chạy Qwen trên những tệp này. Hai tập gồm các tệp khác nhau trong cùng mười tuần; chỉ so tác động của xếp hạng giữa hai nhánh trên cùng một tập. [Commit khóa tập thứ hai](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer/commit/526ec4c7912b05b8aa533c98408d7ddb8b8a5b00) · [Danh sách tệp và nguồn của từng đặc trưng](../training/experiments/ember-capa-merged/cohort.json)

## Kết quả trên 20 tệp sau khi gộp

Trên tập thứ hai, sau khi gộp nguồn, 16/20 tệp có ít nhất một đặc trưng đủ điều kiện. Bảng sau giữ đủ 20 tệp trong mẫu số ở cả hai nhánh. [40 phản hồi gốc và mã băm yêu cầu](../deliverables/real-demo-evidence/ember-capa-merged-study.json)

| Kết quả trên cùng 20 tệp mới | Thứ tự nguồn | Xếp hạng đã train |
|---|---:|---:|
| Verdict lành/độc đúng có dẫn ID | 0/20 | 0/20 |
| Trả lời có ít nhất một ID hợp lệ | 9/20 | 15/20 |
| Stealer nhận `suspicious` | 3/10 | 3/10 |
| Tệp lành nhận `suspicious` | 0/10 | 2/10 |
| Verdict `inconclusive` | 17/20 | 15/20 |

Xếp hạng làm thay đổi danh sách hoặc thứ tự đầu vào trên 14/20 tệp. Sáu tệp có thêm trích dẫn, đồng thời hai tệp lành chuyển sang mức đáng ngờ. Vì không tệp nào nhận được kết luận dứt khoát đúng, phép thử chưa cho thấy cải thiện về verdict. Bảng nguồn cho phép kiểm trực tiếp từng vị trí được dẫn. Khâu tiếp theo của agent là điều tra những câu hỏi mà danh sách khả năng tĩnh còn bỏ ngỏ, chẳng hạn giá trị đọc có thực sự được dùng làm đối số gửi. Đo sự cải thiện đó cần lượt VM và đáp án độc lập cho chính đường nối.

## Phần nhóm train

Mỗi khả năng capa được tính một lần cho mỗi tệp. Gọi `m`, `b` là số tệp stealer và lành chứa khả năng đó. `M`, `B` là tổng tệp huấn luyện của hai lớp. Với `m + b ≥ 5`, chương trình học trọng số `log2(((m+1)/(M+2))/((b+1)/(B+2)))`. Thứ tự mới ưu tiên trị tuyệt đối lớn, nên một khả năng thường gặp ở lớp lành cũng có thể được chọn. Khi bằng điểm, thuật toán giữ thứ tự trong dữ liệu nguồn. Trọng số được dùng để chọn bằng chứng. Qwen3 8B sử dụng nguyên trọng số đã tải. [Mã huấn luyện](../training/train_capa_ranker.py) · [Mã chiếu đặc trưng và câu hỏi](../stealer_agent/capa_triage.py)

Với mỗi tệp, nhánh `source` lấy tối đa tám mục đầu. Nhánh `ranked` lấy tối đa tám mục sau xếp hạng. Cả hai nhận cùng lời nhắc, schema trích dẫn, ngân sách và tham số model. Luân phiên nhánh chạy trước qua từng tệp. Giữ phản hồi đầu tiên, kể cả lỗi và bỏ ngỏ. Verdict đúng chỉ được tính khi trùng nhãn nguồn và dẫn ít nhất một ID hợp lệ từ chính yêu cầu đó. Phép chấm xác nhận ID tồn tại. Việc ID đó có đủ sức chứng minh hành vi cần người phân tích đối chiếu thêm. [Mã chấm và lưu nhật ký](../eval/ember_capa_study.py)

## Kiểm tra trên máy nhóm

1. Từ thư mục dự án đã cài môi trường Python, chạy `.\.venv\Scripts\python.exe -m eval.ember_capa_study --merged`. Bỏ `--merged` để chấm lại lần đầu. Lệnh tính lại điểm từ cohort, trọng số và phản hồi lưu trong Git. Trên web, mở **Đánh giá → EMBER2024 · .NET gộp theo SHA** hoặc **EMBER2024 · .NET lấy dòng đầu**. Chọn SHA và mở từng nhánh để so JSON Qwen trả với đúng vị trí capa trong dòng nguồn.
2. Để kiểm cả nguồn huấn luyện, đặt hai gói đặc trưng vào `private/ember-features` bằng các lệnh bên dưới. Cần khoảng 1,16 GB dung lượng tải. Script kiểm cả dung lượng và mã băm trước khi đọc, rồi tái tạo trọng số, cohort và đối chiếu từng bản ghi với bản trong Git.
3. Để lặp suy luận trên máy có đúng model dự án, chạy nhóm lệnh cuối. Mỗi tên lần lặp có nhật ký riêng, nên khi khởi động lại cùng tên, chương trình giữ những yêu cầu đã gửi. Lần lặp có thể cho thời gian hoặc câu trả lời khác lần đã công bố.

```powershell
$revision = '3d23efef7c0f0b702c5024400cfff4c3744a3832'
$dataset = "https://huggingface.co/datasets/joyce8/EMBER2024/resolve/$revision"
New-Item -ItemType Directory -Force private/ember-features | Out-Null
foreach ($file in 'Dot_Net_train.zip','Dot_Net_test.zip') {
    curl.exe --fail --location --retry 3 --continue-at - --output "private/ember-features/$file" "$dataset/$file"
    if ($LASTEXITCODE) { throw "Lỗi tải $file" }
}
.\.venv\Scripts\python.exe training/train_capa_ranker.py --verify
.\.venv\Scripts\python.exe -m training.merge_capa_rows --verify --audit-first
.\.venv\Scripts\python.exe -m training.merge_capa_rows --verify
```

```powershell
.\scripts\Start-LocalModel.ps1 -PromptCacheMiB 0
try {
    .\.venv\Scripts\python.exe -m eval.ember_capa_study --merged --repeat nhom-lan-1 --run --collect
    if ($LASTEXITCODE) { throw 'Lượt lặp gặp lỗi' }
} finally {
    .\scripts\Stop-LocalModel.ps1
}
```

Phép đo này dùng đặc trưng bên thứ ba đã công bố, nên chỉ cần máy thật chạy Ollama. Mốc buổi 4 và verdict phân tích từ tệp của đồ án dùng chế độ **Chạy điều tra** với VM cô lập. Số liệu EMBER được báo cáo riêng với F1 của IOC/ATT&CK, đường truyền dữ liệu và TPR/FPR của luật YARA. [Hướng dẫn máy nhóm](TEAM_SETUP.md)
