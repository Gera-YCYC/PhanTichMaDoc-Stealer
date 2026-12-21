# Đọc thêm vị trí mới có giúp agent kết luận đúng hơn?

Khi đọc lại cùng một vị trí, agent có thể bỏ qua chỗ khác liên quan đến giả thuyết đang kiểm. Nhóm thử giữ kết quả xếp hạng đầu tiên và chỉ thay kết quả thứ hai nếu VM từng trả vị trí đó cho cùng nguồn. Kết quả thay thế phải khớp truy vấn, chưa từng được chọn và cách vị trí đầu hơn 18 dòng trong danh sách nguồn. Nếu thiếu vị trí phù hợp, VM dùng cặp ban đầu. Lượt kiểm đích danh một đối số, đường dẫn hoặc giá trị truyền vào lệnh ghi tiếp tục dùng thứ tự gốc.

## Demo trên Windows

1. Mở PowerShell trong thư mục dự án và chạy `.\scripts\Start-Web.ps1`. Truy cập `http://127.0.0.1:4180`. Máy Windows chạy web và Qwen3 8B. VM host-only giữ tệp và chạy công cụ phân tích tĩnh.
2. Chọn **Mercurial (.NET)**, mở **Cách chọn đoạn mã → Ưu tiên vị trí mới khi tìm trùng**, rồi bấm **Chạy điều tra**. Trong **Nhật ký**, ghi mã lượt và theo dõi hành động kế tiếp sau mỗi quan sát. Vị trí được đổi phụ thuộc vào kết quả tìm thực tế.
3. Để trình bày một trường hợp đã kiểm, chọn lượt `20261128T152419_f2c063dd` trong lịch sử trên máy lab. Mở **Bản đồ chứng cứ → Xử lý dữ liệu → Ghi ra tệp → Các lần agent kiểm tra liên kết**. Tại bước 9, mở dòng 668, rồi bấm **Đối chiếu với dòng 812 ở bước 8**. Trình duyệt lấy dòng cũ từ đúng lần VM trả kết quả. Liên kết này vẫn ở trạng thái *Cần kiểm tra thêm*.
4. Mở **Đánh giá**, lần lượt chọn PythonStealer, Gomorrah và Mercurial để xem mục nào agent đã bỏ sót. Với Mercurial, mở **Ảnh hưởng tới báo cáo cuối trên Mercurial** và bấm mã lượt để mở các nhận định của lượt đó. Máy chỉ có bản Git xem được các bảng số liệu. Muốn bấm xem trích dẫn cần có nhật ký của lượt tương ứng trên máy.
5. Khi lượt đã kết thúc, bấm **Tắt lab**. Lệnh và nút trong bản đồ chỉ yêu cầu VM đọc tĩnh. Mẫu ở trong VM suốt buổi demo.

## Nhận định bị bỏ ở bước nào?

Nhóm so các vùng nguồn mà hồ sơ tham chiếu yêu cầu với dòng thực sự xuất hiện trong quan sát VM và trong từng yêu cầu đã gửi Qwen. Một mục tính vào đúng một cột. Các lượt gốc dùng các phiên bản khác nhau. Mỗi hàng giải thích một báo cáo cụ thể.

| Mẫu và lượt | Thiếu dòng trong VM | Đủ dòng trong VM nhưng rải ở nhiều yêu cầu hoặc chưa gửi đủ | Đủ dòng trong một yêu cầu gửi Qwen | Tổng mục bỏ sót |
|---|---:|---:|---:|---:|
| PythonStealer · `20261128T144150_b8974286` | 6 | 5 | 5 | 16 |
| Gomorrah · `20261128T102315_837894d1` | 8 | 0 | 17 | 25 |
| Mercurial · `20261128T121940_ea602383` | 5 | 3 | 4 | 12 |

Có 26 mục đã đủ dòng trong ít nhất một yêu cầu nhưng vắng trong báo cáo. Trong số đó, 23 mục có ít nhất một câu cùng loại dẫn đủ vùng nguồn trong danh sách câu đã giữ hoặc đã loại (Python 4/5, Gomorrah 15/17, Mercurial 4/4). Ba mục còn lại thiếu một câu cùng loại dẫn trọn vùng nguồn. Phép đếm này cho biết nơi cần đọc tiếp. Muốn kết luận một câu đã diễn đạt đúng hành vi vẫn phải đọc nội dung câu và nguồn.

Trong **Đánh giá → Mục bỏ sót và ảnh hưởng của việc đọc vị trí mới → Kiểm các mục bỏ sót dù Qwen đã nhận đủ dòng**, mở mục `PY24-A16`. Câu C8 được giữ và C37 bị loại đều dẫn những dòng liên quan. Bấm từng câu để kiểm nội dung, mở trích đoạn, rồi giải thích vì sao báo cáo cuối vẫn bỏ sót mục. Nhãn tham chiếu chỉ phục vụ màn hình chấm sau lượt chạy. [Danh sách tọa độ và trạng thái từng câu](../deliverables/real-demo-evidence/omission-citations.json)

