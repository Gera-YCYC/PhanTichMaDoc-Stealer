# Kịch bản quay StealerLab · Buổi 8

**Thời lượng dự kiến 6 phút 40 giây.** Chỉ đọc phần trích dẫn. Dừng một nhịp ở mỗi con số hoặc dòng chứng cứ để người xem kịp theo dõi. Nếu quay một mình, thu riêng cửa sổ StealerLab và đặt lời thoại ở cửa sổ khác.

**Quay trực tiếp với máy ảo.** Ở thư mục dự án chạy `.\scripts\Start-Web.ps1 -ShowVM`. Giữ cửa sổ điều khiển và cửa sổ theo dõi mở. Quay cả màn hình nếu cần chuyển giữa Chrome và VMware. Màn hình Ubuntu có chữ **STEALERLAB / VM TOOL MONITOR**. Nếu web đã bật, có thể mở riêng màn hình VM từ PowerShell thứ hai bằng `.\.venv\Scripts\python.exe -m scripts.show_vm`.

**Đoạn quay trực tiếp nên đặt sau câu mở đầu** · Chọn `public_python2024.bin` trong **Mẫu trong VM**, bấm **Kiểm tra nhanh trong VM**, chuyển sang VMware. Chỉ ba dòng `OK` liên tiếp và 12 ký tự đầu SHA-256. Thử lại với `public_gomorrah.bin` để thấy công cụ cuối thay đổi. Có thể thao tác ở menu VMware bằng cách bấm vào vùng đen rồi nhấn **1 + Enter** cho Python, **2 + Enter** cho Gomorrah, **3 + Enter** cho ASP.NET. Đợi ít nhất 6 giây giữa hai lần chọn. Khi VMware đang giữ chuột, bấm **Ctrl + Alt** để về Windows. Nếu giao diện VM chưa nhận phím, dùng nút trên web. Số Calls là tổng lượt gọi của phiên dịch vụ VM.

> Em chọn một tệp có sẵn trong máy ảo. Mỗi dòng vàng cho biết công cụ bắt đầu, dòng xanh là kết quả vừa trả về. Em đối chiếu mã băm để chắc chắn các bước đang xét cùng tệp. Với mẫu Python, sau nhận dạng và kiểm tra định dạng, hệ thống đi vào nhánh PyInstaller. Với mẫu .NET, hệ thống gọi ILSpy. Đây là bước kiểm tra công cụ theo quy trình cố định, còn bây giờ em sẽ trình bày cách agent chọn hành động.

**Quay lượt ReAct mới** · Trên web chọn lại Python, bấm **Chạy điều tra** đúng một lần sau khi bắt đầu ghi hình. Tab **Nhật ký** cho thấy mã lượt mới và tiến trình. Đặt cạnh VMware hoặc chuyển cửa sổ khi có bước gọi công cụ. Lúc Qwen suy luận hoặc duyệt kết quả, VM có thể chưa nhận thêm lệnh. Chờ báo cáo của đúng lượt đó. Khi cắt đoạn chờ, giữ mã lượt ở hai đầu. Một lượt mới có thể đi qua các bước khác và cho số liệu khác. Dùng số liệu đúng trên màn hình. Nếu lượt dừng do tài nguyên, giữ thông báo lỗi và chuyển sang ca đã lưu có mã bên dưới.

**Quay lại phần phân tích kết quả** · Tám cảnh dưới đây dùng lượt Python thật đã lưu ngày 20/12 và bảng đánh giá của cùng đợt. Khi chuyển từ lượt vừa chạy sang lượt này, nói rõ “Em xin mở lại lượt mà nhóm đã đối chiếu từng nhận định để trình bày bảng điểm.” Thời lượng 6 phút 40 giây tính riêng tám cảnh.

