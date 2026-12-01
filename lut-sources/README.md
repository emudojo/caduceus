# Nguồn màu cho gói 16 look E-M1 II C17

Sao chép `manifest.example.json` thành `manifest.json` khi tạo cấu hình lần đầu. Mọi đường dẫn của `file` và `ref` tính từ thư mục chứa manifest. Giữ LUT gốc, manifest cá nhân và tham số đã fit ở máy trong `lut-sources/` và `out/`.

## Fujifilm

1. Đọc điều khoản rồi tải `gfx-eterna-55-3d-lut-v110.zip` tại dòng **GFX ETERNA 55**, bản **1.10**. [Trang tải của Fujifilm](https://www.fujifilm-x.com/en-gb/support/download/lut/)
2. Giải nén vào `lut-sources/fuji/`, giữ thư mục `gfx-eterna-55-3d-lut-v110/` có sẵn trong ZIP. Ví dụ đường dẫn của mốc PROVIA là `lut-sources/fuji/gfx-eterna-55-3d-lut-v110/33Grid/F-Log2/FLog2_to_PROVIA_33grid_V.1.00.cube`.
3. Dùng bộ 33 điểm trong `33Grid/F-Log2/`. Manifest tham chiếu PROVIA trong cùng thư mục để fit chênh lệch của bảy look Fuji. Slot 1 dùng thông số màu trung tính của máy. [Phương pháp đo trong tài liệu Caduceus](../docs/FILM_SIMS.md#21-method-for-the-measured-lut-numbers)

## Kodak

| Look | File trong thư mục `lut-sources/` |
|---|---|
| Ektar 100 | `rawtherapee/Kodak Ektar 100.png` |
| Portra 400 | `rawtherapee/Kodak Portra 400 2.png` |
| Gold 200 | `t3mujinpack/t3mujinpack - Color Negative - Kodak Gold 200.png` |
| Kodachrome 64 | `rawtherapee/Kodak Kodachrome 64.png` |

Lấy ba ảnh RawTherapee từ `HaldCLUT/Color/Kodak/` trong ZIP chính thức. Bản Portra 400 là biến thể `2` chuẩn của bộ, còn Kodachrome 64 là bản tên gốc. Các PNG dùng sRGB và đi kèm README của bộ sưu tập ghi CC BY-SA 4.0. [RawPedia](https://rawpedia.pixls.us/film_simulation/), [bộ HaldCLUT của RawTherapee](https://rawtherapee.com/shared/HaldCLUT.zip)

Lấy Gold 200 từ bộ t3mujinpack của João Almeida. Tệp là HaldCLUT sRGB xuất từ Darktable, đi kèm giấy phép MIT. [Tệp Gold 200](https://github.com/t3mujinpack/t3mujinpack/blob/0b421f3e25209ed78253d1724a29cc6255c5e7fe/haldcluts/t3mujinpack%20-%20Color%20Negative%20-%20Kodak%20Gold%20200.png), [giấy phép](https://github.com/t3mujinpack/t3mujinpack/blob/0b421f3e25209ed78253d1724a29cc6255c5e7fe/LICENSE.txt)

Bốn HaldCLUT Kodak mô phỏng màu phim theo cách của tác giả.

## Nguồn còn thiếu

`GR Positive`, `GR Negative`, `L.ClassicNeo` và `Cinelike V2` đang dùng `fallback: "neutral"`. Bốn slot giữ màu như Provia và báo cáo build ghi **chưa có nguồn chuẩn**. Có thể thay bằng `cube-srgb` hoặc `hald` sau khi xác minh đúng Image Control hoặc Photo Style, đầu vào sRGB/Rec.709 và giấy phép sử dụng cá nhân.

Các slot có `file` dùng LUT khi file hiện diện. Nếu thiếu file hoặc `ref`, builder dùng tên look thư viện trong `fallback` và đánh dấu chưa có nguồn chuẩn. `whiteEv` đặt mức trắng đầu vào của F-Log2 theo EV trên xám 18%. `warmK` chỉnh lượng bù ấm vùng cam/vàng của C17.

## Tạo gói thẻ

Lệnh build gói chạy với Node 22 từ thư mục gốc của repo. Cài các gói của `webapp` bằng `npm ci --prefix webapp` trước.

```powershell
node --experimental-transform-types webapp/scripts/build-look-pack.ts lut-sources/manifest.json out/em1-look-pack
```

Mở `out/em1-look-pack/report.md` và `out/em1-look-pack/compare.html` để xem nguồn, mức sai số và các slot dự phòng trước khi thử `EM1MOD/LOOKS.BIN` trên máy.

Thêm `--smoothness 0.75` và chọn thư mục đầu ra riêng để tạo bản mượt. Trọng số này phạt bình phương chênh lệch giữa các vùng kề trên vòng Saturation, Hue và Lightness, kể cả cặp vùng cuối và đầu. Dùng cùng manifest cho hai lượt build để so ΔE và độ chênh trong hai `report.md`.

Dùng [công cụ chép look lên thẻ C17](../README.vi.md#chép-gói-look-lên-thẻ-c17) với file `EM1MOD/LOOKS.BIN` vừa tạo.
