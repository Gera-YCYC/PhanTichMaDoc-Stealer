# Kịch bản quay StealerLab · Buổi 8

## Quay từ lúc máy ảo còn tắt

**Bắt đầu ở cửa sổ `Demo-Buoi-8.cmd`.** Mở tệp này ở thư mục gốc trên máy lab đã cài đặt. Nếu đã có phiên lab đang mở, chờ lượt hiện tại kết thúc, bấm **Tắt lab** và chờ PowerShell xác nhận VM và Ollama đã dừng. Các mẫu, công cụ và trọng số đã được cài từ trước. Phần trình diễn bắt đầu từ lúc khởi động hệ thống.

1. Bật ghi toàn màn hình khi thấy dòng **Nhan Enter de bat dau khoi dong lab**. Nhấn **Enter** một lần. Có thể thay thao tác này bằng lệnh `.\scripts\Start-Web.ps1 -ShowVM` từ PowerShell tại thư mục gốc.
2. Quay VMware bật Ubuntu. Chờ khởi động, kiểm tra mô hình, đồng bộ mã và xác nhận cách ly. Giữ các cửa sổ điều khiển mở. Khi hiện `stealer-lab login:`, để trống và chờ cửa sổ điều khiển đến bước `[3/3]`. Kết nối dùng khóa SSH đã cấu hình trên máy lab. Màn hình Ubuntu tự chuyển sang **VM TOOL MONITOR**. Khi VMware giữ chuột, nhấn **Ctrl + Alt** để về Windows.
3. Đặt cửa sổ web mới bên trái, VMware bên phải. Nếu cần, mở [Điều tra mới](http://127.0.0.1:4180/#new) sau khi web sẵn sàng. Trên máy ảo chỉ vào `Default route: none`, mã phiên và `Calls: 0`. Trên web chỉ vào tên mô hình, trạng thái VM, **Chưa chạy** và các bộ đếm 0. Lịch sử lúc này đang thu gọn.
4. Trong **Mẫu trong VM** chọn `public_python2024.bin`. Bấm thẳng **Chạy điều tra** một lần. Để dành **Kiểm tra nhanh trong VM** cho phần phụ sau khi quay, vì nút này gọi ba công cụ theo quy trình cố định và làm tăng bộ đếm VM.
5. Mở **Nhật ký**, đọc mã lượt mới trên web. Dòng mới nhất xuất hiện phía trên. Quay lúc agent gọi công cụ đầu tiên, VM hiện `START` rồi trả trạng thái và phần đầu SHA-256. Đối chiếu với thông tin của cùng mẫu sau khi có báo cáo. Trong lúc Qwen tổng hợp, số yêu cầu mô hình có thể tăng dù công cụ VM đang chờ.
6. Sau khi hoàn tất, giữ nguyên mã lượt. Ghi lại số lần gọi, thời gian và kết luận của chính lượt vừa chạy. Mở **Bản đồ chứng cứ** → chọn một nút và một đường nối → **Nhận định** → **Hỏi đáp**. Hỏi “Mắt xích nào còn thiếu bằng chứng?” rồi mở trích dẫn. Xem tiếp **YARA**, **Gán nhãn**, **Đánh giá**. Với .NET, chọn `public_gomorrah.bin` và điều tra lượt mới. Có thể dùng `clean_ms_aspnet_compiler.bin` làm đối chứng lành. Bộ đếm trên VM tính cả phiên dịch vụ, bộ đếm trên web tính riêng từng lượt.
7. Kết thúc bằng **Tắt lab**, chờ xác nhận dừng. Muốn quay lại từ lúc máy tắt, mở lại tệp khởi động. Làm mới trang chỉ thay đổi giao diện và giữ nguyên phiên VM.

**Lời thoại khi máy khởi động**

> Em bắt đầu từ lúc máy ảo đang tắt. Windows chạy giao diện và mô hình Qwen3 8B. Ubuntu giữ mẫu và cung cấp các công cụ phân tích tĩnh. Khi web sẵn sàng, bộ đếm trên máy ảo vẫn bằng 0. Bây giờ em chọn mẫu và yêu cầu agent bắt đầu. Mỗi dòng mới bên phải là một sự kiện của dịch vụ trong VM. Nhóm em đọc cấu trúc và mã của mẫu, không thực thi mẫu.

**Thời lượng.** Dự trù khoảng 10 phút cho một lượt Python, cộng thời gian khởi động và thuyết trình. Nếu rút ngắn phần chờ, giữ mã lượt ở cả hai đầu đoạn cắt. Lỗi công cụ, bước thay thế và kết luận chưa đủ chứng cứ đều là kết quả cần giải thích.

## Tám cảnh trình bày kết quả đã chấm

Các mốc dưới đây tính riêng 6 phút 40 giây thuyết trình. Lời thoại dùng lượt `20261221T003700_fa49d93a`. Mở **Lịch sử**, tìm `fa49d93a` hoặc mở [Python 2024 · Lượt 2](http://127.0.0.1:4180/#run=20261221T003700_fa49d93a). Nếu trình bày lượt vừa chạy, đọc số liệu trên màn hình. Khi chuyển sang hồ sơ đã chấm, nói “Em xin mở lượt nhóm đã đối chiếu từng nhận định để trình bày bảng điểm.” Nếu chỉ đọc kết quả, dùng `.\scripts\Start-Web.ps1 -HistoryOnly` và bỏ qua thao tác train trực tiếp.

## 00:00–00:35 · Câu hỏi điều tra

**Thao tác** · Giữ nguyên đầu trang PythonStealer. Trỏ vào tên mẫu, mã lượt và chữ `suspicious`. Chưa mở đoạn mã.

> Thưa thầy, nếu một chương trình vừa đọc dữ liệu trình duyệt, vừa có chức năng gửi thư, liệu mình đã đủ căn cứ kết luận nó gửi chính dữ liệu vừa đọc chưa? Đó là câu hỏi nhóm em đặt ra khi xây dựng StealerLab, một AI agent phân tích tĩnh stealer .NET và Python theo mô hình ReAct. Em sẽ dùng một ca thực tế để chỉ ra agent tìm được gì và vì sao kết luận ở đây vẫn là nghi vấn.

## 00:35–01:10 · Máy thật, máy ảo và mô hình

**Thao tác** · Khi lab đang chạy, bấm nút trạng thái **Ollama sẵn sàng · VM cô lập** để kiểm tra kết nối. Khi đang xem lịch sử, chỉ vào mã lượt, tên mô hình và bốn số đầu trang.

> Máy thật chạy giao diện, bộ điều phối và Qwen3 8B qua Ollama. Máy ảo cô lập giữ mẫu và chạy các công cụ phân tích tĩnh. Mô hình nhận đặc trưng và trích đoạn đã lọc. Phần em đang mở là nhật ký của lần điều tra đã hoàn tất. Lượt Python này mất khoảng 518 giây, có 17 lần gọi công cụ và 62 lần gọi mô hình, bao gồm cả viết và kiểm tra báo cáo.

## 01:10–02:00 · Ai quyết định bước tiếp theo?

**Thao tác** · **Nhật ký → Model thấy tên mẫu nào? → Ai chọn hành động ở từng bước?**. Dừng ở `case.bin` và `17/17`. Cuộn đến bước 3 và 4. Mở **Các hành động được phép** ở bước 4. Thu gọn trước khi đổi tab.

> ReAct nghĩa là sau mỗi kết quả, agent xem mình còn thiếu bằng chứng gì rồi chọn hành động tiếp theo trong danh sách được phép. Mẫu được gọi bằng tên trung tính case.bin. Cả 17 quan sát đều khớp mã băm của cùng một mẫu. Ở bước ba, công cụ dịch ngược Python gặp lỗi. Sang bước bốn, agent chuyển sang đọc các lệnh bytecode. Ở đây thầy có thể đối chiếu phản hồi số 23 của Qwen, lần gọi máy ảo số 24 và kết quả số 25. Trong 17 lần gọi, có 5 lần bộ điều phối chỉ cho phép một loại hành động.

## 02:00–03:15 · Vì sao đường nối còn thiếu?

**Thao tác** · **Bản đồ chứng cứ**. Chỉ dòng **7/8 thao tác** và **5/7 đường nối**. Bấm **↳ Cần kiểm tra thêm** giữa **Ghi ra tệp** và **Tạo bản nén**. Mở **Đối chiếu đích ghi với thư mục nén**. Dừng ở phần đối chiếu dòng 299, 308, 123–124 và 279.

> Mỗi ô trên bản đồ là một thao tác. Mỗi mũi tên là một nhận định riêng về đường đi của dữ liệu. Ca này có căn cứ cho bảy trên tám thao tác và năm trên bảy đường nối. Em lấy ví dụ đoạn ghi tệp rồi nén. Kết quả ở dòng 299 được chuyển vào hàm ghi tại dòng 308. Khi đối chiếu dòng 123 đến 124 với lệnh nén ở dòng 279, agent thấy đường dẫn ghi nằm dưới thư mục dự kiến nén. Vẫn cần chứng cứ cho thấy đúng tệp với đúng nội dung còn tồn tại lúc nén. Vì vậy, đường nối này được đánh dấu cần kiểm tra thêm.

## 03:15–04:05 · Kiểm lại Python và .NET

**Thao tác** · Mở **Đánh giá → Demo · Python 2024 và Gomorrah .NET**. Chọn **Python 2024 · Lượt 2**, bấm C45 ở hàng **Xem trích dẫn**. Trở về **Đánh giá**, chọn **Gomorrah .NET** rồi bấm C44.

> Ở Python, dòng 102 gắn phần đính kèm, dòng 103 chuyển thư thành chuỗi. Đoạn 103 đến 109 cho thấy chuỗi này đi vào lời gọi gửi. Mình vẫn chưa xác nhận được nội dung gốc của tệp hay việc thư được giao. Sang nhánh .NET, hai câu về đối số từng bị bộ kiểm tra trích dẫn loại nhầm ở đợt trước. Báo cáo mới đã giữ cả hai và cho phép xem từng dòng làm căn cứ.

## 04:05–04:55 · Train trực tiếp trên CPU

**Thao tác** · **Gán nhãn → Ranker có tìm đúng lời gọi hàm?**. Chỉ dòng **Gộp** rồi bấm **Train lại 300 bước trên CPU** một lần. Chờ dòng **Đã train 300 bước**. Đọc loss thực tế. Nếu nút bị khóa, chỉ đọc bảng đã lưu và bỏ câu nói về lần train trực tiếp.

> Khi một từ khóa xuất hiện ở nhiều nơi, agent cần ưu tiên chỗ có lời gọi hàm thật. Nhóm em huấn luyện mô hình hồi quy logistic để xếp hạng các dòng đó. Qwen3 8B dùng trọng số có sẵn. Ở đây em vừa chạy lại 300 bước trên CPU, hàm mất mát giảm từ khoảng 0,69 xuống 0,30. Trên 29 truy vấn giữ riêng, lấy dòng đầu theo thứ tự xuất hiện đúng 9 lần. Bộ xếp hạng đang dùng và bản train thử đều đúng 24 lần. Phép đo này đánh giá khả năng tìm dòng, còn kết luận độc hay lành được chấm riêng.

## 04:55–05:30 · Khi luật YARA báo nhầm

**Thao tác** · Mở tab **YARA → Báo nhầm đã ghi trên tệp sạch**. Đặt con trỏ lần lượt ở `1/38`, dòng `clean_ytdlp_20240806.bin` và `0/38`.

> Với luật YARA, nhóm có lưu một lần luật nhận nhầm tệp sạch. Lượt đầu có một báo nhầm trong 38 tệp. Nhóm chuyển trường hợp đã biết đó vào tập phát triển để sửa luật. Lần kiểm sau, tệp này hết báo nhầm và 38 tệp sạch giữ riêng cũng không phát cảnh báo. Hai lượt có cách chia tập khác nhau. Để đánh giá khả năng phát hiện biến thể mới, nhóm vẫn cần thử luật đã chốt trên các mẫu độc giữ riêng.

## 05:30–06:40 · Bảng điểm và kết luận

**Thao tác** · Mở **Đánh giá → Demo · Python 2024 và Gomorrah .NET**. Chỉ cột Khớp ý và F1. Chọn Python lượt 2, bấm C6. Quay lại tab Đánh giá. Chọn Gomorrah, bấm C45 rồi quay về bảng. [Mở trực tiếp khi web đã chạy](http://127.0.0.1:4180/#demo-review)

> Đây là ba lần chạy đã lưu trên hai mẫu công khai. Hai lượt Python tìm đúng cùng 23 ý trên 36. Gomorrah tìm đúng 24 ý trên 40. Tính mỗi tệp một lần, nhóm khớp 47 trên 76 ý. Recall là 61,84%, cần thêm bảy ý để đạt mục tiêu của thầy.
>
> Tại C6, mô hình nhầm tên biến với tên tệp nguồn. Nhóm đã bổ sung kiểm tra và thử lại trên câu đã lưu. Với .NET, C45 cho thấy giá trị được truyền vào hàm. Muốn khẳng định hàm thực hiện thành công cần thêm bằng chứng. Cả ba lượt đều kết luận đáng nghi, trong khi nhãn tham chiếu là độc. Nhóm tính cả ba lượt là chưa đạt về kết luận và vẫn cần chấm độc lập. Em cảm ơn thầy.

## Khi cần rút xuống 3 phút

- **00:00–00:30** · Dùng câu hỏi mở đầu, chỉ VM, Ollama và mã lượt Python. Nói rõ đang đọc nhật ký thật.
- **00:30–01:00** · Chỉ bước 3 và 4 trong Nhật ký. Kể lại lần dịch ngược gặp lỗi và chuyển sang bytecode.
- **01:00–01:55** · Mở mũi tên ghi tệp → nén. Chỉ dòng 123–124 và 279. Giải thích vì sao thao tác có bằng chứng nhưng đường nối còn thiếu.
- **01:55–02:20** · Mở bảng Gộp trong Gán nhãn. Nêu 9/29 và 24/29. Nói đúng tên phần nhóm đã train.
- **02:20–03:00** · Chốt bằng bảng Demo. Khớp 47/76 ý, Recall 61,84%, còn 7 ý để đạt 70%. Kết luận trùng nhãn ở 0/3 lượt.

## Phiếu nhắc khi vấn đáp

- **Tại sao dùng Ubuntu cho tệp Windows?** Các công cụ đọc cấu trúc PE, mã .NET và gói Python ở dạng tĩnh. Nhóm chọn Ubuntu Server 2 GB để máy 12 GB còn tài nguyên chạy Qwen. Đề xuất ban đầu dự trù Windows + FLARE-VM 4–6 GB. Việc quan sát hành vi thực thi bằng Procmon hay Sysmon sẽ cần thêm môi trường Windows cô lập.
- **Vì sao công cụ có sẵn?** Cài đặt là bước chuẩn bị môi trường. Mỗi lần khởi động tạo phiên dịch vụ mới. Thời điểm agent gọi công cụ nằm trong nhật ký trên VM và trong báo cáo của từng lượt.

- **Vì sao chọn Qwen3 8B?** Hướng 6 yêu cầu tối thiểu 7B. Qwen3 8B đáp ứng quy mô, chạy cục bộ qua Ollama và đã cho phản hồi có cấu trúc đối chiếu được với VM. Chưa đủ phép so cùng điều kiện để nói 8B tốt hơn 7B trên toàn bài.
- **I và J ở đâu?** Slide ghi I là .NET 5.632 byte và J là PyInstaller khoảng 8 MB. Nhóm dùng mẫu công khai cùng nền tảng do chưa có bộ gốc. Gomorrah 85.041 byte và PythonStealer 22.183.360 byte. Điểm là kết quả kỹ thuật trên bộ phát triển.
- **Vì sao có cả 1/3 và 0/3?** Đợt 20/12 có một tệp sạch được nhận diện đúng. Bảng Demo gồm hai lượt Python và một lượt Gomorrah, cả ba đều dừng ở mức đáng nghi. Precision đo ý đúng trong các ý được nêu. Verdict chấm riêng kết luận cuối.
- **Tự duyệt có luôn tốt hơn?** Số câu thiếu căn cứ giảm từ 5/101 xuống 2/93, đồng thời mất ba ý đúng. F1 giảm từ 73,44% xuống 72,13%. Nhóm cần kiểm từng ý trong câu ghép.
- **Còn tiêu chí nào chưa xong?** Recall cần ≥70%, F1 ≥75%, mức xuất sắc ≥80%, verdict phải đúng tất cả mẫu. Độ ổn định ở bốn bộ ba Python đủ điều kiện là 54,39% đến 75%, mục tiêu ≥80%. Có 0/11 cặp thử câu chèn đổi kết luận, cả 11 đối chứng đều bỏ ngỏ. Cần đối chứng có kết luận xác định.
- **Tại sao có hai số YARA?** Cảnh 7 là lịch sử một lần sửa báo nhầm. Bảng 4.1 tổng hợp phạm vi phát triển 5/5 tệp độc và 0/39 tệp sạch báo nhầm. Khi đọc số phải nêu đúng bộ thử.

**Kết thúc.** Dừng ghi hình rồi bấm **Tắt lab** khi dùng xong. Chờ lab dừng VM và dịch vụ mô hình. Nếu cần ghi lại, mở đúng lượt theo mã.

**Tài liệu đối chiếu** · [Bảng 4.1](../BIEU_DO_THONG_SO_DU_AN.md#tien-do) · [Ba nhật ký và hai phép kiểm riêng](DOI_CHIEU_LOI_GOI.md) · [Huấn luyện](HUAN_LUYEN_TRUY_VAN.md) · [Biên nhận ba lượt](../deliverables/real-demo-evidence/web-field-20261220.json)
