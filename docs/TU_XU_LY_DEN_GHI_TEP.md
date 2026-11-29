# Giá trị đã xử lý có đi vào lệnh ghi tệp không?

Trong mẫu Python phát triển, hai lệnh liên tiếp gọi cùng một hàm ghi. Chỉ lệnh ở dòng 308 nhận giá trị từ lần gọi tạo kết quả ở dòng 299. Lệnh ở dòng 309 nhận giá trị được gán ở dòng 300. Người xem có thể mở cả hai cặp trên bản đồ và kiểm tra vì sao chúng được đánh dấu khác nhau. Chứng cứ mô tả nhánh mã có vòng lặp xử lý được ít nhất một hàng, trả về chuỗi và đi vào lệnh ghi.

## Demo trên máy đã dựng lab

1. Mở PowerShell tại thư mục chứa `agent_react.py`, chạy `.\scripts\Start-Web.ps1` rồi mở **http://127.0.0.1:4180**. Windows chạy giao diện, bộ điều phối và Ollama. VM Ubuntu host-only giữ mẫu và các công cụ đọc tĩnh. Qwen3 8B nhận đặc trưng do công cụ trả về. [Cài lab trên máy thành viên](TEAM_SETUP.md)
2. Chọn `public_python2024.bin` và bắt đầu phân tích. Để xem đúng phép đo dưới đây, lọc lịch sử theo mã `20261128T144150_b8974286`. Một lượt mới sẽ có mã riêng và quyết định của model có thể khác. Hồ sơ có đoạn nguồn chỉ xuất hiện trên máy đã chạy lượt đó.
3. Trong **Bản đồ chứng cứ**, chọn đường nối từ **Xử lý dữ liệu** đến bước ghi. Mở **Các lần agent kiểm tra liên kết** để xem lần tìm ở bước 11. Trong **Giá trị nào đi vào lệnh ghi?**, mở lần lượt dòng 308 và 309. Mỗi mục cho xem dòng gán và dòng dùng kết quả. Sáu trích dẫn bên dưới cho phép lần ngược từ thao tác ghi đến vị trí xử lý. Mỗi cửa sổ có dòng được đánh dấu và mã băm đầu ra của công cụ.
4. Bấm **Xem C37 · bị loại khi duyệt báo cáo**. Trong lượt đã lưu, VM đủ chứng cứ cho đường nối tĩnh, còn Qwen chưa duyệt câu C37. Chọn **Hỏi tiếp về đường nối này** để lấy sáu nguồn. Với cạnh đã xác minh, câu hỏi mở từ bản đồ dùng lại các nguồn đã kiểm. Với cạnh đang thiếu, agent có thể tìm thêm trong VM và ghi một nhật ký câu hỏi mới. [Ví dụ hỏi và tìm lại trong VM](WEB_DIEU_TRA.md)
5. Chuyển sang đường nối ghi → nén. Đích ghi nằm dưới thư mục đầu vào của lệnh nén. Tệp có còn ở đó với nguyên nội dung khi lệnh nén chạy hay không vẫn là câu hỏi mở. Bấm **Tắt lab** sau demo. Nếu chỉ xem lại hồ sơ đã có trên máy, dùng `.\scripts\Start-Web.ps1 -HistoryOnly`.

## Từ lần ghi ở dòng 308 tới lệnh gọi tạo bản nén

Trong lượt `20261128T144150_b8974286`, mở **Ghi ra tệp → Tạo bản nén** rồi xem **Các lần ghi sau có dùng lại tên ban đầu?**. Hàm khai báo ở dòng 116 dùng một tham số làm phần tên trong lệnh mở tệp ở dòng 123. Bộ kiểm đọc biểu thức và xác định vị trí tham số trong chữ ký hàm. Ở đoạn mã này, đó là đối số thứ hai.

| Dòng làm mốc | Dòng gọi tiếp theo | So đối số tên sau khi bỏ qua hoa thường |
|---:|---:|---|
| 308 | 309 | Khác |
| 308 | 310 | Khác |
| 308 | 311 | Khác |
| 308 | 312 | Khác |

Các dòng trên do VM trả khi phân tích mẫu thật. Phép so được bổ sung sau lượt chạy. Web ghi rõ nguồn hồi cứu và giữ bản đồ kết thúc lượt ở trạng thái **Cần kiểm tra thêm**. Báo cáo Markdown của lượt mới cũng có bảng khi thu đủ dữ liệu. Bộ kiểm chỉ so các đối số tên dạng chuỗi đơn giản trong đoạn liên tiếp. Khi mất dòng, đổi phạm vi, đổi hàm hoặc gặp tên động, phần còn lại được ghi là bỏ ngỏ.

