# Giá trị đã xử lý có đi vào lệnh ghi tệp không?

Trong mẫu Python phát triển, hai lệnh liên tiếp gọi cùng một hàm ghi. Chỉ lệnh ở dòng 308 nhận giá trị từ lần gọi tạo kết quả ở dòng 299. Lệnh ở dòng 309 nhận giá trị được gán ở dòng 300. Người xem có thể mở cả hai cặp trên bản đồ và kiểm tra vì sao chúng được đánh dấu khác nhau. Chứng cứ mô tả nhánh mã có vòng lặp xử lý được ít nhất một hàng, trả về chuỗi và đi vào lệnh ghi.

## Demo trên máy đã dựng lab

1. Mở PowerShell tại thư mục chứa `agent_react.py`, chạy `.\scripts\Start-Web.ps1` rồi mở **http://127.0.0.1:4180**. Windows chạy giao diện, bộ điều phối và Ollama. VM Ubuntu host-only giữ mẫu và các công cụ đọc tĩnh. Qwen3 8B nhận đặc trưng do công cụ trả về. [Cài lab trên máy thành viên](TEAM_SETUP.md)
2. Chọn `public_python2024.bin` và bắt đầu phân tích. Để xem đúng phép đo dưới đây, lọc lịch sử theo mã `20261128T144150_b8974286`. Một lượt mới sẽ có mã riêng và quyết định của model có thể khác. Hồ sơ có đoạn nguồn chỉ xuất hiện trên máy đã chạy lượt đó.
3. Trong **Bản đồ chứng cứ**, chọn đường nối từ **Xử lý dữ liệu** đến bước ghi. Mở **Các lần agent kiểm tra liên kết** để xem lần tìm ở bước 11. Trong **Giá trị nào đi vào lệnh ghi?**, mở lần lượt dòng 308 và 309. Mỗi mục cho xem dòng gán và dòng dùng kết quả. Sáu trích dẫn bên dưới cho phép lần ngược từ thao tác ghi đến vị trí xử lý. Mỗi cửa sổ có dòng được đánh dấu và mã băm đầu ra của công cụ.
4. Bấm **Xem C37 · bị loại khi duyệt báo cáo**. Trong lượt đã lưu, VM đủ chứng cứ cho đường nối tĩnh, còn Qwen chưa duyệt câu C37. Chọn **Hỏi tiếp về đường nối này** để lấy sáu nguồn. Với cạnh đã xác minh, câu hỏi mở từ bản đồ dùng lại các nguồn đã kiểm. Với cạnh đang thiếu, agent có thể tìm thêm trong VM và ghi một nhật ký câu hỏi mới. [Ví dụ hỏi và tìm lại trong VM](WEB_DIEU_TRA.md)
5. Chuyển sang đường nối ghi → nén. Đích ghi nằm dưới thư mục đầu vào của lệnh nén. Tệp có còn ở đó với nguyên nội dung khi lệnh nén chạy hay không vẫn là câu hỏi mở. Bấm **Tắt lab** sau demo. Nếu chỉ xem lại hồ sơ đã có trên máy, dùng `.\scripts\Start-Web.ps1 -HistoryOnly`.

## Quyết định ở bước 11

Tại bước 6, agent có chứng cứ rằng một trường của hàng kết quả được truyền vào hàm xử lý. Đến bước 10, VM đã đối chiếu lời gọi hàm ghi và đích ghi với thư mục đầu vào của thao tác nén. Từ hai quan sát này, bộ điều phối đưa ra các truy vấn lấy từ vị trí nguồn đã biết. Qwen chọn truy vấn, VM phân tích cú pháp rồi trả các vị trí tham chiếu. Máy thật kiểm lại mã mẫu, mã đầu ra, hai chứng cứ cha và nội dung những dòng trích trước khi cập nhật bản đồ. Việc hai tên hàm xuất hiện gần nhau chưa đủ để tạo đường nối. [Nhật ký rút gọn, mục `processed_write`](../deliverables/real-demo-evidence/web-20261128T144150_b8974286.json)

