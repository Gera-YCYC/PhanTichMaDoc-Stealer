# Hồ sơ huấn luyện: trạng thái thực và cách tái lập

[Thí nghiệm 10.000 tệp mã nguồn C# và Python](experiments/source-ranker-10k/README.md) dùng 45.671 vị trí để huấn luyện. Trên 1.000 tệp kiểm thử, bản mới xếp đúng dòng đầu 917 lần, bản VM 905 lần. [Trọng số ứng viên](experiments/source-ranker-10k/model.json) · [Biên nhận](experiments/source-ranker-10k/receipt.json)

**Hiện tại: đã train một mô hình ML phụ trợ xếp hạng chứng cứ; CHƯA fine-tune SLM.** [Thực nghiệm ranker](RANKER_EXPERIMENT.md) có corpus numeric, split theo mẫu, optimizer, loss 300 bước, checkpoint và số đo thật. Qwen vẫn dùng trọng số upstream. Không có adapter/epoch/loss SLM của nhóm. [Trạng thái máy đọc được](status.json).

Ngày 27/11/2026, nhóm bổ sung yêu cầu “thầy xem Git phải thấy train như thế nào”, nhưng chưa rõ fine-tune chính SLM hay ML phụ trợ. [DECISION_LOG](DECISION_LOG.md) ghi phạm vi chưa xác nhận. Ranker được xây để xử lý lỗi truy xuất thật; không tự coi nó thay yêu cầu fine-tune SLM. Các mục QLoRA bên dưới vẫn là **quy trình và code ứng viên**.

## Qwen có cần fine-tune để bớt suy diễn?

Đợt 20/12 về đối số lời gọi dùng **Qwen3 8B**. Mỗi câu được xếp vào đúng, sai hoặc thiếu căn cứ. Tỷ lệ bịa tính bằng số câu thiếu căn cứ chia cho tổng số câu ở từng bước. Một câu có thể dẫn đúng số dòng nhưng diễn giải quá mức, như Gomorrah C13 tự gán một đường dẫn cho thư mục làm việc hiện tại. [Phiếu chấm kỹ thuật](../deliverables/real-demo-evidence/web-field-review.json) · [Cách mở C13](../docs/TOOLS.md#kiem-chi-tiet)

| Giai đoạn trên ba tệp phát triển | Đúng | Sai | Thiếu căn cứ | Tỷ lệ bịa |
|---|---:|---:|---:|---:|
| Bản nháp của agent | 93 | 3 | 5 | 5/101 = 4,95% |
| Báo cáo sau duyệt trong lần chạy gốc | 88 | 3 | 2 | 2/93 = 2,15% |
| Kiểm tra thêm trên chính báo cáo đã chấm | 88 | 0 | 0 | 0/88 = 0% |

Nhóm xây bộ lọc bổ sung sau khi xem các lỗi trên. Khi áp dụng cho báo cáo ngày 14/12, vẫn còn 2/74 câu thiếu căn cứ. Cần đo lại trên tệp mới có đáp án độc lập. [Đối chiếu ba đợt](../deliverables/real-demo-evidence/claim-qualifiers.json)

**Vì sao cần theo dõi cả recall?** Trên hai tệp có bộ đáp án, số ý đúng giảm từ 47/76 trong bản nháp xuống 44/76 sau duyệt. Trong 32 mục bỏ sót, có 14 mục thiếu dòng ngay từ lúc truy xuất, 12 mục đã đủ dòng trong cùng một yêu cầu gửi Qwen, 2 mục bị chia qua nhiều yêu cầu, 1 mục chưa được chuyển cho Qwen và 3 mục mất khi duyệt. Cần kiểm tra cả cách chọn dòng, cách chuyển ngữ cảnh và quyết định duyệt. [So sánh hai bộ xếp hạng trên VM](experiments/source-ranker-10k/README.md#vm)

**Khi nào nên thử tinh chỉnh?** Nếu Qwen vẫn suy diễn trên các tình huống đã có đủ ngữ cảnh, nhóm có thể thử huấn luyện để phân biệt điều đã xác minh và điều còn thiếu. Người đọc cần duyệt cả ví dụ đủ căn cứ và ví dụ phải trả lời “chưa đủ bằng chứng”. Dùng cùng dữ liệu đầu vào, bộ lọc và ngân sách cho Qwen gốc và bản tinh chỉnh. Chấm trên các họ mẫu giữ riêng, kiểm cả số câu sai, bịa, bỏ sót, kết luận toàn tệp và số câu đúng bị loại. [Quy trình duyệt dữ liệu](DATASET_PROTOCOL.md)

## Giảng viên nên xem gì?

1. [MODEL_CARD](MODEL_CARD.md): nguồn base model, cấu hình suy luận đã dùng, trách nhiệm upstream/nhóm.
2. [status.json](status.json): có/chưa train, số train run thực, trạng thái dataset và checkpoint.
3. [configs/qlora.example.json](configs/qlora.example.json): hyperparameter dự kiến, không gọi là tham số tối ưu.
4. [DATASET_PROTOCOL](DATASET_PROTOCOL.md): nguồn nhãn, review, chống rò rỉ, cách tách tập.
5. [validate_dataset.py](validate_dataset.py): kiểm dữ liệu trước khi tải model.
6. [train_lora.py](train_lora.py): script ứng viên cập nhật adapter, chỉ chạy khi có dữ liệu được duyệt và lệnh execute.
7. [EXPERIMENT_CHECKLIST](EXPERIMENT_CHECKLIST.md): các tệp bắt buộc lưu từ một run thực.

## Cần phân biệt bốn việc

| Hoạt động | Có cập nhật trọng số bởi nhóm? | Hiện trạng |
|---|---|---|
| Tải Qwen/GGUF, chạy Ollama | Không | Đã làm |
| Viết prompt, schema, controller, guard | Không | Đã làm |
| Đặt temperature/seed/context hoặc dùng Q4 | Không phải fine-tuning | Đã cấu hình suy luận; dùng weight lượng tử upstream |
| Train ranker logistic regression | Có | Đã train CPU, có loss/checkpoint; nhãn cấu trúc tự động, chưa được người thật duyệt |
| SFT/LoRA/QLoRA của SLM | Có nếu chạy optimizer cho adapter | Chưa làm |

Không tự lấy nhật ký inference, unit-test fixtures hoặc ví dụ trong file đề xuất làm training evidence.

<a id="qwen3"></a>

## Chuẩn bị fine-tune Qwen3 8B để duyệt nhận định

Mục tiêu của tác vụ `card_review` là kiểm tra **toàn bộ nội dung của một câu** dựa trên các dòng công cụ đã trả. Đầu ra gồm `supported` và một lý do ngắn ở `reason`. Nhóm đã kiểm tra định dạng hội thoại và tạo giao diện duyệt. Ngày 21/12 có **0 đáp án được hai người xác nhận**, Qwen3 vẫn dùng trọng số gốc. [Cấu hình Qwen3](configs/qwen3-review.json) · [Kiểm kê](qwen3-review-inventory.json)

| Kết quả trên máy lab ngày 21/12 | Số lượng |
|---|---:|
| Lượt Qwen3 hoàn tất trên 12 tệp | 99 |
| Lượt có yêu cầu đúng dạng kiểm chứng và có lớp chặn | 88 |
| Lần kiểm chứng khớp nguồn trích và phản hồi | 1.044 |
| Tạm ẩn vì cần rà lại dữ liệu | 131 |
| Lượt có thể mở phiếu | 913 |
| Yêu cầu khác nhau sau khi gộp theo mã băm của thông điệp | 675 trên 11 tệp |

Trong đợt 20/12 về đối số lời gọi, 42/101 nhận định nháp đi qua bước duyệt này. Những nhận định còn lại đi qua các bước khác. Số liệu đối chiếu dưới đây dùng phiếu kỹ thuật trên tập phát triển. Câu bị ẩn trong giao diện vẫn tính vào kiểm kê lịch sử.

| Tệp | Yêu cầu | Mở được | Giữ câu sai | Giữ câu thiếu căn cứ | Loại câu đúng |
|---|---:|---:|---:|---:|---:|
| ASP.NET Compiler | 9 | 8 | 1 | 1 | 0 |
| PythonStealer 2024 | 13 | 10 | 2 | 0 | 2 |
| Gomorrah .NET | 20 | 18 | 0 | 1 | 1 |
| Tổng | 42 | 36 | 3 | 2 | 3 |

Từ bản clone, dùng `python -m training.review_inventory --published` để đếm lại ba loại lỗi từ phiếu đã lưu và xem kiểm kê. Trên máy có nhật ký, mở **Gán nhãn → Duyệt bằng chứng cho Qwen3 8B**. Chọn đúng lượt và câu, đọc trích dẫn rồi ghi nhận xét. Dữ liệu duyệt được lưu cục bộ. [Thao tác chi tiết, phân tập và xuất JSONL](DATASET_PROTOCOL.md#qwen3)

### Nếu chỉ sửa bước duyệt của Qwen thì sao?

Trong tab **Gán nhãn → Duyệt bằng chứng cho Qwen3 8B → Kiểm kê ngày 21/12**, nhóm tính lại đợt 20/12 trên cùng bản nháp. Lệnh `python -m training.review_inventory --published` trả kết quả ở mục `review_coverage`. Đây là phép đối chiếu trên tập phát triển. Trọng số Qwen vẫn ở phiên bản gốc.

| Phạm vi | Số ý khớp trên Python 2024 và Gomorrah .NET |
|---|---:|
| Báo cáo đã lưu | 44/76 (57,89%) |
| Giả sử cả 42 quyết định ở bước `card_review` đều khớp nhãn kỹ thuật, các bước khác giữ nguyên | 45/76 (59,21%) |
| Tất cả ý có trong bản nháp, kể cả ý đúng nằm trong câu sai một phần | 47/76 (61,84%) |
| Mức tối thiểu để đạt Recall 70% | 54/76 |

**Tại sao sửa ba câu đúng bị loại chỉ lấy lại một ý?** Câu C1 của Python có hai ý. Báo cáo đã có ý A19 ở nơi khác nên chỉ lấy lại A20. Hai câu còn lại được chấm đúng nhưng không thêm mục mới trong đáp án. Hai ý khác trong bản nháp của Gomorrah xuất hiện ở C2 và C4 trong câu thiếu căn cứ, còn C44 và C45 thuộc bước duyệt khác. Mỗi mục được tính một lần trên từng tệp. Tệp sạch ASP.NET chỉ tham gia bảng chấm câu. [Phiếu chấm đợt 20/12](../deliverables/real-demo-evidence/web-field-review.json)

Với bản nháp này, nhóm cần tìm ít nhất bảy ý ngoài những gì đã viết để chạm mục tiêu Recall. Khi đánh giá một bản tinh chỉnh, cần đo riêng số câu thiếu căn cứ được giữ, số câu đúng bị loại và số ý khớp trong báo cáo. Phép tính trên chỉ thay quyết định giữ hoặc loại câu, chưa đo tác động của huấn luyện lên cách tạo câu và tìm chứng cứ.

### Kiểm tra độ dài trước khi huấn luyện

Nhóm dùng tokenizer tại phiên bản đã khóa của Qwen3 8B, tắt chế độ suy nghĩ theo cấu hình web. Chỉ phần trả lời được tính loss khi train. Lần đo dùng trả lời cũ để thử cách ghép thông điệp và giới hạn token. Đáp án huấn luyện do người đọc ghi và xác nhận riêng. Cả 1.044 cặp có độ dài từ 824 đến 3.330 token. Giới hạn 512 loại toàn bộ, 3.072 loại một cặp. Cấu hình thử dùng 4.096, vẫn kiểm lại từng cặp khi đưa đáp án đã duyệt vào. [Mã kiểm kê](review_inventory.py)

Trên máy giữ nhật ký gốc và có uv, chạy các lệnh sau tại thư mục gốc. Lệnh đầu tải ba tệp cấu hình và tokenizer vào `private/qwen3-review-tokenizer`. Lệnh sau kiểm lại tại chỗ. Nếu đã có lượt phân tích mới, bỏ `--verify-private` để xem số liệu hiện tại thay vì đối chiếu với mốc 21/12.

```powershell
uv run --no-project --isolated --python 3.11 --with transformers==4.57.1 --with jsonschema==4.23.0 --with jinja2==3.1.6 python -m training.review_inventory --fetch-tokenizer
uv run --offline --no-project --isolated --python 3.11 --with transformers==4.57.1 --with jsonschema==4.23.0 --with jinja2==3.1.6 python -m training.review_inventory --verify-private
```

Sau khi xuất dữ liệu đã duyệt, kiểm tra bằng `python training/train_lora.py --config training/configs/qwen3-review.json --validate-only`. Chế độ này kiểm lại phân tập, mã băm, phiếu, phiên bản và nguồn trên máy lab. Khi đủ dữ liệu, bản nền Safetensors đúng phiên bản, tokenizer và môi trường CUDA, lệnh huấn luyện là `python training/train_lora.py --config training/configs/qwen3-review.json --execute`. Thư mục bản nền `private/hf-Qwen3-8B` cần có `UPSTREAM_PROVENANCE.json` ghi `model_id` và `revision` trùng `base_model_id` và `base_revision`. Hiện chưa đo mức VRAM cần cho cập nhật trọng số. [Hồ sơ cần lưu](EXPERIMENT_CHECKLIST.md)

## Cấu hình lịch sử cho tác vụ chọn hành động

**Cấu hình QLoRA bên dưới dành cho Qwen2.5 Coder 7B ở mốc buổi 4.** Phiên bản chạy đợt 20/12 là Qwen3 8B. Muốn đo tác động của tinh chỉnh trên bản đang dùng, cần chọn đúng bản nền Qwen3 8B, kiểm mẫu hội thoại và chuẩn bị bộ dữ liệu đã duyệt. Lần kiểm tra ngày 21/12 dừng tại bước dữ liệu vì thiếu `private/training-data/train.jsonl`. 10.000 tệp mã nguồn dùng cho mô hình xếp hạng chỉ có nhãn vị trí lời gọi hàm.

Mục tiêu hẹp: học trả JSON action hợp lệ, chọn công cụ từ observation, trích citation đúng và biết trả inconclusive. Không huấn luyện mô hình viết/chạy stealer. Nhãn phải do người phân tích kiểm chứng; raw output hiện có có claim sai nên không được tự biến thành đáp án.

Chọn LoRA trên base Qwen2.5 Coder 7B Instruct; có thể dùng lượng tử 4 bit NF4 khi train (QLoRA) để giảm bộ nhớ. GGUF Q4_K_M của Ollama **không phải** thư mục Hugging Face checkpoint dùng trực tiếp cho script này. Cần bản base Safetensors và tokenizer đúng revision, được lưu cục bộ và ghi hash. [PEFT quantization](https://huggingface.co/docs/peft/v0.17.0/en/developer_guides/quantization).

VRAM 6 GB đã đủ chạy inference trong thử nghiệm nhưng không chứng minh đủ train 7B. Cấu hình dự kiến dùng sequence 512, microbatch 1, accumulation 16, rank 8, lr 1e-4, 1 epoch; đây là điểm xuất phát để đo OOM/loss, không là cấu hình đã kiểm GPU hoặc được tối ưu. Chuẩn bị GPU lab có dư bộ nhớ; chỉ quyết định sau dry-run đo thực. Không tự đổi model cuối xuống dưới 7B để bỏ qua yêu cầu hướng 6.

## Quy trình chạy dự kiến

**Bước 1 — Dữ liệu.** Người phụ trách tạo private/training-data/train.jsonl, validation.jsonl, test.jsonl theo DATASET_PROTOCOL; hai người review. Hiện thư mục này chưa có corpus đã duyệt. Không có file mẫu train giả được dùng thay.

```powershell
.\.venv\Scripts\python.exe training/validate_dataset.py --data-dir private/training-data
```

Thiếu file, trùng family/sample/prompt qua tập, nhãn chưa duyệt hoặc có token thật sẽ làm dừng. Kiểm cơ học không thay review nội dung.

**Bước 2 — Môi trường riêng.** Dùng Python 3.11 trong môi trường GPU huấn luyện riêng; không thay .venv của demo. requirements-candidate.txt ghim các bản ứng viên đã có trên PyPI, nhưng tổ hợp GPU/CUDA chưa được kiểm. Lưu pip freeze, CUDA/driver/GPU và lỗi cài đặt thật. Không cài/chạy train trong lượt bàn giao buổi 4 hiện tại.

**Bước 3 — Base model.** Tải từ nguồn Qwen vào thư mục local riêng trước khi chạy; ghi revision từ upstream và hash file. Script dùng local_files_only=True, không tự tải model hoặc upload dữ liệu. Không dùng trust_remote_code.

**Bước 4 — Chạy có chủ đích.**

```powershell
python training/train_lora.py --config training/configs/qlora.example.json --validate-only
python training/train_lora.py --config training/configs/qlora.example.json --execute
```

Lệnh thứ nhất chỉ validate, không train và không tải GPU. Lệnh thứ hai yêu cầu base HF đã có, corpus hợp lệ và CUDA; sinh thư mục run mới dưới private/training-runs. Không ghi đè run cũ. Script lưu config/data hashes/environment, loss history, trainer state, adapter/tokenizer, SHA256 và lỗi. Code ứng viên chưa được nghiệm thu GPU.

**Bước 5 — Đánh giá.** So baseline với adapter trên test khóa trước, chạy agent cùng tools/schema/seeds; chấm claim độc lập theo tiêu chí GV. Eval loss là phép đo tối ưu hóa, không phải F1 phân tích mã độc. Không được tối ưu trên test rồi báo đó là holdout.

**Bước 6 — Triển khai.** Merge/export adapter trên base phù hợp, convert/quantize bằng tool tương thích rồi import thành tag Ollama mới. Không ghi đè qwen2.5-coder:7b baseline. Việc export/convert/tag mới là backlog chưa triển khai, phải kiểm GGUF digest và parity trước khi dùng. [Ollama import](https://docs.ollama.com/import).

## Git cần chứa gì sau khi train thật?

Commit code/config/data manifest/split policy và bản dữ liệu đặc trưng đã duyệt để chia sẻ; không commit binary mẫu/token/raw credentials. Thêm thư mục experiments/<run-id>/ gồm receipt, log loss thật, pip freeze, dataset hashes, base revision, checkpoint hash, bài so sánh baseline/adapter và phiếu chấm. Trọng số adapter/checkpoint dung lượng lớn đặt Release có hash.

Thư mục experiments hiện có một run ranker thật; không được diễn giải nó là run SLM. Không điền số epoch/accuracy/loss SLM giả. Phần TRAIN của rubric vẫn cần xác định loại train được chấp nhận và đánh giá độc lập; tiến độ hiện tại là toàn đồ án, không dừng ở buổi 4.
