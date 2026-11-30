# Giao Codex: đóng lại gói thử thân máy với bản dịch mới

Ngày 2026-11-30. Repo `D:\em1_ii\caduceus`, nhánh `docs/huong-dan-em1ii`. Đọc `AGENTS.md` trước.

## Bối cảnh

- Bản dịch tiếng Việt vừa sửa khoảng cách ở `@A0A8@Set Home` và `@A0A8@Custom Settings` trong `tools/omdem1mk2-vi.json`. [phase-07](phase-07-localization.md)
- Manifest mới đã dựng ở `out/e125-vi-af-spacing/manifests/` (`c17-new-ui-vi.edits.json`, `c17-new-ui-vi.pkg.bin`). Trang 17 trên LCD đã kiểm trong OM-Emu: 41/41 trang Anh và Việt đều đạt.
- Gói thử thân máy hiện có, `out/e125-vi-localization/camera-test/`, là bản cũ (`DCOLYMP/E1259999.BIN` SHA-256 `59330b4f…`). Bản này chưa có sửa đổi trên.

## Việc cần làm

1. Đóng gói thử mới vào `out/e125-vi-af-spacing/camera-test/`, cùng cấu trúc với gói cũ: `DCOLYMP/E1259999.BIN`, `EM1MOD/LOOKS.BIN`, `restore/E1259999.BIN`, `SHA256SUMS`. Xem cách gói cũ được dựng ở [phase-06](phase-06-camera-test-build.md) và [phase-07](phase-07-localization.md), cùng các file `tools/omdem1mk2_new_ui.py` và `caduceus.py`.
2. Xác nhận `DCOLYMP/E1259999.BIN` khớp từng byte với `out/e125-vi-af-spacing/manifests/c17-new-ui-vi.pkg.bin`, nếu đó là cùng một gói. Xác nhận `restore/E1259999.BIN` khớp từng byte với `stock_firmware/OLY_E_125_3700_0000_0000.BIN`. Xác nhận `LOOKS.BIN` có SHA-256 `6765bc85…`.
3. Chạy `python caduceus.py verify out/e125-vi-af-spacing/camera-test` và `python -m unittest tools/test_caduceus_releases.py`.
4. Chạy gói mới trên OM-Emu, cả LCD lẫn EVF, theo lệnh trong phase-07 (`tools/omdem1mk2-vi-qa.py`, các ca `new-ui-tabs`, `new-ui-pages`, `new-ui-language`). Lưu kết quả dưới `out/e125-vi-af-spacing/`.
5. Thêm mục "Gói thử sau khi sửa khoảng cách" vào cuối phase-07: SHA-256 mới, kết quả kiểm, và phần nào chưa kiểm được.

## Giới hạn

- Không commit, push hay sửa lịch sử git. Chỉ sửa `plans/261130-0021-em1ii-c17-new-ui/phase-07-localization.md` và ghi vào `out/`.
- Không sửa `tools/`, `external/` hay `stock_firmware/`. Nếu cần sửa code mới đóng được gói thì dừng lại và báo.
- Không ghi đè `out/e125-vi-localization/`.
- Cuối báo cáo ghi: `Status: DONE | DONE_WITH_CONCERNS | BLOCKED`, kèm một hai câu tóm tắt.
