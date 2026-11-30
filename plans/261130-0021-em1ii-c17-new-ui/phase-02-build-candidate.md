# Phase 02 — Tạo bản ứng viên kiểm thử

- Thêm một công cụ dành cho E-M1 II để đọc đúng patch New UI của DB v0.4.7 đã xác thực và kết hợp với manifest C17. Ràng buộc đúng mã máy, firmware gốc, dữ liệu gốc ở từng vùng ghi và không chồng lấn.
- Dùng trình đọc và đóng gói hiện có. Đầu ra cho bước này là manifest kiểm thử cục bộ trong `out/`, đủ để chạy các harness hiện có. Chỉ đóng gói thành file ứng viên ngoài danh sách release sau khi review dữ liệu và luồng nạp.
- Kiểm tra lại đầu vào khi tạo bản ứng viên để tránh vô tình dùng asset, stock hoặc đích khác. Giữ các file chứa dữ liệu firmware bên ngoài phần được Git theo dõi.

## Chạy lại trong repo

Đặt `db.firmware.0.4.7.exe` từ release v0.4.7 vào `out/dbv0.4.7-reference/`. Dùng đúng stock 3.7 của C17.

```text
python tools/omdem1mk2_new_ui.py out/dbv0.4.7-reference/db.firmware.0.4.7.exe --out out/em1ii-c17-new-ui-check
```

Hai manifest được công bố cùng lúc trong `out/em1ii-c17-new-ui-check/manifests/` sau khi kiểm tra gói kết hợp trong bộ nhớ. Khâu đóng gói kiểm thử dùng `tools/build_package.py` với `c17-new-ui.edits.json`.

## Kết quả

- Manifest đã review có 358 vùng ghi. Chạy lại công cụ cho cùng SHA-256 `c0b7dc1d10e8fe712fc2c6f61a3c88a7d30fe4ff3b60d86533bfc6e836b4a8a5`.
- `out/em1ii-c17-new-ui-candidate/patched.pkg.bin` khớp SHA-256 `0d464f9dfd60a8177fdc0dd3ad328b0cf1afe6f067833c65225100fbd5a93d29`. `restore-stock.pkg.bin` khớp từng byte stock 3.7. Hai file dùng tên gói kiểm thử để tránh được máy đọc như file cập nhật khi chép nhầm lên thẻ.
