# Tái hiện lỗi tester báo trên C17 + New UI (OM-Emu E125)

Ngày 2026-12-01. Gói lấy từ `out/e125-vi-af-spacing/manifests/`: stock (không `--main`), `stock-vi.pkg.bin`, `c17-new-ui.pkg.bin`, `c17-new-ui-vi.pkg.bin`. Ảnh và log ở `out/e125-tester-repro/`. Chỉ LCD (`tft`), `--nvram off`.

## Kết luận

| Lỗi tester báo | Tái hiện | Nguồn lỗi |
|---|---|---|
| INFO ra màn trống | Có, 204/227 vị trí trên 40 trang, cả bản New UI **tiếng Anh**; phần còn lại thường hiện help sai mục | DB New UI. Bản dịch không liên quan |
| Font tiếng Việt lệch | Có, ở cả UI gốc và New UI | Builder tiếng Việt (glyph DejaVu ghép với glyph gốc) |
| SCP loạn | Có, ở cả tiếng Anh | DB New UI: vẽ lại lưới nhưng giữ thứ tự con trỏ gốc |
| Trang chỉnh màu lộn xộn | Một phần: WB, A±0, G±0 tô sáng chung một khối; bộ chọn sâu chưa giả lập được | DB New UI |
| Menu chưa gọn | Chưa có mục cụ thể từ tester | — |

## INFO trống

- Trên `stock` và `stock-vi`, INFO hiện chữ ở mọi tab đã thử (ca `stock-info`; trên máy trống cài đặt, con trỏ bắt đầu ở cột tab nên ca này đi qua 6 tab).
- Trên New UI trang 1, cả tiếng Anh và tiếng Việt cho kết quả giống nhau:

| Mục | INFO |
|---|---|
| Reset / Custom Modes | Có chữ |
| ◀: Set (chất lượng ảnh) | Trống: khung help không vẽ, phần menu phía trên mục bị xóa |
| Image Aspect | Có chữ |
| Rec View | Trống |
| Shading Comp. | Trống |

- Bảng chuỗi gốc có sẵn help cho các mục bị trống, ví dụ chuỗi 465 (`Correct peripheral illumination…`, Bù tối góc) và 395/466 (chế độ ghi). Hai mục có chữ đều nằm trong Menu chụp 1 của máy gốc.
- Giả thuyết font ban đầu (thiếu glyph ở bảng `+0`) **bị loại**: `stock-vi` hiện help tiếng Việt đầy đủ.
- EVF (`qa-evf/new-ui-info/`) cho cùng kết quả, cả tiếng Anh lẫn tiếng Việt.

### Quét 40 trang (New UI tiếng Anh, LCD)

`sweep2/`: mỗi trang nhấn INFO trên 7 vị trí con trỏ (vị trí đầu là thanh tab), 4 phiên song song, cả 4 phiên đạt. Bỏ ảnh trùng do con trỏ quay vòng còn 227 màn:

| Kết quả | Số màn |
|---|---|
| Trống | 204 |
| Có khung help | 23, nhưng chỉ có 8 nội dung khác nhau |

Nhiều khung help **sai mục**. Ở tab Cài đặt (cờ lê), INFO hiện `Preliminary and basic shooting options.` (help của tab Menu chụp 1) và `Reset camera settings…` (help của mục Đặt lại). Tab My Menu cũng hiện help của Menu chụp 1. Kết luận cho phase 02: New UI tra help theo bảng của Menu chụp 1 gốc, bất kể tab và mục đang chọn. Vị trí nào không có trong bảng đó thì ra màn trống, vị trí có thì hiện help của mục khác. Ảnh mẫu: `sweep2/sample.png`.

Nhận diện tự động: màn help có khung gần đen (độ sáng < 12) trên 50 000 điểm ảnh trong vùng `(40,60)–(680,440)`; màn trống có 0 điểm như vậy.

## SCP

Ca `stock-scp` và `new-ui-scp`, cùng thao tác `OK`, 12 lần `RIGHT`, 2 lần `DOWN`.

- Thứ tự ô con trỏ đi qua giống hệt nhau trên hai bản: ISO → WB → A±0 → Chế độ màu → ISO …, rồi Flash → bù flash. Tên ô ở thanh trên cũng giống.
- Trên stock, các ô này nằm cạnh nhau theo hàng. Trên New UI chúng nằm ở chỗ khác: ISO ở góc phải trên, WB hàng 3 giữa, Chế độ màu hàng 3 trái, bù flash cột phải hàng 4. Phím phải làm con trỏ nhảy chéo màn hình.
- Ô `WB` và `A±0` của New UI tô sáng cùng một khối `WB Auto / A±0 / G±0`, nên nhấn phải ở WB không thấy con trỏ đổi.
- Mở sâu bộ chọn WB / Chế độ màu vẫn dừng ở `0x60e5774e` trên cả stock (phase 06–07 cũ). Phần này chưa giả lập được.

Ảnh: `scp/stock-scp-grid.png`, `scp/c17-new-ui-scp-grid.png`, `qa-tft/stock-scp/`, `qa-tft/new-ui-scp/`.

## Font

Ảnh phóng to `font-stock-ui-vi-zoom.png`: chữ có dấu (`ế ộ ỉ ệ ả ự ố`) mảnh hơn, x-height thấp hơn và khoảng cách rộng hơn chữ gốc. Lỗi có trên cả UI gốc, không riêng New UI.

## Công cụ

`tools/omdem1mk2-vi-qa.py` có thêm 4 ca: `stock-info`, `new-ui-info`, `stock-scp`, `new-ui-scp`. Lần chạy `out/e125-tester-repro/qa-tft/`: 8/8 phiên chụp đủ ảnh. Script chỉ kiểm phiên chạy và đủ ảnh, chưa tự đánh giá INFO trống.

EVF: 4 ca mới chạy ở `qa-evf/`, 8/8 phiên chụp đủ ảnh.

## Chưa làm

- Quét 40 trang chỉ chạy tiếng Anh trên LCD; tiếng Việt và EVF dùng ca 6 vị trí ở trang 1.
- Chưa có SHA-256 bản tester đã cài.
- Bộ chọn sâu trong SCP chưa giả lập được.

## Câu hỏi mở

- Tester cần gửi SHA-256 `E1259999.BIN`, ảnh SCP và danh sách mục menu khó dùng.