| Mục nhóm cần tìm | Câu nào dẫn tới đó? | Nội dung còn thiếu trong câu được giữ |
|---|---|---|
| Python · `PY24-A16` | C8 được giữ, C37 bị loại. | C8 mô tả thao tác ghi tệp theo loại dữ liệu. Mục tham chiếu còn yêu cầu xác định kết quả nào được truyền cho lần ghi cụ thể. |
| Gomorrah · `late-two-ascii` | C11 và C12 được giữ. | Cả hai nói đến việc gửi tệp. Mục tham chiếu hỏi cách chương trình xử lý giá trị trả về sau lời gọi. |
| Mercurial · `key-import` | C16 và C17 được giữ. | Hai câu mô tả việc mở nhà cung cấp mật mã và đặt thuộc tính. Thao tác nhập khóa là một mệnh đề riêng. |

## Hai cách tìm trên cùng truy vấn

Nhóm khóa các mẫu, thứ tự truy vấn, tiêu chí chấm và điều kiện bật mặc định trước khi đo. VM dựng lại nguồn bằng công cụ thật và chạy lại 42 truy vấn ở mỗi chế độ. Mỗi cặp dùng cùng model xếp hạng, ngân sách ký tự và tối đa hai vị trí. Chương trình chấm áp hồ sơ tham chiếu sau khi VM trả kết quả. [Điều kiện thí nghiệm](../eval/adjudications/search-diversity-protocol.json) · [Kết quả và tọa độ theo từng bước](../deliverables/real-demo-evidence/search-diversity.json)

| Mẫu | Truy vấn mỗi nhánh | Lần thay vị trí thứ hai | Dòng khác nhau, ban đầu → ưu tiên mới | Mục đủ tất cả dòng, ban đầu → ưu tiên mới |
|---|---:|---:|---:|---:|
| PythonStealer | 12 | 1 | 259 → 259 | 30 → 30 / 36 |
| Gomorrah | 15 | 1 | 696 → 729 | 32 → 32 / 40 |
| Mercurial | 15 | 2 | 431 → 491 | 16 → 16 / 21 |

Cộng số dòng khác nhau trong từng mẫu, cách thứ hai đọc thêm 93 dòng. Cả hai có đủ dòng cho cùng 78/97 mục. Quy tắc đặt trước yêu cầu bổ sung ít nhất một mục từng bị bỏ sót, vì vậy web giữ tùy chọn **tắt mặc định**. Tỷ lệ 78/97 chỉ đo đầu ra tìm kiếm. Recall dưới đây tính trên các mục nhận định đúng mà báo cáo cuối giữ lại.

## Chấm báo cáo cuối

Trên Mercurial, nhóm bấm **Chạy điều tra** hai lần. Cả hai lần dùng cùng SHA-256 mẫu, digest Qwen, phiên bản lõi và cấu hình, chỉ khác tùy chọn đọc vị trí mới. Agent tự quyết định truy vấn ở mỗi bước nên số bước và số câu có thể khác. Bảng **Đánh giá** lấy số từ báo cáo cuối đã chấm hết các câu trên cùng 21 mục. [Hai lượt và cấu hình](../deliverables/real-demo-evidence/search-diversity-reports.json)

| Chỉ số | Xếp hạng ban đầu | Ưu tiên vị trí mới |
|---|---:|---:|
| Lượt web | `20261128T153851_36edef73` | `20261128T152419_f2c063dd` |
| Câu được giữ | 25 | 17 |
| Mục đúng / sai / thiếu căn cứ / bỏ sót | 9 / 2 / 1 / 12 | 7 / 1 / 1 / 14 |
| Precision | 75,00% | 77,78% |
| Recall | 42,86% | 33,33% |
| F1 | 54,55% | 46,67% |
| Verdict (mẫu mang nhãn độc) | suspicious | suspicious |
| Lần gọi VM / lỗi | 17 / 0 | 17 / 0 |
| Lần gọi Qwen | 58 | 53 |
| Token vào / ra | 108.834 / 4.384 | 99.968 / 4.124 |
| Thời gian | 652,83 giây | 552,26 giây |

Cả hai lượt đều khớp luật YARA trên phân hoạch phát triển và đều kết thúc với 0/7 cạnh có đủ chứng cứ để xác minh. Ở lượt ưu tiên vị trí mới, cả bảy cạnh đều ở trạng thái *Cần kiểm tra thêm*. Ở lượt mặc định, sáu cạnh ở trạng thái đó và một cạnh ở *Chưa tìm thấy*. Theo cách chấm lành/độc của slide, verdict còn bỏ ngỏ được tính vào mẫu số và chưa đúng. Phương án thử giảm thời gian khoảng 101 giây nhưng mất hai mục đúng. Đây là một cặp lượt trên một mẫu. [Chấm lượt mặc định](../deliverables/real-demo-evidence/transfer-live-20261128T153851_36edef73.json) · [Chấm lượt ưu tiên vị trí mới](../deliverables/real-demo-evidence/transfer-live-20261128T152419_f2c063dd.json)

## Kiểm lại

Trong PowerShell tại gốc dự án, dùng các lệnh sau để tính lại các bảng từ bằng chứng trong Git.

```powershell
.\.venv\Scripts\python.exe -m eval.search_diversity
.\.venv\Scripts\python.exe -m eval.search_report_pair
.\.venv\Scripts\python.exe -m eval.omission_citations
```

Thêm `--verify-private` vào từng lệnh trên máy giữ nhật ký để kiểm hash và đối chiếu với dữ liệu gốc. Thành viên chấm độc lập cần đối chiếu câu với nội dung nguồn, kể cả khi tọa độ đã đủ. Ba mẫu ở đây đều thuộc tập phát triển của nhóm.