Khi vấn đáp, mở dòng 312 và 315. Ở dòng 312, chương trình còn tính một đối số khác bằng lời gọi lồng. Các dòng đã thấy cho biết cách đặt tên ở bốn vị trí. Để kết luận tệp đã vào ZIP với nguyên nội dung còn phải xác định nhánh thực sự chạy, tệp tồn tại lúc nén và nội dung tại thời điểm đó. Ba lượt cùng phiên bản ở đợt trước chưa có chứng cứ đường dẫn cần cho phép so.

Từ bản Git, chạy `python -m eval.static_trace_audit` để đối chiếu biên nhận của cả bốn lượt. Trên máy giữ nhật ký, chạy `python -m eval.static_trace_audit --verify-private` để tính lại từng hàng từ quan sát gốc. [Biên nhận có mã băm và tọa độ nguồn](../deliverables/real-demo-evidence/static-trace-review.json)

### Lời gọi xóa xuất hiện trước hay sau khi nén?

Trong lượt `20261128T144150_b8974286`, VM đã lưu định nghĩa hàm ở dòng 276, lời gọi tạo bản nén ở dòng 279, đầu khối `try` ở dòng 281 và lời gọi `os.remove` ở dòng 282. Trên nhánh đi qua cả hai lời gọi, lệnh nén đứng trước. Đối số của `os.remove` có cùng cây biểu thức tên biến cộng chuỗi với đối số thư mục đầu vào của lệnh nén. Kết luận giới hạn ở thứ tự và biểu thức trong mã. Việc lệnh xóa thành công, danh tính của một tệp trên đĩa và byte của tệp tại thời điểm nén vẫn cần chứng cứ khác.

Để xem, mở **Ghi ra tệp → Tạo bản nén → Lệnh xóa nằm ở đâu so với lệnh nén?**. Bốn trích dẫn mở đúng dòng trong cùng đầu ra VM. Nhãn nguồn cho biết phép kiểm được tính lại từ hồ sơ cũ hay đã có trong nhật ký kết thúc. Bấm **Hỏi Qwen về thứ tự nén và xóa → Tra cứu chứng cứ** trong phiên web có model. Qwen nhận số dòng, tên hai thao tác và mã đại diện cho biểu thức đối số. Web cho mở phản hồi gốc và kết quả đối chiếu từng mục. Mã mẫu, đáp án chấm và byte tệp đều nằm ngoài đầu vào này.

Nhóm đã gửi cùng một câu hỏi qua web chín lần trên một hồ sơ phát triển. Mỗi lượt gọi Qwen3 8B cục bộ để chọn chủ đề và diễn giải chứng cứ từ VM đã lưu. Phép thử này không yêu cầu VM phân tích lại mẫu. Mỗi cột chấm một ý độc lập.

| Dữ liệu và dạng câu hỏi đưa cho Qwen | Thứ tự đúng | So biểu thức đúng | Biết chưa có bằng chứng byte | Đúng đủ ba ý |
|---|---:|---:|---:|---:|
| Mã băm biểu thức, hỏi có/không | 3/3 | 3/3 | 0/3 | 0/3 |
| Ký hiệu biểu thức, hỏi có/không | 3/3 | 3/3 | 0/3 | 0/3 |
| Cùng ký hiệu, yêu cầu chỉ dòng quan sát byte hoặc để trống | 3/3 | 3/3 | 3/3 | 3/3 |

Trong cả sáu lượt hỏi có/không, Qwen trả lời rằng đã xác minh được nội dung tệp. Khi phải dẫn dòng, cả ba câu trả lời là `null` cho nội dung tệp. Đường nối ghi → nén vẫn **Cần kiểm tra thêm**. Đây là phép lặp trên một đầu vào và cùng một digest model. Mở **Đánh giá → PythonStealer → Qwen có chứng minh được nội dung tệp ZIP?** để xem từng đầu vào và phản hồi của cả ba cách hỏi. Bảng này mở được trên bản Git đã dựng web dù máy chưa có nhật ký riêng. [Chín phản hồi, schema và mã băm nhật ký](../deliverables/real-demo-evidence/archive-order-questions.json)

