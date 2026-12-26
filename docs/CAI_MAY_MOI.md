# StealerLab trên máy mới

**Tải [StealerLab-Win10-x64.zip](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer/releases/download/lab-ubuntu-24.04-win10-v1/StealerLab-Win10-x64.zip) trên máy thật.** Một gói mã nguồn dùng cho cả hai lựa chọn máy ảo. Dùng chức năng **Extract All** vào thư mục ngắn như `C:\Lab`. Mở thư mục chứa `agent_react.py`. Nếu Windows đánh dấu tệp tải về, kiểm tra SHA-256 với [SHA256SUMS](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer/releases/download/lab-ubuntu-24.04-win10-v1/SHA256SUMS.txt) rồi chọn **Properties → Unblock** trên ZIP trước khi giải nén.

| Mục đích | Bắt đầu ở đâu | Điều sẽ thấy |
|---|---|---|
| Đọc kết quả đã chấm | Máy thật → `0-Xem-Ket-Qua.cmd` | Web tự mở bảng đối chiếu Python 2024 và Gomorrah. Nhấn Ctrl+C để đóng trước khi dùng 4180 cho phiên khác. |
| Đã có Windows 10 x64 trong VMware | Máy thật → `1-Cai-Win10.cmd` | Tạo đĩa riêng cho máy ảo Windows. Sau khi ghép nối, `2-Mo-Win10.cmd` mở web. |
| Dựng đúng lab Ubuntu của nhóm | Máy thật → PowerShell → [phần B](#ubuntu) | Bộ cài lấy ảnh Ubuntu gốc, tạo VM, cài công cụ. `Demo-Buoi-8.cmd` mở VMware và web. |

## Chuẩn bị máy thật

1. Cài [Python 3.11 x64](https://www.python.org/downloads/release/python-3119/) kèm Python Launcher. Thử `py -3.11 --version` trong PowerShell. Để xem báo cáo đã lưu chỉ cần Python và mạng tải thư viện lần đầu.
2. Để phân tích trực tiếp, cài [Ollama cho Windows](https://ollama.com/download/windows) và VMware Workstation. Dùng Windows 10/11 x64, bật ảo hóa phần cứng. Máy tham chiếu của nhóm có RAM 12 GB và GPU 6 GB. Nên để trống 35 GB cho bộ cài, model, đĩa ảo và snapshot. Máy thật tải tài nguyên. Mẫu phân tích nằm trong VM.
3. Trong VMware vào **Edit → Virtual Network Editor → Change Settings**. Dành **VMnet1** cho lab, chọn **Host-only**, bật host adapter, subnet `192.168.56.0`, mask `255.255.255.0`, tắt DHCP. Máy thật dùng `192.168.56.1`. Kiểm tra bằng `Get-NetIPAddress -AddressFamily IPv4 | Where-Object InterfaceAlias -match 'VMnet1$'`. Nếu VMnet1 đang phục vụ lab khác, cần phối hợp trước khi đổi cấu hình mạng đó.
4. Chỉ bật một VM lab tại một thời điểm. Hai lựa chọn cùng dùng `192.168.56.101:8765`. Dùng thư mục giải nén riêng cho mỗi máy. Giữ khóa ghép nối, đĩa ảo cá nhân và nhật ký ở máy tạo ra chúng.

Trên cả hai cấu hình, agent và web chạy trên máy thật. Web nghe tại [127.0.0.1:4180](http://127.0.0.1:4180). Qwen3 8B qua Ollama ở `127.0.0.1:11435` nhận đặc trưng. Bộ cài kiểm các blob, so manifest và in digest. Bản đo trước đây dùng `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`. Nếu máy đã có đúng model, có thể sao chép kho Ollama tin cậy vào `private\ollama-models` trước bước cài. Bên trong cần có `blobs` và `manifests` hoặc `manifests-v2`. Nếu thiếu model, lần cài đầu tải thêm khoảng 5,23 GB. Nếu Ollama cài ở vị trí riêng, ghi đường dẫn tuyệt đối của `ollama.exe` vào một dòng trong `private\ollama-runtime.txt`.

## A. Máy ảo Windows 10 x64

### Cài lần đầu

1. **Máy thật** — mở `1-Cai-Win10.cmd`. Đợi dòng `Private VM CD ready` và `Verified qwen3:8b`. Tệp `private\win10\StealerLab-Win10.iso` là đĩa công cụ dành riêng cho cặp máy này. Tệp chứa khóa do máy tự tạo. Chỉ gửi ZIP công khai cho thành viên khác. Từng người tự tạo ISO của họ.
2. **VMware** — dùng máy ảo đã cài hợp lệ Windows 10 x64. Khi VM tắt, vào **Settings → Network Adapter** chọn **Custom → VMnet1** làm card mạng duy nhất. Tắt **Shared Folders**, bỏ chọn **Enable copy and paste** và **Enable drag and drop** trong **Guest Isolation**. Vào **CD/DVD → Use ISO image file**, chọn ISO vừa tạo và bật **Connect at power on**. Đĩa này gắn như CD dữ liệu. Để hệ thống khởi động từ đĩa Windows.
3. **Trong Win10 ảo** — đăng nhập tài khoản Windows của người sử dụng. Nhấn **Win+R**, gõ `ncpa.cpl`, mở **Ethernet → Properties → Internet Protocol Version 4**. Đặt IP `192.168.56.101`, mask `255.255.255.0`, để trống gateway và DNS. Kiểm tra `ipconfig`. Chụp snapshot sạch bằng **VM → Snapshot → Take Snapshot** trước khi đưa dữ liệu nghiên cứu vào.
4. **Trong Win10 ảo** — để máy thật truy cập dịch vụ, mở PowerShell quản trị và cho phép đúng cặp IP trên TCP 8765 một lần. Giữ tường lửa hoạt động.

```powershell
if (-not (Get-NetFirewallRule -Name StealerLabVM -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name StealerLabVM -DisplayName 'StealerLab VM' -Direction Inbound -Action Allow -Protocol TCP -LocalAddress 192.168.56.101 -LocalPort 8765 -RemoteAddress 192.168.56.1
}
```

### Mỗi lần chạy

1. **Trong Win10 ảo** — mở **This PC → DVD STEALERLAB → MO-VM.CMD** bằng tài khoản thường. Chờ giải nén. Sau khi kiểm tra cấu hình và snapshot, gõ `YES`. Dịch vụ tự kiểm tra phần cứng ảo và đường mặc định. Đợi `VM tool server ready on 192.168.56.101:8765`. Giữ cửa sổ này để thấy START và kết quả.
2. **Máy thật** — bấm `2-Mo-Win10.cmd`. Đợi cửa sổ kiểm tra kết nối, mã nguồn, công cụ và model rồi tự mở [Điều tra mới](http://127.0.0.1:4180/#new). Nếu đang chờ VM, hoàn thành bước 1 trong vòng bốn phút.
3. **Trên web** — làm theo [phần C](#demo). Trong Win10 ảo, thư mục mẫu là `%LOCALAPPDATA%\StealerLab\samples`, bằng chứng công cụ nằm ở `%LOCALAPPDATA%\StealerLab\tool-evidence`.
4. **Kết thúc** — bấm **Tắt lab** để đóng web và Ollama của dự án. Trong Win10 ảo nhấn **Ctrl+C** ở cửa sổ công cụ rồi **Shut down** máy ảo. Máy ảo này thuộc người dùng nên họ chủ động tắt Windows.

Khi đổi phiên bản, ngắt kết nối đĩa cũ, chạy lại bước cài trên máy thật rồi gắn ISO mới. Máy thật so mã nguồn bằng SHA-256. Nếu khác phiên bản, trình mở sẽ dừng. Xem [các gói Windows đã khóa](../config/win10-tools.lock.json). Ảnh CD gồm Python nhúng 3.11.9, pefile, tree-sitter, YARA, DIE, FLOSS, ILSpy, pyinstxtractor, pycdc và pycdas. Nhóm biên dịch hai công cụ sau từ cùng phiên bản b4289760 như Ubuntu. Gói đi kèm mã nguồn, LICENSE và lệnh build.

<a id="ubuntu"></a>
## B. Dựng Ubuntu như lab nhóm

1. Trên Windows thật cài **OpenSSH Client** trong Optional Features. Kiểm tra `Get-Command ssh, scp, ssh-keygen` và hai file `vmrun.exe`, `vmware-vdiskmanager.exe` trong `C:\Program Files (x86)\VMware\VMware Workstation`.
2. Mở PowerShell trong thư mục đã giải nén, chạy từng lệnh. Mỗi bước phải kết thúc thành công mới qua bước sau.

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
.\scripts\Setup-Team.ps1 -Stage Download
.\scripts\Setup-Team.ps1 -Stage Prepare
```

**Download** lấy [Ubuntu Server 24.04 LTS Noble amd64](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer/releases/download/lab-ubuntu-24.04-win10-v1/noble-server-cloudimg-amd64.vmdk), công cụ và Qwen3 8B. Ảnh cơ sở ngày 17/10/2026 có 590.749.696 byte, SHA-256 `9a1e3959c9f4ad9d4752101fd4ff9a43191fb7d72e61fa20e033f9fd235ce794`. Nếu đã tải ảnh, đặt đúng tên trong `private\lab-assets\` trước bước Download. [Danh mục SHA-256 và địa chỉ gốc](../config/setup-assets.lock.json)

**Prepare** tạo khóa mới, chuyển đổi VMDK, tạo seed và VMX rồi bật VM 2 vCPU, RAM 2 GB. Chờ vài phút. Màn hình login Ubuntu là bình thường. Dịch vụ dùng khóa SSH của bộ cài. Kiểm tra trên máy thật.

```powershell
ssh -i private/lab-vm/admin_ed25519 -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=private/lab-vm/known_hosts labadmin@192.168.56.101 'test -f /opt/stealer-lab/BOOTSTRAP_READY && echo READY'
```

3. Khi thấy `READY`, chạy `.\scripts\Setup-Team.ps1 -Stage Finish` một lần. Đợi cài công cụ, tắt máy ảo, tạo snapshot sạch, khởi động lại, bật dịch vụ và đồng bộ mã nguồn. Bước này có thể mất vài phút. Khi hoàn tất, chạy `.\scripts\Start-Web.ps1 -ShowVM` trong cùng PowerShell. Các lần sau có thể mở **Demo-Buoi-8.cmd** rồi nhấn Enter. Nếu máy chặn script CMD, dùng lệnh PowerShell trong phiên RemoteSigned ở trên.
4. Kiểm tra `source_matches_vm` là `true`, `default_routes` rỗng và model là `qwen3:8b`. Theo dõi web và màn hình nhật ký VM. Kết thúc bằng **Tắt lab** để bộ điều phối dừng Ollama và Ubuntu. Tránh chạy Prepare hoặc Finish lần thứ hai trên lab đã thiết lập.

<a id="demo"></a>
## C. Chạy kiểm tra đầu tiên

1. Chọn **rich_export_format.py**, tệp Python lành tính từ Rich 13.4.2 đã ghim SHA-256. Danh mục trên web cũng liệt kê tên các ca nghiên cứu cũ. Máy mới có tệp Rich để chạy ngay. Mẫu nghiên cứu và nhật ký gốc thuộc lab đã tạo chúng.
2. Bấm **Kiểm tra nhanh trong VM**. Đối chiếu `identify` và `detect_it_easy` ở hai màn hình. Đây là kiểm tra đường truyền và công cụ.
3. Bấm **Chạy điều tra** để tạo lượt ReAct với Qwen. Vào **Nhật ký** để đọc hành động và kết quả, **Nhận định** để mở dẫn chứng, **Bản đồ chứng cứ** để xem phần đã xác minh. Mã lượt và báo cáo ở `runs\` trên máy thật. Chọn **Đánh giá** để xem lại kết quả đã chấm. Phép thử trên Rich kiểm tra vận hành. Đánh giá khả năng phát hiện cần bộ mẫu và đáp án riêng.
4. Nếu có thêm tệp được phép phân tích ngay trong VM, dùng **Thêm tệp đang ở trong VM**. Web nhận tên tệp và kiểm định danh. Bộ đo YARA toàn tập cần cấu hình `real-v3` cùng bộ dữ liệu được cấp quyền.

## Khi gặp lỗi

| Dấu hiệu | Kiểm tra |
|---|---|
| Cổng 4180 hoặc 11435 bận | Đóng phiên xem bằng Ctrl+C hoặc **Tắt lab** trên phiên web trước. |
| Chờ VM quá hạn | Từ máy thật chạy `Test-NetConnection 192.168.56.101 -Port 8765`. Kiểm tra VMnet1, IP, tường lửa khách và cửa sổ dịch vụ. |
| VM isolation not ready | Kiểm tra loại card và route mặc định IPv4/IPv6 trong guest. Dùng đúng một card host-only. |
| Lỗi khóa hay mã nguồn | Kiểm tra ISO có được tạo từ chính thư mục đang mở trên máy thật. Ubuntu dùng khóa riêng của thư mục đã tạo VM. |
| Mở được web nhưng nút chạy bị khóa | Thoát phiên xem kết quả rồi mở bằng trình chạy tương ứng với VM. |
| Hash sai hoặc tải bị gián đoạn | Tải lại đúng tệp theo danh mục khóa, giữ nguyên SHA-256 và chạy lại bước cài. |

[Thao tác chi tiết trên web](TEAM_SETUP.md) · [Trạng thái và phần còn lại](CONG_VIEC_CON_LAI.md)
