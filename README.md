# StealerLab · Agent phân tích mã độc stealer .NET và Python

**Đối chiếu các lượt demo ngày 21/12.** Chạy `.\scripts\Start-Web.ps1 -HistoryOnly`, mở **Đánh giá → Demo · Python 2024 và Gomorrah .NET**. Hai lượt Python khớp cùng 23/36 ý, Gomorrah khớp 24/40. Tính một lần mỗi tệp được 47/76 ý, Recall 61,84%. Cả ba lượt kết luận `suspicious` trong khi hai tệp được gán nhãn `malicious`. Nhóm đang chờ chấm độc lập. [Mở bảng trên máy lab](http://127.0.0.1:4180/#demo-review) · [Mã lượt và cách kiểm lại](docs/DOI_CHIEU_LOI_GOI.md#demo-21)

[Kịch bản demo buổi 8 · 6 phút 40 giây](docs/KICH_BAN_DEMO_BUOI_8.md) · [Lượt Python đã chấm ngày 20/12](http://127.0.0.1:4180/#run=20261220T142726_7fb6bbe1) · [Lượt Python demo ngày 21/12](http://127.0.0.1:4180/#run=20261221T003700_fa49d93a)

**Thử cách chọn chứng cứ kết hợp.** Trên web, mở **Gán nhãn → So sánh ba cách chọn chứng cứ**. Khi tính lại 38 lần tìm trong nhật ký đợt 20/12, cách kết hợp tìm đủ dòng cho 70/76 ý, tăng 8 ý so với bản gốc. Muốn đo tác động lên báo cáo, chọn **Cách chọn đoạn mã → Kết hợp bản gốc và bản 10.000 tệp** khi chạy lượt mới. Chế độ mặc định là bản gốc. [Điều kiện chọn và cách kiểm chứng](training/experiments/source-ranker-10k/README.md#ket-hop)

**Kiểm tra câu bị loại.** Mở **Chấm báo cáo → Câu nào bị loại khi tự duyệt? → Đối chiếu hai báo cáo**. Bấm mã câu để kiểm tra lại trích dẫn trong bản nháp. Ba lượt demo loại tám câu, trong đó có hai câu đúng theo bảng chấm kỹ thuật. [Xem từng câu và lý do đổi kết luận .NET](docs/DOI_CHIEU_LOI_GOI.md#tu-duyet)

**Đo tác động lên báo cáo.** Mở báo cáo đầu tiên của đợt đo, chọn **Chấm báo cáo → So sánh bản gốc và bản kết hợp trên cùng tệp → Kiểm tra sáu lượt**. Hệ thống đọc ba lượt gốc và ba lượt kết hợp liên tiếp, chỉ ra lượt dừng hoặc đổi mã nguồn, kiểm tra chi phí và độ ổn định. Điểm chất lượng cần sáu phiếu cuối có chung đáp án. [Quy trình và ví dụ thực tế](training/experiments/source-ranker-10k/README.md#sau-luot)

**Kiểm chứng ngày 21/12.** Vào **Gán nhãn → Train lại và kiểm tra 10.000 tệp** để huấn luyện bộ xếp hạng trên CPU. Bản thử nghiệm tìm đúng lời gọi ở vị trí đầu cho 917/1.000 truy vấn. Qwen3 8B dùng trọng số gốc. Mở **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET → Thử bộ lọc mới trên các nhận định đã chấm** để xem các câu bị loại khi chấm lại và mở trích dẫn. [Cách train và chia dữ liệu](training/experiments/source-ranker-10k/README.md) · [Phép thử và giới hạn](docs/TOOLS.md#kiem-chi-tiet)

**Đợt ba tệp ngày 20/12/2026.** Qwen3 8B và VM đã hoàn tất ba lượt với 51 lần gọi công cụ. Agent nhận diện đúng ASP.NET Compiler. PythonStealer và Gomorrah còn thiếu bằng chứng nối dữ liệu thu thập với đầu vào gửi nên giữ mức nghi vấn. Kết luận đúng **1/3**. Trên 76 mục của hai mẫu stealer, agent khớp **44 mục**, precision **95,65%**, recall **57,89%** và F1 **72,13%**. Cả 93 câu có trích dẫn khớp dòng, trong đó 88 câu đúng theo rà soát kỹ thuật. [Bảng 4.1](BIEU_DO_THONG_SO_DU_AN.md#tien-do)

**Kiểm lại A20 và A21 trên PythonStealer.** Trong đợt **20/12 · Đối số tại lời gọi .NET**, mở **PythonStealer · Kiểm lại hai thao tác xử lý thư**. Với cùng 12 truy vấn, số thao tác Python đủ chứng cứ để duyệt tăng từ 21 lên 23. Qwen giữ cả hai thao tác mới. Quan hệ ghi tệp → nén vẫn cần kiểm tra. [Xem từng dòng chứng cứ](docs/DOI_CHIEU_LOI_GOI.md#kiểm-lại-hai-thao-tác-xử-lý-thư-trên-pythonstealer)

**Xem hai câu .NET bị loại.** Mở **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET**. Trên máy lab, nhấn C44 và C45 để đối chiếu từng câu với nguồn. Bản sửa giữ được cả hai khi kiểm lại trích dẫn cũ. Điểm trên vẫn lấy theo báo cáo thực tế của lượt web. [Kết quả và cách kiểm lại](docs/DOI_CHIEU_LOI_GOI.md)

**Buổi 4 và 6 đã có nhật ký. Buổi 8 còn mở.** Nhóm cần thêm 7 mục đúng để đạt Recall 70% trên hai tệp demo, kiểm chứng kết luận, chấm độc lập và đo lại độ ổn định trên bản nghiệm thu. [Công việc còn lại](docs/CONG_VIEC_CON_LAI.md) · [Đợt ghi tệp trước đó](docs/DOI_CHIEU_GHI_TEP.md) · [27 truy vấn cố định](docs/DO_PHU_THAO_TAC.md)

[Cài trên máy mới](#cai-moi) · [Chạy web](#chay-web) · [Chạy bằng PowerShell hoặc CMD](#dong-lenh) · [Công việc còn lại](#ban-giao)

## Mục tiêu đồ án

Stealer là loại mã độc thu thập thông tin, chẳng hạn dữ liệu đăng nhập lưu trong trình duyệt. Nhóm chọn **hướng 6** của môn Phân tích mã độc. Với một tệp .NET hoặc Python đóng gói bằng PyInstaller, mục tiêu là xác định tệp đọc dữ liệu gì, xử lý ra sao, có dấu hiệu dùng kênh gửi nào và đoạn mã nào chứng minh từng bước. Đầu ra cần có hành vi, chỉ báo xâm nhập (IOC), kỹ thuật MITRE ATT&CK, luật phát hiện YARA, kết luận độc/lành và nhật ký để chấm từng nhận định. [12 ảnh slide, đề xuất gốc và ngưỡng chấm](docs/YEU_CAU_GIANG_VIEN.md) · [Điều kiện nghiệm thu](docs/PROJECT_GOAL.md)

Sản phẩm là một **agent ReAct phân tích tĩnh**. Ví dụ, khi phát hiện một thao tác đọc và một lời gọi gửi, agent có thể yêu cầu VM tìm thêm nơi sử dụng dữ liệu. Người xem bấm được cả hai thao tác và đường nối giữa chúng. Đường nối chỉ được xác nhận khi có căn cứ cho thấy dữ liệu đọc đi vào lần gửi. Trên hai stealer trong đợt bàn giao, mắt xích đó vẫn còn thiếu. [Từ lựa chọn của Qwen đến đầu ra VM](docs/TU_QWEN_DEN_CHUNG_CU.md) · [Bản đồ và hỏi đáp điều tra](docs/WEB_DIEU_TRA.md)

## Công nghệ, thành phần và luồng chạy

[Tra 15 công cụ của VM, cách đọc nhật ký ReAct và ví dụ PythonStealer 2024, Gomorrah .NET](docs/TOOLS.md)

| Thành phần | Chạy ở đâu | Vai trò và mã nguồn |
|---|---|---|
| Web cục bộ | Máy Windows, trình duyệt tại `127.0.0.1:4180` | Giao diện HTML/CSS/JavaScript, máy chủ HTTP bằng Python. Chọn mẫu, chạy điều tra, xem nhật ký, bản đồ, hỏi đáp, chấm và xem hồ sơ train. [lab_web](lab_web/) |
| Agent ReAct | Python 3.11 trên Windows | Bộ điều phối giới hạn công cụ theo mẫu và ngân sách bước. Qwen chọn trong các hành động hợp lệ. Agent ghi yêu cầu, phản hồi, lệnh gửi VM, kết quả và câu bị giữ/loại. [stealer_agent](stealer_agent/) |
| SLM cục bộ | Ollama trên Windows, `127.0.0.1:11435` | Web dùng **Qwen3 8B**. CLI mặc định dùng **Qwen2.5-Coder 7B** trong Release. Hai model đáp ứng mức 7B của hướng 6. Kho D trên máy phát triển chỉ có Qwen2.5 1.5B nên các lượt web dùng kho Qwen3 trên C. [Cấu hình web](config/host.web.example.json) · [Cấu hình CLI](config/host.example.json) |
| Phòng lab | Ubuntu 24.04 trong VMware Workstation, mạng host-only | VM giữ mẫu và chạy công cụ. pefile nhận dạng PE, ILSpy đọc mã .NET, pyinstxtractor tháo gói Python, pycdc/pycdas đọc mã hoặc bytecode, YARA quét tệp. Có thêm DIE, FLOSS và bộ phân tích cú pháp. [vm_tools](vm_tools/) · [Kiến trúc](docs/KIEN_TRUC.md) |
| Huấn luyện và đánh giá | Bộ huấn luyện trên CPU, bộ xếp hạng trong VM | Bản VM dùng hồi quy logistic, 300 bước, 117 vị trí mã chia 70 train / 42 validation / 5 test. Bản thử nghiệm mới train trên 45.671 vị trí thuộc 10.000 tệp. [Bản VM](training/RANKER_EXPERIMENT.md) · [Bản thử nghiệm](training/experiments/source-ranker-10k/README.md) · [Phiếu chấm](eval/README.md) |

Một lượt chạy đi từ **chọn tệp trong VM → kiểm SHA-256 → Qwen chọn công cụ → VM trả kết quả có vị trí nguồn → agent điều tra tiếp hoặc dừng → duyệt nhận định và lưu báo cáo**. Windows chỉ chuyển đặc trưng và trích đoạn cần thiết cho model. Mẫu được giữ trong VM cô lập và chỉ đọc tĩnh. Kết quả YARA, kết luận của agent và nhãn dùng để chấm được ghi riêng. [Mở một lượt thật theo từng bước](docs/BA_MAU_CUNG_PHIEN_BAN.md)

**Lưu ý cho người vận hành.** Giải nén mẫu chỉ trong VM bằng bước nhập của dự án. Không chạy tệp mẫu trên Windows, không gửi tệp lên dịch vụ AI đám mây. Trong lúc agent đang điều tra, giữ nguyên phiên dịch vụ VM để các mã chứng cứ còn trỏ đúng dữ liệu. [Quy định trên slide và cách bố trí lab](docs/YEU_CAU_GIANG_VIEN.md)

## Kết quả gần nhất trên ba mẫu phát triển

Slide mô tả mẫu I là tệp .NET **5.632 byte**, mẫu J là tệp PyInstaller **khoảng 8 MB**. Giảng viên không phát hai tệp này. Nhóm dùng Gomorrah **85.041 byte** và PythonStealer **22.183.360 byte** làm mẫu công khai thay thế theo định dạng, kèm một trình biên dịch ASP.NET lành để kiểm kết luận. Mỗi tệp có nhãn đối chiếu theo SHA-256. [Nguồn và kích thước các mẫu](config/public-samples.json) · [Đối chứng ASP.NET](docs/CHAM_NHAN_DINH_ASPNET.md)

| Mẫu | Lượt 14/12 sau sửa | Phản hồi Qwen / lần gọi VM | Câu giữ / loại | Verdict / nhãn tham chiếu |
|---|---|---:|---:|---|
| ASP.NET Compiler · .NET | `20261214T055803_118e62ef` | 30 / 17 | 3 / 0 | Lành / Lành |
| PythonStealer · PyInstaller | `20261214T060220_7bc19f8f` | 56 / 17 | 36 / 3 | Đáng ngờ / Độc |
| Gomorrah · .NET | `20261214T061037_e2de6870` | 67 / 17 | 39 / 2 | Đáng ngờ / Độc |

Cùng Qwen3 8B, cùng cấu hình và VM cô lập trong mỗi đợt. Trước khi sửa, ASP.NET được xếp `inconclusive`. Bản sau xác minh thêm phép gán và lần gọi trên cùng đối tượng trong mã ILSpy, kết hợp với tham chiếu Windows đã ký. Hai stealer còn thiếu liên kết giữa dữ liệu đã thu thập và đầu vào của thao tác gửi. Chạy `python -m eval.web_v5_review` để tính lại bảng chấm kỹ thuật. Người duyệt độc lập cần xác nhận từng câu. [Trước sửa](deliverables/real-demo-evidence/web-recheck-20261214.json) · [Sau sửa](deliverables/real-demo-evidence/web-component-v5-20261214.json) · [Ba lượt cũ ngày 30/11](docs/BA_MAU_CUNG_PHIEN_BAN.md)

| Phần đã có thể kiểm lại | Giới hạn cần ghi khi báo cáo |
|---|---|
| Bản đồ chứng cứ, hỏi đáp có gọi công cụ và mở được dòng nguồn. Ở một lượt Python, pycdc báo lỗi và agent tiếp tục từ bytecode. | Cần chứng minh đường đi của dữ liệu đến đối số gửi và kiểm tra thêm tệp lành độc lập. [Kết quả ba mẫu](docs/BA_MAU_CUNG_PHIEN_BAN.md) |
| Agent sinh, biên dịch, kiểm thử rồi sửa luật YARA. Sau sửa, luật khớp 5/5 mẫu độc phát triển và báo nhầm 0/39 tệp sạch. | Cần đo TPR trên mẫu độc giữ riêng sau khi khóa luật. [Các lần sửa và kết quả quét](docs/YARA_REAL_CORPUS.md) |
| Đã đo độ lặp lại qua ba lượt. PythonStealer đạt 70%, Instaloader đạt 60%. Ở một đợt ba stealer trước đó, 4/69 câu thiếu căn cứ về nghĩa (5,80%). | Đích ổn định ≥80%, bịa ≤5%, dẫn chứng ≥90%. Cần đánh giá độc lập trên bản cuối. [Độ ổn định](docs/SO_BA_LUOT_LIEN_TIEP.md) · [Đợt chấm ba stealer](docs/CHAM_BA_MAU_WEB.md) |
| Thử prompt injection trên 10 cặp tệp ở mỗi chế độ. Sau duyệt, verdict đổi 0/10 khi bật và 0/10 khi tắt lớp chặn. | Cả 10 tệp lành đối chứng đều bị bỏ ngỏ. Cần thử lại với bản cuối, nhiều định dạng và vị trí chèn theo đề xuất. [Thiết kế và kết quả phép thử](docs/NATIVE_TOOLS_AND_EXPOSURE.md) |

<a id="cai-moi"></a>
## Cài trên một máy Windows mới

### 1. Chuẩn bị máy và lấy mã nguồn

Dùng Windows 10/11 x64 có bật ảo hóa phần cứng. Máy đã chạy thử có RAM 12 GB và RTX 3050 6 GB. VM được cấu hình 2 vCPU, RAM 2 GB. Nên dành **ít nhất khoảng 35 GB trống** trên ổ đặt dự án cho bản tải, hai model, đĩa VM và snapshot. Máy thật cần Internet để tải bộ cài. VM phân tích dùng mạng riêng.

Cài **Python 3.11 x64 kèm Python Launcher (`py`)**, **Git for Windows**, **Ollama cho Windows**, **VMware Workstation** và bật **OpenSSH Client** trong Windows Optional Features. Chọn thư mục cài mặc định của VMware vì script gọi `vmrun.exe` và `vmware-vdiskmanager.exe` ở đó. Mở PowerShell mới sau khi cài. [Python 3.11 cho Windows](https://www.python.org/downloads/release/python-3119/) · [Git](https://git-scm.com/downloads/win) · [Ollama](https://ollama.com/download/windows) · [VMware Workstation](https://knowledge.broadcom.com/external/article/368734) · [OpenSSH Client](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse)

```powershell
New-Item -ItemType Directory -Force C:\StealerCourse | Out-Null
Set-Location C:\StealerCourse
git clone https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer.git
Set-Location .\PhanTichMaDoc-Stealer
Set-ExecutionPolicy -Scope Process Bypass
py -3.11 --version
Get-Command git, ollama, ssh, scp, ssh-keygen
Get-Item 'C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe'
Get-Item 'C:\Program Files (x86)\VMware\VMware Workstation\vmware-vdiskmanager.exe'
py -3.11 -m venv .venv
```

Các lệnh bên dưới chạy từ thư mục có `agent_react.py`. Nếu chỉ cần đọc kết quả để họp nhóm, có thể dừng ở môi trường Python, chạy hai lệnh sau rồi mở `http://127.0.0.1:4180` → **Đánh giá**. Chế độ này đọc dữ liệu đã công bố trong Git. Lượt điều tra mới cần làm tiếp các bước 2–4.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-host.txt
.\scripts\Start-Web.ps1 -HistoryOnly
```

Nhấn `Ctrl+C` để đóng phiên xem trước khi tiếp tục.

### 2. Tải bộ cài và model 7B

```powershell
.\scripts\Setup-Team.ps1 -Stage Download
```

Script tải các công cụ và image Ubuntu theo danh mục khóa SHA-256, ghép model 7B vào `private\ollama-models` và giữ các archive nghiên cứu ở dạng mã hóa trên Windows. Release nhóm có 10 tệp gồm 3 phần model 7B, 5 archive và 2 manifest. Qwen3 8B cho web được chuẩn bị riêng ở bước 4. Đợi dòng **Assets verified** trước khi dựng VM. [Danh mục công cụ và VM](config/setup-assets.lock.json) · [Danh mục tài nguyên Release](config/release-assets.lock.json) · [Xử lý lỗi tải](docs/TEAM_SETUP.md)

### 3. Dựng VM cô lập, chụp snapshot và kiểm môi trường

Trong VMware Workstation, mở **Edit → Virtual Network Editor → Change Settings**. Chọn **VMnet1 / Host-only**, bật host virtual adapter, đặt subnet `192.168.56.0`, mask `255.255.255.0`, adapter Windows `192.168.56.1/24`, tắt DHCP. Guest dùng IP tĩnh `192.168.56.101`. Tắt chia sẻ Internet, NAT và bridge cho mạng này. Chỉ bật một VM StealerLab trên máy tại một thời điểm.

```powershell
.\scripts\Setup-Team.ps1 -Stage Prepare
```

Chờ guest khởi động, thường khoảng 1–3 phút. Kiểm từ PowerShell. Nếu SSH chưa sẵn sàng, đợi rồi chạy lại **lệnh kiểm** đến khi thấy `READY`.

```powershell
ssh -i private/lab-vm/admin_ed25519 -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=private/lab-vm/known_hosts labadmin@192.168.56.101 'test -f /opt/stealer-lab/BOOTSTRAP_READY && echo READY'
```

```powershell
.\scripts\Setup-Team.ps1 -Stage Finish
.\.venv\Scripts\python.exe scripts/verify_lab.py
```

`Finish` cài công cụ trong guest, tạo snapshot sạch **trước** khi nhập mẫu, kiểm hash mẫu trong VM và bật lab với model 7B. Kiểm kết quả có `source_matches_vm: true`, `default_routes` rỗng, model `qwen2.5-coder:7b` và snapshot `clean-all-tools-offline-before-public-samples`. Mỗi máy tự sinh khóa và token. Khi đã có snapshot hoặc đã nhập mẫu, dùng `Start-Lab.ps1` cho các lần sau. [Khôi phục nếu cài bị ngắt](docs/TEAM_SETUP.md)

### 4. Chuẩn bị Qwen3 8B nếu chạy giao diện điều tra

Ngay sau bước 3, Ollama của dự án đang nghe trên `127.0.0.1:11435` và dùng kho trong thư mục dự án. Chạy các lệnh dưới đây để tải thêm khoảng **5,23 GB** vào chính kho đó, kiểm model rồi tắt phiên 7B trước khi chuyển sang web. Nếu chỉ chạy CLI 7B, chuyển thẳng tới phần dòng lệnh.

```powershell
$env:PYTHONUTF8 = '1'
try {
    .\.venv\Scripts\python.exe scripts/pull_model_candidate.py
    if ($LASTEXITCODE -ne 0) { throw 'Tải Qwen3 chưa hoàn tất.' }
    .\.venv\Scripts\python.exe scripts/check_model_store.py --config config/host.web.example.json --store private/ollama-models --verify-blobs
    if ($LASTEXITCODE -ne 0) { throw 'Kiểm tra tệp model thất bại.' }
    $models = (Invoke-RestMethod 'http://127.0.0.1:11435/api/tags').models
    $models | Where-Object name -eq 'qwen3:8b' | Select-Object name, digest, size
} finally {
    .\scripts\Stop-Lab.ps1
}
```

Digest Qwen3 8B của đợt bàn giao là `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`. Phần quét YARA sau phân tích đối chiếu digest với lượt sinh luật. Nếu tag tải về đã đổi, dùng kho có đúng digest để tái lập. Nếu đã có Qwen3 đúng phiên bản ở ổ khác, có thể bỏ bước tải 8B, tắt lab 7B rồi truyền `-ModelDirectory` cho `Start-Web.ps1`. Đường dẫn phải trỏ vào thư mục chứa `blobs` và `manifests` hoặc `manifests-v2`. [Chọn kho model và kiểm digest](docs/TEAM_SETUP.md)

<a id="chay-web"></a>
## Chạy bằng giao diện web

**Quay từ lúc máy ảo tắt.** Trên máy lab đã cài đặt, mở [Demo-Buoi-8.cmd](Demo-Buoi-8.cmd), bật quay rồi nhấn **Enter**. Có thể chạy trực tiếp `.\scripts\Start-Web.ps1 -ShowVM`. Chờ Ubuntu hiện `Calls: 0` và web mở [Điều tra mới](http://127.0.0.1:4180/#new). Chọn mẫu rồi bấm **Chạy điều tra**. Bộ đếm trên web dành cho lượt hiện tại. Bảng trong VMware đọc nhật ký của cả phiên dịch vụ mỗi giây trong tối đa hai giờ. Nút **Kiểm tra nhanh trong VM** thực hiện ba thao tác cố định, nên dùng riêng sau khi quay ReAct. Kết thúc bằng **Tắt lab**. [Kịch bản và lời thoại](docs/KICH_BAN_DEMO_BUOI_8.md)

Khi máy dùng bản Ollama đặt riêng, có thể truyền `-OllamaExe` và `-ModelDirectory` cho lệnh khởi động. Để đo tự động ba mẫu qua API của chính web, dùng cửa sổ PowerShell thứ hai sau khi lab sẵn sàng. [Đường dẫn runtime và cách lặp phép đo](docs/TEAM_SETUP.md#lap-lai)

1. Trong PowerShell ở gốc repo, chạy `.\scripts\Start-Web.ps1`. Script khởi động VM và Ollama, đồng bộ mã công cụ, kiểm môi trường rồi in địa chỉ web. Giữ cửa sổ này mở.
2. Mở **http://127.0.0.1:4180**. Khi thấy **Ollama sẵn sàng** và **VM cô lập**, chọn **Gomorrah** hoặc **PythonStealer** rồi bấm **Chạy điều tra**. Ghi mã lượt xuất hiện trong **Nhật ký**. Ba lượt bàn giao mất khoảng 5–14 phút mỗi lượt trên máy phát triển.
3. Vào **Nhận định**, chọn một câu rồi mở dòng nguồn. Trong **Bản đồ chứng cứ**, chọn đường nối để xem agent đã kiểm tra gì. Dùng **Hỏi tiếp về đường nối này** để yêu cầu điều tra thêm. Trong **Đánh giá → Ba mẫu chạy cùng bản agent**, chọn **Đợt kiểm chứng** để xem cùng ba tệp trước và sau khi sửa ASP.NET. Nhấn mã lượt để mở nhật ký nếu máy có lưu lượt đó.
4. Mục **Gán nhãn** có thao tác **Train lại 300 bước trên CPU**. Mục **YARA** có lịch sử sửa luật. Muốn chạy lại *toàn bộ* thí nghiệm sinh luật và đo báo nhầm, chuẩn bị corpus `real-v3` theo hướng dẫn riêng. [Hồ sơ train](docs/HUAN_LUYEN_TRUY_VAN.md) · [Cài corpus YARA](docs/YARA_REAL_CORPUS.md)
5. Khi lượt chạy xong, bấm **Tắt lab** để đóng web và giải phóng VM, RAM/VRAM của model. Chỉ đóng tab trình duyệt thì tiến trình trên máy vẫn còn.

<a id="dong-lenh"></a>
## Chạy bằng PowerShell hoặc CMD

**PowerShell, CLI mặc định 7B.** Khi mở cửa sổ mới, cho phép script trong phiên rồi chạy từ gốc repo. Sau `git pull`, đồng bộ trước khi phân tích để số dòng và mã nguồn VM khớp bản trên Windows. Chạy từng lệnh và kiểm thành công trước khi sang lệnh kế tiếp.

```powershell
Set-ExecutionPolicy -Scope Process Bypass
$env:PYTHONUTF8 = '1'
.\scripts\Start-Lab.ps1
.\.venv\Scripts\python.exe scripts/sync_vm.py
.\.venv\Scripts\python.exe scripts/verify_lab.py
.\scripts\Run-Demo.ps1 -Sample public_gomorrah.bin
.\scripts\Run-Demo.ps1 -Sample public_python2024.bin
.\scripts\Stop-Lab.ps1
```

**PowerShell, điều tra với cùng cấu hình 8B như web.** Bắt đầu khi lab đang tắt và Qwen3 đã sẵn sàng. Chọn `-WithYara` để quét một tệp bằng luật đã khóa sau khi báo cáo có kết luận.

```powershell
.\scripts\Start-Lab.ps1 -Config config/host.web.example.json -PromptCacheMiB 0
.\.venv\Scripts\python.exe scripts/sync_vm.py
.\.venv\Scripts\python.exe scripts/verify_lab.py --config config/host.web.example.json
.\scripts\Run-Demo.ps1 -Profile investigation-8b -Sample public_gomorrah.bin -WithYara
.\scripts\Stop-Lab.ps1
```

**Command Prompt (CMD), CLI 7B.** Dùng sau khi đã cài xong bước 3. Mỗi dòng dưới đây chạy ngay từ `cmd.exe`. Muốn mở giao diện từ CMD, dùng `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start-Web.ps1` khi lab CLI đã tắt.

```bat
cd /d C:\StealerCourse\PhanTichMaDoc-Stealer
set PYTHONUTF8=1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start-Lab.ps1
.\.venv\Scripts\python.exe scripts\sync_vm.py
.\.venv\Scripts\python.exe scripts\verify_lab.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Run-Demo.ps1 -Sample public_python2024.bin
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Stop-Lab.ps1
```

**Đọc kết quả.** CLI in `run_id`, `status`, `successful_tools` và `run_directory`. Trong `runs/<run_id>/`, mở `report.md` để đọc báo cáo, `events.jsonl` để lần theo hành động và quan sát. Giữ lỗi công cụ và câu bị loại khi chấm. Chỉ công bố bản trích đã rà soát. Mẫu, khóa, token, VM, báo cáo riêng và nhật ký thô ở máy lab. Các kết quả chia sẻ được của nhóm nằm trong [bằng chứng công khai](deliverables/real-demo-evidence/).

**Tái lập trên máy chỉ cài Python.** Hai lệnh sau kiểm ba kết quả đã công bố và train lại bộ xếp hạng trên CPU từ dữ liệu trong Git. Đầu ra mong đợi của lệnh đầu là `completed: 3`, `correct_verdicts: 0`, `same_build: true`. Lệnh sau đối chiếu loss và trọng số với hồ sơ huấn luyện. [Dữ liệu và tiêu chí tái lập](training/RANKER_EXPERIMENT.md)

```powershell
.\.venv\Scripts\python.exe -m eval.web_integration
.\.venv\Scripts\python.exe training/verify_ranker_reproduction.py --portable
```

<a id="ban-giao"></a>
## Công việc còn lại cho thành viên tiếp quản

| Thứ tự | Người nhận và việc cần làm | Bằng chứng dùng để đóng việc |
|---|---|---|
| 1 | **Thành viên có máy Windows thứ hai** cài từ clone mới, chạy một mẫu .NET và một mẫu PyInstaller rồi tắt lab. | Mã commit, digest model, kết quả kiểm VM, hai mã lượt, công cụ thành công/lỗi và xác nhận lab đã tắt. Nhóm đã dựng lại VM sạch trên máy phát triển. Kiểm chứng đầu–cuối trên máy vật lý thứ hai còn chờ. [Biên bản VM sạch](deliverables/real-demo-evidence/clean-vm-rehearsal.json) |
| 2 | **Người lập đáp án và người chấm** chọn trước tập mẫu độc/lành giữ riêng, khóa hash và lập đáp án trước khi đọc báo cáo agent. | Phiếu từng hành vi/IOC/ATT&CK có nguồn, đủ bốn loại đúng, sai, thiếu căn cứ và bỏ sót. Chấm cả verdict. [Quy trình đánh giá](eval/README.md) |
| 3 | **Người phụ trách agent** rà các mục bỏ sót trên tập phát triển, đặc biệt đường nối từ dữ liệu đã đọc tới đối số gửi ở cả hai nền tảng. Kiểm cả nguyên nhân bỏ ngỏ trên tệp lành. | Bản đồ mở được chứng cứ từng cạnh, cùng kết quả trước/sau trên cùng điều kiện. Cạnh thiếu nguồn phải giữ trạng thái chưa chứng minh. [Các mục cần kiểm](docs/CONG_VIEC_CON_LAI.md) |
| 4 | **Người phụ trách thực nghiệm** khóa agent/model/luật rồi chạy lại trên tập giữ riêng. Đo P/R/F1, verdict, tỷ lệ bịa và dẫn chứng, độ ổn định ba lượt, YARA, injection, thời gian, token và bộ nhớ. | Bảng nghiệm thu buổi 8 ghi mẫu số, nguồn nhãn, lỗi và chỉ tiêu còn thiếu. Đối chiếu yêu cầu train với giảng viên và chuẩn bị demo trực tiếp, vấn đáp. [Thang điểm và ngưỡng](docs/YEU_CAU_GIANG_VIEN.md) |

Để bắt đầu buổi bàn giao, mở **Đánh giá → Ba mẫu chạy cùng bản agent**, chọn một nhận định có nguồn và một đường nối còn thiếu. Sau đó thành viên nhận phần môi trường chạy lượt đầu trên máy của mình, còn người lập đáp án có thể làm việc độc lập. [Hướng dẫn cài chi tiết và xử lý lỗi](docs/TEAM_SETUP.md) · [Toàn bộ tiến độ kỹ thuật](docs/STATUS.md) · [Phân công theo thành phần](docs/PHAN_CONG.md)
