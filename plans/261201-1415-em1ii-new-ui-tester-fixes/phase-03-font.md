---
phase: 3
title: "Font tiếng Việt đồng bộ với font gốc"
status: done
priority: P1
effort: "6h"
dependencies: [1]
---

# Phase 03: Font tiếng Việt đồng bộ

## Bối cảnh
Chữ không dấu dùng glyph gốc của máy, chữ có dấu vẽ bằng DejaVu Sans Condensed cỡ 26. Hai mặt chữ khác nét, độ đậm và chiều cao chữ hoa. Ảnh tester: `Cài đặt thông số`, `Quét nhấp nháy`.

## Hướng làm (chọn A, B là dự phòng)
- **A. Ghép từ glyph gốc.** Font gốc đã có chữ Latin-1 có dấu (`à á â ã è é ê ì í ò ó ô õ ù ú ý`). Lấy glyph chữ gốc làm thân, cắt dấu thanh từ glyph gốc có dấu (`á`, `à`, `ã`, …), tự vẽ dấu hỏi, nặng, móc `ơ ư`, gạch `đ` theo nét gốc. Mọi chữ dùng chung nét máy.
- **B. Một mặt chữ cho cả slot.** Vẽ lại toàn bộ ASCII và tiếng Việt bằng một font hợp với font gốc (chiều cao chữ hoa và baseline đo từ glyph gốc). Chỉ ảnh hưởng ngôn ngữ Tiếng Việt vì slot là của Bulgaria. Phải vừa 37 376 byte của record 35.

## Việc cần làm
1. Đo từ glyph gốc: chiều cao chữ hoa, x-height, baseline, độ dày nét, khoảng cách chữ.
2. Làm A; xuất bảng so sánh PNG (gốc / hiện tại / mới) cho mọi ký tự tiếng Việt và vài câu mẫu trong menu.
3. Kiểm chữ hai tầng dấu (`ầ ặ ể ỗ ữ`) vừa ô 40 px và không đè dòng trên trong danh sách menu và tiêu đề New UI.
4. Áp cùng cách cho ảnh tên ngôn ngữ và chân hộp chọn ngôn ngữ để không lệch với menu.
5. Chạy lại `new-ui-pages` LCD và EVF, so ảnh với bản trước.

## Tệp
- Sửa: `tools/omdem1mk2_vietnamese.py`
- Có thể bỏ: phụ thuộc `tools/fonts/DejaVuSansCondensed.ttf` nếu A đủ ký tự

## Đạt khi
- [x] Bảng so sánh cho thấy chữ có dấu và không dấu cùng nét và chiều cao.
- [x] Slot font vẫn vừa kích thước; builder kiểm round trip mọi glyph.
- [x] Chủ repo duyệt bảng so sánh trước khi đóng gói (2026-12-01).

## Kết quả (2026-12-01)

Làm theo hướng A. `tools/omdem1mk2_vietnamese.py` không còn dùng DejaVu; đã xóa `tools/fonts/` và dòng tương ứng trong `NOTICE`.

- **Nguồn glyph.** Đọc mọi glyph của 34 font ngôn ngữ (record 35–68). Các font dùng chung glyph ASCII, khác nhau 0 điểm ảnh. Chữ máy đã có (`à á â ã è é ê ì í ò ó ô ù ú ý ă đ Á Â`) chép nguyên. Các chữ còn lại ghép từ chữ gốc và dấu cắt từ chữ gốc có dấu (sắc, huyền, mũ, ngã, trăng), canh theo tâm chữ. `i` có dấu dùng `ı` của font Thổ Nhĩ Kỳ, như `í` gốc.
- **Vẽ thêm.** Dấu hỏi, móc `ơ ư Ư`, gạch `Đ` vẽ bằng ba mức mực của font. Dấu nặng là chấm của chữ `i` gốc.
- **Hai tầng dấu.** Dấu thanh đặt bên phải trên dấu mũ, cách 1 px (`ấ ầ ẩ ố Ố`); trên dấu trăng và dấu ngã thì xếp chồng giữa. Mọi chữ nằm trong ô 40 hàng; `Ố` dùng hàng 0–5.
- **Đo.** Chữ hoa 24 hàng (9–32), x-height từ hàng 16, dấu chữ thường hàng 9–14, dấu chữ hoa cao hơn 6 hàng, khoảng cách chữ 2 px (khớp đúng chân hộp chọn `Назад` gốc).
- **Kích thước.** Glyph gốc rộng hơn DejaVu nên font cần 37 689 byte, vượt slot 37 376. Hai trang mã mới (U+01xx, U+1Exx) giờ dùng chung một khối entry rỗng, mỗi trang đặt ở vị trí đầu tiên mà các entry đang dùng không trùng nhau. Mọi phép tra vẫn rơi vào entry của khối. Builder đọc lại mọi glyph sau khi ghi.
- **Tên ngôn ngữ và chân hộp chọn.** Tên `Tiếng Việt` vẽ bằng glyph máy, thu nhỏ 32/40 bằng lọc trung bình (BOX) để vừa 1 390 byte (1 324 byte, đủ 4 mức mực). `Quay lại` và `Đặt` dùng glyph máy, nâng 2 hàng như chân gốc; `Quay lại` bỏ mức mực mờ nhất để vừa luồng gốc (bản DejaVu cũng vậy), `Đặt` giữ đủ 4 mức.
- **CLI.** `--vietnamese-font TTF` đổi thành `--vietnamese`; installer New UI gọi `build_manifests(..., vietnamese=True)`.

Bằng chứng:
- Bảng glyph: [font-261201-1458-vi-glyph-compare.png](../reports/font-261201-1458-vi-glyph-compare.png) (gốc / DejaVu / mới, và câu mẫu).
- Trước/sau trên OM-Emu LCD: [font-261201-1458-vi-screens-before-after.png](../reports/font-261201-1458-vi-screens-before-after.png).
- OM-Emu `out/e125-vi-font/qa-tft` và `qa-evf`: ca `new-ui-pages`, `new-ui-tabs`, `new-ui-language`, `stock-tabs`, `stock-custom`, `stock-language`, `stock-info`, 28/28 phiên đạt, không lỗi OSD. Ảnh tiếng Anh trùng từng byte với lần chạy trước; 62 ảnh tiếng Việt mỗi màn hình đổi. Gói tiếng Anh `c17-new-ui.pkg.bin` không đổi SHA-256.
- `python -m unittest tools.test_caduceus_releases`: 14/14 đạt.

Chưa làm / còn lại:
- `PACKAGE_SHA256` trong `tools/omdem1mk2_newui_installer.py` vẫn là bản cũ, nên installer sẽ từ chối ghi cho tới khi phase 06 ghim gói mới (`c17-new-ui-vi.pkg.bin` hiện là `55b5cad5…e9e1`).
- Chưa thấy chữ hoa hai tầng (`Ố`) trên màn hình giả lập nào; chỉ kiểm trong bảng glyph.
