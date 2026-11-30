# Rà bản tiếng Việt trên OM-Emu E125

Ngày 2026-11-30. Bản C17 + DB New UI tiếng Việt còn thiếu xác nhận chuyển đủ 8 tab. Các gói dưới đây dùng trong giả lập. Bước thử trên E-M1 II thật đang chờ kết quả đó.

## Đối chiếu hình ảnh

OM-Emu `c28f641` chạy 16 phiên LCD, thu 50 cặp ảnh và log. Các ảnh nằm trong `out/e125-vi-reviewed/screens/`. File `captures.csv` ghi đường dẫn và mã khung hình cho mỗi cặp, kể cả các lần thử trả về ảnh cũ.

| Luồng | Kết quả quan sát |
|---|---|
| Menu dọc gốc | Chuyển đủ 6 tab và xem 21 trang Tùy chỉnh từ A1 đến J2. Kiểm tra các trang 7 dòng, vế giá trị bên phải và biểu tượng xen trong tiêu đề hoặc tên mục. |
| Hộp thoại menu gốc | Đã thấy cảnh báo xóa tất cả khi chọn Có trong hộp Định dạng trên thẻ ảo. Đã thấy cả hai chiều vòng xoay kèm biểu tượng trong lời giải thích. |
| Menu ngang C17 + New UI | Tab đầu, hộp thoại tỉ lệ và lần đổi một nấc, SCP 4×6, tên mục chế độ màu, mức đặt lại và thông báo chưa có thẻ đều hiện chữ tiếng Việt. Thông báo thẻ chồng lên đồng hồ trên cả hai ngôn ngữ. |
| Điều hướng New UI | Các lần nhấn xuống chủ yếu giữ nguyên tiêu đề và nhãn của tab đầu. Cùng thao tác cho kết quả đó trên DB New UI riêng và C17 + New UI tiếng Anh. Thử lại ngày 2026-11-30 với `--settle 1500`, `wait:2000`, `up`, `left`, `right`, `main_dial` và `sub_dial`: trạng thái menu gốc vẫn đổi tab (lời giải thích tab của menu gốc đổi theo, cột giá trị đổi sang giá trị AF), còn thanh tab, tiêu đề và nhãn New UI không vẽ lại. Lỗi không do chụp sớm. DB v0.4.7 ghi New UI E-M1 II là "om-emu tested, hardware unverified". Mức đặt lại hiện được, còn xác nhận đặt lại không tiến thêm trong phiên đã chạy. |
| Chọn ngôn ngữ | Hộp chọn và hàng trạng thái vẽ tên ngôn ngữ bằng 34 ảnh vẽ sẵn trong bản ghi OSD 69, không dùng chuỗi. Bảng ảnh ở `0xA36197C4` trong RAM OM-Emu trỏ slot Bulgaria tới mô tả `0xA3AF6E3C`. Công cụ vẽ lại ảnh này thành `Tiếng Việt` (DejaVu Sans Condensed cỡ 25, 4 mức mực, 1.356/1.390 byte) tại chỗ. OM-Emu hiện `Tiếng Việt` ở cả hộp chọn và hàng trạng thái. Chân hộp chọn vẫn hiện `Назад`/`Настр.` theo ngôn ngữ đang tô sáng; chuỗi này không có trong RAM khi hộp chọn mở và chưa xác định nguồn. |

Tiêu đề tab New UI đang lấy từ chuỗi ASCII của bản DB. Chưa xác nhận các hộp thoại sâu trong SCP, chuyển ngôn ngữ trên thân máy, EVF với bộ font đã rà, hay hành vi ngoài các màn hình trên.

## Quyết định dịch

- Dùng `WB` cho nhãn ngắn và `cân bằng trắng` khi giải thích. Thống nhất `Cài đặt` và viết đủ `Thông tin`, `Phơi sáng`, `Hiển thị`.
- Sáu chuỗi `Fno. Shutter upper` thành `Tăng số f và tốc độ`. Chuỗi cùng ID trong firmware gốc tiếng Nhật giải thích đây là hướng làm tăng số f và tốc độ màn trập. Đã đọc được bản Việt cùng hai biểu tượng chiều xoay trong OM-Emu. [Hướng dẫn E-M1 Mark II, mục Dial Direction](https://download.omsystem.com/pages/inst/em1m2/manual_em1m2_ENU.pdf#page=113)
- Giữ `phóng to LV` cho chức năng phóng to vùng xem trực tiếp. Mục riêng `Close Up Mode` hiện dịch `Chế độ cận cảnh` và còn chờ ngữ cảnh hiển thị. [Hướng dẫn E-M1 Mark II, mục LV Close Up Settings](https://download.omsystem.com/pages/inst/em1m2/manual_em1m2_ENU.pdf#page=116)
- Giữ cách viết `tỉ` và `kĩ`. Đổi `Lens` thành `Ống kính`, `Fluorescent` thành `Đèn huỳnh quang`, và chế độ video `Flat` thành `Màu phẳng`. Kích cỡ raster 26 vẫn dùng ô font 40 pixel. Font dùng 36.947/37.376 byte. [Hướng dẫn E-M1 Mark II, mục Picture Mode](https://download.omsystem.com/pages/inst/em1m2/manual_em1m2_ENU.pdf#page=197)
- `out/e125-vi-reviewed/translation-review.csv` có 2.072 dòng, trong đó 178 mục đổi so với bản trước. 1.865 mục có nội dung khác nguồn. 207 mục giữ ký hiệu, tên hoặc chữ tiếng Anh. Đã đọc lại cả 3.384 chỉ mục văn bản trong gói cuối, đối chiếu mã biểu tượng và giải mã đủ 70 ký tự ngoài ASCII xuất hiện trong slot.

## Tái tạo để kiểm tiếp

Chạy từ gốc repo với firmware stock 3.7 khớp C17, asset DB v0.4.7 đã ghim và `DejaVuSansCondensed.ttf` có SHA-256 `8b4d7f13947aa922594024f078cc9e89e8aa1ae6172150cbfe83f234be4f8985`.

```text
python tools/omdem1mk2_new_ui.py <db-exe> --stock <stock-bin> --vietnamese-font <font-ttf> --emulator-images --out out/vi-review
python tools/omdem1mk2-vi-qa.py --emulator out/om-emu --images out/vi-review/manifests --out out/vi-review/screens
python tools/omdem1mk2_check_loaded.py out/vi-review/manifests/c17-new-ui-vi.edits.json
```

Bản chạy Windows dùng cùng tham số với lệnh Python đầu tiên. Chạy `--help` để xem tham số. Đầu ra `.pkg.bin` dùng với `session.mjs --main`. Gói `c17-new-ui-vi.pkg.bin` đã được đối chiếu có cùng main với bản C17 + New UI tiếng Anh. Chỉ thành phần OSD khác nhau. SHA-256 của gói tiếng Việt đã chụp là `e46164893ec0bb002113880ee53731ae57360c6e426a0550cfa477a8b063d044`. Sau khi thêm ảnh tên ngôn ngữ, `c17-new-ui-vi.pkg.bin` là `5d36726feb7045382d0f9b758636e14de74f2863d0abba72660b1ab1239b0379` và `stock-vi.pkg.bin` là `51daac91403518be66e70ec5579c7bf6a86cf0acdcc10170c3d0ded852cb6771`, ảnh ở `out/e125-vi-langname/screens/stock-language/`.
