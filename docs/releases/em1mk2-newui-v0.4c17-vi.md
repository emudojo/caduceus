**Bản tuỳ chọn: v0.4c17 + New UI tiếng Việt.** Bản EXE ở trang tải dành cho **Olympus OM-D E-M1 Mark II đang ở firmware 3.7** và chạy trên Windows 64 bit.
Bản chính vẫn là [v0.4c17](https://github.com/xtruong88/caduceus-em1ii/releases/tag/em1mk2-v0.4c17). Bản này dành cho
ai muốn thử menu ngang mới.

> **Tình trạng (01/12/2026).** Bản EXE ở trang tải là bản tester đã thử lần đầu. Mã nguồn đã sửa INFO trống, khôi phục
> SCP gốc và chỉnh font tiếng Việt. Các bản sửa đã kiểm trên OM-Emu và đang chờ thử lại trên thân máy.
> Đừng nạp v0.4c24 trở đi vì máy sẽ **lặp khởi động**.

Bản thử cho Mac chip M được dựng qua GitHub Actions. Xem [hướng dẫn macOS](../../README.vi.md#new-ui-trên-macos-apple-silicon).

**Có gì:** toàn bộ v0.4c17 (look / Color Creator, XPan 65:24 và 21:9, video 9 giờ, focus stacking), cộng menu ngang 8 tab,
40 trang của [db firmware v0.4.7](https://github.com/azqeurio/om-c-firmware/releases/tag/dbv0.4.7) (tác giả azqeurio).
Bản này sửa thêm phép so bảng hàm của DB cho E-M1 II, để chuyển tab vẽ lại tiêu đề, và dời hook menu con về đúng ô. Giao
diện tiếng Việt nằm ở ô ngôn ngữ Bulgaria. Chọn **Tiếng Việt** trong menu ngôn ngữ.

**Không chứa mã của db firmware.** `caduceus-em1ii-newui.exe` đọc bản vá New UI từ `db.firmware.0.4.7.exe` của chính bạn,
kiểm SHA-256, rồi dựng gói trên máy bạn. Chương trình chỉ đọc dữ liệu trong tệp đó, không chạy nó.

1. **Sao lưu** ảnh trên thẻ và cài đặt máy. Sạc đầy pin.
2. **Tải `caduceus-em1ii-newui.exe`** ở dưới, bỏ vào thư mục trống. Có sẵn `db.firmware.0.4.7.exe` thì đặt cạnh EXE.
   Nếu chưa có, chương trình hỏi rồi tự tải từ trang db firmware (khoảng 264 MB).
3. **Nhấp đúp** EXE. Windows cảnh báo thì chọn *More info → Run anyway*. Gõ `y` để tải tệp db firmware nếu được hỏi,
   gõ `yes` để đồng ý giấy phép OM. Cắm thẻ SD, gõ số của thẻ rồi gõ `y` để chép. **Giữ lại** thư mục `out`.
4. Tắt máy, lắp thẻ vào **khe 1**, **giữ OK rồi bật máy**. Đèn sáng liên tục là đang nạp: không tắt máy, không rút
   pin/thẻ. Đèn nháy đều là xong. Tắt máy, xoá `DCOLYMP/E1259999.BIN` trên thẻ, bật lại.
5. **Báo lại**: chuyển tab và trang trên LCD/EVF, mở WB và Chế độ màu từ SCP, chọn lại Tiếng Việt rồi tắt bật máy.

**Muốn quay về?** Chép `out/.../restore/E1259999.BIN` vào thư mục `DCOLYMP/` trên thẻ, giữ OK + bật máy để về firmware
gốc 3.7, rồi nạp lại [v0.4c17](https://github.com/xtruong88/caduceus-em1ii/releases/tag/em1mk2-v0.4c17) nếu muốn.

SHA-256 của `DCOLYMP/E1259999.BIN` do **EXE lần đầu** dựng: `29fe1c1cad1ba4f7ca600264abb36dbec47de7bd27d43bab144c92d935bd37c7`.
EXE chỉ ghi file khi gói khớp mã này. Tệp `SHA256SUMS` ghi mã của EXE.

[Hướng dẫn đầy đủ](https://github.com/xtruong88/caduceus-em1ii/blob/main/docs/huong-dan-firmware-em1-ii.md)
