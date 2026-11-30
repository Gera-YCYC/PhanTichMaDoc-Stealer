# Ba mẫu qua cùng một bản agent

Để kiểm mốc buổi 6, nhóm dùng một stealer .NET, một stealer PyInstaller và một tệp .NET lành. Cả ba lượt qua web đều hoàn tất và có nhật ký VM. **Verdict đúng 0/3** khi đối chiếu nghiêm với nhãn theo SHA-256. Có thể xem bảng và mở từng nhật ký từ **Đánh giá → Ba mẫu chạy cùng bản agent**.

| Tệp | Mã lượt | Phản hồi Qwen / lệnh VM | Câu giữ / loại | Thời gian | Verdict / nhãn |
|---|---|---:|---:|---:|---|
| Gomorrah (.NET) | `20261130T130924_4faf105f` | 63 / 17 | 39 / 1 | 814,8 giây | suspicious / malicious |
| PythonStealer (PyInstaller) | `20261130T135603_e05facf1` | 55 / 17 | 39 / 3 | 506,6 giây | suspicious / malicious |
| ASP.NET Compiler (.NET) | `20261130T140440_24320ee6` | 37 / 17 | 8 / 0 | 296,6 giây | inconclusive / benign |

Ở lượt PyInstaller, xem sự kiện 20. Lời gọi `decompile_python` trả lỗi. Nhật ký ghi agent tiếp tục từ phần tháo gói, disassembly và giải mã literal trong VM. Chuỗi có bốn công cụ phân tích thành công khác nhau. Hai lượt .NET đều dùng pefile và ILSpy. Các lượt đều có 18 bước ReAct. Bảng trên web còn hiển thị số lỗi, token vào/ra, RAM đỉnh của tiến trình agent, VRAM của model ở cuối lượt và chi phí API.

## Từ chứng cứ đến kết luận

Tất cả 86 câu được giữ (39 + 39 + 8) đều có ít nhất một trích dẫn khớp nguyên văn dòng công cụ trả trong VM. Riêng lượt Python có bốn đoạn trích chỉ khớp bản đã xử lý để đưa cho model. Việc chấm từng mệnh đề còn phụ thuộc vào ý nghĩa của đoạn trích. Ở cả hai stealer, agent giữ được căn cứ cho thao tác đọc và gửi nhưng chưa chỉ ra dữ liệu đã đọc đi vào đối số gửi. Trên trình biên dịch ASP.NET, báo cáo bỏ ngỏ verdict. [Cách chấm từng mệnh đề trên Gomorrah](CHAM_GOMORRAH.md)

Sau mỗi báo cáo, VM quét tệp bằng cùng bộ luật YARA đã khóa. Hai mẫu stealer khớp luật, tệp lành không khớp. Hai mẫu dương từng được dùng để phát triển luật, tệp lành cũng đã được kiểm trước. Phép quét cho thấy hành vi của bản luật hiện tại trên ba tệp đã biết. Đo khả năng phát hiện mẫu mới cần dùng tệp giữ riêng. [Corpus và nguồn gốc luật](YARA_REAL_CORPUS.md)

## Điều kiện so sánh

Lượt Gomorrah là mốc đã có. Sau mốc này nhóm chốt thứ tự PythonStealer rồi ASP.NET Compiler và lấy lần thử đầu tiên của từng SHA-256. Bộ kiểm đối chiếu ba hash-chain, báo cáo cuối, mã nguồn agent và công cụ, Qwen3 8B, cấu hình và xác nhận VM cô lập. Hai trường cấu hình phụ thuộc vào tệp là hash đầu vào và loại dữ liệu đăng ký. Mẫu dùng mã trung tính trong yêu cầu gửi model. Ba hash đầu vào khác nhau. Độ ổn định ba lần trên cùng một tệp là phép đo riêng. [Điều kiện chọn lượt](../eval/corpora/web-integration-v1.json) · [Biên nhận](../deliverables/real-demo-evidence/web-integration-v1.json)

Trong môi trường Python của dự án, chạy `python -m eval.web_integration` để kiểm bảng đã công bố. Trên máy lab có ba nhật ký riêng, thêm `--verify-private` để tính lại từ kết quả VM. Để tự tạo lượt mới trên Windows đã dựng lab, chạy `.\scripts\Start-Web.ps1`, mở địa chỉ web script in ra, chọn tệp và bấm **Chạy điều tra**. Mở **Lịch sử** theo mã lượt mới. Khi dùng kho Ollama ở ổ khác, truyền `-ModelDirectory` và đường dẫn đến kho. [Cài lần đầu và chọn kho model](TEAM_SETUP.md)
