# Khi VM đọc được bytecode mà báo cáo vẫn rỗng

Nhóm đã thử tiếp bộ đọc lệnh tạo lớp trên năm mô-đun khác có cả khai báo lẫn lời gọi mang tên lớp. Bảng mới cho mở từng đoạn gửi model và hai phản hồi vẫn sai sau khi thu hẹp cửa sổ. [Đối chiếu với nguồn CPython](DOI_CHIEU_LOP_CPYTHON.md)

Nhóm dùng bản phát hành Windows của Instaloader 4.14.2 làm đối chứng sạch cho nhánh PyInstaller. Trong từng lượt, người dùng chọn cùng tệp trên web, Ollama chạy Qwen3 8B trên máy thật và VM đọc tĩnh entry Python 3.12. SHA-256 của tệp là `a4c6501fdd725546c2ad41dbbd67784c32e6bf586efa68adf1526fff6e67212d`. Mẫu số của phép chấm lần đầu vẫn gồm cả Instaloader và NuGet. Các lượt sau khi mở kết quả dùng để phát triển. [Kế hoạch chốt trước](../eval/corpora/release-controls-v1.json)

## Thông tin bị mất ở đâu?

Trong lượt đầu, pycdc phát cảnh báo nên VM giữ trạng thái lỗi. pycdas vẫn phân rã được entry thành 3.896 dòng trên 154 trang. Bộ tìm trang cũ ưu tiên cú pháp lời gọi dạng `object.method(...)`. Nó nhận nhầm tiêu đề chứa tên tệp và phiên bản Python thành một vị trí hữu ích, rồi chỉ gợi ý lại trang 0 mà agent đã đọc. Cả 11 truy vấn tìm chuỗi đều trả 0 kết quả. Trong yêu cầu viết báo cáo số 99, Qwen nhận 32 dòng đầu gồm tiêu đề và bảng tên, rồi trả hai danh sách rỗng ở phản hồi 100. [Biên nhận lần đầu và lượt sửa](../deliverables/real-demo-evidence/release-python-bytecode.json)

Nhánh bytecode hiện tìm trang có lệnh gọi và các lệnh nạp toán hạng ở gần. Sau hai lần tìm trượt, bộ điều phối cho phép đọc một trong các trang VM đã gợi ý. Qwen chọn trang, VM trả nguyên văn các dòng ở trang đó. Hệ thống chỉ dùng vị trí lệnh gọi để tìm chỗ đọc. Tên hàm được gọi và tác dụng của nó cần được kiểm trên từng trích đoạn.

Trên cùng đầu ra pycdas, Qwen chọn bốn trang với dòng trọng tâm 790, 412, 3745 và 532. Tại dòng 790, yêu cầu số 42 cho phép tám trang, phản hồi 43 chọn trang 28, lệnh 44 gửi sang VM và quan sát 45 trả trang đó. Dòng 790 xuất hiện lại trong yêu cầu viết báo cáo 103. Cả bốn lượt đọc đưa được dòng trọng tâm vào đoạn viết câu. Tổng cộng mười dòng có lệnh gọi xuất hiện trong các đoạn gửi Qwen. [Mã kiểm tra từ nhật ký gốc](../eval/bytecode_recovery.py)

## Chấm thử cách model đọc lệnh CALL

Ở lượt đầu có trang bytecode, Qwen giữ bốn nhận định. Đối chiếu với tệp `instaloader/__main__.py` của bản phát hành cho thấy:

