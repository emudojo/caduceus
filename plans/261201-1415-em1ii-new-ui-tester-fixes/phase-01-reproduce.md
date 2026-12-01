---
phase: 1
title: "Tái hiện lỗi trong OM-Emu"
status: completed
priority: P1
effort: "4h"
dependencies: []
---

# Phase 01: Tái hiện lỗi trong OM-Emu

## Mục tiêu
Mỗi lỗi tester báo phải có ca giả lập cho thấy lỗi, trước khi sửa. Mỗi ca chạy trên ba gói để biết lỗi nằm ở đâu.

| Gói | Tạo bằng | Cho biết |
|---|---|---|
| C17 stock UI tiếng Anh | release C17 | Đối chứng |
| `stock-vi.pkg.bin` (UI gốc + tiếng Việt) | `omdem1mk2_new_ui.py --emulator-images` | Lỗi do bản dịch / font |
| `c17-new-ui-vi.pkg.bin` | như trên | Lỗi do DB New UI |

## Việc cần làm
1. Xin tester SHA-256 của `E1259999.BIN` đã cài và đối chiếu với `out/e125-vi-af-spacing/camera-test/SHA256SUMS`. Nếu tester cài bản cũ hơn thì ghi lại trước khi chẩn đoán.
2. Thêm ca `info-help` vào `tools/omdem1mk2-vi-qa.py`: mở menu, chọn một mục ở 3 tab, nhấn `INFO`, chụp LCD và EVF. Chạy trên cả ba gói.
3. Thêm ca `scp-color`: mở SCP, đi qua mọi ô, chụp từng ô; mở Chế độ màu, WB, Color Creator nếu OM-Emu đi tới được. Ghi lại ô nào dừng ở `0x60e5774e`.
4. Ghi trace ghi/đọc font khi vẽ màn INFO: bảng glyph nào (`+0` hay `+4` trong record 35) và hàm vẽ trả gì khi gặp ký tự thiếu glyph.
5. Lưu ảnh và log dưới `out/e125-tester-repro/`, báo cáo ở `plans/reports/`.

## Tệp
- Sửa: `tools/omdem1mk2-vi-qa.py` (thêm ca)
- Có thể cần mở rộng fixture OM-Emu nếu đường SCP không chạy được; nếu vậy ghi rõ phần chưa giả lập.

## Đạt khi
- [ ] Ca `info-help` cho màn trống trên gói tiếng Việt và có chữ trên gói tiếng Anh, hoặc chứng minh OM-Emu không tái hiện được và ghi lý do.
- [ ] Biết lỗi INFO có trên `stock-vi` hay không (tách lỗi bản dịch khỏi New UI).
- [ ] Có ảnh SCP stock và New UI cạnh nhau.

## Kết quả (2026-12-01)

[Báo cáo tái hiện](../reports/repro-261201-1424-em1ii-new-ui-tester-issues.md)

- INFO trống: tái hiện được trên New UI cả tiếng Anh lẫn tiếng Việt, LCD và EVF; UI gốc tiếng Việt hiện help bình thường. Quét 40 trang: 204/227 vị trí trống, phần còn lại thường hiện help sai mục (help của Menu chụp 1). Lỗi do DB New UI, không do font.
- SCP: New UI vẽ lại vị trí ô nhưng thứ tự con trỏ vẫn theo máy gốc; WB / A±0 / G±0 tô chung một khối.
- Font: chữ có dấu mảnh, thấp và thưa hơn chữ gốc, có trên cả UI gốc.
- Ca mới trong `tools/omdem1mk2-vi-qa.py`: `stock-info`, `new-ui-info`, `stock-scp`, `new-ui-scp`.

## Rủi ro
OM-Emu E125 chưa vào sâu được bộ chọn trong SCP. Nếu không mở rộng được fixture trong thời gian hợp lý, ghi rõ và chuyển phần đó sang checklist thân máy.
