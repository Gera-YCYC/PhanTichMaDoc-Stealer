# Từ lựa chọn của Qwen đến dòng chứng cứ

## Ai chọn bước điều tra?

Mỗi kết quả có thể kiểm ở hai mức. Nhật ký cho biết Qwen thực sự đã chọn dòng nào. Người chấm đọc dòng đó để xác định nó có chứng minh nội dung câu hay không. Ở C3 trên Gomorrah, trích dẫn đã khớp mã nguồn nhưng Qwen từng chọn một vòng lặp làm nguồn dữ liệu trình duyệt. [Đối chiếu quyết định cũ và cách kiểm ba dòng trong bản mới](KIEM_NGUON_DOC_NET.md)

### Theo một yêu cầu thật từ Qwen tới VM

Trên máy lab, mở lượt Gomorrah `20261129T200236_c9bfc5c6` trong **Lịch sử → Nhật ký → Model thấy tên mẫu nào? → Ai chọn hành động ở từng bước?**. Mở **Mục tiêu tìm kiếm và nguồn VM đã trả** tại bước 4. Trong lời nhắc số 23, bộ điều phối đặt câu hỏi liệu phản hồi của một lời gọi gửi tệp có được xử lý tiếp. Qwen chọn truy vấn ở sự kiện 24. Agent ghi mục tiêu ở 25, gọi VM ở 26 và nhận kết quả ILSpy ở 27. Ở sự kiện 28, bộ kiểm ghi đủ bằng chứng cho liên kết tĩnh `send-response`. Muốn xem dòng nguồn, chuyển sang **Bản đồ chứng cứ**, chọn đường nối tương ứng rồi mở các lần kiểm liên kết.

| Gomorrah, cùng SHA-256 và Qwen3 8B | Lượt trước · `20261129T121456_172265da` | Lượt mới · `20261129T200236_c9bfc5c6` |
|---|---:|---:|
| Phản hồi Qwen / yêu cầu | 65/65 | 65/65 |
| Lệnh công cụ có quan sát VM | 17/17 | 17/17 |
| Lần tìm khớp mục tiêu, truy vấn Qwen, mã nguồn và SHA-256 đầu ra ban đầu | 15/15 | 15/15 |
| Lần tìm chỉ có một loại hành động được phép | 4 | 4 |
| Lần tìm chỉ có một truy vấn để chọn cho nguồn đó | 3 | 2 |
| Kết quả kiểm liên kết | 1 có chứng cứ, 14 cần kiểm thêm | 1 có chứng cứ, 14 cần kiểm thêm |
| Nhận định giữ / loại | 37 / 2 | 37 / 2 |
| Thời gian báo cáo | 579,32 giây | 575,11 giây |

Ở lượt trước, mỗi lần tìm có một nguồn khả dụng và một mục tiêu chung trong lời nhắc. Ở lượt mới, lời nhắc gắn mục tiêu với từng mã chứng cứ được đề nghị. Phép kiểm tra lại đọc đúng thông điệp đã gửi, JSON Ollama trả, đối số đưa sang VM, tên công cụ và mã băm đầu ra ban đầu. Trường hợp có hai nguồn với hai mục tiêu khác nhau được kiểm bằng test phần mềm. Hai lượt Gomorrah này dùng một nguồn ILSpy cho mỗi lần tìm. [Hồ sơ đã lược dữ liệu riêng của từng bước](../deliverables/real-demo-evidence/gomorrah-search-targets.json)

Cả hai lượt kết luận **đáng ngờ** trên mẫu có nhãn độc. Bộ kiểm không xác nhận được dữ liệu thu thập đã đi vào lần gửi. Riêng lượt mới, bước chốt verdict còn thiếu cả căn cứ đọc dữ liệu nhạy cảm trong danh sách câu được dẫn. Có đủ 15/15 biên nhận giúp truy lại các quyết định, còn việc chấm đúng từng hành vi cần đáp án độc lập. Nhãn danh mục và tên tệp đăng ký xuất hiện trong 0/65 yêu cầu theo phép dò của hệ thống ở mỗi lượt. Cả hai báo cáo đều là phân tích tĩnh trên mẫu phát triển.

