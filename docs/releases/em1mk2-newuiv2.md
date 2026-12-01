# Cài và thử newUiv2

`newUiv2` là gói thử Caduceus v0.4c17 với menu ngang tiếng Việt dành cho **Olympus OM-D E-M1 Mark II đang ở firmware 3.7**. Bản này khôi phục bố cục SCP gốc, hiện trợ giúp INFO cho các mục menu và dùng nét font của máy cho chữ có dấu. Các thay đổi đã được kiểm tra trên OM-Emu và đang chờ thử lại trên thân máy.

## Tải và dựng gói

1. Mở lượt chạy thành công trên GitHub Actions và tải artifact dành cho máy tính của anh.

   | Hệ điều hành | Lượt dựng | ZIP bên trong artifact | Tệp để mở |
   | --- | --- | --- | --- |
   | Windows x64 | [newUiv2 cho Windows](https://github.com/xtruong88/caduceus-em1ii/actions/workflows/build-newuiv2-windows.yml) | `caduceus-em1ii-newUiv2-windows-x64.zip` | `caduceus-em1ii-newUiv2.exe` |
   | macOS Apple Silicon | [newUiv2 cho macOS](https://github.com/xtruong88/caduceus-em1ii/actions/workflows/build-newui-macos.yml) | `caduceus-em1ii-newUiv2-macos-arm64.zip` | `Install Caduceus newUiv2.command` |

2. Giải nén artifact GitHub, rồi đối chiếu SHA-256 của ZIP bộ cài với `SHA256SUMS`. Trên Windows, dùng `Get-FileHash -Algorithm SHA256 .\caduceus-em1ii-newUiv2-windows-x64.zip`. Trên macOS, dùng `shasum -a 256 -c SHA256SUMS`.
3. Giải nén ZIP bộ cài vào một thư mục riêng có quyền ghi. Mở tệp tương ứng trong bảng. Bản Mac có sẵn Python arm64. Nếu macOS yêu cầu xác nhận, làm theo [hướng dẫn của Apple](https://support.apple.com/vi-vn/102445) sau khi kiểm SHA-256.
4. Nếu có `db.firmware.0.4.7.exe`, đặt tệp cạnh bộ cài. Chương trình sẽ xin phép tải nếu chưa tìm thấy tệp này. Khi được hỏi, đọc và chấp nhận giấy phép OM để tải firmware 3.7 gốc. Trình cài xác minh các đầu vào rồi dựng `out/em1mk2-newUiv2/` trên máy tính.
5. Cắm thẻ SD đã dùng trong máy ảnh, chọn đúng thẻ rồi xác nhận để chép `DCOLYMP/` và `EM1MOD/`. Giữ lại thư mục `out/em1mk2-newUiv2/` để có tệp khôi phục firmware gốc.

Firmware thử `DCOLYMP/E1259999.BIN` có SHA-256 `051750d2cb145929888dac7fd20905a2150d05cd5d024afbf2daddb7458c6236`.

## Nạp và thử trên E-M1 II

1. Sao lưu ảnh trên thẻ và cài đặt máy ảnh, rồi sạc đầy pin. Kiểm tra thẻ chỉ có tệp cập nhật dự kiến trong `DCOLYMP/`.
2. Tắt máy, lắp thẻ vào **khe 1**, giữ **OK** rồi bật máy. Trong lúc đèn sáng liên tục, để máy bật và giữ nguyên pin, thẻ. Khi đèn nháy đều, tắt máy, xoá `DCOLYMP/E1259999.BIN` trên thẻ, rồi bật lại.
3. Chọn **Tiếng Việt**. Kiểm tra INFO trên các mục menu, chữ tiếng Việt, di chuyển qua các ô SCP, mở WB / Chế độ màu / Color Creator từ SCP, đổi tab trên LCD và EVF, rồi tắt bật lại để kiểm tra ngôn ngữ. Gửi kết quả kèm SHA-256 của tệp đã chép lên thẻ.

INFO trên thanh tab hiện dùng trợ giúp của Menu chụp 1. Các bộ chọn sâu trong SCP, lưu ngôn ngữ và thao tác nạp/khôi phục firmware cần xác nhận trên thân máy.

## Khôi phục firmware gốc

Chép `out/em1mk2-newUiv2/restore/E1259999.BIN` vào `DCOLYMP/` trên thẻ rồi giữ **OK** và bật máy như ở bước nạp. Sau khi máy về 3.7, có thể [nạp lại v0.4c17 với menu gốc](https://github.com/xtruong88/caduceus-em1ii/releases/tag/em1mk2-v0.4c17) nếu cần.

Bản New UI đầu tiên có đường tải riêng tại [release New UI ban đầu](https://github.com/xtruong88/caduceus-em1ii/releases/tag/em1mk2-newui-v0.4c17-vi).
