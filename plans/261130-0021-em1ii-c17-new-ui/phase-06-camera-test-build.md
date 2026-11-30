# Bản thử E‑M1 II C17 + New UI tiếng Việt

Bản `v0.4c17-new-ui-vi-test` dành cho E‑M1 II dùng stock 3.7. Đã xác minh điều hướng trên gói firmware hoàn chỉnh trong OM-Emu. Bước tiếp theo là thử trên thân máy.

## Thay đổi

Trình dựng xác thực asset DB v0.4.7, kiểm tra đủ ba lệnh so sánh trong phần mã New UI, rồi thay giá trị `0x61220d68` bằng con trỏ `0x61220d64` mà firmware gốc dùng. So sánh manifest trước và sau xác nhận đúng ba byte khác ở `0x60bcbaf8`, `0x60bcbb2f` và `0x60bcbbae` trong main. Đã thử đầu vào có toán hạng sai và trình dựng từ chối. Gói tiếng Việt dùng phần OSD đã rà, gồm ảnh `Tiếng Việt` trong hộp chọn ngôn ngữ. [Nguyên nhân và trace ban đầu](phase-05-trace-new-ui-redraw.md) · [Ghi chú phần dịch](phase-04-vietnamese-review.md)

## Kiểm tra gói đã đóng

| Ca thử | Kết quả |
|---|---|
| Tab New UI | Phím trái/phải đi hết tám tab theo hai chiều và quay vòng. Đã chạy tiếng Anh và Việt trên LCD và EVF. Vòng xoay phụ chuyển tab. |
| Trang New UI | Vòng xoay chính đi hết 40 trang và quay về trang đầu trên cả hai màn hình. Đã xem cặp Anh–Việt của 40 trang LCD, gồm các trang bảy dòng, nhãn đứng cạnh giá trị và nhãn có biểu tượng. |
| Hộp thoại | Cảnh báo định dạng, mức đặt lại và thông báo thiếu thẻ hiển thị. Đã mở và đổi một nấc tỉ lệ ảnh. Cảnh báo định dạng chạy trên thẻ ảo và thoát bằng `MENU`. |
| SCP | Mở được SCP 4×6 và chuyển tới mục chế độ màu. Khi nhấn `OK` để mở sâu vào bộ chọn Chế độ màu hoặc WB, OM-Emu dừng tại `0x60e5774e`. Ca đối chứng cùng mục trên firmware gốc cũng dừng ở đó. Trace stock thấy con trỏ bảng hàm của đối tượng đang bằng `1` tại lệnh đọc. Luồng bộ chọn vẫn cần kiểm tra trên thân máy. |
| Trace đổi tab | Gói tiếng Việt nạp qua `--main`, chạy bằng phím. `RIGHT` và `LEFT` đi qua cả hàm chuyển tab `0x60bcba8d` lẫn hàm vẽ tiêu đề `0x60bc98b8`. |
| Kiểm tra trình dựng | 12/12 unittest đạt. Kiểm tra vùng nạp và đích nhảy đạt. Gói có cùng năm thành phần với stock 3.7. |

Kết quả chụp gồm 104 cặp ảnh LCD và 71 cặp ảnh EVF. Danh mục `captures.csv` và log của từng phiên nằm ở `out/e125-vi-tab-fix/screens-tft/` và `out/e125-vi-tab-fix/screens-evf/`. Log mở sâu SCP và trace đổi tab nằm trực tiếp trong `out/e125-vi-tab-fix/`.

Tiêu đề nhóm New UI vẫn là tiếng Anh. Chân hộp chọn ngôn ngữ còn `Назад` / `Настр.`. Một số nhãn ghép sẵn còn dính chữ, ví dụ `ModeCài đặt`. Các ảnh từng trang cho thấy tình trạng này để rà tiếp.

## Tệp dùng cho lượt thử

EXE cục bộ nằm ở `out/e125-vi-tab-fix/dist/caduceus-em1ii-new-ui-vi-test.exe`. Nó dùng manifest đã niêm phong để áp bản vá vào stock 3.7. Dữ liệu gói thử và EXE nằm trong `out/`.

| File | SHA-256 |
|---|---|
| `DCOLYMP/E1259999.BIN`, cũng là gói tiếng Việt đã chạy trên giả lập | `7edfc1cda72e0b481982f5d1b99dbbb263fba5e100f129226b4f31ebdfed1f27` |
| `restore/E1259999.BIN`, bằng từng byte với stock 3.7 | `691a8a8e90af75b3848b70856a3a49ef24d72394cdfd2766fa37bdfe6325de70` |
| `EM1MOD/LOOKS.BIN`, lấy từ C17 | `6765bc85613ff3d215c93499fb83f958df22e9b56babd6673076c9f71ca59d68` |

```powershell
$exe = 'out/e125-vi-tab-fix/dist/caduceus-em1ii-new-ui-vi-test.exe'
& $exe build --release v0.4c17-new-ui-vi-test `
  --stock stock_firmware/OLY_E_125_3700_0000_0000.BIN `
  --out out/em1ii-new-ui-vi-card
& $exe verify out/em1ii-new-ui-vi-card
```

Trong lượt thử thân máy, kiểm tra chuyển tab và trang trên LCD/EVF, vào bộ chọn WB và Chế độ màu từ SCP, chọn lại ngôn ngữ rồi tắt bật để kiểm tra lưu cài đặt. Giữ thư mục `restore` trên máy tính. [Hướng dẫn cập nhật E-M1 II](../../docs/huong-dan-firmware-em1-ii.md)
