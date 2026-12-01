---
phase: 2
title: "Màn INFO hiện chữ trên New UI"
status: completed
priority: P1
effort: "1d"
dependencies: [1]
---

# Phase 02: Màn INFO hiện chữ trên New UI

## Bối cảnh (từ phase 01)
- Lỗi có trên New UI cả tiếng Anh lẫn tiếng Việt. UI gốc tiếng Việt hiện help bình thường, nên bản dịch và font không phải nguyên nhân.
- Trang 1: `Reset / Custom Modes` và `Image Aspect` có help; `◀: Set`, `Rec View`, `Shading Comp.` ra màn trống (xóa vùng menu, không vẽ khung). Hai mục có help đều thuộc Menu chụp 1 của máy gốc.
- Quét 40 trang: 204/227 vị trí trống; 23 vị trí có khung nhưng chỉ 8 nội dung, nhiều cái sai mục (tab Cài đặt hiện help Menu chụp 1). New UI có vẻ luôn tra bảng help của Menu chụp 1 gốc.
- Bảng chuỗi gốc có sẵn help cho các mục trống (ví dụ chuỗi 465 cho Bù tối góc).
- Danh sách đầy đủ mục trống: [báo cáo tái hiện](../reports/repro-261201-1424-em1ii-new-ui-tester-issues.md).

## Việc cần làm
1. Trace trong OM-Emu khi nhấn INFO trên `Rec View` (trống) và `Image Aspect` (có chữ), cả stock và New UI: hàm xử lý INFO, ID mục và ID chuỗi help được tra, nhánh rẽ khiến bỏ vẽ khung.
2. Xác định help ID đúng cho từng mục New UI. Nguồn: bảng mục của DB (`0x60BD4456`, 20 byte mỗi trang) và bảng help của menu gốc chứa mục đó.
3. Sửa theo một trong hai cách, chọn sau khi có trace:
   - Tra help theo menu gốc của từng mục, nếu firmware có sẵn hàm tra theo cặp (menu, mục).
   - Nếu mục không có help: bỏ qua phím INFO như máy gốc, không xóa màn hình.
4. Thêm kiểm tra tự động vào ca `new-ui-info`: màn help có khung gần đen; màn trống có 0 điểm ảnh độ sáng < 12 trong vùng `(40,60)–(680,440)`.
5. Chạy lại ca `new-ui-info` và quét 40 trang, LCD và EVF, tiếng Anh và tiếng Việt.

## Tệp
- Tạo: `tools/omdem1mk2_menu_help.py`
- Sửa: `tools/omdem1mk2_new_ui.py`
- Sửa: `tools/omdem1mk2-vi-qa.py` (tự đánh giá INFO)

## Đạt khi
- [x] Không còn mục nào ra màn trống hay help sai mục trên 40 trang. (Mọi khóa New UI gửi đi đều có help gốc, nên không có mục "không có help".)
- [x] Help của mục chuyển từ menu khác đúng nội dung chuỗi gốc.
- [x] Gói `stock-vi` không đổi byte nào (manifest không chứa hai sửa đổi mới).

## Kết quả (2026-12-01)

### Nguyên nhân
Hàm tra help gốc `0x60e7b044` (New UI không sửa hàm này) lấy khóa trang menu và khóa mục, tìm trang trong danh sách 7 trang gốc (header `0x6124eea4`, mỗi trang 28 byte, bảng help ở `+8`), rồi chỉ dò khóa mục trong bảng help của trang đó. New UI dựng mọi trang trên trang gốc Menu chụp 1 (`0x6124ebdc`), nên chỉ mục nào có trong bảng của Menu chụp 1 mới có help. Các mục khác thì DB đã xóa vùng menu nhưng không có khung nào được vẽ, nên ra màn trống. Help "sai mục" ở trang Cài đặt thật ra là help đúng của mục `Reset` có mặt ở trang đó.

Menu Tùy chỉnh gốc dùng bảng riêng: 24 nhóm 20 byte ở `0x61233008`, mỗi mục 36 byte, bản ghi help ở `+16`. Gộp hai nguồn được 176 khóa, chỉ 3 khóa có hai help khác nhau. Quét 40 trang ghi được 137 khóa New UI gửi đi, cả 137 đều có trong bản đồ.

### Sửa
`tools/omdem1mk2_menu_help.py`:
- Hook 9 byte tại `0x60e7b0c9` nhảy sang đoạn code 76 byte ở `0x60bed000`, trong vùng còn trống của section New UI đã nạp.
- Đoạn code dò bảng của trang hiện tại trước, đúng như máy gốc. Nếu không thấy, nó dò bảng gộp 176 mục `{khóa, con trỏ bản ghi help}` dựng từ firmware gốc lúc build.
- Thấy thì trả về đường vẽ help gốc tại `0x60e7b0ec`, không thấy thì về `0x60e7b114`.
- Byte máy đã đối chiếu với `mn10300-elf-as`. Builder kiểm byte gốc của hook, cấu trúc bảng và vùng trống trước khi ghi.

`tools/omdem1mk2_new_ui.py` đưa hai sửa đổi vào cả bản New UI tiếng Anh lẫn tiếng Việt; `db-new-ui.edits.json` vẫn giữ nguyên bản vá DB.

### Kiểm
- Quét 40 trang × 7 vị trí trên LCD, cả tiếng Anh và tiếng Việt: 227/227 màn có khung help, 138 nội dung khác nhau. Trước khi sửa: 204 màn trống, 8 nội dung.
- `new-ui-info` LCD và EVF, tiếng Anh và tiếng Việt: 6/6 vị trí có help. Ca này giờ tự báo lỗi khi thiếu khung help; với gói cũ nó báo đúng vị trí 3, 5, 6.
- `new-ui-tabs`, `new-ui-pages` (LCD), `new-ui-tabs` (EVF): ảnh trùng từng byte với lần chạy trước khi sửa.
- `python -m unittest tools.test_caduceus_releases`: 14/14.
- Gói ở `out/e125-info-help/manifests/`. SHA-256 `c17-new-ui-vi.pkg.bin` là `15042de5…77ae`, `c17-new-ui.pkg.bin` là `e6ac927b…77e3`.

### Còn lại
- INFO ngay trên thanh tab dùng nhánh tra khác (bảng tab). Ở mọi tab nó vẫn hiện help của tab Menu chụp 1 (`Tùy chọn chụp sơ bộ và cơ bản`). Muốn sửa phải đọc tab New UI đang chọn từ trạng thái DB; chưa làm.
- Đường mã đã chạy trên OM-Emu; chưa thử trên thân máy (phase 06).
- `PACKAGE_SHA256` của installer New UI phải ghim lại ở phase 06.
