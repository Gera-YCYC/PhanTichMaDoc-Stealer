# Qwen phân loại được gì khi chỉ thấy báo cáo capa của một tệp .NET?

Đây là phép đo một bước của sản phẩm. Capa đã đọc tệp và xuất danh sách khả năng tĩnh. Qwen cục bộ nhận tối đa tám mục từ danh sách đó rồi chọn verdict và dẫn ID. Nhãn lành hoặc stealer để chấm được lấy từ bộ dữ liệu EMBER2024 của Joyce và cộng sự. Trong demo điều tra chính, VM của nhóm tự đọc mẫu và agent có thể yêu cầu công cụ tìm thêm bằng chứng. [Bộ dữ liệu và mô tả capa ở phiên bản đã dùng](https://huggingface.co/datasets/joyce8/EMBER2024/blob/3d23efef7c0f0b702c5024400cfff4c3744a3832/README.md) · [Luồng điều tra trong VM](WEB_DIEU_TRA.md)

## Cách chọn tệp trước khi hỏi model

| Quyết định | Cách tái lập |
|---|---|
| Đầu vào | Hai gói JSONL đặc trưng .NET của EMBER2024. Khóa phiên bản, dung lượng và SHA-256 cho cả hai ZIP. |
| Nhãn | Lành khi nhãn nguồn bằng 0. Stealer khi nhãn nguồn bằng 1 và danh sách hành vi chứa đúng `stealer` hoặc `passwordstealer`. Đây là nhãn cấp tệp của bộ dữ liệu. |
| Học | Lấy tám tuần đầu của tập train, bỏ các SHA từng có trong tập dự án đã liệt kê. Mỗi SHA chỉ tính một lần. |
| Chấm | Tuần 54 đến 63 của tập test. Mỗi tuần lấy SHA nhỏ nhất theo thứ tự từ điển ở mỗi lớp sau khi loại trùng. Tổng cộng 10 lành và 10 stealer. Tuần 52 dùng xem cấu trúc trước khi chốt nên nằm ngoài tập chấm. |
| Bản ghi lặp | Giữ dòng vật lý đầu tiên của một SHA trong phạm vi đang đọc, kể cả khi dòng đó thiếu đặc trưng. Lưu tên thành viên ZIP, số dòng đánh từ 1 và SHA-256 của dòng nguyên bản, gồm cả ký tự xuống dòng. |
| Qwen nhìn thấy | Số đặc trưng đủ điều kiện và các bộ ba ID, tên khả năng, namespace. Tên họ, SHA, nhãn lớp, thẻ hành vi và tỷ lệ phát hiện của phần mềm bảo mật nằm ngoài yêu cầu gửi model. |

Chọn tệp theo tuần và SHA giúp tái lập thí nghiệm. Hai lớp được lấy với số lượng bằng nhau. Tỷ lệ này do thiết kế phép đo và không thể dùng để ước tính tỷ lệ stealer ngoài thực tế. Chưa kiểm sự trùng lặp theo họ mã độc hoặc với dữ liệu tiền huấn luyện của Qwen. [Kế hoạch chấm và danh sách SHA cần loại](../eval/corpora/ember-capa-plan.json)

## Phần nhóm train

Mỗi khả năng capa được tính một lần cho mỗi tệp. Gọi `m`, `b` là số tệp stealer và lành chứa khả năng đó. `M`, `B` là tổng tệp huấn luyện của hai lớp. Với `m + b ≥ 5`, chương trình học trọng số `log2(((m+1)/(M+2))/((b+1)/(B+2)))`. Thứ tự mới ưu tiên trị tuyệt đối lớn, nên một khả năng thường gặp ở lớp lành cũng có thể được chọn. Khi bằng điểm, thuật toán giữ thứ tự trong dữ liệu nguồn. Trọng số được dùng để chọn bằng chứng. Qwen3 8B sử dụng nguyên trọng số đã tải. [Mã huấn luyện](../training/train_capa_ranker.py) · [Mã chiếu đặc trưng và câu hỏi](../stealer_agent/capa_triage.py)

Với mỗi tệp, nhánh `source` lấy tối đa tám mục đầu. Nhánh `ranked` lấy tối đa tám mục sau xếp hạng. Cả hai nhận cùng lời nhắc, schema trích dẫn, ngân sách và tham số model. Luân phiên nhánh chạy trước qua từng tệp. Giữ phản hồi đầu tiên, kể cả lỗi và bỏ ngỏ. Verdict đúng chỉ được tính khi trùng nhãn nguồn và dẫn ít nhất một ID hợp lệ từ chính yêu cầu đó. Phép chấm xác nhận ID tồn tại. Việc ID đó có đủ sức chứng minh hành vi cần người phân tích đối chiếu thêm. [Mã chấm và lưu nhật ký](../eval/ember_capa_study.py)

## Kiểm tra trên máy nhóm

1. Từ thư mục dự án đã cài môi trường Python, chạy `.\.venv\Scripts\python.exe -m eval.ember_capa_study`. Lệnh tính lại điểm từ cohort, trọng số và phản hồi lưu trong Git. Có thể xem từng tệp qua **Đánh giá → EMBER2024 · tập .NET giữ riêng**.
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
```

```powershell
.\scripts\Start-LocalModel.ps1 -PromptCacheMiB 0
try {
    .\.venv\Scripts\python.exe -m eval.ember_capa_study --repeat nhom-lan-1 --run --collect
    if ($LASTEXITCODE) { throw 'Lượt lặp gặp lỗi' }
} finally {
    .\scripts\Stop-LocalModel.ps1
}
```

Phép đo này dùng đặc trưng bên thứ ba đã công bố, nên chỉ cần máy thật chạy Ollama. Mốc buổi 4 và verdict phân tích từ tệp của đồ án dùng chế độ **Chạy điều tra** với VM cô lập. Số liệu EMBER được báo cáo riêng với F1 của IOC/ATT&CK, đường truyền dữ liệu và TPR/FPR của luật YARA. [Hướng dẫn máy nhóm](TEAM_SETUP.md)
