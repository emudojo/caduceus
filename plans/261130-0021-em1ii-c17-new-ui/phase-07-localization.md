# Hoàn thiện tiếng Việt và kiểm lại trên OM-Emu E125

Ngày 2026-11-30. Gói C17 + DB New UI tiếng Việt đã qua lượt kiểm tra giao diện trên OM-Emu. Thân máy E-M1 II vẫn đang chờ thử.

- Tiêu đề 40 trang dùng bảng UTF-16 khi firmware đang dùng bộ chuỗi tiếng Việt. Phần mã thêm nằm trong vùng `0x60BEB4A0–0x60BEC186` của section New UI đã nạp. Khi chọn ngôn ngữ khác, firmware dùng lại vòng chép tiêu đề của DB.
- Chân hộp chọn ngôn ngữ gốc lấy hai ảnh ở OSD record 0 theo ngôn ngữ được tô sáng. Hai ảnh tiếng Bulgaria đã vẽ lại thành `Quay lại` và `Đặt`, giữ nguyên hình phím `MENU` và `OK`. Hộp chọn của New UI dùng hình phím riêng.
- `ModeCài đặt` dùng ảnh biểu tượng điểm AF có sẵn chữ `Mode`. Nhãn tiếng Việt dùng biểu tượng điểm AF và dòng `Cài đặt chế độ điểm AF`. Ba nhãn ở trang Kiểu chụp có thêm khoảng cách giữa biểu tượng và chữ. Hai nhãn `Đặt gốc` và `Cài đặt riêng` cùng trang điểm AF cũng có khoảng cách này, nhờ các mục đầy đủ `@A0A8@Set Home` và `@A0A8@Custom Settings` trong bảng dịch.

## Kết quả

| Ca thử | Kết quả |
|---|---|
| Menu trên LCD và EVF | Qua đủ 8 tab theo hai hướng, vòng xoay phụ đổi tab và vòng xoay chính đi đủ 40 trang rồi quay về trang đầu. Ảnh đối chiếu có 106 cặp LCD và 67 cặp EVF. Không có lỗi vẽ OSD trong log các phiên đạt. |
| Tiếng Anh trên gói song ngữ | 120 ảnh điều hướng khớp từng byte với gói New UI tiếng Anh, gồm 60 ảnh LCD và 60 ảnh EVF. |
| Chọn lại ngôn ngữ | Chọn từ `Türkçe` sang `Tiếng Việt` bằng phím trên gói đã đóng. Menu mở lại với tiêu đề tiếng Việt và firmware báo giá trị 30 cho mục ngôn ngữ. OM-Emu từ chối bật `--nvram` cho E125 vì thiếu ánh xạ lệnh gửi ghi flash. |
| WB và Chế độ màu trong SCP | Tô sáng được cả hai mục. Cả bốn lần mở bộ chọn trên stock và bản vá đều dừng tại `0x60e5774e` với `fault=3`. |
| Trình dựng | 12 unittest đạt. Kiểm tra vùng nạp đạt. `caduceus.py verify` xác nhận ba tệp trong gói thử. |

## Chạy lại trên Windows

Checkout OM-Emu ở `out/om-emu` dùng Node 22, commit `c28f641`, hai block stock E125 3.7 và bản sửa đường dẫn Windows cùng vòng xoay E125 đã dùng trong lượt trước. Diff lưu ở `out/e125-vi-localization/om-emu-windows.patch`. Gói đóng và log kiểm thử nằm dưới `out/e125-vi-localization/`.

```powershell
node out/om-emu/emu/bin/play.mjs --model E125 `
  --main out/e125-vi-localization/camera-test/DCOLYMP/E1259999.BIN `
  --lang bg --nvram off

python tools/omdem1mk2_new_ui.py out/dbv0.4.7-reference/db.firmware.0.4.7.exe `
  --stock stock_firmware/OLY_E_125_3700_0000_0000.BIN `
  --vietnamese-font out/wsl-test-deps/deps/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf `
  --emulator-images --out out/e125-vi-rebuild

python tools/omdem1mk2-vi-qa.py --emulator out/om-emu `
  --images out/e125-vi-rebuild/manifests --out out/e125-vi-rebuild/screens-lcd
python tools/omdem1mk2-vi-qa.py --emulator out/om-emu `
  --images out/e125-vi-rebuild/manifests --out out/e125-vi-rebuild/screens-evf `
  --device evf --case new-ui-tabs --case new-ui-pages --case new-ui-language --case new-ui-aspect-scp

python caduceus.py verify out/e125-vi-localization/camera-test
```

