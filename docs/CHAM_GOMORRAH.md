# Hai lỗi đọc tham số .NET ảnh hưởng thế nào đến báo cáo Gomorrah?

Trong lần phân tích đầu, Qwen nhận ra hai lời gọi cùng API nhưng đặt sai tên tham số ở cả hai. Bước duyệt dùng chính Qwen đã giữ cả hai câu. Khi có bảng giá trị enum của .NET, lượt tiếp theo đọc đúng cả hai vị trí. **Báo cáo cuối vẫn bỏ sót 21/40 mục và vẫn kết luận “đáng ngờ” trên tệp có nhãn độc.**

## Theo một quyết định từ web tới chứng cứ

Mở **Đánh giá → Gomorrah → Qwen có đọc đúng phạm vi bảo vệ ở hai lời gọi .NET?** Bấm **C15** hoặc **C16** ở lượt cần xem rồi mở **Xem đoạn mã đã dẫn**. Dòng 4099 và 4890 trong đầu ra ILSpy đều truyền giá trị 0. Lượt đầu ghi lần lượt `None` và `LocalMachine`. Lượt sau ghi `CurrentUser` ở cả hai nơi. C17 của lượt sau mô tả việc chuyển mảng byte thành chuỗi ở vị trí thứ hai nên bảng để phạm vi của riêng C17 ở mức “chưa nêu”. Trên máy lab đã mở cả bốn trích dẫn C15/C16 trong Chrome ở chiều rộng 1280 và 390 pixel.

Thành viên có thể kiểm nghĩa của tham số độc lập với model. Microsoft định nghĩa `CurrentUser = 0` và `LocalMachine = 1`. Phép liệt kê giá trị enum bằng Windows PowerShell và .NET Framework trên máy lab cho cùng kết quả. Chứng cứ về lời gọi nằm trong đầu ra VM. Tài liệu API giải thích nghĩa của giá trị đó. [Microsoft Learn](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.dataprotectionscope?view=netframework-4.8.1)

## Hai lượt chạy bằng cùng một tệp

### Phần nào do Qwen viết?

Trong **Nhận định**, mở câu để xem ai tạo nội dung và số thứ tự sự kiện. Web đối chiếu lời nhắc, JSON gốc Ollama trả, quyết định ghi vào nhật ký và khoảng nguồn ở câu cuối. Trên lượt `20261130T130924_4faf105f`, có thể kiểm đủ 40 đề xuất, kể cả câu bị loại.

| Nguồn của câu | Số đề xuất | Ví dụ để mở |
|---|---:|---|
| Qwen viết nội dung từ đoạn mã được cung cấp | 19 | C15 giải thích giá trị 0. C4 cũng do Qwen viết và bị loại khi duyệt. |
| Bộ phân tích trích thao tác, Qwen chọn câu có sẵn từ danh sách | 18 | C21 có câu và trích dẫn trong yêu cầu gửi Qwen trước lúc model chọn. |
| Qwen đối chiếu một kỹ thuật ATT&CK, bộ điều phối điền tên kỹ thuật vào mẫu câu | 1 | C20 |
| Bộ điều phối đề xuất câu về đường truyền, Qwen đối chiếu với nguồn | 2 | C39 và C40 |

Ở lượt đầu có 18 câu do Qwen viết, 18 câu từ thao tác, một câu ATT&CK và hai câu về đường truyền. Số câu có biên nhận nguồn gốc và số câu đúng được tính riêng. Ví dụ C15 ở lượt đầu truy được tới đúng phản hồi Qwen, nhưng câu trả lời sai. Cả hai lượt đều dùng cùng quy trình kiểm nguồn gốc.

| Điều kiện | Lượt đầu | Lượt sau |
|---|---|---|
| Mã lượt trên web | `20261130T124251_6ba6036e` | `20261130T130924_4faf105f` |
| Tài liệu API cục bộ | Phiên bản 2 | Phiên bản 3, bổ sung định nghĩa enum |
| Phản hồi Ollama / lệnh có kết quả từ VM | 65 / 17 | 63 / 17 |
| Thời gian agent | 624,42 giây | 814,78 giây |
| Số câu đề xuất / giữ | 39 / 37 | 40 / 39 |
| Verdict cuối / nhãn danh mục | suspicious / malicious | suspicious / malicious |