- C1 mô tả lệnh in chuỗi có tên người dùng. Dòng 131–132 trong nguồn chính thức thực sự chứa hai lệnh in như vậy. [Nguồn Instaloader](https://github.com/instaloader/instaloader/blob/0bc9ab55dde7020b9c6a9457bdce86b43fddc5d1/instaloader/__main__.py#L129-L132)
- C2 xác định hai đối số của `hasattr(item_type, node.id)`. Lời gọi nằm ở dòng 67. [Đoạn kiểm trường trong bộ lọc](https://github.com/instaloader/instaloader/blob/0bc9ab55dde7020b9c6a9457bdce86b43fddc5d1/instaloader/__main__.py#L61-L69)
- C3 ghi đúng tên mô-đun `browser_cookie3`, nhưng gắn loại hành vi cho một lệnh import. Dòng 18–22 có xử lý `ImportError`. Sự xuất hiện của lệnh import tự nó chưa chứng minh thư viện đã được nạp hoặc đã truy cập cookie. [Đoạn import có điều kiện](https://github.com/instaloader/instaloader/blob/0bc9ab55dde7020b9c6a9457bdce86b43fddc5d1/instaloader/__main__.py#L18-L22)
- C4 nói mã gọi `ast.NodeTransformer` với ba đối số. Dòng 61 thực tế khai báo lớp `TransformFilterAst` kế thừa `ast.NodeTransformer`. Bytecode dòng 524 nạp hàm dựng lớp, dòng 530–531 nạp lớp cha và dòng 532 gọi hàm dựng lớp. Model tự duyệt đã chấp nhận C4. [Khai báo trong nguồn chính thức](https://github.com/instaloader/instaloader/blob/0bc9ab55dde7020b9c6a9457bdce86b43fddc5d1/instaloader/__main__.py#L61)

Nhóm thử bổ sung hướng dẫn đọc ngăn xếp vào prompt cho mọi thẻ bytecode. Năm thông điệp dữ liệu dùng để viết vẫn trùng nhau giữa hai lượt. Qwen loại cả hai câu nói về in thông báo và kiểm thuộc tính, nhưng vẫn giữ câu sai về lớp cha. Bản thử này cho thấy việc bổ sung một lời nhắc có thể làm mất nhận định đúng. [Kết quả từng thẻ trước và sau khi đổi prompt](../deliverables/real-demo-evidence/release-python-bytecode-review.json)

## Kiểm cấu trúc tại lệnh gọi

Bản dùng để demo hiện chỉ áp dụng phép kiểm chuyên biệt khi trọng tâm trích đoạn khớp một dạng dựng lớp có một lớp cha trong bytecode CPython 3.12. Bộ kiểm yêu cầu thấy phần nạp hàm dựng lớp, thân hàm, tên lớp, lớp cha, lệnh gọi và lệnh lưu kết quả dưới đúng tên. Nó nhận cả dạng có một biến closure. Các trang được đọc và ví dụ K4 đều giữ tọa độ gốc. [Mô tả chính thức của LOAD_BUILD_CLASS](https://github.com/python/cpython/blob/v3.12.0/Doc/library/dis.rst#L794) · [Mã đối chiếu](../stealer_agent/bytecode_classes.py)

Qwen nhận nguyên trích đoạn và tự trả loại quan hệ, tên lớp và tên lớp cha. Bộ điều phối so ba trường với chuỗi lệnh trong VM. Khi ba trường khớp, bộ điều phối diễn đạt lại thành một nhận định cấu trúc theo mẫu câu cố định rồi chuyển qua bước duyệt. Khi chúng khác nhau, bước này bỏ ngỏ. Ở những trích đoạn khác, Qwen tiếp tục viết câu tự do theo quy trình chung. Việc tập trung một lời gọi có thể bỏ sót những thao tác khác ở cùng trang. Phép kiểm hiện chưa bao phủ nhiều lớp cha, metaclass, hay các phiên bản bytecode khác.

## Cách nhóm kiểm chứng khi demo

| Lượt thật trên cùng tệp | Qwen / lệnh VM | Thời gian | Nhận định giữ lại | Verdict |
|---|---:|---:|---:|---|
| Lần đầu theo kế hoạch | 19 / 17 | 185,54 s | 0 | Bỏ ngỏ |
| Đọc trang có lệnh gọi | 28 / 17 | 254,17 s | 4, gồm câu sai về lớp cha | Bỏ ngỏ |
| Thử nhắc model cách đọc ngăn xếp | 28 / 17 | 245,15 s | 1, chính là câu sai về lớp cha | Bỏ ngỏ |
| Kiểm cấu trúc tại lệnh tạo lớp | 28 / 17 | 227,79 s | 4 | Bỏ ngỏ |

Trong lượt cuối `20261129T061320_259e32c5`, Qwen nhận ra hai cặp **ExitCode / IntEnum** và **TransformFilterAst / ast.NodeTransformer**. Các phản hồi 115 và 138 khớp với toán hạng và lệnh lưu tên trong bytecode. Báo cáo giữ hai quan sát về khai báo lớp, một câu về lời gọi `hasattr` và một câu về nội dung thông báo in ra. Bốn vị trí này đều có thể kiểm trong nguồn chính thức ở dòng 25, 61, 67 và 131–132. Câu về in mô tả nội dung thông báo; lượt phân tích chỉ đọc tĩnh. Năm trích đoạn có cùng nội dung sau khi bỏ mã thứ tự thẻ. Ba thẻ đổi thứ tự ở lượt cuối. Thử nghiệm này chưa đo độ ổn định ba lần trên cùng phiên bản. [Kết quả từng câu và cặp dòng](../deliverables/real-demo-evidence/release-python-class-check.json)

1. Để mở biên bản đã lưu, chạy `.\scripts\Start-Web.ps1 -HistoryOnly`. Trong **YARA → Quét hai bản phát hành giữ riêng**, mở **Xem trang bytecode Qwen đã chọn** rồi **So các lần Qwen viết từ cùng đoạn bytecode**. Kiểm K4 và mở nguồn chính thức ở dòng 61. Máy có nhật ký gốc còn cho mở trực tiếp các lượt điều tra.
2. Để tạo một lượt mới, bật `.\scripts\Start-Web.ps1`, chuẩn bị hai bản phát hành bằng `.\.venv\Scripts\python.exe scripts/release_controls.py prepare` nếu VM chưa có chúng, chọn `ref_a4c6501fdd725546.bin` rồi bấm **Chạy điều tra**. Sau khi có báo cáo, dừng lab bằng nút trên web.
3. Để tính lại kết quả công khai từ repo, chạy `python -m eval.bytecode_recovery` và `python -m eval.bytecode_review --fetch-source`. Lệnh thứ hai tải riêng mã nguồn chính thức đã ghim commit và SHA-256, dùng AST để tìm khai báo, lệnh import và các lời gọi được đối chiếu. Trên máy giữ nhật ký, thêm `--verify-private` để đối chiếu với các dòng VM, thông điệp thực gửi Qwen và quyết định giữ hay loại từng câu.

Phép kiểm này chỉ đọc tĩnh entry của một bản phát hành đã biết. Nguồn chính thức dùng để kiểm sau khi chạy. Bảng điểm cuối môn còn cần người chấm độc lập, mẫu độc và sạch giữ riêng và các lượt lặp cùng cấu hình.

## Cùng phiên bản, chạy ba lần có lặp lại kết quả không?

Nhóm giữ lượt đầu đã biết kết quả và chốt trước cách lấy hai lượt kế tiếp ở commit `0a015d7`. Nhóm gửi hai yêu cầu đến cùng API mà nút **Chạy điều tra** sử dụng, với tùy chọn mặc định. Web gọi Ollama trên Windows và công cụ trong VM Ubuntu cô lập. Bộ kiểm đọc ba nhật ký theo thời điểm bắt đầu và đối chiếu SHA-256 của tệp, trọng số, mã nguồn và cấu hình. Model nhận tên `case.bin`. Cả ba lượt dùng cùng bản phân rã pycdas 3.896 dòng. [Kế hoạch đã chốt](../eval/corpora/instaloader-repeat-v1.json)

| Lượt | Thứ tự trang Qwen chọn | Câu giữ | Lần gọi Qwen / VM | Lỗi công cụ | Giây |
|---|---|---:|---:|---:|---:|
| [1](../deliverables/real-demo-evidence/web-20261129T061320_259e32c5.json) | 13 → 147 → 28 → 18 | 4 | 28 / 17 | 2 | 227,79 |
| [2](../deliverables/real-demo-evidence/web-20261129T063059_20a84967.json) | 28 → 13 → 147 → 18 | 4 | 28 / 17 | 2 | 246,91 |
| [3](../deliverables/real-demo-evidence/web-20261129T063507_2bc9c94a.json) | 28 → 13 → 147 → 18 | 4 | 28 / 17 | 2 | 236,19 |

Mỗi lượt có tám lần gọi VM mà Qwen có thể chọn giữa nhiều công cụ và chín lần chỉ có một công cụ hợp lệ. Khi công cụ đã cố định, model vẫn có thể chọn trang hoặc truy vấn nếu bước đó cho phép. Bốn khoảng dòng được trích giống nhau qua ba lượt, kể cả SHA-256 của đầu ra. Hai khai báo lớp và lời gọi `hasattr` có cùng câu mô tả ở cả ba báo cáo. Câu về lệnh in tên người dùng ở lượt 1 có thêm phần diễn giải thông điệp đăng nhập. Lượt 2 và 3 dùng câu ngắn hơn. Trong nguồn chính thức có cả lệnh in và nội dung của thông điệp ở dòng 131–132. [Mã nguồn ở đúng phiên bản](https://github.com/instaloader/instaloader/blob/0bc9ab55dde7020b9c6a9457bdce86b43fddc5d1/instaloader/__main__.py#L125-L132)

Theo cách đếm đã chốt, ba câu trùng trên hợp năm câu cho **độ ổn định 60%**, dưới mục tiêu 80%. Tỷ lệ trùng khoảng dẫn là **4/4**. Cả ba verdict đều là `inconclusive` nên điểm verdict trên bản phát hành sạch này là **0/3 lượt**. Mẫu số để đánh giá khả năng khái quát vẫn chỉ có **một** tệp. Giờ chạy, token và số đo bộ nhớ của từng tiến trình có trong biên nhận. [Kết quả gồm từng câu và tọa độ](../deliverables/real-demo-evidence/instaloader-repeat.json)

**Cách trình bày trên máy lab.** Mở **YARA → Quét hai bản phát hành giữ riêng → Ba lượt Instaloader cùng phiên bản → Mở nhận định lượt 1**. Mở C1 rồi bấm **Xem đoạn mã đã dẫn**. Dòng 412 có lệnh `CALL` với hai đối số, các dòng ngay trước cho thấy dữ liệu đưa vào. Phản hồi Qwen số 104 chứa nguyên văn nhận định. Mở C2 để xem trường hợp khác. Qwen chọn quan hệ và tên ở phản hồi 115, chương trình đối chiếu chuỗi lệnh ở sự kiện 116 rồi viết thành câu theo mẫu. Phần **Hỏi đáp → Tra dòng VM và yêu cầu gửi Qwen** cho phép kiểm một dòng đã vào lần viết câu nào. Bản chỉ có Git hiển thị bảng so sánh. Các trích đoạn mở trên máy giữ nhật ký gốc.

Để tính lại từ biên nhận đã phát hành, chạy `python -m eval.release_repeat` tại thư mục dự án. Trên máy lab, `python -m eval.release_repeat --verify-private` còn kiểm các dòng trích với kết quả VM và tái lập thứ tự chọn ba lượt. Giữ riêng kết quả đối chứng sạch này khi chấm stealer hoặc so với đáp án độc lập.