Từ thư mục dự án, chạy `.\.venv\Scripts\python.exe -m eval.search_target_study` để tính lại bảng. Trên máy lab, thêm `--verify-private` để đối chiếu với hai nhật ký và báo cáo riêng. Mở rộng bảng kết quả trên từng lượt khác bằng mục **Nhật ký**.

### Cách bộ điều phối và model chia việc

Người dùng chọn mẫu. Web trên Windows gọi bộ điều phối, Ollama suy luận ở máy thật, các công cụ phân tích tĩnh đọc mẫu bên trong VM. Sau mỗi quan sát, bộ điều phối lập danh sách hành động hợp lệ theo định dạng tệp, chứng cứ hiện có, phần còn thiếu và ngân sách. Khi điều tra một liên kết, mã chương trình chọn loại liên kết cần kiểm và đề xuất các từ tìm. Qwen chọn hành động và đối số trong schema của bước đó. VM trả kết quả thực. Bộ kiểm chỉ nâng trạng thái liên kết khi quan sát có chứng cứ phù hợp. Qwen viết nhận định từ những đoạn được gửi và báo cáo giữ cả dấu vết duyệt.

Như vậy, khi thầy hỏi “cái gì do model chọn?”, nhóm có thể mở chính schema và biên nhận của bước đó. Ở một số bước bộ điều phối chỉ cho một hành động, nhưng Qwen vẫn có thể có nhiều truy vấn để chọn. Số kết quả khớp một từ và quyết định của Qwen duyệt lại câu do chính nó viết đều cần được đối chiếu với nguồn. [Bộ điều phối](../stealer_agent/engine.py) · [Bộ kiểm nhật ký](../eval/model_identity.py)

## Các bước đã diễn ra trên ba mẫu phát triển

| Lượt | Lệnh tới VM | Bước chỉ có 1 loại hành động hợp lệ trong schema | Truy vấn tìm khớp lựa chọn Qwen và nguồn | Trong đó có nhiều truy vấn để chọn | Kết quả kiểm liên kết theo từng bước |
|---|---:|---:|---:|---:|---|
| PythonStealer · `20261128T021511_bec5b2e5` | 17 | 5 | 12 | 11 | 1 có chứng cứ, 11 cần kiểm thêm |
| Gomorrah · `20261128T030521_c76fc69a` | 17 | 4 | 15 | 14 | 15 cần kiểm thêm |
| Mercurial · `20261128T031606_ca91de35` | 17 | 5 | 14 | 9 | 11 cần kiểm thêm, 1 chưa tìm thấy |

Mỗi hàng đếm những bước đã gửi lệnh tới VM. Số loại hành động là số tên khác nhau trong schema lúc đó, kể cả lựa chọn kết thúc nếu được phép. Các lần kiểm có thể quay lại cùng một liên kết. Có 41 truy vấn tìm và 39 lần kiểm liên kết có sự kiện kết quả. Những lượt cũ này cho Qwen thấy tên đăng ký mẫu. Việc dùng mã trung tính trong các lượt sau và phép kiểm rò tên đã có biên bản riêng. [So sánh hai cách đặt tên](DOI_CHIEU_TEN_MAU.md)

## Bấm kiểm trong demo

### Đối số nào đến từ Qwen?

Trên máy chỉ có bản Git của nhóm, chạy `.\scripts\Start-Web.ps1 -HistoryOnly`, mở **Đánh giá**, chọn mẫu rồi mở **Đối chiếu phản hồi Qwen với lệnh thật gửi VM**. Chọn mã lượt để xem từng bước, tên tham số và số sự kiện. Với PythonStealer, so lượt đầu với lượt sử dụng mã trung tính. Các bản ghi chi tiết riêng tư nằm trên máy lab.

