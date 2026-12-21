# Quy trình duyệt dữ liệu fine-tuning

<a id="qwen3"></a>

## Qwen3 8B duyệt từng nhận định

Trên máy lưu nhật ký, chạy `.\scripts\Start-Web.ps1 -HistoryOnly` rồi mở **Gán nhãn → Duyệt bằng chứng cho Qwen3 8B**. Có thể đọc và lưu phiếu khi VM và Ollama đã tắt. Mỗi phiếu khớp một yêu cầu `card_review` với đúng câu, khoảng dòng, mã băm thông điệp, mã băm đầu ra công cụ và nhật ký. Giao diện ẩn quyết định ban đầu của Qwen. Bộ lọc dữ liệu dựa vào mẫu chuỗi, cần người đọc kiểm tra thêm trước khi lưu.

1. Chọn lượt và mã câu. Có thể bắt đầu với lượt PythonStealer 2024 `20261220T142726_7fb6bbe1`. Đọc từng chi tiết của câu, mở hướng dẫn và dữ liệu cú pháp bên dưới trích dẫn.
2. Người đề xuất nhập mã thành viên, chọn mức hỗ trợ, ghi số dòng và lý do ngắn. Chọn “Đủ căn cứ” khi chứng cứ hỗ trợ toàn bộ câu. Nếu còn một chi tiết suy đoán, chỉ rõ phần thiếu. Xác nhận đã kiểm tra dữ liệu rồi chọn **Lưu đề xuất**.
3. Người thứ hai mở cùng lượt trên máy lab, dùng mã riêng và kiểm lại cả nhận định lẫn giải thích. Chọn **Xác nhận bản này** hoặc **Chưa đồng ý**. Nếu cần sửa, chọn **Đề xuất bản sửa**. Mỗi bản sửa cần xác nhận lại. Hệ thống kiểm hai mã khác nhau sau chuẩn hóa. Nhóm chịu trách nhiệm bảo đảm hai người thực sự tham gia.
4. Phiếu đang chờ, bất đồng hoặc bị ẩn đều chưa đủ điều kiện xuất. Kho SQLite lưu các phiên bản ở `private/manual-review/qwen-cards.sqlite3`. Thay đổi đồng thời trên cùng phiếu cần tải lại. [Mã lưu phiếu](review_queue.py)

### Phân tập và xuất dữ liệu

Chốt danh sách họ mẫu và mục đích sử dụng trước khi xem kết quả. Dùng `python -m training.export_reviews --list` trên máy lab để tra tên, SHA-256 và mã lượt. Ghi kế hoạch tại `private/manual-review/qwen-splits.json` theo dạng một đối tượng JSON. Mỗi khóa là SHA-256 đầy đủ của tệp, giá trị gồm `family` viết thường và `split` thuộc `train`, `validation` hoặc `test`. Các biến thể cùng họ phải ở cùng tập. Dùng tệp giữ riêng chưa tham gia sửa bộ lọc để đo khả năng tổng quát. Mốc 20/12 đã được dùng để phát triển.

- Chạy `python -m training.export_reviews` khi mọi tệp trong kế hoạch có phiếu đã duyệt và cả ba tập có dữ liệu. Lệnh kiểm lại nguồn từng phiếu, gộp lời nhắc trùng cùng nguồn và đáp án, dừng khi có mâu thuẫn. [Mã xuất](export_reviews.py)
- Đầu ra cục bộ ở `private/qwen-review-data` gồm ba tệp JSONL và `manifest.json`. Mỗi dòng giữ thông điệp từ nhật ký, tọa độ nguồn và câu trả lời do hai người duyệt. Giữ riêng các tệp này vì có trích đoạn mã.
- Dùng `--new-version` khi đã xuất một lần. Lệnh tạo thư mục mới. Cập nhật `data_dir` trong bản sao cấu hình cho phiên bản mới rồi kiểm lại trước khi train. Mỗi lần kiểm tra cần truy cập các phiếu, nhật ký và kế hoạch gốc còn khớp. [Cấu hình và số liệu](README.md#qwen3)

## Dữ liệu chọn hành động cho cấu hình buổi 4

Corpus chưa có record được nhóm duyệt. Năm mẫu đã tải là tập ứng viên phân tích, không tự trở thành dữ liệu train có nhãn.

## Record JSONL

Mỗi dòng là tình huống chọn action hoặc lập báo cáo có chứng cứ, không phải binary mẫu:

- id: mã duy nhất.
- sample_sha256: SHA256 mẫu đã xác minh trong VM.
- family_id: nhóm family/nguồn dùng chia tập; không đổi tên để lọt kiểm leakage.
- source_evidence: danh sách artifact_sha256, line_start, line_end trỏ chứng cứ tool.
- prompt_messages: system/user messages kết thúc bằng user; đặc trưng đã duyệt và mô tả nhiệm vụ.
- completion: action JSON theo stealer_agent/contracts.py, do người phân tích chỉnh/duyệt.
- review: approved=true, reviewers có ít nhất hai người khác nhau, redacted=true, synthetic=false.

Không có record mẫu giả trong corpus. Unit tests dùng record tổng hợp để thử validator, tách khỏi corpus/experiments và không tính vào số train record.

## Thu thập và duyệt

1. Tool chạy trong VM, lấy đặc trưng/chứng cứ; không đưa binary vào training.
2. TV1/TV2 phân tích độc lập để xác định action/report mục tiêu; không copy nhãn từ SLM chưa kiểm.
3. TV4 đối chiếu, loại claim thiếu căn cứ; unresolved ghi inconclusive khi phù hợp.
4. Che webhook/token/PII trước khi xuất dataset; giữ raw evidence riêng trong VM.
5. Hai reviewer ký trạng thái. Validator kiểm metadata/schema/candidate secrets, không tự xác minh chất lượng nhãn.

## Tách tập

Tạo train.jsonl, validation.jsonl, test.jsonl tại private/training-data. Chia theo sample/family trước khi sinh nhiều record. Mọi record cùng sample/family phải cùng tập, không random từng dòng để cùng file/family xuất hiện cả train/test.

Validator chặn id trùng, sample/family qua tập, prompt trùng qua tập, thiếu review và chuỗi dạng token. Chưa kiểm near-duplicate hoặc contamination từ upstream; nhóm phải nêu giới hạn.

Tỉ lệ dự kiến70/15/15 chỉ dùng khi đủ nhóm độc lập; không ép năm mẫu thành ba tập rồi tuyên bố đủ đánh giá. Công bố số group/file/record thực và lý do chọn quy mô. Chưa có ngưỡng số lượng do GV xác nhận.

Validation chọn hyperparameter; test khóa trước và chỉ dùng sau chốt, không đưa vào Trainer. Bổ sung file sạch, thiếu chứng cứ, lỗi tool và injection để tránh chỉ học kết luận malicious.

## Chia sẻ

Dataset đặc trưng được review/che bí mật có thể đưa Git hoặc Release. Nếu không thể công khai, công bố manifest/hash/protocol và cung cấp bản được phép cho GV. Không tuyên bố tái lập đầy đủ khi dữ liệu chưa cung cấp.
