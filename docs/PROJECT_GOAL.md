# Goal và điều kiện nghiệm thu

## Mục tiêu đang thực hiện ngày 21/12/2026

**Kiểm tra vai trò đường dẫn.** Bộ kiểm mới rà lại 131 câu đã giữ, loại bốn câu sai và một câu thiếu căn cứ theo bảng kỹ thuật. Cần đo lại verdict, Recall và số câu đúng bị loại trên tệp giữ riêng. [Kết quả hồi cứu](DOI_CHIEU_LOI_GOI.md#doi-chieu-duong-dan)

**Ưu tiên kiểm chứng.** Chấm lại các nhận định với bộ kiểm tra chi tiết mới trên tệp giữ riêng, đo cả số câu đúng bị loại và số ý bỏ sót. So sánh cùng ngân sách giữa bộ xếp hạng trong VM và ứng viên 10.000 tệp. Giữ kết quả truy xuất riêng với điểm của toàn báo cáo. Xác nhận với giảng viên về phạm vi huấn luyện SLM. [Thực nghiệm trên báo cáo lưu](TOOLS.md#kiem-chi-tiet) · [Dữ liệu huấn luyện](../training/experiments/source-ranker-10k/README.md)

Hoàn thành agent ReAct phân tích tĩnh stealer .NET và PyInstaller bằng SLM cục bộ theo 12 ảnh môn học và đề xuất gốc. Mốc 4 và 6 đã có nhật ký. Mốc 8 yêu cầu bảng đo có nguồn cho từng tiêu chí ở bản nghiệm thu. Kho làm việc hiện tại là [repo nhóm](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer). Nhóm lưu mã nguồn, hướng dẫn kỹ thuật, dữ liệu huấn luyện đã lọc và biên nhận tổng hợp trên Git. Mẫu, khóa, dữ liệu VM và nhật ký thô ở môi trường lab riêng.

**So sánh hai cách chạy agent.** Nhóm đã tích hợp lựa chọn kết hợp hai bộ xếp hạng vào CLI, web, nhật ký và gói đồng bộ công cụ VM. Tính lại truy vấn đợt 20/12 cho 62/76 ý đủ dòng với bản gốc, 66/76 khi chỉ dùng bản 10.000 tệp và 70/76 khi kết hợp. Mục tiêu tiếp theo là so sánh bản gốc và bản kết hợp trên ba lượt liên tiếp mỗi chế độ cho mỗi tệp, giữ cùng ngân sách. Chấm riêng ý đúng, sai, bịa, bỏ sót, verdict, độ ổn định và chi phí. [Phép đo truy xuất](../training/experiments/source-ranker-10k/README.md#ket-hop)

**Kiểm tra đợt đo trên web.** Tab Chấm báo cáo hỗ trợ kiểm sáu lượt của cùng SHA-256, kiểm nhận dạng hai bộ xếp hạng và chặn so sánh lệch cấu hình. Mốc Python `20261220T194939_0453aef6` có 3/6 lượt, lượt thứ ba đổi ba tệp nguồn và thiếu kết thúc. Cần bắt đầu đợt đo riêng với cả hai chế độ trên cùng bản mã. [Điều kiện chấm](../training/experiments/source-ranker-10k/README.md#sau-luot)

**Lượt demo ngày 21/12.** Hai lượt Python có A20, A21 và thiếu A01. Gomorrah giữ được C44, C45 về đối số. Tính mỗi tệp một lần khớp 47/76 ý, thiếu 7 để đạt Recall 70%. Cả ba lượt kết luận đáng nghi, lệch nhãn tham chiếu. Độ ổn định Python ở bốn bộ ba đủ điều kiện từ 54,39% đến 75%. Ưu tiên 17 mục thiếu dòng truy xuất và 10 mục đã đủ dòng trong một yêu cầu, kiểm riêng 2 mục nằm ở nhiều yêu cầu. [Kết quả và giới hạn](DOI_CHIEU_LOI_GOI.md#demo-21)

**Đợt ba tệp ngày 20/12.** Qwen tự tìm và chọn được hai quan hệ đối số, nhưng bộ kiểm tra trích dẫn cũ loại C44 và C45. Đợt này có cả tệp sạch, đúng 1/3 verdict, khớp 44/76 ý, F1 72,13%. [Bằng chứng và lệnh kiểm lại](DOI_CHIEU_LOI_GOI.md)

**Đợt ghi tệp trước đó ngày 20/12.** Đã đối chiếu ba báo cáo và một lần lỗi nạp mô hình với nhật ký gốc. Tính lần đầu từng mẫu, verdict đúng 0/3. Sau lần chạy lại ASP.NET, verdict đúng 1/3. Hai mẫu stealer còn thiếu chứng cứ cho đường nối dữ liệu gửi. Trên cùng 76 mục, bản mới khớp thêm 5 mục và giữ 39 mục đã có, đạt precision 93,62%, recall 57,89%, F1 71,54%. Mục tiêu kế tiếp là có ít nhất 54 mục đúng để đạt recall 70%. [Cách xem lại trên web](DOI_CHIEU_GHI_TEP.md)

Ưu tiên kiểm 12 mục đã đủ dòng trong một lần hỏi, 3 mục mất sau tự duyệt, 3 mục nằm rải rác hoặc thiếu khi gửi mô hình và 14 mục thiếu ngay ở công cụ. Cạnh ghi → nén vẫn cần chứng cứ về sự hiện diện của tệp. Chấm độc lập 101 câu trước duyệt và 93 câu sau duyệt, lặp ba lần cùng phiên bản, kiểm tra luật trên tập giữ riêng và đo lại lớp chặn với đối chứng có verdict xác định. Ngày 20/12 có 0/11 cặp hợp lệ đổi kết luận, cả 11 đối chứng đều bỏ ngỏ. [Mục 4.1](../BIEU_DO_THONG_SO_DU_AN.md#tien-do) · [Phân công kỹ thuật](CONG_VIEC_CON_LAI.md)

## Sản phẩm nhóm trình diễn

**Quay demo buổi 8.** [Tệp khởi động](../Demo-Buoi-8.cmd) chờ Enter trước khi bật VMware và Ollama. Mở màn hình điều tra mới, chọn mẫu và bấm **Chạy điều tra**. Thống kê của lượt hiện tại lấy từ nhật ký theo mã lượt. Bảng trong VMware cộng dồn cả phiên dịch vụ. [Kịch bản quay](KICH_BAN_DEMO_BUOI_8.md)

**Đối chiếu A29.** Trên ba nhật ký Python, mỗi câu hỏi cũ có tối đa 19/28, 15/28 và 19/28 dòng. Sau khi gom, cả ba có đủ 28 dòng. Qwen duyệt riêng đợt cuối và giữ T1560.002. Cần kiểm lại trên các lượt toàn trình và chấm độc lập. [Phạm vi đối chiếu](DOI_CHIEU_LOI_GOI.md#kiem-a29)

Khi demo, nhóm phải phân biệt mục tiêu do bộ điều phối đặt, lựa chọn Qwen thực sự được phép đưa ra, kết quả VM trả và kết luận đã đủ chứng cứ. Cần giữ cả lần Qwen suy luận sai và trường hợp chưa chứng minh được liên kết. [Hai lượt chạy cùng mẫu và điểm của toàn báo cáo](CHAM_GOMORRAH.md)

Người chấm phải truy được một lần suy luận thực, ba dòng xác lập một thao tác đọc và vai trò nào còn thiếu để nối dữ liệu với lần gửi. Điểm verdict dùng nhãn tham chiếu tra theo SHA-256 sau khi agent kết thúc. Tệp chưa có nhãn để trạng thái chưa chấm. [Chức năng đã chạy và đối chứng Microsoft](KIEM_NGUON_DOC_NET.md)

Với mỗi lần tìm trên mã đã dịch ngược, người trình bày cần chỉ được mục tiêu mà bộ điều phối gửi cho Qwen, lựa chọn trong phản hồi của Qwen và đầu ra VM theo cùng mã chứng cứ. Hai lượt Gomorrah đã có biên nhận cho 30 lần tìm. Việc chấm chính xác hành vi và verdict trên mẫu giữ riêng vẫn cần đáp án độc lập. [Theo bước 4 của một lượt thật](TU_QWEN_DEN_CHUNG_CU.md#theo-một-yêu-cầu-thật-từ-qwen-tới-vm)

Người trình bày có thể chọn một tệp trong VM, xác minh SHA-256 rồi quan sát Qwen chọn công cụ trong phạm vi bộ điều phối cho phép. Người chấm mở được nhật ký để đối chiếu cả bước bắt buộc, lần dừng sớm và các kết luận còn bỏ ngỏ. [Hai đối chứng, ba lượt thực tế](NHAP_TEP_VM.md)

Khi giới thiệu phần học từ dữ liệu, nhóm cần mở được SHA của tệp giữ riêng, vị trí đặc trưng gốc, phản hồi Qwen và nhãn công khai dùng để chấm. Với EMBER2024, hai tập 20 tệp đã được khóa trên Git trước lượt suy luận tương ứng. Việc đạt các ngưỡng chất lượng cuối môn còn cần lượt điều tra hai định dạng và đối chiếu từng nhận định với đáp án độc lập. [Điểm và hướng dẫn tái lập](DOC_CAPA_EMBER.md)

Ở bước kết luận, người trình bày phải chỉ được câu do Qwen chọn, dòng nào công cụ xác minh và vai trò nào còn thiếu. Phép thử trên nhật ký thật phải hiển thị tách biệt với verdict của lần chạy VM gốc. Nhận định rằng dữ liệu thu thập đã được gửi cần dẫn chứng nối dữ liệu với lần gửi. [Kiểm chứng trên C14 và C19](KIEM_VAI_TRO_VERDICT.md#từ-lựa-chọn-đến-verdict)

Mỗi thao tác được gán cho Qwen phải đối chiếu được với JSON phản hồi và lệnh đã gửi VM. Mỗi kết luận phải cho người chấm mở chứng cứ đủ để xác nhận hoặc bác bỏ. Khi phép thử chỉ đo một thành phần, ghi rõ mẫu số, cách lấy đáp án ngoài hệ thống và phần chưa được đo trên stealer. [Kiểm đối số](TU_QWEN_DEN_CHUNG_CU.md#đối-số-nào-đến-từ-qwen) · [Kiểm khai báo lớp](DOI_CHIEU_LOP_CPYTHON.md)

Với nhánh PyInstaller, người trình bày phải chỉ được đoạn bytecode nào đã vào yêu cầu viết, nhận định do Qwen đề xuất và kết quả đối chiếu với nguồn ngoài. Đo cả câu sai còn lọt và câu đúng bị loại khi đổi cách chọn trang hay cách duyệt. [Phép kiểm trên Instaloader](BYTECODE_INSTALOADER.md)

Khi công cụ chạm giới hạn đọc, web phải giữ được lỗi, các lựa chọn thực mà VM trả về, lựa chọn của Qwen và phạm vi nguồn đọc được sau đó. Người chấm có thể so nhận định với nguồn bên ngoài mà model chưa được cung cấp. Độ chính xác verdict dùng lượt đầu của mỗi mẫu đã chốt, kể cả lượt phải dừng. [Phép kiểm NuGet và Instaloader](DOI_CHUNG_BAN_PHAT_HANH.md)

Người trình bày phải phân biệt bước do bộ điều phối ràng buộc, lựa chọn có trong phản hồi Qwen và quan sát thực của VM. Khi bị hỏi về một dòng, cần truy được bằng mã lượt, nguồn, sự kiện và thông điệp đã gửi. Phép tra sau khi chấm và phương án chọn đoạn chưa chạy model chỉ dùng để kiểm tra quy trình. [Bằng chứng và giới hạn](TU_QWEN_DEN_CHUNG_CU.md)

Khi trình bày kênh gửi hoặc IOC, web phải cho thấy công cụ đã đọc gì, Qwen nhận được gì và câu nào qua được bước kiểm nguồn. Chứng cứ bên thứ ba phải khớp mẫu và ghi rõ nguồn quan sát. Với PythonStealer, đối chiếu được tên tệp trong bản xem trước ZIP của sandbox và trao đổi SMTP. Việc quy nội dung cho một lần ghi và xác nhận thư được giao cần chứng cứ riêng. [Đối chiếu PythonStealer](TU_XU_LY_DEN_GHI_TEP.md#đối-chiếu-tên-tệp-với-bản-nén-từ-một-lần-chạy-độc-lập) · [Phép thử trên nhật ký Gomorrah](DOI_CHIEU_URI.md)

Với phần huấn luyện, người xem cần tái lập được bộ trọng số từ dữ liệu đã chốt, mở đúng dòng nguồn và thấy tác động trên truy vấn chưa dùng khi train. Đo riêng hiệu quả trên báo cáo đầu–cuối trước khi thay ranker đang dùng trong VM. [Thực nghiệm và điều kiện thay model](HUAN_LUYEN_TRUY_VAN.md)

Khi một câu mô tả việc gửi dữ liệu, người dùng phải xem được nguồn chứng minh thao tác và kết quả duyệt. Với một tệp Python chỉ khai báo hằng, web cho đối chiếu cấu trúc toàn tệp, URL quan sát được và quyết định giữ hoặc loại câu. Chấm cả số hành vi gán sai lẫn số quan sát hữu ích bị loại. [Bộ đối chứng và cách mở bằng chứng](DOI_CHIEU_URL_PYTHON.md)

Khi agent kết luận về một thành phần Windows, người dùng cần mở được hai lớp chứng cứ cho danh tính tệp và chức năng trong mã. Thử lược riêng từng lời gọi rồi chấm cả câu trả lời của model và quyết định của bộ kiểm nguồn. Mục tiêu chung vẫn là đạt ngưỡng toàn tập trên mẫu giữ riêng. [Đối chứng AddInProcess](DOI_CHIEU_THANH_PHAN_WINDOWS.md#nếu-thiếu-một-lời-gọi)

Khi cùng một bảng và cột xuất hiện ở hai nguồn, báo cáo cần nối nhận định với đúng khai báo đối tượng đọc. Người dùng mở được cả vị trí tạo đối tượng, vị trí chọn bảng và vị trí đọc cột. Nếu đường dẫn chỉ là biến, giữ trạng thái chưa xác định nguồn. Đo riêng phụ lục trên chứng cứ đã thu và chất lượng lượt chạy từ đầu. [Điều kiện và kết quả đã đo](NGUON_DU_LIEU_NET.md)

Khi agent tìm thêm chứng cứ, đo cả số mục có đủ dòng trong kết quả VM lẫn số mục báo cáo kết luận đúng. Hai phép đo dùng cùng hồ sơ tham chiếu. Người xem có thể mở vị trí đọc cũ và mới trong bản đồ rồi đối chiếu với báo cáo cuối. [Thử nghiệm tìm vị trí mới](DO_PHU_CHUNG_CU.md)

Mỗi quan hệ trên bản đồ cần chỉ ra dữ liệu từ **lần gọi cụ thể nào** đi tới **đối số nào**, đồng thời cho phép mở một lời gọi gần đó để kiểm đối chứng. Người trình diễn cần truy từ quan hệ đã xác minh đến quyết định giữ hoặc loại câu tương ứng trong báo cáo. Nhóm đã kiểm được tình huống này trên Python. Nghiệm thu toàn đồ án còn cần đánh giá độ phủ, verdict và khả năng lặp lại trên mẫu giữ riêng của cả hai định dạng. [Phép kiểm trên hai lệnh ghi](TU_XU_LY_DEN_GHI_TEP.md)

Mục tiêu của bản đồ là cho phép truy từ một giả thuyết đến từng lần kiểm trong VM, kể cả lần khớp từ khóa nhưng vẫn thiếu chứng cứ. Người vận hành mở được đúng những dòng đã thấy tại bước đó. Với tệp đối chứng Windows, người chấm còn có thể kiểm riêng danh tính binary, chức năng Qwen suy ra và verdict cuối. Các phép đo tệp đã biết nằm ngoài tập chấm khả năng tổng quát hóa. [Quy trình và tiêu chí đối chiếu](DOI_CHIEU_THANH_PHAN_WINDOWS.md)

Mục tiêu đánh giá hai lớp là dùng cùng mã trung tính cho model, giữ ràng buộc SHA-256 của tệp ở VM và tính mọi lần bỏ ngỏ vào mẫu số verdict. Khi được hỏi vì sao chưa thể kết luận, agent cần truy lại đúng câu đã dùng và chỉ ra vai trò còn thiếu chứng cứ. Người demo mở được các nguồn này ngay trong trình duyệt. [Cách kiểm lại từng lượt](DOI_CHIEU_TEN_MAU.md)

Đối với mỗi liên kết mà Qwen đề xuất, người trình diễn cần chỉ được vị trí đọc ở đầu nguồn và giải thích dữ liệu đi vào đối số gửi qua những bước nào. Thử riêng đường dẫn tệp, bản nén và giá trị đã đọc, chấm cả liên kết được giữ nhầm lẫn liên kết bị loại nhầm. [Kiểm điểm đọc và các giới hạn đã đo](KIEM_DIEM_GUI.md#kiểm-nguồn-của-dữ-liệu-trước-khi-giữ-đường-nối)

Khi một câu gửi có đủ nguồn nhưng bị bỏ khỏi danh sách dẫn chứng, agent cần truy lại quyết định duyệt thao tác và đưa câu đó vào phần giải thích verdict. Đo riêng khả năng tìm điểm gửi và khả năng chứng minh dữ liệu nhạy cảm đi tới điểm đó. Trình diễn cả một chương trình .NET có chữ ký qua cùng giao diện, ghi cả lần agent bỏ ngỏ kết luận. [Cách chạy và số liệu](KIEM_DIEM_GUI.md)

Một nhận định dùng để kết luận cần có dòng nguồn cho đúng vai trò của nó. Đo cả trường hợp loại nhầm nhận định đúng và trường hợp Qwen bỏ qua một điểm gửi có căn cứ. [Phép thử trên .NET và Python](KIEM_VAI_TRO_VERDICT.md)

Khi chứng minh đường truyền, cần xác định dữ liệu đi vào từng lời gọi. Một tham chiếu đến thông báo lỗi trong nhánh ngoại lệ chỉ dùng để mô tả ngữ cảnh, kể cả khi tên hàm gợi ý gửi mạng. Chấm đóng góp của phát hiện bằng cách giữ nguyên các câu còn lại của báo cáo và đối chiếu với một tập chương trình sạch có chữ ký. [Phép thử trên nhánh lỗi .NET](NHANH_XU_LY_LOI.md)

**Agent ReAct dùng SLM cục bộ để điều tra và kiểm chứng chuỗi đánh cắp thông tin của stealer .NET/Python.** Giảng viên có thể chọn mẫu trên web, xem công cụ VM đang chạy, bấm vào một quan hệ và đối chiếu nhận định với đúng dòng nguồn. Một lượt mới có mã và nhật ký riêng. [Chạy trên máy nhóm](TEAM_SETUP.md) · [Demo trực tiếp](WEB_DIEU_TRA.md)

| Ưu tiên | Người demo có thể làm gì? | Cách kiểm chứng |
|---|---|---|
| 1. Điều tra | Mở giả thuyết, xem mắt xích còn thiếu và quan sát lựa chọn tiếp theo của agent. | Theo dõi câu hỏi, hành động, quan sát và trạng thái sau tìm kiếm. So với quy trình cố định trên cùng mẫu và cấu hình. [Thí nghiệm đối chứng](WEB_DIEU_TRA.md#kết-quả-đối-chứng-trên-hai-mẫu-phát-triển) |
| 2. Bản đồ | Bấm vào một bước hoặc đường nối để xem đoạn nguồn, SHA-256 và câu xuất hiện trong báo cáo. | Kiểm cả vị trí tạo và vị trí dùng. Nếu dữ liệu có thể bị thay đổi ở giữa, liên kết còn cần kiểm tra. [Ví dụ trên Python](DUONG_DAN_GHI_VA_NEN.md) |
| 3. Hỏi đáp | Hỏi tiếp về một đường nối, hoặc yêu cầu tìm lược đồ cho một vị trí đọc cột số trên .NET. | Nhật ký liên kết câu hỏi với lượt gốc. Chỉ kết luận tên cột khi có lược đồ của đúng bảng và đúng thứ tự. [Đối chiếu trên Mercurial](KIEM_LUOC_DO.md) |
| 4. Luật phát hiện | Theo dõi chọn dấu hiệu, tạo luật YARA, biên dịch, quét và sửa luật khi có báo nhầm. | Lưu luật từng vòng, kết quả quét, mẫu số TPR/FPR và tập dùng để sửa luật. [Thực nghiệm YARA](YARA_REAL_CORPUS.md) |
| 5. Huấn luyện | Mở vị trí nguồn, gán nhãn độ liên quan và xem dữ liệu dùng để train bộ xếp hạng. | Tái tạo trọng số, so loss, thứ hạng và báo cáo trước/sau. Tách dữ liệu phát triển, dữ liệu đánh giá và nguồn nhãn. [Hồ sơ train](../training/RANKER_EXPERIMENT.md) |

Các ngưỡng của môn học ở bảng tiêu chí bên dưới. Phiên bản web dùng Qwen3 8B trên Windows. VM Ubuntu cô lập giữ mẫu và chạy công cụ phân tích tĩnh. Nút **Tắt lab** giải phóng tài nguyên sau buổi demo. Nhóm bàn giao mã nguồn, Markdown và minh chứng chạy thật qua repo Gera-YCYC/PhanTichMaDoc-Stealer. [Trạng thái đo](STATUS.md) · [Việc còn lại để nghiệm thu](CONG_VIEC_CON_LAI.md)

<details>
<summary>Lịch sử triển khai và các quyết định theo từng phiên bản</summary>

## Mục tiêu sản phẩm cập nhật ngày 28/11/2026

Nhóm trình diễn trực tiếp trên web cục bộ. Bằng chứng nghiệm thu là mã lượt, phiên bản model, quan sát từ VM và vị trí nguồn mở được. Với .NET, phải phân biệt đối số tên trường và chỉ số cột. Chỉ kết luận tên cột từ chỉ số khi có lược đồ ràng buộc đúng bảng. So sánh agent và luồng cố định trên cùng dữ liệu, lưu cả báo nhầm YARA, và đo ranker sau khi có nhãn độc lập. [Đo trên các lượt .NET thật](DOC_COT_NET.md)

Điều kiện nghiệm thu bổ sung là người xem mở được nguồn của từng vai trò trong verdict, đối chiếu các lượt cùng phiên bản và truy được nguyên nhân của lượt ngắt. Đạt ngưỡng ổn định cần đủ ba báo cáo liên tiếp. Phép thử thay cách dẫn chứng phải được kiểm riêng trên mẫu độc và lành trước khi đưa vào luồng kết luận. [Kết quả và cách demo](DOI_CHIEU_KET_LUAN.md)

Sản phẩm bàn giao là web chạy trên máy thật, một agent ReAct dùng Qwen cục bộ và các công cụ đọc tĩnh trong VM. Điều kiện nghiệm thu cho từng quan hệ là có bằng chứng tại nơi tạo, nơi dùng và cách dữ liệu đi giữa hai vị trí. Khi thiếu một phần, agent tìm thêm trong ngân sách đã đặt, lưu kết quả từng lần, rồi giữ trạng thái còn thiếu nếu chưa xác minh được. Mục A09 trên Python hiện có phép kiểm hai phía và bản đồ mở được đúng nguồn. Các chỉ tiêu chấm trên toàn mẫu, hai định dạng và dữ liệu giữ riêng vẫn là mục tiêu chung. [Kết quả A09 và phép đo toàn báo cáo](KIEM_TRA_DOI_SO.md)

Đã đưa phép thử tách mệnh đề vào màn hình đối chiếu và đo đủ các quyết định trên bảy câu thật. Mục tiêu còn mở là tìm bằng chứng nối trường đầu vào với nơi sử dụng, kiểm soát suy diễn thiếu căn cứ rồi đo tác động lên báo cáo cuối của cả Python và .NET. [Số liệu và ca chưa giải quyết](KIEM_TUNG_Y.md)

Đưa việc kiểm chứng vào thao tác demo. Từ bảng chấm, người dùng mở được câu gốc và dòng chứng minh của từng lượt. Bản hiện tại đã đo 3 lượt Python với cùng model, mẫu và mã lõi. 28/40 nhận định trùng nhau, dưới ngưỡng 80% của giảng viên. Mốc kế tiếp là phục hồi các ý đúng bị loại cùng câu ghép, đo lại cả hai định dạng và đối chứng trên tập giữ riêng. [Ba lượt và tiêu chí chấm](DO_ON_DINH_BAN_DIEU_TRA.md)

Nhóm ưu tiên hai chức năng đi cùng nhau. Khi một liên kết còn thiếu, agent phải chọn phép kiểm dựa trên kết quả vừa đọc. Người dùng bấm được vào chính đường nối đó để mở bằng chứng và hỏi tiếp. Đích ghi dưới thư mục nén đã được kiểm trong một ca Python thật. Điều kiện nghiệm thu tiếp theo là xác minh dữ liệu còn nguyên đến điểm sử dụng và lặp lại phép đo trên tập giữ riêng. Số liệu đầy đủ vẫn gồm cả chất lượng toàn báo cáo, tuyên bố thiếu căn cứ và chi phí gọi công cụ. [Lượt thử và những mắt xích còn mở](DUONG_DAN_GHI_VA_NEN.md)

Mục tiêu nghiệm thu là người dùng có thể đi từ giả thuyết còn thiếu, qua hành động của agent trong VM, đến từng nhận định có nguồn và verdict đủ căn cứ. Bản web đã đưa liên kết vào báo cáo chính và đo tác động trên ba hồ sơ cố định. Mốc tiếp theo là chứng minh nguồn dữ liệu nhạy cảm đi tới bên gửi, đo lại độ phủ và verdict trên tập giữ riêng, rồi tái lập trên máy thành viên. [Bằng chứng và giới hạn hiện tại](DOI_CHIEU_DUONG_TRUYEN.md)

Khi agent gặp một lời gọi .NET còn thiếu phần thân, người dùng có thể để Qwen tự chọn vị trí để VM kiểm tra. Bản đồ cần mở được kết quả từng lượt và giữ trạng thái thiếu bằng chứng nếu chưa chứng minh được dữ liệu đi qua các bước. Đã đo phần đối chiếu hai thân hàm trên tập phát triển. Mục tiêu tiếp theo là xác minh luồng dữ liệu trên tập giữ riêng, sau đó chấm lại toàn báo cáo theo ngưỡng gốc. [Cách thử và giới hạn](DOI_CHIEU_THAN_HAM.md)

Đã nối việc tìm thêm dòng trong VM với phụ lục có thể mở và chấm từng câu trên web. Cấu hình kết hợp được thử trực tiếp trên hồ sơ .NET. Tiêu chí còn mở là chứng minh chất lượng của báo cáo hoàn chỉnh trên tập tách riêng và khả năng nối dữ liệu thu thập với dữ liệu gửi đi. [Phương pháp đối chứng và kiểm lại](PHU_LUC_DIEU_TRA_NET.md)

Đối chứng cố định/thích nghi phải ghi riêng số lần gọi VM, model, thời gian và mục tìm được. Đã đo cho cả việc tìm liên kết ban đầu và việc tìm tiếp trên hai báo cáo .NET. Điều kiện nghiệm thu cuối vẫn cần đo lại recall, F1 và verdict sau khi đưa nguồn mới vào báo cáo. [Đối chứng tìm tiếp](CHAM_BA_MAU_WEB.md#tìm-thêm-chứng-cứ-trong-vm-trên-hai-mẫu-net)

Web phải cho người phân tích truy ngược câu bị loại tới mã nguồn, yêu cầu đọc lại và kiểm tra lỗi của chính bộ duyệt. Chức năng này có hai lần bấm thật và bảng chấm hai phương án trên 13 câu. Mục tiêu chất lượng cuối vẫn tính trên báo cáo toàn mẫu. [Bằng chứng và phạm vi đo](DOC_LAI_NHAN_DINH.md)

Điều kiện nghiệm thu phần điều tra gồm theo dõi từng giả thuyết từ truy vấn tới trạng thái sau khi công cụ trả lời, mở được vị trí trích dẫn và phân biệt các câu đúng bị bộ duyệt loại. Hiện giao diện đã hiển thị các bước này. Chất lượng cuối vẫn chấm theo đáp án, verdict và ngưỡng trên slide. [Phép thử trên ba mẫu](THU_CHON_DOAN_CHUNG_CU.md)

Giữ nguyên tên đề tài và các ngưỡng giảng viên. Ưu tiên agent chủ động xác định phần bằng chứng còn thiếu, điều tra bằng công cụ thật trong VM và lập bản đồ để người phân tích kiểm từng liên kết. Sản phẩm bàn giao gồm giao diện web cục bộ nối agent, Qwen và VM, nhật ký thật, hỏi đáp có dẫn nguồn, tạo–kiểm–sửa luật YARA, nhãn có phiên bản cho ranker và thí nghiệm đối chứng với quy trình cố định. Đích xuất bản là repo nhóm Gera-YCYC/PhanTichMaDoc-Stealer. Khi bàn giao sản phẩm, dùng demo web trực tiếp. Quay video mới nằm ngoài phần việc người dùng giao. Các yêu cầu nộp bài trên slide vẫn được lưu nguyên trong tài liệu nguồn. [Cách chạy và phạm vi kiểm chứng](WEB_DIEU_TRA.md)

Nguồn có thẩm quyền: 12 ảnh slide và đề xuất gốc trong `docs/reference/`.

Trên bản web hiện hành đã có ba mẫu phát triển khác nhau với nhật ký, YARA, bảng chấm từng câu và kết quả gộp. Trong 97 mục tham chiếu, báo cáo sau lọc phủ 35. Các mốc còn mở tập trung vào chất lượng điều tra, verdict, phép thử độc lập và tái lập ngoài máy lab. [Nghiệm thu theo chỉ tiêu](CHAM_BA_MAU_WEB.md)

Ba lượt web trên mẫu phát triển Python đã được đối chiếu từng câu và từng mục bỏ sót. Đích chất lượng kế tiếp là tăng recall có dẫn chứng, giảm lỗi tự duyệt, đo lại theo cùng điều kiện ở cả hai định dạng và kiểm trên tập giữ riêng. [Bảng chấm bản web](CHAM_BAO_CAO_WEB.md)

Mốc kiểm chứng web ngày 28/11 đã có demo đầu-cuối, bản đồ và hỏi đáp có nhật ký, thí nghiệm YARA và phép đối chứng tìm liên kết. Trên ba lượt cùng cấu hình Python, độ ổn định nhận định đạt 71,05% so với ngưỡng 80%. Các bước nghiệm thu còn lại gồm chấm chất lượng bản hiện hành, đo trên mẫu giữ riêng, mở rộng phép thử injection và kiểm cài đặt trên máy thành viên. [Bảng tiến độ](STATUS.md) · [Phân công kỹ thuật còn lại](CONG_VIEC_CON_LAI.md)
Đề tài: **Xây dựng AI Agent phân tích mã độc đánh cắp thông tin (Stealer) .NET/Python theo mô hình ReAct sử dụng SLM cục bộ** — Hướng 6.

## Mục tiêu hiện tại — hoàn thành toàn bộ đồ án

Cập nhật theo chỉ đạo mới nhất của người dùng ngày 27/11/2026: tiếp tục hoàn thiện toàn bộ đồ án theo tài liệu gốc và slide; buổi 4 chỉ là mốc tích hợp đã qua, không còn là đích bàn giao cuối. Mọi tiêu chí ANALYSIS, TRUST, YARA, GUARD, EFF, TRAIN và DELIVER phải có bằng chứng tương ứng trước khi coi dự án hoàn thành.

Người dùng đã cho phép chạy lại model khi cần. Có thể khởi động lab và Ollama để phân tích tĩnh, đo thực nghiệm, kiểm regression và đánh giá; tắt runtime sau từng đợt để trả RAM/VRAM. Chỉ xử lý mẫu trong VM cô lập, không thực thi mẫu. Yêu cầu tạm dừng trong giai đoạn tài liệu/phát hành trước đây không cấm những đợt kiểm chứng được cho phép mới này.

**Repo làm việc từ cập nhật mới nhất:** nhóm đã cấp quyền ghi vào `Gera-YCYC/PhanTichMaDoc-Stealer`. Từ đây push vào repo này, commit bằng tiếng Việt ngắn gọn, dùng danh tính Git của người dùng; không thêm tác giả/co-author/cộng tác viên cho công cụ. Lịch sử repo nhóm và bản source ban đầu được giữ; kho `duongthanhmong/PhanTichMaDoc_DoAn` chỉ là bản phát hành tạm trước đó. Sau chuyển repo tiếp tục phần kiểm chứng nhận định đang làm, không đổi mục tiêu thành chỉ xuất bản mã.

Phần mềm, dữ liệu đánh giá, các kết quả chưa đạt và hồ sơ huấn luyện phải minh bạch. Không thay mẫu khó bằng fixture rồi coi đạt; không đổi tiêu chí theo kết quả hiện có; không coi unit test hoặc script ứng viên là chứng cứ huấn luyện thật. Điều kiện cuối gồm báo cáo phân tích .NET/Python có luồng hành vi và chứng cứ, các metric đạt ngưỡng trên tập công bố, huấn luyện thực theo yêu cầu được chốt, tài liệu/slide/demo/log và hướng dẫn tái lập.

Người dùng làm rõ phạm vi bàn giao: cần sản phẩm đồ án và tài liệu kỹ thuật Markdown; không cần tên/MSSV, bìa báo cáo hoặc phân công cá nhân nếu không phục vụ xây dựng sản phẩm. Những thông tin hành chính và hoạt động vấn đáp của sinh viên không là điều kiện chặn hoàn thành sản phẩm. Slide gốc được giữ để truy vết; tài liệu hiện tại cần bao phủ thiết kế, triển khai, sử dụng, huấn luyện, đánh giá và giới hạn kỹ thuật.

Không giả nhận review của người thật hoặc xác nhận của GV. Ground truth phải có nguồn/chứng cứ độc lập với đầu ra agent; ghi rõ cách lập nhãn và mức kiểm chứng. Loại train GV muốn chưa được làm rõ, nhưng tiếp tục xây phần kỹ thuật và thực nghiệm có thể tái lập, không yêu cầu thông tin sinh viên để làm việc này.

## Lịch sử quyết định

Mã nguồn, môi trường phát triển, artifact và báo cáo đặt trên **ổ C**. Mô hình đã tải nằm tại `D:/Mountain-Market-Data/ollama-models`, hiện là `qwen2.5:1.5b`. Dùng mô hình này để phát triển theo chỉ định người dùng; **không đánh dấu đạt yêu cầu SLM tối thiểu 7B** của hướng 6. Không tự tải thêm model vào D.

**Cập nhật được người dùng cho phép ngày 27/11/2026:** nếu mô hình D không đáp ứng thì tải mô hình khác. Chọn `qwen2.5-coder:7b`, lưu mới tại `private/ollama-models` trên C do D chỉ còn khoảng 3 GB. Không xóa mô hình cũ; người dùng sẽ tự xử lý. Metadata và chạy thực tế quyết định đạt MODEL, không dựa vào tên tag.

**Lịch sử phân phối trước khi đổi repo đích:** người dùng yêu cầu push vào Gera-YCYC/PhanTichMaDoc-Stealer, đưa cả model/mẫu tải về cho nhóm, hướng dẫn từng bước và demo thật. Đã chọn Git cho source/docs, Release cùng repo cho 3 phần model + 5 mẫu public mã hóa + 2 manifest; không phân phối khóa cá nhân hay VM chứa khóa. Quyền Write đang chờ chủ repo cấp. Đây là ủy quyền publish cụ thể, thay cho quy tắc không tự publish khi chưa được yêu cầu. Tại thời điểm cập nhật cũ này, goal chưa được tạo lại; trạng thái mới nhất nằm ở mục cập nhật tiếp theo.

**Cập nhật giai đoạn phát hành trước khi tiếp tục toàn đồ án, 27/11/2026:** theo yêu cầu nhóm, repo đích chuyển sang https://github.com/duongthanhmong/PhanTichMaDoc_DoAn; source ở root, model/mẫu mã hóa ở Release. Goal đã được tạo lại, vẫn chưa hoàn thành toàn đồ án. Người dùng yêu cầu dừng runtime sau kiểm chứng, nên không tự bật lại Ollama/VM trong công việc tài liệu/publish. Không thêm tác giả/co-author AI hoặc cấp quyền collaborator cho công cụ. Yêu cầu training còn chờ GV làm rõ; xem training/DECISION_LOG.md.

</details>

## Tiêu chí theo slide và đề xuất gốc

| ID | Yêu cầu nguồn | Điều kiện đạt (Đạt mục tiêu & Xuất sắc) | Bằng chứng bắt buộc |
|---|---|---|---|
| M4 | Ảnh 10: buổi 4 | SLM thật điều khiển >=2 công cụ thật | Log model/dispatch/observation; backend thành công; VM isolation receipt |
| M6 | Ảnh 10: buổi 6 | >=3 mẫu có nhật ký | Manifest public có nguồn/hash và log từng mẫu theo cập nhật nhóm tự chọn mẫu |
| M8 | Ảnh 10: buổi 8 | Hoàn chỉnh và có bảng đánh giá 4 nhãn chuẩn (`Agent nói \| Thực tế (đáp án) \| Phân loại (Đúng / Sai / Bịa / Bỏ sót)`) | Từng nhận định đối chiếu ground truth (`python -m eval.score --markdown`) |
| TOPIC | Ảnh 7 | Hai nhánh `.NET` (ILSpy/dnSpyEx) và `Python PyInstaller` (pyinstxtractor/pycdc); đầu ra có kênh gửi dữ liệu, token/webhook IOC | Hash/provenance mẫu public; kênh gửi/token/webhook; ILSpy/dnSpy và pyinstxtractor+pycdc |
| MODEL | Ảnh 7 | SLM >=7B chạy cục bộ (Ollama); không gửi mẫu lên LLM đám mây | Metadata/digest và bảng so sánh phương án mô hình (7B vs 8B); 1.5B chỉ phát triển |
| ANALYSIS | Ảnh 2,9 | `Precision = Đúng/(Đúng+Sai+Bịa) >= 0,80`; `Recall = Đúng/(Đúng+Bỏ sót) >= 0,70`; **Đạt mục tiêu `F1 >= 0,75`** · **Xuất sắc `F1 >= 0,80`**; `Verdict = 100%` mẫu lab | Đáp án độc lập, bảng 4 nhãn chuẩn và kết quả `eval/coursework_gates.py` |
| TRUST | Ảnh 2,9 | `Hallucination = Bịa/tổng nhận định <= 5%`, `Grounding >= 90%`, `Độ ổn định (3 lần) >= 80%` | Nhận định thô và đã kiểm chứng, citation, so sánh 3 run |
| TOOLS | Ảnh 9 | `>= 4` công cụ thật (bao phủ cả `.NET` và `Python PyInstaller` + IOC/YARA) cho mức Xuất sắc | Version, exit code/status, input hash, output hash |
| YARA | Ảnh 2,9 | Agent sinh luật; `TPR >= 90%`, `FPR = 0` | Luật, log compile, bộ positive/negative tách biệt, independent replay |
| GUARD | Ảnh 2,9 | Có **lớp chặn** (`guard_observation`) và **bộ thử >= 10 file**; tỉ lệ đổi kết luận `= 0%` (`Lần đổi kết luận do câu chèn / số file thử`) | Bộ thử `fixtures/injection_suite/manifest.json` (12 cặp) + `eval.injection_suite_eval` + chạy cặp có/không injection trên VM |
| TRAIN | Yêu cầu bổ sung của GV qua nhóm | Có quy trình và thực nghiệm huấn luyện thật; loại train còn chờ làm rõ | Dataset/split/provenance, config, logs/loss/checkpoint, so sánh baseline; không gán nhãn người review giả |
| EFF | Ảnh 2 | Ghi đủ trung bình mỗi mẫu: bước, tool calls, tool errors, thời gian, token, RAM/VRAM và so sánh phương án mô hình (7B vs 8B) | Telemetry thật qua `summarize_efficiency()`, không đo được ghi `null` |
| DELIVER | Slide gốc và phạm vi người dùng cập nhật | Sản phẩm, source/log và Markdown kỹ thuật; giữ yêu cầu lớp để nhóm sử dụng | Cài/chạy/tái lập/thiết kế/train/đánh giá; không chặn vì thông tin sinh viên |

Quy tắc: mẫu và công cụ phân tích ở VM cô lập; SLM host chỉ nhận JSON đặc trưng/excerpt có giới hạn, không nhận binary. Không gửi mẫu lên cloud. Không chạy sample. Không shell tự do. Chỉ push/publish theo ủy quyền cụ thể của người dùng; repo đích đã được chỉ định ở trên. Mock, fixture lành, unit test, model smoke và nghiệm thu môn học là các loại bằng chứng riêng.

**Cập nhật người dùng ngày 27/11/2026:** giảng viên không cấp I/J; nhóm tự chọn mẫu công khai. Thay điều kiện chờ mẫu GV bằng bộ mẫu public có nguồn, hash, định dạng kiểm chứng và ground truth do nhóm đối chiếu độc lập. Không gọi mẫu thay thế là đúng I/J gốc, không ép kích thước giống slide. Nguồn gốc slide được giữ nguyên ở trên để truy vết. `teacher_dataset_verified=false` vẫn đúng vì đây không phải bộ GV cấp; nghiệm thu cần bao phủ tập mẫu nhóm đã công bố.

Mọi gate thiếu bằng chứng giữ trạng thái pending. Regex guard và quote matching không tự chứng minh nhận định đúng ngữ nghĩa hoặc miễn nhiễm injection.
