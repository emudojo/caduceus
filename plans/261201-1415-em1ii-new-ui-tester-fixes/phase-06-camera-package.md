---
phase: 6
title: "Gói thử và checklist thân máy"
status: in-progress
priority: P1
effort: "2h"
dependencies: [2, 3, 4, 5]
---

# Phase 06: Gói thử thân máy

## Việc cần làm
1. Đóng gói vào `out/e125-tester-fixes/camera-test/` cùng cấu trúc gói cũ (`DCOLYMP/E1259999.BIN`, `EM1MOD/LOOKS.BIN`, `restore/E1259999.BIN`, `SHA256SUMS`).
2. `python caduceus.py verify`, `python -m unittest tools/test_caduceus_releases.py`, kiểm `restore/` khớp byte stock E125 3.7.
3. Chạy toàn bộ ca OM-Emu LCD và EVF trên gói đã đóng; ghi rõ phần đã giả lập và chưa giả lập.
4. Cung cấp trình cài `newUiv2` với tên và đường dẫn riêng để tester thử. Phát hành chính thức sau khi tester xác nhận gói thử.

## Kết quả (2026-12-01)

Gói thử ở `out/e125-tester-fixes/camera-test/`. Gói gồm phase 02 (INFO), phase 03 (font) và phase 04 (SCP). Phase 05 chưa làm vì còn chờ góp ý menu của tester.

| Tệp | SHA-256 | Đối chiếu |
|---|---|---|
| `DCOLYMP/E1259999.BIN` | `051750d2cb145929888dac7fd20905a2150d05cd5d024afbf2daddb7458c6236` | Khớp từng byte với `c17-new-ui-vi.pkg.bin` |
| `EM1MOD/LOOKS.BIN` | `6765bc85613ff3d215c93499fb83f958df22e9b56babd6673076c9f71ca59d68` | Gói look của C17 |
| `restore/E1259999.BIN` | `691a8a8e90af75b3848b70856a3a49ef24d72394cdfd2766fa37bdfe6325de70` | Khớp từng byte với stock E125 3.7 |

- Gói được dựng bằng chính installer New UI (`tools/omdem1mk2_newui_installer.py`, đã ghim `PACKAGE_SHA256` mới), từ `db.firmware.0.4.7.exe` và stock 3.7. `python caduceus.py verify` xác nhận cả ba tệp.
- `caduceus.write_build` giờ thay được thư mục build cũ của chính chương trình. Trước đây, người đã chạy EXE cũ khi chạy EXE mới sẽ gặp `WinError 145`. Thư mục không phải build Caduceus thì vẫn bị từ chối. Đã thêm test; `python -m unittest tools.test_caduceus_releases` đạt 15/15.
- OM-Emu trên chính file đã đóng gói, cả LCD và EVF, tiếng Anh và tiếng Việt, 10 ca (`new-ui-tabs`, `-pages`, `-language`, `-aspect-scp`, `-info`, `-scp`, `-format`, `-warning`, `stock-scp`, `stock-info`): 40/40 phiên đạt, không lỗi OSD, không thiếu khung help. SCP New UI trùng từng điểm ảnh với SCP gốc ở 15/15 ảnh trên cả 4 tổ hợp. Log ở `out/e125-tester-fixes/qa-*.log`.
- **Chưa giả lập được:** mở bộ chọn sâu WB / Chế độ màu / Color Creator từ SCP (OM-Emu dừng ở `0x60e5774e` cả trên firmware gốc), ghi và khôi phục firmware, lưu ngôn ngữ qua tắt bật (OM-Emu chưa hỗ trợ `--nvram` cho E125).
- Trình cài Windows và macOS của `newUiv2` dùng thư mục đầu ra `out/em1mk2-newUiv2/`. Xem [hướng dẫn tải và thử newUiv2](../../docs/releases/em1mk2-newuiv2.md).

## Checklist cho tester
- [ ] Nhấn `INFO` trên 5 mục ở 3 tab: có chữ, đọc được.
- [ ] Chữ có dấu và không dấu nhìn cùng một kiểu.
- [ ] SCP: đi hết các ô, mở WB, Chế độ màu, Color Creator, thoát ra.
- [ ] Đổi tab và trang trên LCD và EVF.
- [ ] Tắt bật máy, ngôn ngữ vẫn là Tiếng Việt.
- [ ] Look C17 vẫn chọn được và đổi tên trong SCP.
- [ ] Nhấn `INFO` ngay trên thanh tab: hiện tại mọi tab đều ra help của Menu chụp 1 (đã biết, chưa sửa).
- [ ] Gửi lại SHA-256 của `E1259999.BIN` đã chép vào thẻ (phải là `051750d2…6236`) và danh sách mục menu còn khó dùng (cho phase 05).
