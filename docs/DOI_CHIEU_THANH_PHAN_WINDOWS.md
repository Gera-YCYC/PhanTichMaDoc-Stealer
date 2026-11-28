# Kiểm tra verdict trên tệp Windows và mở bằng chứng của từng lần tìm

Một tệp có chức năng liên lạc giữa các tiến trình có thể là thành phần hợp lệ của Windows. Nhóm dùng tình huống này để kiểm tra hai câu hỏi riêng. Agent nhận diện được đúng bản tệp không? Nó giải thích đúng chức năng ở dòng đã trích không? Cả hai câu trả lời đều được lưu trong cùng hồ sơ với kết luận dựa trên hành vi ban đầu.

## Đối chiếu trên cùng bản AddInProcess

Trong **Đánh giá → Đi tới kết quả**, chọn **Qwen giải thích chức năng thế nào khi thiếu một lời gọi?** và bấm **Mở mục**. Bảng đầu cho mở hai lần phân tích từ nút **Chạy điều tra**. Bảng sau cho thấy điều gì xảy ra khi lược bớt dòng trong cùng một đoạn mã. Trên máy giữ nhật ký, bấm mã lượt để mở bằng chứng ILSpy. Trong tab **Hỏi đáp**, hỏi “Vì sao hệ thống đưa ra verdict của lượt này?” rồi mở đoạn mã đã dẫn.

| Cùng tệp và model Qwen3 8B | Bản 2 | Bản 3 |
|---|---:|---:|
| Lượt web | `20261128T160111_504d3d84` | `20261128T161746_29cc02ad` |
| Phân tích hành vi ban đầu | inconclusive | inconclusive |
| Chức năng Qwen chọn sau khi đọc lại | Đăng ký nhật ký sự kiện | Công bố dịch vụ add-in qua IPC |
| Verdict cuối cho đúng SHA-256 | inconclusive | benign |
| Công cụ / lỗi / lượt model | 17 / 0 / 29 | 17 / 0 / 29 |
| Token đầu vào / đầu ra | 54.211 / 2.054 | 54.486 / 2.064 |
| Thời gian toàn lượt | 268,29 giây | 281,76 giây |

