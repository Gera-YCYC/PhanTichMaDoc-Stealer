# Bộ xếp hạng có đưa người phân tích đến đúng lời gọi hàm?

Trong StealerLab, Qwen chọn công cụ và từ khóa. Khi nhiều dòng cùng khớp một từ khóa, bộ xếp hạng trong VM sắp thứ tự các vị trí để công cụ trả về tối đa hai đoạn mã. Nhóm huấn luyện thành phần này bằng hồi quy logistic trên CPU. Trọng số Qwen3 8B vẫn là trọng số do nhà phát hành cung cấp.

## Trình diễn trên web

1. Trên máy Windows đã cài lab, mở PowerShell ở gốc repo và chạy `.\scripts\Start-Web.ps1`. Vào `http://127.0.0.1:4180` và mở **Gán nhãn**. Phần train dùng được cả trước khi chọn một lượt phân tích.
2. Bấm **Train lại 300 bước trên CPU**. Server khởi tạo trọng số từ 0 và chạy tối ưu trên tập train. Khi xong, web hiện loss, thời gian và thư mục `private/web-ranker-demo/<mã lượt>/`. Mở `loss.json` để xem 301 giá trị, gồm điểm khởi tạo. `candidate.json` chứa trọng số, `receipt.json` chứa hash dữ liệu, mã train, trọng số và điểm kiểm tra.
3. Mở **Đối chiếu dòng xếp đầu với mã nguồn**, chọn **system-version → TryParse**. So dòng 356 do bản đang dùng xếp đầu và dòng 347 do bản mới xếp đầu với lời gọi thật ở dòng 387. Cả hai đều sai ở vị trí đầu. Bản mới đưa lời gọi từ hạng 5 lên hạng 2. Chọn **Clone** để thấy trường hợp có dòng khớp tên nhưng cả tệp thiếu lời gọi mang tên đó. [Mã nguồn .NET cố định tại dòng 387](https://github.com/dotnet/runtime/blob/5535e31a712343a63f5d7d796cd874e563e5ac14/src/libraries/System.Private.CoreLib/src/System/Version.cs#L387)
4. Để chuyển sang đánh giá của người phân tích, chọn một lượt thật trong lịch sử. Phần **Huấn luyện từ nhận xét của nhóm** hiển thị phân tập của mẫu. Mở đoạn mã của một vị trí, đọc từ khóa, dòng được đánh dấu và các dòng xung quanh. Chọn **Hỗ trợ nhận định**, **Chỉ là tên / khai báo** hoặc **Không liên quan** rồi bấm **Lưu nhận xét**. Hai nhãn sau là lớp âm trong bài toán xếp hạng.
5. Khi có vị trí thuộc tập train đã được người đọc chấm, bấm **Train từ nhãn đã lưu**. Server kiểm lại từ khóa, dòng, hash đầu ra và vector với nhật ký gốc rồi mới train. Kết quả trong `private/web-ranker/<mã lượt>/` có điểm trên toàn corpus và điểm tính riêng trên những vị trí được nhóm gán nhãn. Mỗi lần train tạo một ứng viên riêng. Tắt lab sau khi kết thúc demo.

Trong lần kiểm bằng Edge, lượt train mất 0,2832 giây trên máy nhóm. Trên hồ sơ AddInProcess32 đã lưu, cả sáu vị trí đều mở được dòng nguồn. Ở hai kích thước màn hình 1.360 và 390 px, từ khóa `AsyncProcessResponse` dẫn về dòng 340. Bộ đếm phiếu của người đọc bằng 0 ở cả ba tập. [Biên bản trình duyệt và lần train](../deliverables/real-demo-evidence/web-ranker-training.json)

## Chia dữ liệu và tạo đáp án

Corpus gốc có 117 vị trí thuộc bốn mẫu phát triển. Thí nghiệm mới chỉ lấy 70 vị trí train từ corpus này, bổ sung 271 vị trí từ hai tệp sạch. Trước khi chấm, nhóm cố định bốn tệp nguồn, SHA-256, cách chọn truy vấn, mô hình đối chiếu và chỉ số. Hai thư viện Python nằm trong cùng wheel pip 24.0. [Kế hoạch và nguồn theo phiên bản](../training/corpus/call-ranking-plan.json)

| Vai trò | Mã C# | Mã Python |
|---|---|---|
| Bổ sung tập train | StringUtils.cs, Newtonsoft.Json 13.0.3 | packaging/version.py |
| Giữ riêng để chấm | System/Version.cs, .NET 8.0.0 | idna/core.py |

Với mỗi tên hàm ASCII từ ba ký tự trở lên có khai báo trong tệp và có từ hai dòng khớp trở lên, công cụ thu tất cả dòng ứng viên. Tree-sitter đánh dấu dương khi tên được gọi khớp đúng cả chữ hoa/thường tại chính dòng đó. Đáp án này độc lập với Qwen và chỉ xác nhận cú pháp. Việc xác định overload, kiểu đối tượng, alias hoặc đường chạy thực tế cần chứng cứ khác. [Mã tạo dữ liệu và tính điểm](../training/call_ranking.py) · [Các dòng, hash và vector công khai](../training/corpus/call-ranking-rows.json)

Trên 341 vị trí train, mô hình nhận 13 đặc trưng cấu trúc, dùng gradient descent trên toàn bộ tập, tốc độ học 0,3 và L2 bằng 0,01. Sau 300 bước, loss từ 0,693147 xuống 0,303485. Tập kiểm có 156 vị trí của 29 truy vấn. Có 28 truy vấn chứa ít nhất một lời gọi. Số cặp *từ khóa, hash dòng* trùng từ train sang test là 0. [Trọng số, loss từng bước và thứ hạng từng truy vấn](../training/experiments/call-ranking/receipt.json)

## Kết quả trên hai tệp giữ riêng

| Phép đo | Thứ tự xuất hiện | Ranker đang dùng trong VM | Ứng viên train bổ sung |
|---|---:|---:|---:|
| Đúng ngay dòng đầu, C# | 6/11 | 7/11 | 7/11 |
| Đúng ngay dòng đầu, Python | 3/18 | 17/18 | 17/18 |
| Đúng ngay dòng đầu, gộp | 9/29 | 24/29 | 24/29 |
| Trung bình nghịch đảo hạng đúng đầu tiên (MRR) | 0,6011 | 0,8805 | 0,8966 |
| Lời gọi nằm ở một trong hai vị trí trung tâm | 24/29 | 27/29 | 27/29 |
| Lời gọi xuất hiện trong các dòng công cụ trả về | 25/29 | 28/29 | 28/29 |

Mỗi truy vấn có trọng số như nhau. Khi không có lời gọi, đóng góp vào MRR bằng 0 và truy vấn vẫn nằm trong mẫu số. Hai hàng cuối là phép kiểm bổ sung sau khi xem điểm dòng đầu. Nhóm chạy lại chính hàm chọn đoạn của VM trên hai tệp sạch, giữ giới hạn hai đoạn và ngân sách ký tự mặc định. Đây là phép chạy trên CPU với mã nguồn nguyên bản. [Vị trí trung tâm và khoảng dòng thực sự trả về](../training/experiments/call-ranking/windows.json)

Cả hai ranker đưa lời gọi vào phần đọc được ở toàn bộ 28 truy vấn có đáp án. Ứng viên mới tăng MRR nhưng chưa thêm được truy vấn nào đúng ở dòng đầu hay trong hai đoạn trả về. Nhóm giữ checkpoint đang dùng và dành phép thử triển khai cho khi có đánh giá mới theo mẫu. Chất lượng báo cáo đầu–cuối được tính riêng trên nhật ký của agent. [Bảng điểm ba mẫu stealer](CHAM_BA_MAU_WEB.md)

## Tái lập và bổ sung nhận xét

Từ gốc repo, dùng Python trong môi trường dự án. Lệnh đầu chỉ cần dữ liệu số đã có trong Git. Hai lệnh sau dùng các gói tree-sitter trong `requirements-test.txt` và bốn tệp nguồn đúng hash. Lần đầu cần mạng để tải các tệp nguồn sạch vào cache riêng.

```powershell
.\.venv\Scripts\python.exe -m training.call_ranking
.\.venv\Scripts\python.exe -m training.call_ranking --fetch --check-source
.\.venv\Scripts\python.exe -m training.call_windows --check-source
```

Đối với nhãn do người đọc cung cấp, Gomorrah và PythonStealer thuộc tập train, Mercurial thuộc validation, AgentTesla thuộc test trong corpus gốc. Khi bổ sung mẫu mới, chốt trước phân tập của toàn bộ mẫu trong `private/web-ranker/splits.json` dưới dạng đối tượng JSON ánh xạ SHA-256 của tệp tới `train`, `validation` hoặc `test`. Web đọc kế hoạch này. Qua CLI, truyền tệp bằng `python -m training.train_web_ranker --splits private/web-ranker/splits.json`.

Nếu hai phiếu cho cùng vị trí mâu thuẫn về lớp dương/âm, nhóm cần mở lại nguồn và thống nhất nhãn. Lưu phiếu bị thay thế cùng lý do trong thư mục lưu trữ riêng bên ngoài `evidence/local/web-feedback/`, giữ phiếu còn hiệu lực trong thư mục đó rồi train lại. Phiếu validation/test chỉ dùng để chấm. Giữ một tập mẫu mới để người khác chấm độc lập trước khi dùng điểm số quyết định đổi model hoặc báo cáo mức đạt theo slide. [Hồ sơ huấn luyện của phiên bản đang dùng](../training/RANKER_EXPERIMENT.md)