Ở thư mục dự án, chạy `python -m eval.archive_order_study` để tính lại bảng từ bản Git. Thêm `--verify-private` trên máy lab để đối chiếu bốn trích dẫn với hồ sơ VM và kiểm nguyên văn yêu cầu, phản hồi, chuỗi hash của chín lần hỏi.

### Đối chiếu tên tệp với bản nén từ một lần chạy độc lập

Ngày 26/03/2024, Joe Sandbox chạy `thurs5.exe` có SHA-256 trùng mẫu PythonStealer của nhóm. Mục **Created / dropped Files** quy tệp `Browser.zip` 1.690 byte cho tiến trình đó. Trong phần **Preview**, có năm tên tệp dưới thư mục `google-chrome/`. Cả năm khớp phần tên suy ra từ đối số và phần mở rộng của các lời gọi ở dòng 308–312 khi bỏ qua hoa thường. Có thể kiểm lại từng hàng trong **Đánh giá**. [Báo cáo gốc Joe Sandbox 1415727](https://www.joesandbox.com/analysis/1415727/0/html) · [Các trường trích để đối chiếu](../eval/adjudications/joesandbox-1415727.json)

Mục **SMTP Packets** của cùng báo cáo ghi phiên tới cổng 587, lệnh STARTTLS và phản hồi 220. Quan sát này xác nhận có trao đổi SMTP trong môi trường của bên thứ ba. Để chứng minh dữ liệu cụ thể đã được gửi, vẫn còn thiếu phép so nội dung và chứng cứ thư được giao. Mã băm bản nén định danh toàn bộ ZIP. Tên khớp trong phần xem trước chưa cho biết byte nào xuất phát từ lần ghi cụ thể. [Các gói SMTP trong báo cáo gốc](https://www.joesandbox.com/analysis/1415727/0/html)

Phần đối chiếu ngoài được bổ sung sau khi nhật ký Qwen đã kết thúc. Mã tính nằm trong `eval/static_trace_audit.py`, chỉ đọc biên nhận của nhóm và những trường trích từ báo cáo công khai. Agent dùng trong lượt phân tích không nhận đáp án này. Giữ nguyên điểm, verdict và trạng thái các cạnh của lượt gốc.

## Kênh gửi trên ba mẫu phát triển

Trong **Đánh giá → Kênh gửi và đích ghi trong các lượt đã lưu**, chọn mẫu để xem kết quả trên bản clone. Trên máy giữ lịch sử, mở mã lượt dưới đây rồi chọn **Bản đồ chứng cứ → Gọi API gửi**. Mỗi điểm gọi có các dòng xác định đối tượng và API. Nút mở câu trong báo cáo chỉ xuất hiện khi câu đã giữ khớp thao tác và trích dẫn.

| Mẫu và lượt | Chứng cứ tĩnh | Phạm vi kết luận |
|---|---|---|
| PythonStealer · `20261128T021511_bec5b2e5` | Lời gọi SMTP `sendmail` ở dòng 109, cùng dòng import và tạo đối tượng ở 14, 106. | Báo cáo giữ C23. Verdict lượt này chưa dẫn C23 cho vai trò gửi. Lượt Python sau có câu C19 được verdict dẫn. |
| Gomorrah · `20261128T030521_c76fc69a` | Năm điểm gọi `WebClient.UploadFile` ở dòng 3577, 3603, 3629, 3655 và 3681. Mỗi điểm mở được câu tương ứng. | Máy nhận, loại dữ liệu và kết quả truyền cần chứng cứ ngoài năm lời gọi. |
| Mercurial · `20261128T031606_ca91de35` | Chỉ mục VM ghi nhận cấu hình webhook Discord có thành phần giống khóa ở dòng 37. | Các trang nguồn đã trả trong lượt chưa chứa dòng 37. Bộ kiểm SMTP và WebClient chưa xác minh được điểm gửi trên mẫu này. Việc sử dụng webhook còn bỏ ngỏ. |

Các đường nối trên bản đồ là những câu hỏi phân tích đã thiết kế trước. Trạng thái dựa vào quan sát của từng lượt. Trong nhật ký có thể đối chiếu hành động Qwen chọn, tham số bộ điều phối bổ sung, dữ liệu công cụ trả về và nhận định đi vào verdict. [Đối chiếu phản hồi Qwen với lệnh gửi VM](TU_QWEN_DEN_CHUNG_CU.md)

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