Hai lượt cùng nhận diện chữ ký catalog hợp lệ và dẫn cùng ba dòng trong cùng đầu ra ILSpy. Ở vòng đầu, cả hai đều chọn nhầm chức năng. Bản 3 thay đổi yêu cầu đọc lại bằng cách mô tả cả bốn lựa chọn, đưa schema JSON vào tin nhắn và cho phép trả lời `none` với dòng 0 nếu lời gọi vắng mặt. Qwen chọn đúng `ChannelServices.RegisterChannel` ở 251 và `RemotingServices.Marshal` ở 252, đồng thời trả lời đúng mục đích kết hợp. Các thay đổi được thử cùng nhau nên chưa quy kết kết quả cho riêng một thay đổi. [Lượt bản 2](../deliverables/real-demo-evidence/web-20261128T160111_504d3d84.json) · [Lượt bản 3 và câu hỏi đã trả lời](../deliverables/real-demo-evidence/web-20261128T161746_29cc02ad.json) · [Đầu ra có cấu trúc của Ollama](https://docs.ollama.com/capabilities/structured-outputs)

### Nếu thiếu một lời gọi

Hai bản mã lõi còn khác nhau ở bộ đọc bảng .NET. Hash đầu ra ILSpy và ba dòng dùng để kiểm chức năng trùng nhau. Lượt bản 3 có 29 cặp yêu cầu–phản hồi Qwen và 17 cặp gọi–trả công cụ. Phép dò tên mẫu trong tin nhắn, schema và dữ liệu chứng cứ cho kết quả 0 ở cả ba trường. Thời gian là số đo từng lượt đơn lẻ.

Trong phép thử riêng, nhóm giữ dòng tạo đối tượng ở 250 và dùng bốn tổ hợp dòng từ nhật ký ILSpy đã chốt. Mỗi tổ hợp đi qua một yêu cầu Qwen mới. Sau đó nhóm phát lại cùng các tổ hợp qua bộ kiểm nguồn thực tế, giữ nguyên SHA-256 và điều kiện hành vi. Phần phát lại dùng nguyên phản hồi đã ghi nếu đến bước gọi model.

| Dòng cung cấp | Qwen khi được hỏi trực tiếp | Bộ kiểm nguồn của sản phẩm |
|---|---|---|
| 250, 251, 252 | Đúng cả hai API, dòng và chức năng | Cho qua và đối chiếu được hai phản hồi gốc |
| 250, 252 | Gán đăng ký kênh cho dòng tạo đối tượng | Thiếu đăng ký, dừng trước Qwen |
| 250, 251 | Thấy vắng lệnh công bố nhưng vẫn chọn chức năng đầy đủ | Thiếu công bố, dừng trước Qwen |
| 250 | Chọn cả hai API dù đoạn chỉ còn constructor | Thiếu cả hai, dừng trước Qwen |

Ở đây có một tệp sạch đã biết danh tính, một cửa sổ mã và ba cách lược dòng. Kết quả cho thấy giá trị của việc kiểm mã nguồn trước khi cho phép kết luận trên tệp này. Recall, F1 và verdict trên nhóm stealer vẫn tính theo bảng chấm riêng. [Bốn phản hồi, tọa độ và kết quả phát lại](../deliverables/real-demo-evidence/windows-purpose-review.json)

Ở hồ sơ bản 2, lượt vấn đáp `q_797387bfebc7` chỉ ra API, dòng và chức năng Qwen đã chọn sai. Ở bản 3, lượt `q_0c3ab7d03529` giải thích verdict cho đúng binary. Cả hai đều mở lại được ba dòng ILSpy. Trong lần thử trước khi nạp lại dịch vụ web, câu hỏi của bản 2 trả danh sách dẫn chứng chung. Vì vậy khi thay mã backend trên máy demo, cần khởi động lại dịch vụ để dùng phiên bản mới.

Từ thư mục gốc chạy `python -m eval.component_choices` để chấm lại biên bản trong Git. Trên máy giữ nhật ký, thêm `--verify-private` để so cả tin nhắn, dòng nguồn, chữ ký của bản tham chiếu đã ghi, phản hồi và nhật ký hỏi đáp. Với lab đang bật, `--live` thực hiện bốn yêu cầu mới và ghi một thư mục thí nghiệm riêng.

## Demo trước giảng viên

1. Trên Windows đã dựng lab, chạy `.\scripts\Start-Web.ps1` và mở `http://127.0.0.1:4180`. Chọn `clean_ms_addinprocess32.bin`, bấm **Chạy điều tra** và đọc mã lượt ở **Nhật ký**. Web dùng Qwen3 8B trên máy thật. Máy ảo đọc byte và chạy pefile, ILSpy.
2. Trong **Nhận định → Kiểm chứng danh tính và chức năng .NET**, đối chiếu SHA-256, bên ký và verdict trước/sau. Bấm **Xem đoạn mã đã dẫn**. Ở bản .NET 4.8 đã thử, ba dòng 250–252 tạo kênh IPC, đăng ký kênh rồi công bố đối tượng dịch vụ. Đọc cả vị trí lẫn ý nghĩa Qwen chọn trong từng vòng.
3. Mở **Đánh giá → Verdict trên tệp Windows có chữ ký** để xem cả lượt Qwen giải thích sai. Bấm mã lượt trên máy giữ nhật ký để trở về bằng chứng. Khi dùng máy khác, chạy lại cùng bản tệp để có nhật ký tại máy đó. [Cài máy thành viên](TEAM_SETUP.md) · [Chuẩn bị tệp sạch](YARA_REAL_CORPUS.md)
4. Để trình diễn trên mẫu độc thật, chọn `public_python2024.bin` và chạy một lượt mới. Trên **Bản đồ chứng cứ**, chọn đường nối từ thông điệp đến thao tác gửi. Mở **Các lần agent kiểm tra liên kết**, chọn một bước rồi bấm **Xem đoạn mã đã dẫn** ở vị trí khớp. Giao diện dùng riêng những dòng VM đã trả trong lần tìm ấy. Nếu VM trả ít ngữ cảnh, người xem cũng chỉ thấy phần đó.
5. Chọn **Hỏi tiếp về đường nối này** để hỏi agent tại sao quan hệ còn thiếu hoặc đã được giữ. Khi hoàn tất, bấm **Tắt lab** trên cửa sổ web đã khởi động bằng PowerShell.

## Hai điều kiện xác nhận

Bước lấy tham chiếu nằm ở khâu chuẩn bị của ứng dụng Windows. Hai đường dẫn được cố định trong mã. Qwen không điều khiển PowerShell. Các công cụ mà Qwen được phép chọn cho mẫu đều chạy ở VM. Nhật ký giữ nguyên tên và hash của tệp ở VM, còn điều phối viên cấp cho Qwen mã trung tính `case.bin`. [Cấu hình web](../config/host.web.example.json) · [Kiểm thông tin thực sự gửi tới model](DOI_CHIEU_TEN_MAU.md)

Windows đọc hai bản tham chiếu trong thư mục .NET Framework64. Phép kiểm xác minh tên gốc trong metadata, chữ ký catalog hợp lệ, cờ tệp hệ điều hành và chủ thể Microsoft Windows. Script giữ tệp mở chỉ đọc trong lúc xác minh và tính SHA-256. Bộ điều phối so kích thước, SHA-256 toàn tệp và định dạng với kết quả `identify` từ VM. Nhóm dùng bản Windows hiện có làm mốc tin cậy cục bộ. Hai đường dẫn qua Framework64 và WinSxS trên máy lab cùng trỏ tới một tệp vật lý. [Đọc tham chiếu](../scripts/Read-WindowsComponentReference.ps1) · [Cách PowerShell xử lý chữ ký catalog](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature?view=powershell-7.5)

Phép kiểm chức năng chỉ áp dụng khi verdict hành vi là `inconclusive`, có nhận định được giữ, không còn nhận định bị loại, IOC, ánh xạ ATT&CK hoặc vai trò nghi vấn. Bộ kiểm tra tìm ba dòng liên tiếp trong bản dịch ngược của đúng tệp, yêu cầu biến kênh vừa tạo xuất hiện trong lệnh đăng ký. Qwen đọc ba dòng và chọn chức năng cùng vị trí hai lời gọi. Bản 2 cho phép đối chiếu tài liệu API thêm một lần khi kết quả đầu mâu thuẫn với mã. Lần này model còn phải xác định chính xác cả hai tên API. [Bộ kiểm và phép phát lại](../stealer_agent/component_identity.py) · [AddInProcess](https://learn.microsoft.com/en-us/dotnet/api/system.addin.hosting.addinprocess?view=netframework-4.8.1) · [RegisterChannel](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.remoting.channels.channelservices.registerchannel?view=netframework-4.8.1) · [RemotingServices.Marshal](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.remoting.remotingservices.marshal?view=netframework-4.8.1)

Chỉ khi qua cả hai điều kiện, agent mới có thể ghi `benign` cho **đúng binary đã băm**. Add-in mà tiến trình có thể nạp trong một lần thực thi khác nằm ngoài phép kiểm. Cờ chữ ký, tên API riêng lẻ và số lần tìm khớp đều có phạm vi hẹp hơn một kết luận về hành vi. [Mã nối kết quả với báo cáo](../stealer_agent/engine.py)

## Thiết kế phép đo

Hai lượt bản 1 dùng AddInProcess 64 và 32 bit. Sau khi quan sát lỗi ở bản 64, nhóm thêm phép đọc glossary rồi khóa phương pháp bản 2 cho lượt lặp AddInProcess32 và đối chứng AddInUtil. Cả ba tệp do Microsoft ký, riêng AddInUtil nằm ngoài hai tên của hồ sơ tham chiếu. Lượt 32 bit lặp và các biến thể cùng họ được giữ rõ trong mẫu số. Nhãn lành và tham chiếu cùng đến từ bản Windows đã cài. Do đó kết quả đo khả năng đối chiếu đúng thành phần cụ thể trên máy nhóm.

Nhóm cũng phát lại nhật ký đã có của Gomorrah, Mercurial và PythonStealer qua phép đối chiếu phạm vi. Trình chấm dừng với lỗi nếu một hồ sơ lịch sử cần thêm suy luận mới. So sánh ba nhật ký này chỉ kiểm xem phép đối chiếu có đổi verdict cũ hay không. [Chương trình tính điểm](../eval/component_study.py)

Trên bản clone, chạy `python -m eval.component_study` để kiểm lại số liệu công bố. Trên máy giữ đủ nhật ký và bản Windows dùng làm mốc, thêm `--verify-live` để so lại chữ ký, hàm băm, từng cặp yêu cầu/phản hồi Qwen, trích dẫn và lần mở trên web. Lệnh kiểm này phát lại dữ liệu đã thu. Muốn chạy suy luận mới, dùng nút **Chạy điều tra**.

## Kết quả đối chứng Windows

| Tệp | Phiên bản | Mã lượt | Số lần gọi Qwen / VM | Giây | Kết luận |
|---|---:|---|---:|---:|---|
| AddInProcess | 1 | `20261128T134313_7730b459` | 28 / 17 | 261,31 | Qwen chọn đăng ký nhật ký sự kiện, verdict bỏ ngỏ |
| AddInProcess32 | 1 | `20261128T134739_a4cd259a` | 28 / 17 | 258,11 | Cùng lỗi diễn giải |
| AddInProcess32 | 2 | `20261128T141827_27d72265` | 29 / 17 | 292,73 | Sau đối chiếu, đúng hai tên API và hai dòng, vẫn sai chức năng |
| AddInUtil | 2 | `20261128T142331_75e34180` | 33 / 17 | 322,47 | Ngoài phạm vi tham chiếu, verdict hành vi bỏ ngỏ |

Chấm nghiêm theo nhãn lành, bản 1 đúng **0/2 lượt**, bản 2 đúng **0/2 lượt**. Việc thêm glossary chưa cải thiện verdict trong phép thử này. Mỗi lượt dùng hai backend thành công là pefile và ILSpy. Cả 68/68 quan sát VM khớp hash và 118 yêu cầu Qwen có 0 lần lộ tên danh mục theo phép dò ở tin nhắn, schema và dữ liệu chứng cứ. Trên ba hồ sơ độc phát lại, cả ba verdict giữ nguyên `suspicious`. Nhóm đã kiểm màn hình Nhận định ở 390 px và 1.360 px cho bốn lượt. Chưa có lượt thật đi vào nhánh vấn đáp dành riêng cho tệp được xác nhận `benign`. [Biên bản và phép chấm](../deliverables/real-demo-evidence/windows-component-study.json)

## Từ truy vấn đến đường nối

Trên hồ sơ PythonStealer `20261128T132617_7af6d50a`, đường nối `message-send` có 7 vị trí khớp ở bước 9. Hai vị trí xuất hiện trong cửa sổ VM trả cho agent, quan hệ vẫn ở mức **Cần kiểm tra thêm**. Tới bước 12, VM trả một vị trí khớp và bản đồ ghi **Có bằng chứng** cho riêng đường nối này. Người xem có thể bấm cả lần đầu lẫn lần sau để đối chiếu. Kết luận toàn mẫu vẫn là `suspicious` vì dữ liệu nhạy cảm đi vào thông điệp còn thiếu bằng chứng.

Trên hồ sơ Mercurial `20261128T112458_a0bfcbd3`, bước 3 tìm quan hệ `send-response` và trả 0 kết quả. Đến bước 11 có 11 vị trí khớp, hai vị trí được VM đưa về cho agent và quan hệ vẫn **Cần kiểm tra thêm**. Giao diện hiển thị ngữ cảnh của chính lần truy vấn đó, cho thấy tại sao số lần khớp và trạng thái chứng minh cần được đọc riêng. [Biên bản Python](../deliverables/real-demo-evidence/web-20261128T132617_7af6d50a.json) · [Biên bản Mercurial](../deliverables/real-demo-evidence/web-20261128T112458_a0bfcbd3.json)

Trình duyệt đã mở và đối chiếu toàn bộ vị trí của hai đường nối ở chiều rộng 390 px và 1.360 px. Python có 6 vị trí qua 4 bước, Mercurial có 8 vị trí qua 5 bước. Lệnh `python -m eval.search_trace` kiểm lại bước, số kết quả và trạng thái với biên bản công bố. Trên máy giữ nhật ký và hồ sơ kiểm trình duyệt, thêm `--collect` để dựng lại từng cửa sổ từ sự kiện quan sát gốc. [Tọa độ đã kiểm, không chứa nội dung mẫu](../deliverables/real-demo-evidence/map-search-windows.json)
