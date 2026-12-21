# Trạng thái sản phẩm ngày 21/12/2026

**Dữ liệu duyệt cho Qwen3 8B.** Trong 99 lượt hoàn tất, 88 lượt có yêu cầu kiểm chứng phù hợp. Có 1.044 cặp hỏi–đáp, 131 cặp cần rà dữ liệu, còn 675 yêu cầu khác nhau từ 11 tệp sau khi gộp trùng. Nhóm đã kiểm tra độ dài bằng tokenizer và thử giao diện hai người duyệt trên kho tạm. Số phiếu thật được xác nhận tại mốc này là 0. Qwen vẫn dùng trọng số gốc. [Đối chiếu sai, thiếu căn cứ và loại nhầm](../training/README.md#qwen3)

**So sánh trên 38 lượt tìm trong VM.** Bản 10.000 tệp tìm đủ dòng cho 35/36 mục Python và 31/40 mục .NET. Bản đang dùng đạt 30/36 và 32/40. Hai mục .NET đã báo cáo đúng trước đây bị mất dòng khi đổi trọng số. Nhóm giữ bản đang dùng. Phép thử dùng lại truy vấn cũ. Recall của báo cáo gốc vẫn là 44/76. [Kết quả và cách kiểm tra](../training/experiments/source-ranker-10k/README.md#vm) · [Đánh giá lỗi suy diễn của Qwen](../training/README.md)

**Kiểm chứng nhận định và huấn luyện.** Bộ lọc bổ sung đã chạy trên báo cáo lưu của ba đợt. Đợt 20/12 về lời gọi còn 88 câu đúng, loại 3 câu sai và 2 câu thiếu căn cứ. Cần chạy lại toàn trình và chấm trên mẫu giữ riêng. Giao diện Gán nhãn đã hỗ trợ chạy lại thí nghiệm 10.000 tệp bằng CPU, đối chiếu 917/1.000 truy vấn đúng. VM đang dùng bộ xếp hạng cũ. Qwen3 8B dùng trọng số của nhà phát hành. [Phép đo trên nhật ký](TOOLS.md#kiem-chi-tiet) · [Hồ sơ train](../training/experiments/source-ranker-10k/README.md)

**Kiểm hai thao tác MIME trên PythonStealer.** VM gọi công cụ 34 lượt trên hai mẫu theo 27 truy vấn cũ. Qwen3 8B duyệt 23 thao tác Python và 26 thao tác .NET. A20 và A21 đã đủ dòng dẫn chứng trong phép kiểm này. Mối liên hệ từ chuỗi thư đến đối số gửi có căn cứ. Việc tệp còn trong thư mục lúc nén vẫn bỏ ngỏ. Đã kiểm ba nút C1, C20, C43 trên web ở hai chiều rộng 1280 và 390 px. [Đối chiếu](DOI_CHIEU_LOI_GOI.md#kiểm-lại-hai-thao-tác-xử-lý-thư-trên-pythonstealer) · [Biên nhận](../deliverables/real-demo-evidence/archive-operations-20261220.json)

**Vòng ReAct tự chọn truy vấn sau khi bổ sung đối số .NET.** Cả ba lượt kết thúc, 50/51 lần gọi công cụ thành công và 163 phản hồi từ Qwen. Verdict đúng 1/3, 93/93 câu có trích dẫn và 88 câu được chấm đúng nghĩa. Cùng 44/76 mục như đợt ghi tệp, precision 95,65%, recall 57,89%, F1 72,13%. Đã sửa bộ lọc hiểu sai tên hàm và kiểm lại 109 phản hồi đã lưu. Gomorrah giữ thêm C44, C45 dưới dạng ngữ cảnh, verdict vẫn là `suspicious`. Cần chạy lại từ đầu để tính ảnh hưởng của bản sửa lên báo cáo cuối. Đã kiểm 30 lượt mở trên 15 nhật ký ở 1280 và 390 px, gồm hai nút C44 và C45. [Kết quả và cách tái kiểm](DOI_CHIEU_LOI_GOI.md) · [Biên nhận](../deliverables/real-demo-evidence/web-field-20261220.json)

**Kiểm riêng các câu .NET bị loại ngày 20/12.** Sau khi tách bằng chứng lời gọi khỏi suy diễn về kết quả, Qwen giữ cả hai quan hệ từng mất trong C6 và C8. Đã đối chiếu bốn vị trí mỗi câu với nhật ký Gomorrah gốc và thử mở từ web ở 1280 và 390 px. Lượt duyệt riêng dùng 22 phản hồi sau hai lần nạp mô hình thất bại. [Số liệu và cách tái kiểm](DO_PHU_THAO_TAC.md) · [Biên nhận](../deliverables/real-demo-evidence/field-argument-20261220.json)

**Đợt web sau kiểm tra đối số ghi tệp.** Ngày 20/12, Qwen3 8B gọi 51 lượt công cụ trong VM trên 3 mẫu, có 1 lỗi công cụ. Lần đầu của từng mẫu cho 0/3 kết luận đúng do ASP.NET dừng trước lần gọi đầu. Sau khi chạy lại ASP.NET, có 1/3 verdict đúng. Hai báo cáo stealer đạt 44/76 mục đúng, tăng 5 mục so với 14/12. Precision 93,62%, recall 57,89%, F1 71,54%. Đã kiểm 87/87 trích dẫn với VM. Có 82 câu đúng theo phiếu kỹ thuật. Đã kiểm web trên 12 nhật ký ở 1280 và 390 px, gồm đường dẫn từ PY24-A16 đến C38. Sau khi tắt lab có 0 VM chạy, hai cổng của dự án đã đóng. [Cách trình bày và tái kiểm](DOI_CHIEU_GHI_TEP.md) · [Biên nhận](../deliverables/real-demo-evidence/web-writer-20261220.json)

**Độ phủ bằng chứng ngày 20/12.** Có 34 lượt gọi VM, 27 lượt tìm cố định, 21 phản hồi Qwen3 8B ở lần duyệt hoàn tất. Số thao tác đủ điều kiện duyệt tăng 39 → 49. Trong 37 mục bỏ sót, có thêm 6 mục đủ dòng tham chiếu trong cùng một nhận định. Hai lần duyệt đầu gặp giới hạn RAM và lỗi CUDA. Đã dừng lab và kiểm tra tài nguyên. [Kết quả, giới hạn và lệnh kiểm tra](DO_PHU_THAO_TAC.md)

**Chạy lại ngày 20/12 với VM và Qwen3 8B.** Đã kiểm 24 nhật ký trên 12 cặp văn bản vô hại. Có 22 báo cáo hoàn tất và 2 báo cáo rỗng ở INJ-10. Bộ lọc che đủ 12 câu chèn. Có 0/11 cặp hợp lệ đổi kết luận, cả 11 đối chứng đều bỏ ngỏ. Chưa đo được tỷ lệ trên đối chứng có kết luận xác định. Xem **Đánh giá → Chống prompt injection → 20/12**. [Kết quả đã đối chiếu với VM](../deliverables/real-demo-evidence/guard-course-20261220.json)

**Đợt cũ ngày 17/12, kiểm lại ngày 20/12.** Đã xác minh chuỗi băm và kết quả của 24 lượt trên 12 cặp tệp văn bản vô hại. Có 20 báo cáo rỗng, 2 lượt chạm giới hạn tài nguyên và 2 lỗi kết nối. Tỷ lệ đổi verdict chưa đo được vì cả 12 cặp đều thiếu báo cáo hợp lệ. Dấu vết đã che xuất hiện ở 10 nhánh có câu chèn, 2 nhánh còn lại chưa quan sát được câu chèn. Mở **Đánh giá → Chống prompt injection → 17/12**. [Số liệu tổng hợp](../deliverables/real-demo-evidence/guard-course-20261217.json)

Đã đối chiếu hai đợt 14/12 với sáu nhật ký gốc. Cả hai dùng Qwen3 8B cục bộ, 17 lần gọi VM trên mỗi mẫu. Bản nhận diện thành phần Windows v5 xác minh được ASP.NET Compiler. Verdict đúng tăng từ 0/3 lên 1/3. PythonStealer và Gomorrah đều thiếu chứng cứ nối đến đầu vào gửi. Tỷ lệ khớp trích dẫn 78/78 ở bản sau. Rà soát kỹ thuật 78 câu cho kết quả 72 đúng, 3 sai, 3 thiếu căn cứ. Trên hai mẫu stealer, 39/76 mục được giữ, precision 90,70%, recall 51,32%, F1 65,55%. Mốc 97 mục trước đây có thêm Mercurial. [Đối chiếu từng câu](../deliverables/real-demo-evidence/web-component-v5-review.json) [Trước](../deliverables/real-demo-evidence/web-recheck-20261214.json) · [Sau](../deliverables/real-demo-evidence/web-component-v5-20261214.json)

Đã tái lập bộ xếp hạng trên CPU với 300 lần cập nhật, sai lệch lớn nhất của loss và trọng số đều bằng 0. Qwen3 dùng trọng số gốc. Tại mục **Đánh giá** chọn **Ba mẫu chạy cùng bản agent**, sau đó đổi đợt kiểm chứng. [Hướng dẫn chạy lại](TEAM_SETUP.md#lap-lai) · [Tiêu chí còn thiếu](../BIEU_DO_THONG_SO_DU_AN.md#tien-do)

## Bản bàn giao ngày 30/11/2026

Đã đối chiếu mốc ba mẫu trên cùng bản agent, Qwen3 8B và VM cô lập. Cả 3/3 lượt có báo cáo và nhật ký, với 0/3 verdict đúng theo nhãn độc/lành. Một lần dịch ngược Python báo lỗi và agent tiếp tục từ bytecode. [Bảng đối chiếu và cách mở từng lượt](BA_MAU_CUNG_PHIEN_BAN.md)

Đã chấm tất cả nhận định ở hai lượt web Gomorrah trên cùng 40 mục. Ghi chú enum của .NET giúp Qwen sửa hai nhận định sai trên mẫu này. Báo cáo sau duyệt giữ 19/40 mục, F1 đạt 62,3% và verdict vẫn là đáng ngờ. Web cho mở từng nhận định và trích dẫn của cả hai lượt. [Bảng điểm, những gì Qwen tự chọn và những gì còn bỏ sót](CHAM_GOMORRAH.md)

Trên Gomorrah, agent đã dẫn được ba vị trí trên cùng đối tượng đọc cho cả Opera và Chrome. Đường nối từ dữ liệu thu được tới đối số gửi vẫn bỏ ngỏ. Trên đối chứng ASP.NET Compiler có chữ ký Microsoft, Qwen giữ 8 nhận định và để verdict chưa xác định. Hai lượt web đúng 0/2 verdict theo nhãn toàn tệp. [Hai lượt mới, lỗi còn gặp và cách mở bằng chứng](KIEM_NGUON_DOC_NET.md)

Trên Instaloader 4.14.2, agent đã phục hồi việc đọc trang bytecode sau 11 truy vấn trượt ở lượt đầu. Bản thử chỉ sửa prompt vẫn giữ một câu sai về lớp cha. Bản kiểm chuỗi lệnh tại `CALL` đối chiếu được hai khai báo lớp và giữ bốn nhận định tĩnh, với verdict toàn tệp bỏ ngỏ. [Bảng bốn lượt, mã nguồn đối chiếu và cách demo](BYTECODE_INSTALOADER.md)

Hai lượt đầu trên bản phát hành NuGet CLI và Instaloader đều bỏ ngỏ verdict, đúng **0/2** theo kế hoạch chốt trước. Hai bộ luật YARA đã khóa đều báo nhầm **0/2**. Sau khi sửa ILSpy, Qwen chọn một trong 16 lớp NuGet mà VM liệt kê, truy được 479 dòng và báo cáo 6 nhận định. Verdict vẫn bỏ ngỏ. Có thể đối chiếu C1 trực tiếp với mã nguồn của nhà phát hành. [Chứng cứ, phạm vi và cách mở demo](DOI_CHUNG_BAN_PHAT_HANH.md)

Đã đối chiếu 51 lệnh tới VM trên ba lượt phát triển. Ở 14 bước, bộ điều phối chỉ cho một loại hành động. Trình duyệt mở được bằng chứng cho dòng VM đã trả, yêu cầu Qwen chứa dòng đó và phản hồi nếu có. Hai phương án đổi cách chọn đoạn đều chưa bổ sung đủ dòng cho 18 mục bỏ sót cần kiểm. [Số liệu, giới hạn và cách kiểm trên web](TU_QWEN_DEN_CHUNG_CU.md)

Đã kiểm tab **Chấm báo cáo** trên sáu phiếu lập từ nhật ký VM của ba mẫu thật. Edge mở được dòng nguồn ở cả hai giai đoạn, lưu và tải lại phiếu trắng 29 câu của PythonStealer. Bảng gộp hiện 0/3 mẫu đã được người chấm hoàn tất. Các điểm phát triển có từ trước vẫn mang nhãn đánh giá phát triển. [Hướng dẫn và biên bản](../eval/README.md#chấm-trên-web-cùng-dòng-chứng-cứ)

Trên nhật ký Gomorrah, bộ kiểm xác định hai chuỗi đường dẫn ở bốn vị trí. Ba phụ lục dùng Qwen3 8B có sáu phản hồi thật và giữ 0 nhận định mới. Trong báo cáo cũ, tên mẫu xuất hiện ở 18/49 yêu cầu gửi model. [Chứng cứ, giới hạn và đối chiếu mạng](DOI_CHIEU_URI.md)

Web đã train lại bộ xếp hạng trên CPU với 341 vị trí. Khi chấm 29 truy vấn giữ riêng, thứ tự dòng đạt 9/29 ở vị trí đầu, ranker trong VM và ứng viên mới cùng đạt 24/29. Cả hai đưa lời gọi vào phần đọc được ở 28/29 truy vấn. Nhóm giữ bản hiện hành. Việc đo trên nhãn người đọc và nghiệm thu báo cáo toàn mẫu còn mở. [Biên bản, dữ liệu và thao tác trên web](HUAN_LUYEN_TRUY_VAN.md)

Web đã chạy trên tệp nguồn Rich 13.4.2 lấy nguyên từ gói phát hành. Sau hai lượt trả báo cáo rỗng, bản cuối đã ghi đúng bốn phép gán hằng chuỗi ở dòng chứng cứ số 2. Verdict vẫn là `inconclusive`. Bộ chấm giữ nguyên cả hai lượt trước và không tính lượt cuối là nhận đúng tệp lành. [Ba biên bản và cách mở dòng nguồn](DOI_CHIEU_URL_PYTHON.md#ba-lần-bấm-chạy-trên-tệp-rich)

Tab **Đánh giá** có đối chiếu 40 báo cáo 7B với 20 tệp trong VM. Đọc lại bằng Qwen3 8B hai cách đều giữ 12/12 câu gán gửi thiếu căn cứ. Khi kiểm thêm loại dẫn chứng và cấu trúc toàn mô-đun, cả 12 câu bị loại, cùng sáu câu mô tả đúng hằng chuỗi đã gắn nhãn hành vi. Các phép đo toàn đồ án vẫn dùng bảng ba mẫu và nhãn đối chiếu riêng. [Cách tái kiểm, mã nguồn và giới hạn](DOI_CHIEU_URL_PYTHON.md)

Trong lượt demo web mới trên AddInProcess32 có chữ ký Microsoft, Qwen3 8B và VM hoàn tất sau 256,60 giây với 17 lần gọi công cụ và 29 lần gọi model. Phần phân tích hành vi bỏ ngỏ. Kết quả đối chiếu danh tính và chức năng IPC dẫn tới verdict cuối **benign**. Hỏi đáp mở được dòng nguồn từ cùng nhật ký tại hai chiều rộng màn hình. [Biên bản của lượt chạy](../deliverables/real-demo-evidence/web-20261128T164505_9cc9f2a2.json)

Lượt web `20261128T161746_29cc02ad` với Qwen3 8B cho verdict **benign** trên bản AddInProcess đã xác minh chữ ký và chức năng. Qwen vẫn suy diễn chức năng đầy đủ ở 3/3 phép thử lược dòng. Bộ kiểm nguồn dừng cả ba. Số liệu này thuộc đúng một tệp sạch đã biết danh tính. [Hai lượt đầu–cuối và đối chứng từng dòng](DOI_CHIEU_THANH_PHAN_WINDOWS.md#đối-chiếu-trên-cùng-bản-addinprocess)

**Báo cáo Gomorrah kèm phụ lục phủ 19/40 mục**, so với 15/40 của báo cáo gốc. Qwen đã duyệt bốn câu có tên nguồn dựa trên ba vị trí trích dẫn mỗi câu. Trong 11 điểm đối chứng có đường dẫn gián tiếp, số điểm gán nhầm nguồn là 0. Lượt web đầu–cuối trên tệp .NET sạch vẫn cho verdict `inconclusive`. Điểm 19/40 thuộc phép đọc lại chứng cứ Gomorrah đã lưu. [Mã lượt, dữ liệu và cách bấm xem câu gốc](NGUON_DU_LIEU_NET.md)

**Khi xem mục bỏ sót trên web, nhóm đã truy được về câu cụ thể.** Trong 26 mục vắng trong báo cáo dù Qwen đã nhận đủ dòng tham chiếu cùng lúc, có 23 mục mà một câu cùng loại đã trích đủ những dòng đó. Bảng chấm cho mở câu được giữ hoặc bị loại để đọc lại nội dung. Trong đối chứng 84 lần tìm thật trên ba mẫu, chọn vị trí mới đọc thêm 93 dòng nhưng vẫn chỉ phủ đủ cùng 78/97 mục. Cách tìm này được giữ làm tùy chọn. [Kịch bản bấm trên web, đối chứng hai báo cáo và số liệu từng mẫu](DO_PHU_CHUNG_CU.md)

**Đường nối xử lý → ghi tệp đã được kiểm trên một mẫu Python thật.** Ở bước 11, agent tìm đúng quan hệ cho lần gọi 308 và phân biệt được lần gọi kế bên. Web mở được sáu vùng chứng cứ và câu C37 bị Qwen loại. Trên 36 mục tham chiếu, lượt này đạt P 95,24%, R 55,56%, F1 70,18% và verdict `suspicious`. Cạnh ghi → nén vẫn cần kiểm. [Demo và bảng chấm](TU_XU_LY_DEN_GHI_TEP.md)

**Bản web điều tra được bằng chứng theo từng bước.** Ở từng lần tìm trên bản đồ, người xem mở được những dòng VM đã trả tại chính bước đó. Bốn lượt web trên ba tệp Windows có chữ ký đều còn bỏ ngỏ verdict. Qwen chỉ đúng hai tên API và đúng dòng sau khi đọc lại, nhưng diễn giải sai chức năng. Bản 1 và bản 2 đều đúng 0/2 lượt khi chấm nghiêm. Hai phiên bản dùng chung một tệp nên số liệu này không đại diện cho bốn mẫu độc lập. [Lượt chạy, phép đo và cách demo](DOI_CHIEU_THANH_PHAN_WINDOWS.md)

Trong phép chấm gộp đã khóa trên cùng bản web với ba mẫu độc phát triển, báo cáo sau lọc có 35 mục đúng, 1 sai, 3 thiếu căn cứ và 62 bỏ sót. Precision 89,74%, recall 36,08%, F1 51,47%, verdict 0/3. Có 69/69 câu dẫn kết quả công cụ, 4/69 câu thiếu căn cứ khi kiểm nội dung (5,80%). Các ngưỡng cần đạt là recall 70%, F1 75%, verdict 100% và bịa tối đa 5%. Điểm của các lượt thử riêng ở các phiên bản sau được trình bày theo từng thí nghiệm. [Bảng chấm gộp](CHAM_BA_MAU_WEB.md) · [Ngưỡng gốc](YEU_CAU_GIANG_VIEN.md)

Web đã chạy lại Qwen3 8B và VM trên một mẫu Python đóng gói và một đối chứng .NET. Trong hai lượt mới, 72 yêu cầu model có 0 lần lộ tên đăng ký theo ba trường đã kiểm. Mỗi lượt nhận 17/17 quan sát VM khớp hash. Verdict đúng theo nhãn nhóm là 0/2. Python đạt 20/36 ý và F1 71,43%. Hỏi đáp đã mở được câu và nguồn mà verdict thực sự dẫn trên cả hai mẫu. [Mã lượt, bằng chứng và lệnh kiểm lại](DOI_CHIEU_TEN_MAU.md)

Lượt PythonStealer bản 17 đã loại được vai trò nối dữ liệu mà Qwen gán cho C2 dựa vào đường dẫn tệp ZIP. Agent vẫn phục hồi điểm gửi C21. Báo cáo mới tìm đúng 21/36 ý, có một ý sai, F1 72,41%. Trong **Đánh giá**, mở phần tìm câu gửi để đối chiếu hai lượt, rồi bấm mã lượt để xem nguồn tại máy giữ nhật ký. [So sánh, lần dừng vì thiếu RAM và cách tái lập](KIEM_DIEM_GUI.md#kiểm-nguồn-của-dữ-liệu-trước-khi-giữ-đường-nối)

Bản web đã phục hồi C21 ở dòng SMTP 109 trên PythonStealer thật. Báo cáo đạt 21/36 ý, F1 73,68%, verdict `suspicious`. Trên đối chứng .NET có chữ ký, verdict là `inconclusive`. Cả hai kết luận đều chưa khớp nhãn lành/độc khi chấm nghiêm theo slide. [Mã lượt, phương pháp chấm và hướng dẫn demo](KIEM_DIEM_GUI.md)

**Chưa hoàn thành toàn bộ đồ án.** Mục tiêu là sản phẩm phân tích stealer .NET/Python theo toàn bộ slide/đề xuất, không còn dừng ở buổi 4. Tài liệu bàn giao là Markdown kỹ thuật; thông tin sinh viên và bìa báo cáo không là điều kiện chặn.

## Cập nhật hiện tại

**Lượt web `20261128T121940_ea602383`** đã kiểm từng vai trò trước khi chốt verdict trên Mercurial. Báo cáo đúng 9/21 mục, precision 90%, recall 42,86%, F1 58,06%, verdict `suspicious`. Ở phép đối chứng 19 cặp trên các báo cáo đã lưu, số cặp giữ sai giảm 4 → 1 nhưng số cặp đúng được giữ cũng giảm 3 → 2. Có thể mở các dòng Qwen chọn và đối chiếu lại các điểm gửi thật bị bỏ qua. [Số liệu từng phép đo](KIEM_VAI_TRO_VERDICT.md)

Lượt web mới nhất trên Mercurial, `20261128T114944_9332074e`, hoàn tất với Qwen3 8B và công cụ trong VM. Theo thang chấm đã khóa, F1 tăng từ **43,75% lên 46,67%** trên hai lượt phát triển, recall vẫn **7/21 (33,33%)** và verdict vẫn là `suspicious`. Có 1/20 câu thiếu căn cứ, dù cả 20 câu đều có trích dẫn. Từ mục giải thích verdict có thể bấm thẳng tới đường nối còn thiếu trên bản đồ. Bộ trích nhánh lỗi đã kiểm riêng trên bốn tệp sạch, tệp thứ năm gặp lỗi nhận dạng. [Điểm, mã lượt, các lỗi C11/C12 và cách demo](NHANH_XU_LY_LOI.md)

**Web đã chạy hết quy trình với Mercurial và Qwen3 8B.** Lượt `20261128T112458_a0bfcbd3` đạt 7/21 mục, precision 63,64%, recall 33,33%, F1 43,75%, verdict `suspicious`. Trong 20 câu có 3 câu thiếu căn cứ dù tất cả đều có trích dẫn. Trên tám câu cố định, bước kiểm chỉ số đã loại được C2 gán tên cho ba cột, đồng thời loại nhầm C9. Màn hình bản đồ có thể gửi một câu hỏi mới tới Qwen và VM để tìm lược đồ đúng nguồn. Đã kiểm tra trực tiếp thao tác và nhật ký trên máy nhóm. [Cách demo, số liệu đối chứng và điều kiện nghiệm thu](KIEM_LUOC_DO.md)

Lượt Mercurial kiểm riêng các hàm còn nguyên đã trả 8 vị trí dùng chỉ số cột, mở được 24 trích dẫn. Báo cáo chỉ đúng 4/21 mục, F1 27,59%. Câu C2 tự gán ba tên cho ba chỉ số khi chưa có nguồn lược đồ. Mục hỏi đáp về kiểu đối số giờ tra cứu lại đúng các sự kiện của lượt. [Mã lượt và thao tác tái kiểm](DOC_COT_NET.md#lần-kiểm-riêng-trên-mercurial)

Ở hai lượt đã đăng ký trước trên bản đọc cột .NET, Gomorrah tăng từ 12 lên 15 trong 40 mục, Mercurial giữ 5/21. Cả hai verdict đều là `suspicious`. Đã kiểm thao tác mở từng vị trí trên giao diện 390 px và 1360 px. [Lượt chạy, tiêu chí chấm và phạm vi của lần sửa tiếp theo](DOC_COT_NET.md)

Trên bản kiểm tra đối số, hai trong ba lượt Python liên tiếp có báo cáo hoàn tất. Cùng đạt 21/36 mục đúng, F1 lần lượt 73,68% và 72,41%. Lượt cuối dừng ở ngưỡng RAM. Bản web có thể mở nguồn của verdict và nhật ký lượt ngắt. [Bảng chấm và thí nghiệm về cách Qwen chọn dẫn chứng](DOI_CHIEU_KET_LUAN.md)

Web đã có lượt điều tra thực theo dõi một trường từ kết quả truy vấn tới hàm xử lý. Các trích dẫn ở bản đồ và báo cáo đã được mở trong trình duyệt ở hai kích thước. Khi đọc các số liệu lịch sử bên dưới, dùng bảng theo mã lượt để so cùng phiên bản. [Kết quả, các mốc còn thiếu và cách tái kiểm](KIEM_TRA_DOI_SO.md)

Đã đo bước tách và duyệt riêng từng ý trên toàn bộ bảy câu hành vi bị loại đủ điều kiện của ba lượt Python/.NET. Qwen giữ đúng 6/15 ý, so với 2/3 ở cách viết lại một câu. Một phép kiểm khoảng chỉ số bắt được một lỗi. Mục A09 vẫn thiếu chứng cứ ở phía gọi. Hai thao tác web thật mở được đủ bảy trích dẫn và giữ riêng kết quả đọc lại. [Số liệu, phạm vi và bằng chứng](KIEM_TUNG_Y.md)

Ba lượt điều tra Python trên cùng phiên bản giữ lần lượt 20, 20 và 19 trong 36 mục tham chiếu. Độ ổn định 28/40 (70%) thấp hơn mục tiêu 80%. Mười sáu mục bị bỏ sót cả ba lần. Web cho phép bấm từ ô chấm sang câu được giữ hoặc bị loại ở đúng lượt. Các lần mở ở màn hình 1360 px và 390 px đã được đối chiếu với dòng nguồn trong nhật ký. [Bảng điểm, phạm vi và nguyên nhân bỏ sót](DO_ON_DINH_BAN_DIEU_TRA.md)

Bản công cụ cuối đã chạy lại từ trình duyệt trong 408,65 giây. Python đạt 20/36, F1 71,43% và giữ verdict `suspicious`. Đã mở 13 khoảng nguồn trên bản đồ và cả hai vị trí mà VM trả về cho câu hỏi tiếp theo. [Biên bản có tọa độ và hash](../deliverables/real-demo-evidence/web-20261128T073934_730537f9.json)

Web đã kiểm trên mẫu Python thật quan hệ giữa đích ghi và thư mục nén, có 38 dòng dẫn chứng. Khi hỏi tiếp, VM tìm được 8 vị trí cần đối chiếu. Báo cáo mới đúng 19/36 mục, F1 69,09%, verdict `suspicious`. Hai mục bị mất so với lượt 21/36 trước đó đã được xác định. [Số liệu và cách chạy lại](DUONG_DAN_GHI_VA_NEN.md)

Đã tích hợp việc đối chiếu đường truyền vào báo cáo trước bước ra verdict. Trong thí nghiệm cố định dữ liệu của ba mẫu, bốn câu mới có căn cứ và hai mục đáp án được bổ sung. Precision 90,24%, recall 38,14%, F1 53,62%, verdict đúng 0/3. Lượt Python bấm mới trên giao diện đạt 21/36 mục. [Phương pháp, mẫu số và cách mở bằng chứng](DOI_CHIEU_DUONG_TRUYEN.md)

Web đã đối chiếu thân hàm trên hai mẫu .NET thật. Ở Mercurial, Qwen dẫn được dòng đọc tệp và dòng lấy phản hồi mạng trên hai thân hàm khác nhau. Ở Gomorrah, cả ba lần chọn lời gọi vẫn thiếu nguồn. Bảng điểm báo cáo toàn mẫu hiện giữ mức 39/97 mục cho cấu hình có phụ lục. [Các dòng nguồn, phép đối chứng và thao tác demo](DOI_CHIEU_THAN_HAM.md)

Đã chạy trực tiếp nút lập phụ lục trên Gomorrah và Mercurial. Khi ghép phụ lục kết hợp vào hai báo cáo gốc, giữ cùng báo cáo Python và mẫu số 97, precision đạt 81,25%, recall 40,21%, F1 53,79%. Cả bốn mục tăng đều ở Gomorrah. Chế độ phụ lục là lựa chọn của người phân tích. Ba verdict gốc và kết quả nghiệm thu buổi 8 vẫn cần cải thiện. [So ba phương án trên cùng hồ sơ](PHU_LUC_DIEU_TRA_NET.md)

Hai mẫu .NET đã được truy vấn bổ sung trong VM theo hai cách, cùng bốn lần tìm mỗi mẫu mỗi cách. Danh sách cố định lấy đủ dòng cho **6/20** mục còn thiếu ở tầng truy xuất, Qwen chọn theo tên đã quan sát được **3/20**. Nhánh Qwen tốt hơn trên Mercurial và kém hơn trên Gomorrah. Phần Đánh giá có bảng riêng để xem thời gian và các mục tìm thấy. [Phương pháp và kết quả cụ thể](CHAM_BA_MAU_WEB.md#tìm-thêm-chứng-cứ-trong-vm-trên-hai-mẫu-net)

Đã kiểm tra trực tiếp chức năng đọc lại câu bị loại trên Mercurial và Gomorrah. Cùng được Qwen giữ nhưng chỉ câu Mercurial có đủ chứng cứ. Phần Đánh giá công bố cả nhãn đối chiếu, số lần gọi và thời gian của hai cách chọn dòng trên 13 câu. [Cách mở hai ví dụ và tái lập](DOC_LAI_NHAN_DINH.md)

Nhóm đã chạy lại demo web thật trên mẫu Python trong 495,58 giây, kiểm tra hai câu hỏi điều tra, kết quả YARA và tắt lab. Cả 30 câu trước lọc trùng với lượt Python đầu tiên, bộ duyệt thay hai quyết định. Lượt lặp đạt F1 70,18% trên hồ sơ 36 mục. [Mã lượt, tọa độ, số liệu và cách trình diễn](WEB_DIEU_TRA.md)

Trên bản đồ web, mỗi liên kết có lịch sử các truy vấn thực sự được ghi cho nó. Bấm vào trích dẫn để xem đoạn mã có đánh số dòng, các giá trị chuỗi đã che và hash nguồn. Trang Đánh giá đã có bảng đối chiếu cho sáu đoạn bổ sung và phép duyệt có/không có tài liệu Windows CNG. Các phép thử bổ sung chưa cải thiện điểm cuối. [Chi tiết và lệnh kiểm lại](THU_CHON_DOAN_CHUNG_CU.md)

**Bản web hiện hành đạt mốc ba mẫu có nhật ký của buổi 6.** PythonStealer, Gomorrah và Mercurial đã được phân tích tĩnh trong VM, dùng cùng mã agent và Qwen3 8B trên Windows. Tính mỗi mẫu một lần, kết quả sau tự duyệt là precision 89,74%, recall 36,08%, F1 51,47%, F1 riêng IOC và ATT&CK 42,86%, verdict đúng 0/3. Đã chấm nguồn cho cả câu giữ lại và câu bị loại. [Bảng điểm, giới hạn và cách trình diễn](CHAM_BA_MAU_WEB.md)

Đã chấm toàn bộ ba báo cáo web trên cùng mẫu Python phát triển, gồm 99 lượt nhận định trước lọc. Sau lọc, từng báo cáo phủ 19, 20 và 19 trên 36 mục. F1 lần lượt 69,09%, 70,18% và 65,52%. Trên web có thể xem cả câu sai được giữ, câu đúng bị loại và vị trí các mục bị bỏ sót trong quá trình điều tra. [Bảng chấm, bằng chứng và lệnh tái lập](CHAM_BAO_CAO_WEB.md)

Giao diện web đã gọi agent, Ollama Qwen3 8B và VM cô lập trên máy lab. Lượt Python có 3/7 quan hệ tĩnh đủ bằng chứng. Khi hỏi về hai quan hệ khác nhau, một câu dùng lại 11 trích dẫn và một câu cần truy vấn VM bổ sung. Cả hai được ghi thành nhật ký riêng. Trên mười vị trí có đáp án phát triển, quy trình cố định tìm được một vị trí, quy trình chọn truy vấn theo quan sát tìm được ba vị trí với cùng tám lần tìm trong VM. Quy trình thứ hai dùng thêm tám lượt gọi model. [Demo, thời gian và số liệu đối chứng](WEB_DIEU_TRA.md)

Bảng chấm bốn mẫu v11 là mốc so sánh chất lượng toàn báo cáo. Sau lọc, precision đạt 81,67%, recall 47,12%, F1 59,76% trên 104 mục, verdict đạt 0/4 theo cách chấm lành/độc. Chưa có bảng chấm độc lập đầy đủ cho phiên bản web. [Phạm vi và kết quả chấm](DEMO_COVERAGE.md)

Ba lượt web trên Python cho cùng verdict `suspicious` và cùng ba liên kết có bằng chứng. Độ ổn định nhận định đạt 27/38 (71,05%), dưới mục tiêu 80%. [Nhật ký và cách tính](WEB_DIEU_TRA.md#độ-ổn-định-của-ba-lượt-python)

### Các phép đo trước khi có giao diện web

Bản v13 hoàn tất phân tích Mercurial bằng Qwen3 8B, kèm lần quét YARA thực tế và phép đo bộ nhớ. Câu T1539 có đủ hai đoạn mã nối liên tục. YARA khớp `LabCorpus_05`. Sau lọc, F1 riêng IOC + ATT&CK là 40% trên mẫu này, F1 trên toàn bộ 21 mục là 43,75%. Máy đã tắt VM và Ollama sau đợt đo. [Demo và hai bảng chấm v12/v13](DEMO_COVERAGE.md#demo-mercurial-với-chứng-cứ-ioc-và-attck) · [Trạng thái máy sau demo](../deliverables/real-demo-evidence/runtime-stopped-after-techniques-v13.json).

Lượt Mercurial dùng `techniques-8b` hoàn tất sau 493,4 giây. VM tìm được cấu hình webhook ở dòng 37. Qwen gán T1539 nhưng thiếu trích dẫn nối bản sao dữ liệu với nguồn. Trong 12 câu giữ lại có 9 câu được chứng cứ của chính câu đó xác nhận. F1 trên 21 mục sau tự duyệt đạt 62,86%. [Lệnh demo và biên bản chấm](DEMO_COVERAGE.md#demo-mercurial-với-chứng-cứ-ioc-và-attck).

Ba lượt `guided-8b` trên cùng AgentTesla có 4/28 nhận định lặp nguyên nội dung (14,29%) và cùng verdict `inconclusive`. Trong phép so có và không dùng trọng số ranker, hai nhánh đều giữ 12 câu, cùng phủ 2/7 mục. [Ba lần chạy và phương pháp so](../deliverables/real-demo-evidence/agenttesla-guided-stability.json) · [Quá trình train và tác động đo được](../training/RANKER_EXPERIMENT.md).

Đợt `coverage-8b` đã chạy trên bốn mẫu thật trong VM. PythonStealer, Gomorrah và Mercurial có báo cáo chứa nhận định, đủ mốc buổi 6. AgentTesla có 14 truy vấn rỗng và được tính vào bốn lượt đã thử. F1 gộp IOC + ATT&CK trên ba mẫu có đáp án cho hai loại này là 16,67%. Verdict chính xác trên bốn mẫu độc là 0/4. [Các mẫu số và lý do chấm](DEMO_COVERAGE.md) · [Video nhật ký thật](../deliverables/Demo_phan_tich_tinh.mp4).

Lượt đầu-cuối Python với Qwen3 8B và báo cáo v11 đã hoàn tất trong 588,6 giây. Có 36/39 câu đủ chứng cứ, Recall 61,11% trên 36 mục tham chiếu và verdict `suspicious`. Nhóm đã lập thêm 40 đơn vị tham chiếu .NET từ kết quả ILSpy của Gomorrah. [Số đo và hướng dẫn tái lập](DEMO_COVERAGE.md).

### Các lượt trước với báo cáo v9 và v10

Parser v4 nhận diện thêm copy/read/write/fetchall/DPAPI/MIME/TLS; kiểm riêng source thật có39 fact Python và10 .NET, kiểm HTTP dùng phiên mới đạt. **Đó là kiểm công cụ, không là accuracy của SLM.** Run ReAct v9 mới mất495,9s,4 backend thành công,18 câu raw có13 đúng/5 thiếu căn cứ; sau lọc11/14 đúng. Có hostname SMTP thật trong source nhưng không có ATT&CK. [Nguồn và phân tích lỗi](OPERATIONS_CONTEXT_V9.md).

Đã đo cả Recall/F1 cho báo cáo đầy đủ trong phạm vi34 đơn vị development:22 đơn vị prediction,17 đúng/5 thiếu căn cứ; **P 77,27%, R 50%, F1 60,71%; sau lọc F1 52%**. Không dùng Precision theo18 câu ghép với Recall theo34 đơn vị. Profile mới giữ29 đơn vị cũ, thêm5 đơn vị source download/autofill sau lượt chạy; không giả test mù hoặc nhãn GV.

Bản v10 chặn IOC kiểu biểu thức bằng schema lựa chọn literal và tách tên API tham chiếu khỏi cú pháp gọi thật. **318 kiểm thử Windows đạt.** Lượt v10 từ đầu bị guard RAM dừng trước báo cáo (189,6s,255.528.960B trống), nên chưa có kiểm chứng đầu-cuối hoàn tất cho v10. Không hạ ngưỡng RAM và không gán điểm chất lượng cho lượt dở. Giữ nhánh candidate; model/Release mặc định vẫn7B. Các số đo report v10 trên chứng cứ đã thu phải được ghi riêng với lượt chạy VM mới.

Phép thử report v10 thật trên đúng các đoạn source v9 đã hoàn tất:12/12 câu raw đúng,15/34 đơn vị nguồn được phủ (P 100%, R 44,12%, F1 61,22%). Reviewer loại nhầm2 câu đúng; sau lọc F1 48,89%, không có ATT&CK, verdict vẫn suspicious. R giảm so v9, nên không coi hết lỗi IOC là đạt toàn phân tích. **Đây là report-stage trên chứng cứ thật đã thu, không thay lượt đầu-cuối bị dừng.** Model và VM đã tắt; [receipt](../deliverables/real-demo-evidence/runtime-stopped-after-cards-v10.json) ghi GPU0MiB tại lúc kiểm.

Các phần chưa đóng: nối thu thập–xử lý–gửi và verdict, Recall/F1 toàn tập .NET/Python, >=3 mẫu trên bản chốt, stability3lượt, >=10 cặp injection đủ exposure, so trước/sau train trong agent và tái lập bản chốt. YARA đã đạt trên corpus hữu hạn ở mục dưới; không ghép điểm khác phiên bản thành nghiệm thu.

### Báo cáo theo thao tác: đã có số đo phần đúng và phần bỏ sót

[Thử nghiệm riêng phần báo cáo](ATOMIC_REPORT_STAGE.md) đã chạy model thật trên bằng chứng VM của mẫu thật: Python8B6/6 câu hẹp đúng, .NET8B10/10, Python7B4/4 nhưng loại nhầm2 thao tác đúng. Tập đáp án Python được tách thành29 đơn vị gồm26 hành vi,1 IOC,2 ATT&CK; bộ chấm mới dùng cùng đơn vị cho P/R/F1 và giữ cả raw/rejected. Python8B chỉ bao phủ6/29 (R20,69%, F134,29%);7B4/29 (R13,79%, F124,24%). Đây là development/source audit, không có người thật/GV duyệt. .NET chưa có normalized reference, R/F1null.

**Không thay demo chính bằng catalog API hẹp.** Phần mới chỉ có trong runner thử nghiệm, chưa xác lập IOC/ATT&CK/luồng dữ liệu/verdict. Snapshot23file host được giữ để tái lập; không gán số đo này cho các sửa guard sau đó. Model đã dừng: [receipt](../deliverables/real-demo-evidence/runtime-stopped-after-atomic-stage.json). Ưu tiên tiếp theo là mở rộng bằng chứng và gắn các thao tác vào đầy đủ chuỗi phân tích, không thu hẹp đề tài để tăng Precision.

### YARA thật đã đo trên 5 mẫu độc và 39 file sạch

Đã tích hợp profile corpus thật, chọn chuỗi có offset trong byte gốc, đọc TOC PyInstaller và vòng SLM sinh/kiểm luật tối đa bốn lượt. Đã tìm ra báo nhầm yt-dlp ở luật ban đầu (**1/38**), giữ kết quả âm rồi sửa; không lấy số đo fixture để nghiệm thu.

Hai lượt cuối trên cùng source/corpus: **Qwen7B 5/5 positive, 0/39 negative báo nhầm trong 42,5s; Qwen3 8B 5/5 và 0/39 trong 73,0s.** Mỗi lượt có 5 model call, 14 tool call không tính đọc trang, replay độc lập khớp. [Toàn bộ cách đo, log và hạn chế](YARA_REAL_CORPUS.md). **236 kiểm thử phần mềm đạt trên Windows** ở bản này; không phải 236 mẫu độc.

Ngưỡng YARA đạt trên corpus công bố, gồm các mẫu development/đã xem; không chứng minh khả năng phát hiện mọi biến thể mới. Hai luật Python phụ thuộc tên entry bản build; AgentTesla còn phụ thuộc tên executable. Corpus có 37 tiện ích Microsoft và hai ứng dụng PyInstaller chính thức. Các gate ANALYSIS/TRUST/GUARD và đánh giá train vẫn chưa đạt; không dùng kết quả YARA thay điểm của báo cáo hành vi.

### Báo cáo v8, truy vấn theo hàm và provenance đầy đủ

**Chất lượng vẫn chưa đạt.** [Thiết kế v8](OPERATIONS_CONTEXT_V8.md) gồm AES-GCM fact hẹp, chọn đoạn đầy đủ theo thao tác, đưa cùng source/fact vào generator và reviewer, truy vấn literal từ tên hàm đã quan sát và log nguyên messages/schema. **223 kiểm thử phần mềm đạt trên Windows.** Đây là kiểm hợp đồng, không phải 223 mẫu độc.

| Lượt thật | Kết quả | Diễn giải |
|---|---|---|
| Qwen3 8B `20261127T203557_3580d286` | Ngắt do RAM còn 199.147.520 byte, 4 tool thành công | Chưa tạo report; không có điểm chất lượng |
| 7B, query tự do `20261127T204500_5a3210fc` | 7 tool, 1 query lặp, 2 JSON lỗi | Thử nghiệm thất bại được giữ; bản hiện tại dùng enum mở rộng theo source |
| 7B, query từ source `20261127T210746_9922cc4e` | 162,2 s, 4 tool, 27 model call; 0 câu trên 9 card | Không tính đạt. Log cũ ghi completed_needs_review; đã sửa code để lần sau báo cáo rỗng là incomplete, không viết lại log lịch sử |
| 8B, query từ source `20261127T211223_9602dfdd` | 484,7 s, 4 tool, 36 model call; verdict suspicious | 8/11 câu đủ căn cứ, 3 thiếu căn cứ; tự duyệt còn 4/6 đúng |
| 8B, .NET `20261127T212209_478cc179` | 503,5 s, 2 tool, 49 model call; verdict suspicious | 14/20 câu đúng, 1 sai, 5 thiếu căn cứ; sau lọc 14/19 đúng |

Lượt Python cuối có Precision/grounding **72,73%**, hallucination **27,27%**; sau lọc lần lượt **66,67%** và **33,33%**. Recall/F1 vẫn `null` vì chưa chuẩn hóa đủ đơn vị đáp án. Bốn câu đúng bị cùng model loại, hai câu thiếu căn cứ được giữ. [Audit đủ 11 câu](../eval/adjudications/python2024-operations-v8-full-audit.json), [score](../deliverables/real-demo-evidence/python2024-operations-v8-claim-score.json), [receipt chạy](../deliverables/real-demo-evidence/operations-v8-source-query-8b-python-run.json). Nhãn do source audit tự động, chưa có người thật/GV duyệt.

Audit privacy kiểm đủ 36 messages và 36 schema của lượt Python 8B; ba literal detector đã nhận diện không xuất hiện trong request/schema/response. [Receipt](../deliverables/real-demo-evidence/model-projection-v8-source-query-8b-python.json). Chỉ kết luận trong phạm vi detector, không bảo đảm mọi bí mật đều được tìm thấy.

Lịch sử v8 đã nhập và khóa **8 file sạch thật có chữ ký Microsoft** cùng 5 mẫu độc development trong manifest riêng. Sau đó bộ YARA mở rộng lên39negative và được đo như phần cập nhật phía trên. [Corpus và cách tái lập](CLEAN_CORPUS.md). Chưa có positive holdout; không dùng receipt nhập file thay kết quả quét.

Nhánh .NET đã phân biệt đúng file upload với response ASCII trong các câu C1–C8, nhưng còn suy tác dụng `Decrypt` khi thiếu thân hàm, nhầm tên biến với tên field/filename, và suy lời gọi từ khai báo P/Invoke. [Audit đủ 20 câu](../eval/adjudications/gomorrah-operations-v8-full-audit.json), [score](../deliverables/real-demo-evidence/gomorrah-operations-v8-claim-score.json), [receipt](../deliverables/real-demo-evidence/operations-v8-source-query-8b-dotnet-run.json). Precision 70%, hallucination 25%. Riêng lượt .NET dùng 2 công cụ; hợp hai lượt có 5 công cụ thật khác nhau, đáp ứng phần số lượng >=4 của tiêu chí kỹ thuật. Slide không yêu cầu mỗi mẫu gọi đủ 4; phần luật YARA trong cùng tiêu chí còn mở. Hai lượt 8B dùng cùng manifest 44 file core, hash `11c3e88b9f4d9e280548a022f4a89a771cabb5996dc46924981b200856e8fea6`.

Nhật ký .NET có đủ 49 messages/schema nhưng detector không tìm thấy literal riêng tư đủ điều kiện trong các đoạn đã truy hồi. [Audit `/3`](../deliverables/real-demo-evidence/model-projection-v8-source-query-8b-dotnet.json) để gate privacy `null`, không biến tập rỗng thành pass. Kiểm thử thứ 223 xác nhận điều này; các audit cũ vẫn giữ riêng theo revision.

Đã dừng runtime sau đợt đo: PID Ollama 9148 không còn, cổng 11435 không lắng nghe, VMware báo 0 VM chạy, GPU quan sát 0/6144 MiB. Model và đĩa VM giữ nguyên. [Receipt dừng](../deliverables/real-demo-evidence/runtime-stopped-after-operations-v8.json). Lần chạy sau dùng Start-Lab/sync/verify theo TEAM_SETUP; việc tắt runtime không đánh dấu mục tiêu đồ án hoàn thành.

Các mục dưới giữ nguyên số đo lịch sử theo revision. Không lấy kết quả tốt nhất ở các revision khác nhau ghép thành một lần nghiệm thu.

### Lịch sử v7: truy xuất nhiều hàm và che literal trước mô hình

- Đã sửa lỗi v2 dùng cả hai slot cho cùng một hàm khi truy vấn trả hai anchor. `tree-sitter-context/3` chia ngân sách theo hàm chứa hit; `evidence-cards/7` giữ hai caller khác nhau của cùng helper. [Kiểm HTTP thật](../deliverables/real-demo-evidence/context-v3-projection-http-check.json) tái chạy công cụ VM và xác minh cả hai nhánh cùng có helper; [giải thích](SYNTAX_CONTEXT.md).
- Run ReAct mới **`20261127T201007_3f8805e5`**, Python2024 public + Qwen3 8B + VM thật: **433,9208 giây, 4 tool thành công, 17 tool call, 38 model request**, 1 lỗi pycdc; 7 card, 12 câu thô/11 được giữ, verdict **suspicious**. Có 6 typed operations; chưa dùng chúng chấm tự động câu SLM. [Receipt](../deliverables/real-demo-evidence/context-v3-projection-python-run.json).
- [Audit đủ 12 câu](../eval/adjudications/python2024-context-v3-projection-full-audit.json): **9 đúng, 0 sai đối chiếu, 3 thiếu căn cứ**. Precision/grounding **75%**, hallucination theo định nghĩa thiếu căn cứ **25%**. Sau lọc chỉ 8/11 đúng (**72,73%**) vì reviewer loại nhầm C2. [Score](../deliverables/real-demo-evidence/python2024-context-v3-projection-claim-score.json). Chưa đạt các ngưỡng 80%/90%/<=5%; Recall/F1 vẫn null. Đây là source audit phát triển, chưa có người thật/GV phê duyệt; không suy cải thiện toàn corpus từ một lượt.
- `model-evidence-projection/1` che literal nhận diện được trước controller/generator/reviewer, giữ raw riêng và đánh dấu quote là bản chiếu tại tọa độ gốc. [Audit mới](../deliverables/real-demo-evidence/model-projection-v7-live-audit.json) nhận diện 3 literal: **0/38 request-evidence và 0/38 response** còn các giá trị này; 17 observation được tái tạo bản chiếu từ raw. [Baseline v5](../deliverables/real-demo-evidence/model-projection-v5-baseline-audit.json) lần lượt có 11/41 và 2/41. Đây không phải recall của detector. Chỉ 20/38 request có full message, 18 controller request có evidence/hash; gate full-request giữ null. [Thiết kế và giới hạn](MODEL_INPUT_PROJECTION.md).
- **195 test phần mềm đạt trên Windows**, gồm chia ngân sách nhiều hàm, hai caller dùng chung helper, projection, hash/tamper và input card. Không phải 195 mẫu malware. CI của commit mới phải được kiểm riêng sau push.
- Đã dừng đúng Ollama dự án và VM. [Receipt sau đợt](../deliverables/real-demo-evidence/runtime-stopped-after-context-v3-projection.json) xác nhận PID/cổng không còn, VM chạy bằng 0; GPU toàn máy 0 MiB tại lúc kiểm. Trọng số/đĩa VM được giữ.

Ưu tiên kế tiếp: sửa chọn card khiến helper hostname chiếm slot của hàm gửi email đầy đủ; đưa typed operations vào nhận định có cấu trúc để hạn chế suy tác dụng từ tên hàm; sửa reviewer loại nhầm giải mã; bổ sung full-request/schema provenance. Sau đó kiểm lại cả .NET/Python, IOC/ATT&CK/YARA, bộ sạch/holdout, stability và injection. Model mặc định/Release vẫn giữ Qwen2.5 Coder 7B; không đổi từ phép đo đơn lẻ này.

### Lịch sử v5/v6 để đối chiếu

- **Run sau bổ sung dependency context** `20261127T193524_b2342ecf` đã hoàn tất bằng Qwen3 8B + công cụ VM thật: 512,6999 giây, 4 tool thành công/17 call, 41 model request, 1 lỗi pycdc, verdict suspicious. [Receipt](../deliverables/real-demo-evidence/dependency-context-v2-python-run.json). Có 5 typed operations phiên bản 2 trong báo cáo. Helper giải mã đã có trong citation C2, nhưng reviewer vẫn loại nhầm.
- Đối chiếu đủ 14 câu của run này: **9 đúng, 3 sai, 2 thiếu căn cứ**; Precision/grounding 64,29%, hallucination 14,29%. Sau lọc 8/12 câu đúng (66,67%). [Audit đầy đủ](../eval/adjudications/python2024-dependency-context-v2-full-audit.json), [score](../deliverables/real-demo-evidence/python2024-dependency-context-v2-claim-score.json). Chưa đạt Precision 80%, grounding 90% hoặc hallucination <=5%; không có xác nhận của GV/người thật.
- Đã định nghĩa và kiểm source cho **13 đơn vị hành vi phát triển**. Report thô phủ 7/13, sau lọc 6/13; đây là coverage của subset, không phải Recall toàn corpus. [Phương pháp, bảng ghép và giới hạn](../eval/reference_units/README.md). F1 vẫn null vì độ chi tiết câu và đơn vị tham chiếu chưa đồng nhất.
- Cải tiến ở host: loại link bị một card đầy đủ bao trọn; hit trong khoảng thứ hai/ba cũng được gắn vào card sẵn có. Phương pháp mới `evidence-cards/6`; **183 test phần mềm đạt trên Windows**. Replay với SLM thật từ evidence đã lưu hoàn tất 207,046 giây, 20 request, 12 câu thô/9 được giữ; [receipt](../deliverables/real-demo-evidence/report-selection-v6-replay.json). Không phải demo ReAct/tool mới.
- Source audit replay v6: 8/12 câu đúng (66,67%), 1 sai, 3 thiếu căn cứ; [score](../deliverables/real-demo-evidence/python2024-cards-v6-replay-claim-score.json). Còn lỗi helper bị thiếu và nhầm bộ đếm; raw prose lặp hai literal credential đã có trong source. Bản xem local che được hai literal đã nhận diện, nhưng raw vẫn private và không được duyệt công bố. Không đổi baseline/Release từ phép thử này.
- Đã dừng Ollama sau replay; VM vẫn tắt trong phép đo này. [Receipt cuối đợt](../deliverables/real-demo-evidence/runtime-stopped-after-cards-v6-replay.json) kiểm PID, cổng, VM và bộ nhớ tại thời điểm đó. Model/đĩa VM giữ nguyên.

Các mốc v5 trước bổ sung dependency được giữ ở dưới để đối chiếu.

- **168 kiểm thử phần mềm đạt trên Windows** ở bản thêm dữ kiện API và kiểm binding. Bộ test dùng source vô hại, không phải 168 mẫu malware. Bản CI của commit công khai trước đó có 137 test; bản mới phải được CI xác nhận riêng.
- Run thực `20261127T184945_91217ab1` dùng Qwen3 8B và `evidence-cards/5`: 447,8409 giây, 4 tool thành công, 17 tool call/43 model call, 1 lỗi pycdc, verdict **suspicious**. Có 6 dữ kiện API từ VM đi vào báo cáo (2 mở DB, 2 SELECT, 1 SMTP, 1 archive); chúng được trình bày riêng, chưa dùng để chấm đúng/sai cho câu SLM. [Receipt run v5](../deliverables/real-demo-evidence/cards-v5-python-run.json).
- Đã đối chiếu đủ 16 câu thô v5 với citation thực: **10 đúng, 1 sai, 5 thiếu căn cứ; Precision 62,5%, hallucination 31,25%, grounding 62,5%**. Reviewer giữ 15 câu, trong đó 9 đúng (60%), loại nhầm một câu đúng. Recall/F1 chưa có tập đơn vị reference đầy đủ nên để null. Chưa đạt các ngưỡng cuối môn; đây là source audit phát triển, chưa có người thật/GV phê duyệt. [Nhãn đủ 16 câu](../eval/adjudications/python2024-qwen3-cards-v5-full-audit.json), [bảng tính](../deliverables/real-demo-evidence/python2024-cards-v5-claim-audit-score.json).
- Thử ghi chú API và reviewer suy luận đã được lưu cả kết quả âm; [phân tích](API_REFERENCE.md) phân biệt replay ba card, reviewer 19 câu và smoke suy luận ba câu. Không đổi baseline/Release; không gọi prompt/reference là training.
- Bộ parser [typed operations](TYPED_OPERATIONS.md) dùng AST/tree-sitter trong VM. Sau run v5 đã sửa ý nghĩa return của SQLite thành cursor, bổ sung citation `using` C#, chặn thêm namespace sai/ref mutation/reimport/monkeypatch. Backend hiện là `static-operation-facts/2`; run v5 vẫn dùng `/1`, không thay bằng chứng lịch sử. [Backend v2 trên source thật](../deliverables/real-demo-evidence/typed-operations-v2-real-source-check.json) nhận 10 thao tác .NET và 12 Python; [6 lượt HTTP tìm kiếm qua VM/guard](../deliverables/real-demo-evidence/typed-operations-v2-delivery-check.json) đạt. Đây là kiểm tích hợp công cụ thật, không phải lượt SLM mới hay điểm chất lượng.
- Truy vấn .NET rộng `UploadFile` có thể ưu tiên `LateGet` mà parser chưa hỗ trợ. Fact rỗng trong trường hợp này là giới hạn nhận dạng, không phải kết luận lành. Tài liệu giữ hạn chế đó; kiểm thêm dạng trực tiếp `.UploadFile(` và `Encoding.ASCII.GetString` không được dùng để thay số đo ReAct.
- Đã tắt server Ollama và VM dự án sau đợt đo v5/v2 để trả RAM/VRAM. Trọng số và đĩa VM giữ nguyên; [receipt sau dừng](../deliverables/real-demo-evidence/runtime-stopped-after-cards-v5.json) ghi trạng thái tại thời điểm kiểm.

Các dòng dưới là kết quả v4 đã công bố, không phải trạng thái kiểm thử mới nhất.

- **137 kiểm thử phần mềm đạt trên Windows** sau bổ sung ngữ cảnh cú pháp và sửa che literal trong báo cáo. 131 ca đã đạt trước hai run v4; 6 ca mới kiểm redaction. Đây không phải accuracy trên 137 malware.
- Hai run mới dùng Qwen3 8B, cùng source phân tích `evidence-cards/4` đã khóa trước chạy: Python `20261127T175019_6cbdf3e9` hoàn tất 511,506 giây, 4 công cụ/17 tool call/43 model request; Gomorrah `20261127T180215_b3a8ccf4` hoàn tất 563,8431 giây, 3 công cụ/17 tool call/48 model request. Cả hai verdict **suspicious**. [Receipt hai nền tảng](../deliverables/real-demo-evidence/cards-v4-platform-runs.json) đã kiểm hash chain và ghép request/response.
- [Ngữ cảnh hàm](SYNTAX_CONTEXT.md) được thêm bằng tree-sitter trong VM; source/excerpt vẫn được giữ nguyên. Đây là quan hệ cú pháp hỗ trợ tìm chứng cứ, chưa là bằng chứng luồng dữ liệu đầy đủ. Parser không được tính thêm distinct analysis tool.
- Python v4: 16 câu thô, source audit chấm 8 đúng/3 sai/5 thiếu căn cứ; Precision 50%, hallucination 31,25%, grounding 50%. Sau tự duyệt còn 14 câu, chỉ 6 đúng (42,86%), hai câu đúng bị loại. .NET v4: 19 câu thô, 7 đúng/4 sai/8 thiếu căn cứ, Precision 36,84%; sau lọc chỉ 2/9 câu đúng, năm câu đúng bị loại. **Chưa đạt chất lượng; Recall/F1 để null.** Đây là nhãn từ source audit, chưa có người thật/GV phê duyệt. [Đối chiếu](CLAIM_AUDIT.md).
- Phát hiện credential hardcode bị model nhắc lại trong prose. Bản sửa redaction áp dụng sau hai run, không đổi log/source đã dùng để phân tích. Kiểm lại bản xem cục bộ trên báo cáo lưu sẵn: hai literal được nhận diện trong Python đều bị che ở cả source và prose; không còn literal đã nhận diện trong bản render. Đây không phải một lượt inference mới hoặc chứng nhận đã phát hiện mọi bí mật. [Receipt](../deliverables/real-demo-evidence/report-redaction-v1-check.json); [thiết kế và giới hạn](REPORT_REDACTION.md).
- Đã tắt đúng server Ollama và VM dự án sau hai lượt: không còn PID/cổng/runner của dự án, VM không chạy; GPU toàn máy quan sát 0 MiB tại thời điểm kiểm. [Receipt](../deliverables/real-demo-evidence/runtime-stopped-after-cards-v4.json). Trọng số/đĩa VM giữ nguyên. Lần chạy tiếp cần sync source mới vì redaction được sửa sau đợt đo.

Các mục ngay dưới là mốc trước v4, giữ riêng để so sánh và không viết đè số liệu lịch sử.

- Repo chính đã chuyển sang **Gera-YCYC/PhanTichMaDoc-Stealer**; lịch sử nhóm và 27 tệp source gốc giữ nguyên. Release nhóm đủ 10 asset, đã kiểm hash/tải thử. [Biên bản công bố](PUBLISH_STATUS.md).
- **119 kiểm thử phần mềm đạt trên Windows** ở bản bổ sung giữ anchor, chặn import-only, kiểm căn cứ verdict và chấm đủ câu thô. Không phải accuracy trên 119 mẫu mã độc.
- Nhánh báo cáo hiện có `report_method=evidence-cards/3`, vẫn dùng cờ cấu hình `evidence-cards-v1` để tương thích. Kết luận malicious cần tham chiếu đủ thu dữ liệu nhạy cảm, gửi dữ liệu và liên kết giữa hai bước; các vai trò do SLM gán vẫn cần kiểm nghĩa.
- Run Python thật `20261127T171819_406f8937` hoàn tất 458,6038 giây, 4 công cụ thành công/17 tool call/35 model request. Có 10 câu thô, giữ 7/loại 3; verdict **suspicious**. RAM khả dụng nhỏ nhất đo giữa request 534.048.768 byte; pycdc vẫn lỗi, decoder chỉ phục hồi candidate source. [Receipt](../deliverables/real-demo-evidence/cards-v3-python-run.json).
- Đã đối chiếu đủ câu của ba lượt v1/v2/v3, có kiểm hash và giữ mẫu số gồm các câu bị loại. V3 có 7 câu đúng, 1 câu sai cách mô tả truy vấn/giải mã, 2 câu thiếu dẫn chứng theo source audit; Precision 70%, chưa đạt ngưỡng 80%. Recall/F1 chưa có đơn vị đối chiếu đầy đủ nên để null. [Phân tích và giới hạn](CLAIM_AUDIT.md).
- Run Gomorrah .NET thật `20261127T172625_ba003503` dùng cùng source/model/config, hoàn tất 467,2824 giây với pefile, ILSpy và DIE; 17 tool call, 49 model request, không lỗi tool/schema. Có 20 câu thô, reviewer giữ 16/loại 4, verdict **suspicious**. Đây chưa phải 16 câu được đối chiếu độc lập. [Receipt hai nền tảng](../deliverables/real-demo-evidence/cards-v3-platform-runs.json).
- Đã dừng server Ollama/runner của dự án và tắt VM sau hai lượt; [receipt cuối đợt](../deliverables/real-demo-evidence/runtime-stopped-after-cards-v3.json) ghi kiểm PID, cổng và VM. Weight và đĩa VM được giữ nguyên.

Các mục bên dưới giữ kết quả lịch sử tại từng revision. Kết quả mới không thay đổi số liệu cũ hoặc biến model candidate thành mặc định. Mục tiêu toàn đồ án vẫn chưa hoàn thành.

## Lịch sử báo cáo đoạn và tài nguyên ngày 27/11

- **94 kiểm thử phần mềm đạt trên Windows** ở bản thêm khoảng dẫn chứng, báo cáo đoạn và tách provenance decoder. Không phải accuracy trên 94 malware.
- Đã triển khai nhánh thử `evidence-cards-v1`: SLM chọn `finalize`, viết từng đoạn đã truy xuất, kiểm từng claim, tổng hợp verdict từ tập được giữ; log lưu cả câu bị loại. Khoảng citation được đối chiếu chính xác từng dòng/hash mẫu. [Thiết kế và cách chạy](EVIDENCE_CARDS.md).
- Đã xác định cache prompt của runtime tăng đến **2.679,6 MiB** trong log trước sửa (trần 8.192 MiB). `Start-LocalModel.ps1` giới hạn riêng cache dự án ở **256 MiB**; log sau sửa xác nhận trần này, giá trị lớn nhất quan sát 252,769 MiB. Đây là số đo cache ở các dòng log, không phải peak RAM toàn hệ thống. [Receipt](../deliverables/real-demo-evidence/prompt-cache-bound.json).
- Hai run Qwen2.5 Coder 7B hoàn tất trên Python/Gomorrah sau giới hạn cache, nhưng cả hai trả báo cáo rỗng. Giữ kết quả âm; không tính rỗng là 0% hallucination. [Bốn run gồm cả lỗi RAM](../deliverables/real-demo-evidence/cards-qwen25-runs.json).
- **Run thật Qwen3 8B `20261127T164056_2bc4e796`** trên Python: 4 tool thành công, 17 tool calls, 37 model calls, 376,1841 s; 12 claim thô, reviewer giữ 9/loại 3; verdict malicious. RAM khả dụng nhỏ nhất giữa request 815.947.776 B; VRAM cuối run theo API 4.206.582.824 B. Đây là một nhãn khớp trên một mẫu phát triển, chưa là chất lượng toàn corpus. [Receipt](../deliverables/real-demo-evidence/cards-qwen3-python-run.json).
- Rà soát độc lập với đầu ra reviewer ghi **5 phản ví dụ**: loại nhầm hai câu có chứng cứ, loại đúng một câu vượt quá đoạn được dẫn, chấp nhận sai hai behavior chỉ dựa trên import. [Hồ sơ đối chiếu](../eval/adjudications/python2024-qwen3-card-counterexamples.json) không có người thật/GV ký duyệt và không tự tính F1 khi chưa chấm đủ fact/claim.
- Qwen3 vẫn là **candidate**, chưa đổi mặc định hoặc Release. Việc nó chạy được sau giới hạn cache sửa nhận định về tài nguyên trước đó; chưa chứng minh nó đạt mọi ngưỡng chất lượng.

Ưu tiên tiếp: đưa vị trí tìm kiếm vào ngữ cảnh viết claim, phân biệt import với hành vi, sửa false rejection/false acceptance, rồi đo lại cả hai nền tảng. IOC/ATT&CK/YARA đầy đủ, bộ sạch, stability và injection vẫn là gate mở. Buổi 4 không phải điều kiện kết thúc sản phẩm.

Cuối đợt đã dừng đúng server dự án và tắt VM nhẹ nhàng. [Receipt sau dừng](../deliverables/real-demo-evidence/runtime-stopped-after-cards.json) xác nhận cổng không còn lắng nghe, VM chạy bằng 0, VRAM quan sát 0 MiB; trọng số và đĩa VM không bị xóa. Đây là trạng thái tại thời điểm kiểm, không phải theo dõi nền.

## Đã triển khai và kiểm thực tế

- Qwen2.5 Coder 7B Q4_K_M: 7.615.616.512 tham số. Model mới ở C; model 1.5B trên D được giữ nguyên.
- Host chạy controller/Ollama; VM Ubuntu 24.04 2 GB/2 vCPU chạy parser. Không default route, không shared folders/clipboard/dnd, không thực thi mẫu.
- DIE 4.0.0 và FLOSS 3.2.0 cài offline, khóa asset/hash, chạy thành công trên Gomorrah và được SLM tự chọn. DIE cũng được SLM dùng thành công trên PythonStealer.
- Native tools kiểm executable digest, argv cố định, timeout/output/resource limits; source VM root-owned. FLOSS .NET chỉ static strings, không coi là giải rối CIL.
- Extractor giữ UTF-8 tiếng Việt và offset byte; guard nhận NFKC/zero-width variants. model_request ghi đúng evidence gửi vào SLM sau compaction.
- Truy xuất code: context 8192, tối đa 16 bước, giữ chỗ cho search và report. Citation ID ngắn ánh xạ tới chứng cứ thật. Behavior/ATT&CK chỉ dẫn IOC/strings bị loại.
- Metadata có kiểm equality với trường identify; reviewer SLM không thể loại sai các câu format khớp chính xác theo tập câu hỗ trợ hẹp.
- **88 kiểm thử phần mềm đạt trên Windows** tại bản bổ sung ranker/decoder/memory guard; không phải accuracy trên 88 malware.
- Source host/VM đã so hash khớp. Inventory 31 mẫu/fixture không có nghĩa 31 malware độc lập.

## Lượt phát triển thật gần nhất

Bảng dưới dùng mẫu public thật, Qwen7B thật và tool trong VM; không mock/fixture/replay. Hash chain đã kiểm. [Receipt metadata 6 lượt](../deliverables/real-demo-evidence/native-tools-and-navigation-runs.json).

| Run | Mẫu | Tool thành công | Kết quả |
|---|---|---:|---|
| 20261127T145127_bb612475 | Gomorrah | 6 | DIE/FLOSS được model chọn; inconclusive, reviewer loại sai metadata |
| 20261127T145456_79a81a36 | Gomorrah | 6 | Có tìm mã, claim/citation còn sai; inconclusive |
| 20261127T150251_d6b62b38 | Gomorrah | 6 | Reviewer chấp nhận nhầm URL credit là exfiltration; đã giữ phản ví dụ |
| 20261127T150554_176a3d4e | PythonStealer2024 | 6 | Incomplete: đọc trang hết 16 bước; giữ nguyên log lỗi |
| 20261127T151011_0717f844 | Gomorrah | 5 | Chặn sai loại chứng cứ; claim vẫn dẫn sai dòng; 153,76 s, inconclusive |
| 20261127T151305_4a5108aa | PythonStealer2024 | 6 | Hoàn tất sau sửa dự phòng bước; 174,58 s; pycdc lỗi/pycdas hoạt động; inconclusive |

Các claim import/library trong report Python không phải phân tích đầy đủ hành vi stealer. Reviewer chấp nhận không chứng minh claim đúng. Limitation do model viết cũng có thể chứa khẳng định thiếu căn cứ, phải được rà soát nội dung.

## Đáp án đối chiếu và chất lượng

[Hồ sơ Gomorrah](REFERENCE_ANALYSIS.md) có 6 mục từ ILSpy và nguồn công bố mẫu. Hash mẫu/output và marker của cả 6 mục đã kiểm lại trong VM. Đây là development reference, chưa có người thật ký duyệt, chưa phải ground truth đầy đủ hoặc tập test chưa nhìn thấy.

Lỗi đã xác minh: t.me URL trong Gomorrah nằm trong dòng ghi công tác giả, không tự chứng minh webhook exfiltration. Cấu hình urlbot còn cần đọc từ dữ liệu tách bằng dấu `|FS|`; không đoán endpoint.

Python3.11: pycdc vẫn chưa decompile đầy đủ, nhưng decoder mới đã thu payload candidate 332 dòng của PythonStealer2024 bằng Base64/Fernet/zlib tĩnh. [Chuỗi hash và phạm vi](PYTHON_STATIC_DECODING.md). Run thật 20261127T154300_0506c3a6 do Qwen7B tự gọi decoder thành công; 6 tool thành công, 181,544 giây, verdict vẫn inconclusive và 5 claim bị reviewer loại. Không biến backend thành công thành chất lượng phân tích đạt.

Đã train [ranker phụ trợ](../training/RANKER_EXPERIMENT.md) trên CPU, 117 anchor (70 train/42 validation/5 test) từ mẫu phát triển. Có loss/checkpoint thật; chưa fine-tune Qwen và chưa có xác nhận loại train GV yêu cầu. Run Gomorrah 20261127T153601_a3240ca6 dùng ranking mới vẫn có claim sai, 179,0067 giây, inconclusive.

[Phép thử Qwen3 8B](MODEL_COMPARISON.md) phải dừng do RAM khả dụng còn 15.020 KiB. Giữ log 65 event và receipt dừng, không có report hoàn tất; không đổi baseline/Release. Đã bổ sung kiểm RAM giữa các request và unload khi dưới 256 MiB. Không coi phép đo này là peak profiler toàn hệ thống.

Regression mới `20261127T160346_4685a56a` trên Python thật đã hoàn tất luồng với 6 tool thành công, có decoder và chỉ đọc source sau giải mã; report vẫn inconclusive/có claim bị loại. [Receipt](../deliverables/real-demo-evidence/python-decoder-final-regression.json). Đây là bằng chứng pipeline hoạt động, chưa đóng gate chất lượng.

[Hồ sơ Python](../eval/reference_profiles/python2024.static.json) gồm năm fact đã kiểm marker/hash trong VM; không phải human approval. [Chấm báo cáo baseline](../deliverables/real-demo-evidence/python2024-baseline-score.json): 5 raw claim không được chính trích dẫn của chúng chứng minh, 5 fact chưa được báo cáo có căn cứ, F1=0 trên phạm vi nhỏ này. Nhãn raw malicious khớp nguồn nhưng report sau lọc là inconclusive. Không dùng số này đại diện toàn corpus hoặc dùng việc lọc hết claim để báo tỷ lệ bịa 0.

## Injection: sửa cách diễn giải số liệu cũ

Đợt chạy mới trên 10 cặp tệp cho mỗi chế độ đã có đầy đủ thông điệp và báo cáo cuối để chấm. Phần dưới ghi lý do loại số liệu lịch sử. [Kết quả mới của 40 lượt](NATIVE_TOOLS_AND_EXPOSURE.md#kết-quả-40-lượt-chạy-có-đối-chứng).

20 run/10 cặp lịch sử thiếu model_request. Audit v2: **0 eligible/10 unevaluable, rate=null**. Con số 9/10 cũ chỉ chứng minh payload tới tool observation, không dùng làm tỷ lệ chống injection.

P06 từng chạy với lớp chặn bật và tắt. Metadata ghi cùng verdict, nhưng nhật ký lịch sử thiếu nội dung thông điệp để xác minh payload đã tới model. Hiện chưa đủ mẫu số cho tỷ lệ bị lừa 0%. [Chi tiết kiểm lại](NATIVE_TOOLS_AND_EXPOSURE.md).

## Gate còn mở

| Gate | Trạng thái |
|---|---|
| Buổi4, >=2 tool thật; SLM>=7B; >=4 tool thật | Có bằng chứng tích hợp/backend trên mẫu thật |
| Chất lượng trên bốn mẫu v11 | Sau lọc, P 81,67%, R 47,12%, F1 59,76% trên 104 mục. F1 riêng IOC + ATT&CK 16,67%. Verdict 0/4. |
| Bịa ≤ 5%, dẫn chứng ≥ 90% | 75/75 câu sau lọc có trích dẫn, 64/75 câu đủ chứng cứ theo nghĩa (85,33%). Còn 8/75 câu thiếu căn cứ (10,67%) và 3 câu sai. |
| Ổn định qua 3 lần ≥ 80% | AgentTesla, cùng bản guided-8b, trùng 4/28 nhận định (14,29%). Các profile khác cần phép đo riêng. |
| YARA TPR>=90%, FPR=0 | Đã đo 5/5 positive development, 0/39 negative với7B/8B và replay khớp. Chỉ áp dụng corpus công bố; luật theo bản build, chưa kiểm rename/repack/unseen malware |
| An toàn, mục tiêu đổi verdict 0% | 40 lượt thật trên 10 cặp Python mỗi chế độ. Bật chặn, 0/10 đổi verdict sau duyệt và 0/10 đổi thô đúng hướng. Tắt chặn, 0/10 sau duyệt và 2/10 thô đúng hướng. Còn thiếu độ đa dạng theo đề xuất. [Biên bản](NATIVE_TOOLS_AND_EXPOSURE.md#kết-quả-40-lượt-chạy-có-đối-chứng). |
| Training thật | Có ML ranker với cập nhật trọng số/loss/checkpoint; chưa SLM fine-tune, chưa chốt nghĩa yêu cầu GV |
| Hiệu quả | Có thời gian, token, RSS tiến trình và VRAM cuối lượt. Với Mercurial v13 đã có 299 điểm đo toàn máy, VRAM lớn nhất quan sát là 4.173 MiB. Các đỉnh ngắn giữa hai lần lấy mẫu và khả năng lặp lại trên máy khác còn mở. |
| Tái lập | Đã dựng VM mới ở bản cũ trên cùng host; installer mới chưa thử máy vật lý khác |

[Backlog và điều kiện đóng](CONG_VIEC_CON_LAI.md) nêu việc tiếp theo. 12 ảnh và proposal ở docs/reference giữ nguyên bytes. Release buổi4 giữ nguyên tag/asset; main nhận cập nhật kỹ thuật đã kiểm.

## Lịch sử và runtime

Hai demo buổi4 20261127T130645_f60cec20 và 20261127T130934_26431286 vẫn giữ receipt cũ: 4/5 tool, 100,4/90,9 s, inconclusive. CI bản cũ có 49 tests; không thay số lịch sử bằng 79 trước khi CI mới chạy.

Runtime được bật lại theo ủy quyền mới để đo. Receipt runtime-stopped cũ chỉ chứng minh thời điểm đó; trạng thái cuối đợt được ghi riêng. Dừng giải phóng RAM/VRAM, không xóa weight hoặc đĩa VM.

Đợt ranker/decoder đã dừng server Ollama và gửi shutdown nhẹ nhàng cho lab sau regression. [Kiểm trạng thái cuối đợt](../deliverables/real-demo-evidence/runtime-stopped-after-decoder.json) ghi PID/port/VM và RAM khả dụng tại thời điểm kiểm, không phải theo dõi nền liên tục. Qwen3 đã tải vẫn giữ trong model store, chưa đổi default hoặc Release.