Mẫu có SHA-256 `93d03c6d0c24ce480a06e77c84b33e0bbc0d606fd055ef7cedf772db05c7891d`. Hai lượt có cùng digest Qwen3 8B, cấu hình điều tra và SHA-256 đầu ra ILSpy. Trong danh sách mã nguồn agent và công cụ được ghi đầu lượt, chỉ tệp định nghĩa tài liệu API thay đổi. Ở hai yêu cầu viết C15 và C16, dữ liệu nguồn, schema và phần lời nhắc hệ thống ngoài ghi chú mới đều khớp. Lượt sau là lần phân tích web kế tiếp, với các lựa chọn, thời gian và câu do Ollama thực sự trả về. [Điều kiện chọn lượt](../eval/adjudications/gomorrah-scope-trial.json) · [Biên nhận hai lượt](../deliverables/real-demo-evidence/gomorrah-scope-study.json)

Mỗi lượt có 15 lần tìm chứng cứ. Cả 15 lần khớp mục tiêu bộ điều phối đề xuất, truy vấn Qwen chọn, lệnh gửi VM và mã băm đầu ra. Có 4 lần chỉ có một loại hành động được phép và 3 lần chỉ có một truy vấn cho nguồn đã chọn. Bộ kiểm ghi **một lần đủ chứng cứ và 14 lần còn thiếu**. Các con số đếm số lần tìm, một đường nối có thể được kiểm nhiều lần. Báo cáo giữ dấu hiệu đọc và dấu hiệu gửi riêng vì còn thiếu chứng cứ nối dữ liệu đã đọc với đối số gửi. [Ai chọn bước tiếp theo](TU_QWEN_DEN_CHUNG_CU.md)

## Chấm tất cả câu

Hồ sơ phát triển có 40 mục gồm hành vi, IOC và ATT&CK. Mỗi câu có thể gồm nhiều ý. Khi cùng một ý xuất hiện ở nhiều câu, bảng chỉ tính một lần. Ý đúng ngoài 40 mục được ghi riêng. Câu được kế thừa điểm khi nội dung, loại, tệp, công cụ, khoảng dòng và toàn văn trích dẫn khớp phiếu cũ. Mỗi câu còn lại có quyết định gắn với chữ ký của chính câu đó. Đây là đánh giá kỹ thuật của dự án trên mẫu phát triển. Danh sách người chấm độc lập còn trống. [40 mục đối chiếu](../eval/reference_units/gomorrah.atomic-v1.json) · [Phiếu bổ sung](../eval/adjudications/gomorrah-scope-grades.json)

| Lượt và giai đoạn | Đúng trong 40 | Sai | Thiếu căn cứ | Bỏ sót | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Đầu, trước duyệt | 21 | 2 | 4 | 19 | 77,8% | 52,5% | 62,7% |
| Sau, trước duyệt | 20 | 0 | 3 | 20 | 87,0% | 50,0% | 63,5% |
| Đầu, sau duyệt | 19 | 2 | 2 | 21 | 82,6% | 47,5% | 60,3% |
| Sau, sau duyệt | 19 | 0 | 2 | 21 | 90,5% | 47,5% | 62,3% |

Hai lỗi enum nằm ngoài 40 mục nhưng tính vào mẫu số precision theo quy tắc đã dùng cho những lượt trước. Hai phần thiếu căn cứ còn giữ liên quan tới thư mục làm việc và đích từ xa chưa xác định. Trước duyệt, lượt sau mất nhận định về một lời gọi hàm xử lý trên nhánh Opera, còn nhận định về trường tên người dùng trùng với mục đã có. Sau duyệt, danh sách 21 mục bị bỏ sót giống hệt nhau. Kết quả trên hai điểm có giá trị 0 để ngỏ khả năng đọc giá trị 1 trên tệp khác. Các ngưỡng recall 70% và F1 75% trên slide vẫn cao hơn kết quả toàn báo cáo này. Muốn chấm riêng IOC và ATT&CK theo rubric, dùng đúng tập mục và nhóm chỉ số tương ứng.

## Chạy lại

Từ thư mục dự án trên máy đã cài theo README, khởi động bản web có VM và model bằng `.\scripts\Start-Web.ps1`. Mở địa chỉ loopback mà script in ra, chọn mẫu Gomorrah rồi bấm **Chạy điều tra**. Ghi lại mã lượt mới trước khi đối chiếu lịch sử. Các lượt lịch sử và bảng so sánh ở trên có mã riêng. [Hướng dẫn web và sơ đồ điều tra](WEB_DIEU_TRA.md)

Để tính lại bảng trong checkout của nhóm, dùng `python -m eval.gomorrah_scope` trong môi trường của dự án. Trên máy đang giữ nhật ký, thêm `--verify-private` để kiểm hash-chain, dữ liệu thật đưa cho model, phản hồi, trích dẫn và từng quyết định kế thừa trước khi so với bản công bố.