**Mở trước khi quay.** [Ca PythonStealer ngày 20/12](http://127.0.0.1:4180/#run=20261220T142726_7fb6bbe1). Nếu cần mở lại lab từ thư mục dự án, chạy `.\scripts\Start-Web.ps1` trong PowerShell. Tại **Lịch sử** tìm `7fb6bbe1` rồi chọn đúng lượt. Máy phải có nhật ký gốc để mở chứng cứ. Đối chiếu `public_python2024.bin`, `suspicious`, 17 lần gọi công cụ, 59 lần gọi model, 559 giây. Phóng vừa màn hình để thấy cả hai cột.

**Phần trực tiếp.** Kiểm tra trạng thái lab và train mô hình xếp hạng trên CPU. Phần điều tra đọc nhật ký ReAct thật đã lưu. Nút **Chạy điều tra** khởi tạo lượt khác. Lượt Python gốc mất hơn 9 phút. Khi chỉ xem lại, có thể mở lab bằng `.\scripts\Start-Web.ps1 -HistoryOnly` sau khi tắt phiên hiện tại và dùng phương án đọc bảng ở cảnh 6.

## 00:00–00:35 · Câu hỏi điều tra

**Thao tác** · Giữ nguyên đầu trang PythonStealer. Trỏ vào tên mẫu, mã lượt và chữ `suspicious`. Chưa mở đoạn mã.

> Thưa thầy, nếu một chương trình vừa đọc dữ liệu trình duyệt, vừa có chức năng gửi thư, liệu mình đã đủ căn cứ kết luận nó gửi chính dữ liệu vừa đọc chưa? Đó là câu hỏi nhóm em đặt ra khi xây dựng StealerLab, một AI agent phân tích tĩnh stealer .NET và Python theo mô hình ReAct. Em sẽ dùng một ca thực tế để chỉ ra agent tìm được gì và vì sao kết luận ở đây vẫn là nghi vấn.

## 00:35–01:10 · Máy thật, máy ảo và mô hình

**Thao tác** · Bấm nút trạng thái **Ollama sẵn sàng · VM cô lập** để kiểm tra kết nối. Giữ chuột trên nút để thấy tên model. Chỉ vào **Lịch sử** và bốn số đầu trang. Chỉ đọc tình trạng đang hiển thị.

> Máy thật chạy giao diện, bộ điều phối và Qwen3 8B qua Ollama. Máy ảo cô lập giữ mẫu và chạy các công cụ phân tích tĩnh. Mô hình nhận đặc trưng và trích đoạn đã lọc. Nhóm em không thực thi mẫu. Phần em đang mở là nhật ký của lần điều tra đã hoàn tất. Riêng ca Python mất 559 giây, có 17 lần gọi công cụ và 59 lần gọi mô hình, bao gồm cả viết và kiểm tra báo cáo.

## 01:10–02:00 · Ai quyết định bước tiếp theo?

**Thao tác** · **Nhật ký → Model thấy tên mẫu nào? → Ai chọn hành động ở từng bước?**. Dừng ở `case.bin` và `17/17`. Cuộn đến bước 3 và 4. Mở **Các hành động được phép** ở bước 4. Thu gọn trước khi đổi tab.

> ReAct nghĩa là sau mỗi kết quả, agent xem mình còn thiếu bằng chứng gì rồi chọn hành động tiếp theo trong danh sách được phép. Mẫu được gọi bằng tên trung tính case.bin. Cả 17 quan sát đều khớp mã băm của cùng một mẫu. Ở bước ba, công cụ dịch ngược Python gặp lỗi. Sang bước bốn, agent chuyển sang đọc các lệnh bytecode. Ở đây thầy có thể đối chiếu phản hồi số 23 của Qwen, lần gọi máy ảo số 24 và kết quả số 25. Trong 17 lần gọi, có 5 lần bộ điều phối chỉ cho phép một loại hành động.

## 02:00–03:15 · Vì sao đường nối còn thiếu?

**Thao tác** · **Bản đồ chứng cứ**. Chỉ dòng **7/8 thao tác** và **4/7 đường nối**. Bấm dòng mũi tên **↳ Cần kiểm tra thêm** giữa **Ghi ra tệp** và **Tạo bản nén**. Mở **Đối chiếu đích ghi với thư mục nén**, sau đó **Đối chiếu hai nhánh trả về và điều kiện ghi**. Chọn **Xem đoạn mã đã dẫn** ở trích dẫn đầu và cuối. Dừng ở dòng 137 và 122–124.

> Mỗi ô trên bản đồ là một thao tác. Mỗi mũi tên là một nhận định riêng về đường đi của dữ liệu. Ca này có căn cứ cho bảy trên tám thao tác nhưng mới xác nhận được bốn trên bảy đường nối. Em lấy ví dụ đoạn ghi tệp rồi nén. Đường dẫn ghi nằm trong thư mục mà chương trình dự kiến nén. Tuy nhiên, khi kiểm lại mã từ nhật ký, mình thấy một nhánh có thể trả về None ở dòng 137. Kết quả từ dòng 299 được chuyển vào hàm ghi tại dòng 308. Điều kiện ở dòng 122 sẽ bỏ qua lệnh ghi ở dòng 124 nếu giá trị là None. Vì vậy, mình vẫn cần chứng cứ cho thấy đúng tệp với đúng nội dung còn tồn tại vào lúc nén. Đó là lý do mũi tên này vẫn ghi cần kiểm tra thêm.

## 03:15–04:05 · Kiểm lại Python và .NET

**Thao tác** · **Đánh giá → Mẫu dùng để đối chiếu → Ba mẫu chạy cùng bản agent → Đợt kiểm chứng → 20/12 · Đối số tại lời gọi .NET**. Mở **PythonStealer · Kiểm lại hai thao tác xử lý thư**. Chỉ A20, A21 và dòng 103–109. Mở **Gomorrah · Hai câu bị loại ở bước kiểm tra trích dẫn**. Trỏ vào C44, C45. Bấm C44 nếu có thời gian xem nguồn.

> Nhóm kiểm lại cùng 12 truy vấn Python và tìm thêm hai thao tác đủ căn cứ. Dòng 102 gắn phần đính kèm, dòng 103 chuyển thư thành chuỗi. Đoạn 103 đến 109 cho thấy chuỗi này đi vào lời gọi gửi. Mình vẫn chưa xác nhận nội dung tệp trong thư hay việc thư được giao. Ở nhánh .NET, Qwen đã chọn hai câu về đối số hàm nhưng bộ kiểm trích dẫn loại nhầm. Sau khi sửa, cả hai qua được bước kiểm lại. Điểm tổng vẫn tính trên ba báo cáo gốc.

## 04:05–04:55 · Train trực tiếp trên CPU

**Thao tác** · **Gán nhãn → Ranker có tìm đúng lời gọi hàm?**. Chỉ dòng **Gộp** rồi bấm **Train lại 300 bước trên CPU** một lần. Chờ dòng **Đã train 300 bước**. Đọc loss thực tế. Nếu nút bị khóa, chỉ đọc bảng đã lưu và bỏ câu nói về lần train trực tiếp.

> Khi một từ khóa xuất hiện ở nhiều nơi, agent cần ưu tiên chỗ có lời gọi hàm thật. Nhóm em huấn luyện mô hình hồi quy logistic để xếp hạng các dòng đó. Qwen3 8B dùng trọng số có sẵn. Ở đây em vừa chạy lại 300 bước trên CPU, hàm mất mát giảm từ khoảng 0,69 xuống 0,30. Trên 29 truy vấn giữ riêng, lấy dòng đầu theo thứ tự xuất hiện đúng 9 lần. Bộ xếp hạng đang dùng và bản train thử đều đúng 24 lần. Phép đo này đánh giá khả năng tìm dòng, còn kết luận độc hay lành được chấm riêng.

## 04:55–05:30 · Khi luật YARA báo nhầm

**Thao tác** · Mở tab **YARA → Báo nhầm đã ghi trên tệp sạch**. Đặt con trỏ lần lượt ở `1/38`, dòng `clean_ytdlp_20240806.bin` và `0/38`.

> Với luật YARA, nhóm có lưu một lần luật nhận nhầm tệp sạch. Lượt đầu có một báo nhầm trong 38 tệp. Nhóm chuyển trường hợp đã biết đó vào tập phát triển để sửa luật. Lần kiểm sau, tệp này hết báo nhầm và 38 tệp sạch giữ riêng cũng không phát cảnh báo. Hai lượt có cách chia tập khác nhau. Để đánh giá khả năng phát hiện biến thể mới, nhóm vẫn cần thử luật đã chốt trên các mẫu độc giữ riêng.

## 05:30–06:40 · Bảng điểm và kết luận

**Thao tác** · Trở về **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET**. Chỉ ba hàng verdict. Dừng tại **Đối chiếu từng nhận định**, rồi **Độ bao phủ trên hai mẫu stealer → Sau tự duyệt**. Giữ bảng trên màn hình ba giây cuối.

> Nhóm dùng hai mẫu công khai thay cho I và J là Gomorrah .NET và PythonStealer đóng gói bằng PyInstaller, cùng một tệp sạch là ASP.NET Compiler. Agent kết luận đúng tệp sạch. Cả hai mẫu độc dừng ở mức nghi vấn nên điểm kết luận là một trên ba. Sau tự duyệt, cả 93 câu đều dẫn được dòng nguồn, nhưng khi đối chiếu nội dung chỉ có 88 câu đúng, ba câu sai và hai câu thiếu căn cứ.
>
> Nếu tính theo từng ý trong đáp án của hai stealer, nhóm khớp 44 trên 76 ý. Precision đạt 95,65 phần trăm. Recall là 57,89 phần trăm và F1 là 72,13 phần trăm, còn dưới yêu cầu. Nhóm cần tìm đúng thêm ít nhất mười ý để đạt ngưỡng recall. Ưu tiên tiếp theo là kiểm tra các đường nối còn thiếu, chạy lặp ba lần cùng phiên bản và nhờ người khác chấm độc lập. Qua ca này, thầy có thể mở từng nhận định để xem agent dựa vào đâu và còn thiếu chứng cứ gì. Em cảm ơn thầy.

## Khi cần rút xuống 3 phút

- **00:00–00:30** · Dùng câu hỏi mở đầu, chỉ VM, Ollama và mã lượt Python. Nói rõ đang đọc nhật ký thật.
- **00:30–01:00** · Chỉ bước 3 và 4 trong Nhật ký. Kể lại lần dịch ngược gặp lỗi và chuyển sang bytecode.
- **01:00–01:55** · Mở mũi tên ghi tệp → nén. Chỉ dòng 137 và 122–124. Giải thích vì sao thao tác có bằng chứng nhưng đường nối còn thiếu.
- **01:55–02:20** · Mở bảng Gộp trong Gán nhãn. Nêu 9/29 và 24/29. Nói đúng tên phần nhóm đã train.
- **02:20–03:00** · Chốt bằng 1/3 verdict, 44/76 ý, F1 72,13% và mục tiêu cải thiện recall.

## Phiếu nhắc khi vấn đáp

- **Vì sao chọn Qwen3 8B?** Hướng 6 yêu cầu tối thiểu 7B. Qwen3 8B đáp ứng quy mô, chạy cục bộ qua Ollama và đã cho phản hồi có cấu trúc đối chiếu được với VM. Chưa đủ phép so cùng điều kiện để nói 8B tốt hơn 7B trên toàn bài.
- **I và J ở đâu?** Slide ghi I là .NET 5.632 byte và J là PyInstaller khoảng 8 MB. Nhóm dùng mẫu công khai cùng nền tảng do chưa có bộ gốc. Gomorrah 85.041 byte và PythonStealer 22.183.360 byte. Điểm là kết quả kỹ thuật trên bộ phát triển.
- **Vì sao precision cao mà kết luận chỉ đúng một mẫu?** Precision tính 44 ý đúng trên 46 ý được nêu theo bộ đáp án. Recall tính 44 ý trên 76 ý cần tìm. Verdict xét riêng từng tệp, hai ca thiếu đường nối thu thập → gửi vẫn bị tính trượt.
- **Tự duyệt có luôn tốt hơn?** Số câu thiếu căn cứ giảm từ 5/101 xuống 2/93, đồng thời mất ba ý đúng. F1 giảm từ 73,44% xuống 72,13%. Nhóm cần kiểm từng ý trong câu ghép.
- **Còn tiêu chí nào chưa xong?** Mốc buổi 8 cần sản phẩm hoàn chỉnh và bảng đánh giá. Recall cần ≥70%, F1 ≥75%, mức xuất sắc ≥80%, verdict cần 3/3. Độ ổn định Python đợt cũ là 28/40, tức 70%, mục tiêu ≥80%. Có 0/11 cặp thử câu chèn đổi kết luận, cả 11 đối chứng đều bỏ ngỏ. Cần đối chứng có kết luận xác định.
- **Tại sao có hai số YARA?** Cảnh 7 là lịch sử một lần sửa báo nhầm. Bảng 4.1 tổng hợp phạm vi phát triển 5/5 tệp độc và 0/39 tệp sạch báo nhầm. Khi đọc số phải nêu đúng bộ thử.

**Kết thúc.** Dừng ghi hình rồi bấm **Tắt lab** khi dùng xong. Chờ lab dừng VM và dịch vụ mô hình. Nếu cần ghi lại, mở đúng lượt theo mã.

**Tài liệu đối chiếu** · [Bảng 4.1](../BIEU_DO_THONG_SO_DU_AN.md#tien-do) · [Ba nhật ký và hai phép kiểm riêng](DOI_CHIEU_LOI_GOI.md) · [Huấn luyện](HUAN_LUYEN_TRUY_VAN.md) · [Biên nhận ba lượt](../deliverables/real-demo-evidence/web-field-20261220.json)