Trên máy có nhật ký, chọn lượt PythonStealer `20261128T132617_7af6d50a` rồi mở **Nhật ký → Model thấy tên mẫu nào? → Ai chọn hành động ở từng bước?**. Mỗi hàng cho biết số lựa chọn hợp lệ khi đó, thứ tự bốn sự kiện và tên tham số của từng bên. Ví dụ trong lượt này, VM nhận thêm tùy chọn kiểm tra dòng dữ liệu một lần và tùy chọn kiểm tra ghi/nén hai lần. Bộ điều phối thêm các cờ này sau khi đọc kết quả bước trước. Qwen chọn hành động và đối số trong phạm vi schema. Chữ “khớp” cho biết những giá trị Qwen đề xuất đã tới lệnh VM sau khi phân giải mã mẫu và chuẩn hóa khoảng trắng ngoài truy vấn.

| Nhật ký được kiểm lại | JSON Ollama khớp quyết định đã ghi | Lệnh VM giữ đủ giá trị model đã chọn | Lệnh có thêm trường từ bộ điều phối |
|---|---:|---:|---:|
| PythonStealer, Gomorrah, Mercurial ở bảng ba mẫu | 51/51 | 51/51 | 0/51 |
| PythonStealer chạy sau, dùng mã `case.bin` | 17/17 | 17/17 | 3/17 |

Đây là bốn lượt trên ba tệp. Ba lượt đầu vẫn lộ tên đăng ký mẫu cho model. Lượt sau đổi mã mẫu ở ranh giới gọi VM trong cả 17 lệnh. Kết quả kiểm đối số cho biết phần mềm đã thực hiện quyết định nào. Ý nghĩa của một hành vi và verdict cần đối chiếu riêng với dòng nguồn. Từ Git chạy `python -m eval.dispatch_origins`. Trên máy giữ nhật ký, thêm `--verify-private` để tính lại từ phản hồi gốc. [Các sự kiện được đối chiếu](../deliverables/real-demo-evidence/stealer-dispatch-origins.json)

Để xuất phép đối chiếu các lựa chọn của một lượt trên máy lab, chạy `python -m eval.model_identity 20261128T030521_c76fc69a --choices`. Mỗi bước trong `react_choices` có chỉ mục yêu cầu, phản hồi, lệnh gửi và quan sát để lần lại nhật ký.

1. Trên máy giữ nhật ký, mở PowerShell tại thư mục dự án và chạy `.\scripts\Start-Web.ps1 -HistoryOnly`. Mở `http://127.0.0.1:4180`. Chế độ này đọc được các lượt có sẵn ngay cả khi Ollama và VM đang tắt. Khi cần trình diễn lượt suy luận mới, chạy `.\scripts\Start-Web.ps1` rồi chọn mẫu và bấm **Chạy điều tra**. [Hướng dẫn khởi động](TEAM_SETUP.md)
2. Tìm lượt Gomorrah ở bảng trên. Vào **Nhật ký**, mở **Model thấy tên mẫu nào?** rồi **Ai chọn hành động ở từng bước?**. Kiểm số lựa chọn, mã sự kiện phản hồi Qwen, mã lệnh sang VM, mã quan sát và kết quả kiểm liên kết.
3. Vào **Hỏi đáp → Tra dòng VM và yêu cầu gửi Qwen**. Chọn đầu ra ILSpy `ev_98a9e5cedd7b4e5a`. Nhập từng dòng ở bảng dưới và mở **Biên nhận yêu cầu và phản hồi**. Số dòng là tọa độ trong đầu ra công cụ. Ô truy vấn ở đây không sửa báo cáo.
4. Tại **Đánh giá**, chọn **Gomorrah → So sánh đoạn thực gửi và hai cách chọn thêm dòng**. Chọn một mục và bấm **Mở dòng trong lượt gốc**. Danh sách mục này có được sau khi chấm. Mỗi lần tra lại đọc cùng nhật ký, kiểm chuỗi băm và đối chiếu số dòng với nội dung thông điệp.