Gói `camera-test/DCOLYMP/E1259999.BIN` có SHA-256 `59330b4fd9bd78b1962a2e8eadeabfc5c84bee74eb7daa68b2c73a6a87afe291`. File trong `restore/` khớp từng byte với stock E125 3.7. Lượt thử thân máy gồm đổi tab và trang trên LCD/EVF, mở hai bộ chọn từ SCP và chọn lại tiếng Việt rồi tắt bật máy để kiểm tra lưu cài đặt. [Quy trình thử trên thân máy](phase-06-camera-test-build.md#tệp-dùng-cho-lượt-thử)

## Gói thử sau khi sửa khoảng cách

Gói mới ở `out/e125-vi-af-spacing/camera-test/`. Trình dựng áp manifest `c17-new-ui-vi.edits.json` lên stock E125 3.7 và xác thực 364 mục chỉnh sửa trên gói năm thành phần. [SHA256SUMS](../../out/e125-vi-af-spacing/camera-test/SHA256SUMS)

| Tệp | SHA-256 | Đối chiếu |
|---|---|---|
| `DCOLYMP/E1259999.BIN` | `29fe1c1cad1ba4f7ca600264abb36dbec47de7bd27d43bab144c92d935bd37c7` | Khớp từng byte với `manifests/c17-new-ui-vi.pkg.bin`. |
| `EM1MOD/LOOKS.BIN` | `6765bc85613ff3d215c93499fb83f958df22e9b56babd6673076c9f71ca59d68` | Khớp checksum của C17. |
| `restore/E1259999.BIN` | `691a8a8e90af75b3848b70856a3a49ef24d72394cdfd2766fa37bdfe6325de70` | Khớp từng byte với `stock_firmware/OLY_E_125_3700_0000_0000.BIN`. |

`python caduceus.py verify` xác nhận cả ba tệp theo `SHA256SUMS` cục bộ. `python -m unittest tools/test_caduceus_releases.py` đạt 12/12. [Log verify](../../out/e125-vi-af-spacing/camera-test-verify.log) · [Log unittest](../../out/e125-vi-af-spacing/camera-test-unittest.log)

| Ca OM-Emu | Kết quả trên mỗi màn hình LCD và EVF |
|---|---|
| `new-ui-tabs` | 19 cặp ảnh Anh–Việt, qua tám tab theo hai chiều, quay vòng và đổi tab bằng vòng xoay phụ. |
| `new-ui-pages` | 41 cặp ảnh, qua 40 trang rồi quay về trang đầu. Trang 17 hiện khoảng cách sau biểu tượng AF ở cả hai nhãn `Đặt gốc` và `Cài đặt riêng`. |
| `new-ui-language` | Hai cặp ảnh, gồm dòng ngôn ngữ và hộp chọn có mục `Tiếng Việt`. |

Tổng cộng 12/12 phiên đạt, không có lỗi vẽ OSD. Phiên đối chứng nạp trực tiếp `DCOLYMP/E1259999.BIN` cho ảnh trang AF trùng từng điểm ảnh với lượt chạy manifest trên cả hai màn hình. Với cùng thao tác phím và vòng xoay, stock hiển thị menu khác. [Ảnh và log LCD](../../out/e125-vi-af-spacing/camera-qa/lcd/captures.csv) · [Ảnh và log EVF](../../out/e125-vi-af-spacing/camera-qa/evf/captures.csv) · [Đối chứng gói và stock](../../out/e125-vi-af-spacing/camera-qa/control/)

Manifest mới còn chứa sửa đổi ở nhánh trở về từ menu con. OM-Emu xác nhận hook nằm ở ô `0x61220da4` và lệnh nhảy tại `0x60bc8a94` tới `0x60e3fe88`, cùng đích với ô gốc trên stock. Lượt mở rồi thoát hộp chọn ngôn ngữ chạy thành công trên LCD và EVF, nhưng trace của lượt đó chưa ghi nhận lần gọi hook này qua phím. [Log đối chiếu nhánh](../../out/e125-vi-af-spacing/camera-qa/control/submenu-branch/) · [Trace qua phím](../../out/e125-vi-af-spacing/camera-qa/control/submenu-hook/)

### Trace ô bảng hàm của hook menu con

Theo dõi lệnh đọc trên cả bảng hàm `0x61220d64` (0x80 byte). Khi firmware gọi phương thức, thanh ghi `a1` bằng `0x61220d64`, khớp với cơ sở bảng hàm đã dùng để sửa ba phép so.

| Ca | Ô `+0x40` (`0x61220da4`) | Ô `+0x44` (`0x61220da8`) | Hook `0x60bc8a89` |
|---|---|---|---|
| Stock, mở menu, vào menu con, thoát | 0 lần đọc | Đọc mỗi lần mở menu, `OK` và `MENU`, gọi từ `0x60e3a687` | — |
| Gói hiện tại, cùng thao tác | 0 lần đọc | Đọc như stock, giá trị gốc `0x60e3fe93` | 0 lần |
| Gói hiện tại và stock, 47 bước gồm `info`, `s1`, `play`, `delete`, joystick, hai dial, SCP | 0 lần đọc | Stock đọc 3 lần | 0 lần |
| Gói hiện tại, trả hook về ô DB chọn trong RAM | — | Hook chạy 10 lần, 4 lần chuyển tiếp về `0x60e3fe93` | 10 lần |

Khi hook nằm ở ô `+0x44` như bản DB gốc, `MENU` trong menu con "Reset / Custom Modes" lại mở sâu vào "Reset Scope", rồi kẹt ở đó và không thoát ra màn hình chụp. Gói hiện tại quay về trang New UI, vào lại menu con bằng phím phải, và thoát bằng hai lần `MENU`. [Ảnh so sánh](../../out/e125-vi-af-spacing/camera-qa/control/submenu-slot/menu-return-compare.png) · [Log](../../out/e125-vi-af-spacing/camera-qa/control/submenu-slot/)

Kết luận: không được trả hook về ô `0x61220da8`. Ở ô `0x61220da4`, hook không được gọi trong mọi luồng đã giả lập, kể cả trên stock. Đường mã của hook vì vậy **chưa được giả lập**. Nếu firmware gọi ô này trong một luồng chưa thử, hook sẽ chuyển tiếp về đúng hàm gốc `0x60e3fe88`.

OM-Emu nạp mã chính và phần tài nguyên OSD cần cho menu. Lượt này còn để thân máy kiểm tra ghi và khôi phục firmware, lưu ngôn ngữ sau khi tắt bật, và mở sâu bộ chọn WB và Chế độ màu từ SCP.