| Phần đã kiểm | Dòng người demo mở được |
|---|---|
| Giá trị xử lý đi vào nhánh trả của helper | 73–75 |
| Kết quả lời gọi được định dạng vào chuỗi tích lũy | 144–151 |
| Nhánh trả chuỗi và lần gọi nhận chuỗi đó | 154 và 299 |
| Đối số của lần gọi được lần theo tới thao tác ghi | 308 và 116–124 |
| Đối chứng cùng hàm ghi, giá trị từ lần gán khác | 300 và 309 |

Hai trường hợp 308 và 309 đã có nhãn trước khi chạy. Bộ kiểm phân biệt đúng cả hai. Hai lời gọi khác ở dòng 310 và 311 cũng mở được trên web, nằm ngoài mẫu số chấm. Đây là một ca phát triển trên một tệp, với nhãn do nhóm đối chiếu mã. Sau khi siết phép kiểm biến bị gán lại trong nhánh điều kiện, nhóm đã gọi lại công cụ VM trên bản trích xuất mới. Các vùng dòng, bốn cặp gọi và mã băm nội dung những dòng đó trùng với lượt gốc. [Hai ca đã định trước](../eval/adjudications/processed-write-protocol.json)

## Chất lượng báo cáo trên cùng 36 mục tham chiếu

| Chỉ số | Lượt trước `132617` | Lượt mới `144150` |
|---|---:|---:|
| Đúng / sai / thiếu căn cứ / bỏ sót | 20 / 0 / 0 / 16 | 20 / 1 / 0 / 16 |
| Precision | 100% | 95,24% |
| Recall | 55,56% | 55,56% |
| F1 | 71,43% | 70,18% |
| Verdict | suspicious | suspicious |
| Tổng lần gọi công cụ / lỗi | 17 / 1 | 17 / 1 |
| Lần gọi model | 45 | 50 |
| Thời gian (giây) | 417,59 | 482,78 |

Ở lượt mới, hai câu gọi nhầm tên tệp cơ sở dữ liệu thành tên bảng. Bảng chấm tính một lỗi trên cùng ý sai. Bước dịch ngược Python bằng pycdc thất bại, agent chuyển sang đọc bytecode tĩnh và chỉ dùng phần nguồn thu được. YARA khớp mẫu này trên phân hoạch dùng để phát triển. Kết quả toàn báo cáo vẫn dưới ngưỡng recall 70% và F1 75%. [Bảng điểm có mã băm từng lượt](../deliverables/real-demo-evidence/transfer-live-20261128T144150_b8974286.json) · [Lý do chấm từng câu mới](../eval/adjudications/transfer-live-20261128T144150_b8974286.json)

Cả hai lượt dùng cùng tệp và digest Qwen3 8B. Mã điều tra đã thay đổi và cấu hình mới có thêm tùy chọn kiểm thành phần Windows. Vì thế, chênh lệch thời gian và F1 là số quan sát giữa hai phiên bản. Phép so sánh riêng giữa tìm cố định và agent có cùng ngân sách trên .NET và Python nằm ở thí nghiệm đối chứng. [Phép so sánh cố định và ReAct](WEB_DIEU_TRA.md#kết-quả-đối-chứng-trên-hai-mẫu-phát-triển)

Từ một bản clone, chạy `python -m eval.processed_write_study` để tính lại đối chứng từ hồ sơ công khai. Trên máy đã chạy lab, thêm `--verify-live` để so với nhật ký gốc và dựng lại bảng điểm. Lần bấm kiểm ở 390 và 1360 px đã mở đủ sáu vùng, đối chiếu bốn cặp và mở đúng câu bị loại trong báo cáo. Hai lần hỏi từ cạnh này đều dùng lại chứng cứ, không phát sinh lần tìm VM mới.