| Dòng ILSpy | Quan sát VM | Yêu cầu Qwen ở các bước được kiểm | Có thể trình bày |
|---:|---|---|---|
| 3516 | Có, gồm sự kiện #33 | #127 và #175, phản hồi #128 và #176 | Dòng cụ thể đã có mặt khi Qwen viết. Nội dung kết luận vẫn cần chấm. |
| 1119 | Có ở #61 và #103 | Vắng trong 13 yêu cầu đã kiểm | Công cụ đã trả dòng này. Phần viết và duyệt được kiểm chưa dùng nó. |
| 37 | Vắng trong nguồn này ở lượt này | Vắng trong 13 yêu cầu đã kiểm | Nhật ký này chưa cung cấp nội dung dòng 37 để kết luận. |

Phép tra kiểm bốn loại yêu cầu `card_generate`, `operation_review`, `technique_review`, `flow_review`. Các bước ReAct, tổng hợp hoặc duyệt khác nằm ngoài phạm vi. Giao diện ghi “chưa xác định” nếu không có yêu cầu phù hợp hoặc thiếu dữ liệu cần để kiểm. Khi tìm thấy dòng, giao diện ghi riêng số phản hồi liền sau nếu ghép được. Bản công khai chỉ giữ tọa độ, số sự kiện và mã băm. [Biên nhận kiểm qua trình duyệt](../deliverables/real-demo-evidence/web-source-window-check.json)

## Thử đổi cách chọn đoạn

Nhóm lấy 24 yêu cầu viết câu đã ghi trong ba lượt trên. Mỗi phương án thử giữ nguyên mọi trích đoạn cũ và giới hạn số byte UTF-8 của từng thông điệp người dùng. Phần dung lượng dành được khi đổi cách ghi số dòng được dùng cho tối đa một đoạn riêng, dài nhất chín dòng, của đúng đầu ra VM đã đọc. Hai phương án chọn đoạn trước khi đối chiếu đáp án. Chỉ yêu cầu gốc đã chạy Qwen. [Biên bản tọa độ](../deliverables/real-demo-evidence/source-section-coverage.json)

| Cách chọn | Dòng mới so với các đoạn viết câu gốc | Mục có đủ dòng trong cùng một đoạn gửi hoặc dự kiến gửi | Trong 18 mục bỏ sót cần thêm dòng, số mục được bổ sung đủ |
|---|---:|---:|---:|
| Các đoạn thực gửi Qwen | 0 | 45/97 | 0/18 |
| Thêm quanh vị trí tìm hoặc thao tác đã quan sát | 29 | 47/97 | 0/18 |
| Thêm quanh tên có dạng lời gọi | 111 | 45/97 | 0/18 |

Hai mục Gomorrah có thêm đủ dòng theo phương án thứ nhất đều đã có câu được giữ ở báo cáo gốc. Trên Mercurial, phương án thứ hai thêm được dòng 768 cho một mục, nhưng vẫn thiếu dòng 765. Nhóm giữ cấu hình mặc định. Việc đo recall, F1 và verdict cần báo cáo thật cùng bộ đáp án độc lập. Bảng chấm gộp ba mẫu phát triển vẫn có P 89,74%, R 36,08%, F1 51,47% và verdict đúng 0/3 theo tiêu chí lành/độc. [Bảng chấm](CHAM_BA_MAU_WEB.md)

Từ thư mục gốc, chạy `python -m eval.section_coverage` để tính lại độ phủ từ các khoảng dòng công khai. Trên máy còn giữ nhật ký, thêm `--verify-private` để dựng lại toàn bộ hai phương án từ input thực và so từng byte qua hash. Việc tiếp theo là chốt đáp án và tập giữ riêng trước khi thay cách lấy chứng cứ, sau đó so quy trình cố định và agent trên cùng điều kiện về số lần gọi, thời gian và số nhận định đúng. [Các việc cần phân công](CONG_VIEC_CON_LAI.md)
