# Phase 01 — Đối chiếu các thay đổi

- Dùng gói Windows của [db firmware v0.4.7](https://github.com/azqeurio/om-c-firmware/releases/tag/dbv0.4.7). SHA-256 khớp asset được công bố. Đọc mục dữ liệu New UI trong gói PyInstaller mà không chạy app.
- Đích `em1ii-3.7` dùng `OLY_E_125_3700_0000_0000.BIN`, cùng SHA-256 `691a8a8e…` với [bản C17](../../releases/em1mk2/v0.4c17/build.json). Cả 131 phạm vi ghi đều khớp stock và không giao với 227 phạm vi của C17. New UI ghi 145.607 byte trong main, trong đó 142.857 byte đổi giá trị, và thay đổi độ dài nạp một section.
- [Manifest C17](../../releases/em1mk2/v0.4c17/edits.json) cho thấy các điểm cần giữ gồm tên look trong SCP, thao tác nút và dial của Color Creator, điều khiển tỷ lệ 65:24 và 21:9. Phạm vi byte riêng biệt chưa chứng minh các luồng này vẫn gọi đúng hàm sau khi menu hoặc SCP đổi.
