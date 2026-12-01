---
title: "Sửa các lỗi tester báo trên bản C17 + New UI tiếng Việt"
status: pending
created: 2026-12-01
branch: feat/em1ii-c17-look-installer
blocks: [261130-0021-em1ii-c17-new-ui]
---

# Sửa lỗi tester báo trên bản C17 + New UI tiếng Việt

Tester chạy EXE New UI trên E-M1 II và báo năm lỗi: màn INFO trống chữ, font tiếng Việt lệch, SCP rối, các trang chỉnh màu lộn xộn, menu chưa gọn. **Chưa đưa bản New UI tiếng Việt lên máy lần nữa cho tới khi xong phase 01–04.** Bản C17 chính (UI gốc) không bị ảnh hưởng và vẫn dùng được.

| Phase | Kết quả | Phụ thuộc | Trạng thái |
|---|---|---|---|
| [01](phase-01-reproduce.md) | Tái hiện từng lỗi trong OM-Emu, tách lỗi do bản dịch hay do DB New UI | — | Xong 2026-12-01 |
| [02](phase-02-info-help.md) | Màn INFO hiện đủ chữ tiếng Việt | 01 | Xong trên OM-Emu 2026-12-01 (227/227 vị trí có help); help thanh tab còn là của Menu chụp 1 |
| [03](phase-03-font.md) | Glyph tiếng Việt cùng nét, cùng cỡ với font gốc | 01 | Xong 2026-12-01 (OM-Emu, chủ repo đã duyệt) |
| [04](phase-04-scp.md) | Giữ menu ngang, SCP và trang chỉnh màu về bố cục gốc E-M1 II | 01 | Xong trên OM-Emu 2026-12-01: SCP trùng từng điểm ảnh với máy gốc, menu không đổi; bộ chọn sâu chờ thân máy |
| [05](phase-05-menu-ux.md) | Sửa các điểm menu cụ thể tester chỉ ra | 01 | Chờ |
| [06](phase-06-camera-package.md) | Gói thử mới, checklist thân máy | 02–05 | Gói `out/e125-tester-fixes/camera-test/` (`051750d2…`) đã kiểm trên OM-Emu 2026-12-01, chờ tester thử thân máy; EXE chưa dựng lại |

## Chẩn đoán (đã tái hiện trong OM-Emu, phase 01)

[Báo cáo tái hiện](../reports/repro-261201-1424-em1ii-new-ui-tester-issues.md)

- **INFO trống.** Lỗi của DB New UI, có cả ở bản tiếng Anh. Trên 40 trang, 204/227 vị trí ra màn trống; phần còn lại thường hiện help sai mục. UI gốc tiếng Việt hiện help bình thường.
- **Font lệch.** Ký tự ASCII lấy từ font gốc, ký tự có dấu vẽ bằng DejaVu Sans Condensed cỡ 26: mảnh, thấp và thưa hơn. Có trên cả UI gốc.
- **SCP rối.** New UI vẽ lưới mới nhưng phím mũi tên vẫn đi theo thứ tự ô gốc, nên con trỏ nhảy chéo màn hình; WB / A±0 / G±0 tô chung một khối. Manifest DB có 131 patch không nhãn và một cave 142 KB. Bộ chọn WB / Chế độ màu mở từ SCP vẫn dừng OM-Emu tại `0x60e5774e` trên cả stock.
- **Menu chưa gọn.** Cấu trúc 8 tab / 40 trang do DB đặt. Phạm vi sửa chỉ gồm điểm cụ thể (tiêu đề dài, nhãn cụt, dịch không nhất quán).

## Chấp nhận

- OM-Emu: INFO hiện chữ trên ít nhất 10 mục ở 3 tab, LCD và EVF. Bảng glyph render đối chiếu font gốc. SCP và các bộ chọn chỉnh màu khớp ảnh tester mong muốn.
- Mỗi phần đã giả lập và chưa giả lập được ghi rõ trong release notes theo `AGENTS.md`.
- Thân máy: tester xác nhận checklist ở phase 06.

## Câu hỏi mở

- Đã chốt 2026-12-01: giữ menu ngang, SCP gốc. Nếu không tách được patch SCP thì hỏi lại trước khi bỏ New UI. (phase 04)
- Tester cần gửi SHA-256 của EXE / `E1259999.BIN` đã cài, ảnh SCP và trang chỉnh màu, và danh sách mục menu cụ thể thấy khó dùng.
