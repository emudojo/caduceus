# Nguyên nhân New UI không vẽ lại khi đổi tab

## Kết luận

Bản vá DB v0.4.7 cho E‑M1 II 3.7 nhận đúng phím nhưng so sai con trỏ bảng hàm ảo của đối tượng menu. Hàm khởi tạo gốc gán `0x61220d64`, còn trình điều hướng của DB so với `0x61220d68`, địa chỉ ô kế tiếp của bảng. Phép so trượt khiến trình điều hướng đọc mã mục menu từ sai vị trí trong đối tượng. Sửa giá trị so sánh trong RAM giả lập khôi phục cả tám tab. Kết quả xác định được lỗi trong mã DB được chạy trên OM-Emu. Hành vi trên thân máy vẫn cần xác nhận.

## Bằng chứng

1. Theo dõi ghi vào đầu đối tượng menu. Khi mở menu, mã firmware gốc tại `0x60e3f9c1` nạp hằng `0x61220d64`, và lệnh tại `0x60e3f9c7` ghi nó vào đầu đối tượng. Các lệnh tiếp theo ghi mã mục ở `+0x50` và xóa trường ở `+0x30`. Cùng đối tượng đi từ mã `0x3d` đến `0x41` sau bốn lần nhấn xuống trên bản DB chưa sửa.
2. `RIGHT` gửi sự kiện `0x900a` vào `0x60bc89ab`, rồi gọi `0x60bcbad3`. Trình xử lý lấy con trỏ bảng hàm của đối tượng cha và chọn `+0x50` nếu con trỏ bằng `0x61220d68`, hoặc `+0x30` trong nhánh còn lại. Trace ghi mã đọc được là `0`, nên sau khi trừ `0x3d` giá trị là `0xffffffc3`, nằm ngoài khoảng hợp lệ. Trình xử lý trả `0` và nhường cho menu gốc. Cột giá trị có thể đổi trong khi tiêu đề, nhãn và thanh tab cũ vẫn hiện.
3. Đổi riêng byte tại `0x60bcbb2f` từ `68` thành `64` trong RAM của bản DB. `RIGHT` chuyển từ tab 1 sang tab 2 và `LEFT` quay lại tab 1. Sau khi qua điều kiện kiểm tra, trace đi qua `0x60bcba8d` để đổi tab, `0x60bcb9c9` và `0x60bcb87b` để cập nhật trang, rồi `0x60bc98b8` để vẽ tiêu đề mới. Bước vẽ không xuất hiện trong trace của cùng lần bấm trước khi can thiệp.
4. Cả ba phép so cùng dùng hằng sai, tại lệnh `0x60bcbaf6`, `0x60bcbb2d` và `0x60bcbbac`. Sửa byte đầu của ba toán hạng trong RAM khôi phục chuyển đủ tám tab và quay vòng từ tab 8 về tab 1. Đã kiểm trên DB riêng, C17 + New UI tiếng Việt qua LCD và EVF. Ca LCD tiếng Việt còn thử chiều ngược qua ranh giới 1–8 và cả hai dial.

Lượt truy vết này dùng gói E125 trước khi sửa trình dựng và can thiệp trong RAM. Tám tab tiếng Việt đã hiện đúng nhãn của từng trang đầu. Tiêu đề nhóm vẫn là chuỗi tiếng Anh của DB. [Kết quả kiểm tra gói đã sửa](phase-06-camera-test-build.md)

## Chạy lại trong OM-Emu

Chạy PowerShell từ gốc repo với OM-Emu `c28f641`. Dùng thư mục đầu ra mới cho mỗi lượt. Giữ câu lệnh `expect:mem` để từ chối một gói có byte gốc khác.

```powershell
$base = @(
  '--model', 'E125', '--main', 'out/e125-vi-reviewed/manifests/db-new-ui.pkg.bin'
)
$trace = 'trace:0x60bcbb3f,0x60bcba8d,0x60bcb9c9,0x60bc98b8'
$keys = @($trace, 'menu', 'shot:first.png', 'right', 'shot:after-right.png', 'left', 'shot:after-left.png')
node out/om-emu/emu/bin/session.mjs @base --out out/db-tab-before @keys
node out/om-emu/emu/bin/session.mjs @base --out out/db-tab-after `
  'expect:mem:0x60bcbb2f=680d2261' 'write:0x60bcbb2f=64' @keys
```

Để kiểm cả ba đường điều hướng, kiểm hằng `680d2261` rồi ghi `64` tại `0x60bcbaf8`, `0x60bcbb2f` và `0x60bcbbae` trước khi mở menu. Bấm `RIGHT` tám lần để đi qua các tab rồi quay lại tab 1.

Log và ảnh của lượt truy vết nằm ở `out/e125-new-ui-redraw/`. `state.log` ghi trạng thái đối tượng, `vtable-c17.log` ghi giá trị do hàm khởi tạo gốc ghi, `keys.log` ghi nhánh lỗi, `right-only.log` cô lập phép so của phím trái/phải. `ram-diagnostic.log`, `vi-tft.log` và `vi-evf.log` ghi các lượt thử đủ tám tab sau khi thay đổi RAM.
