# Phase 03 — Review và xác minh

- So sánh stock, C17, DB New UI và bản kết hợp trong kiểm tra vùng nạp và giả lập khởi động. Xem code mới, lệnh gọi, con trỏ và dữ liệu của các màn hình mà hai mod cùng ảnh hưởng.
- Chạy các harness cho SCP, Color Creator, SD looks, AF, aspect và patch cố định. Một harness chạy trực tiếp hàm cũ chỉ chứng minh hàm còn chạy, nên kiểm thêm đường đi từ menu, SCP hoặc nút/dial tới hàm đó.
- Review độc lập đầu vào sai, lỗi một phần, trường hợp xung đột và tác động đến release C17. Nếu luồng chưa chứng minh được, ghi nhận cụ thể trước khi tạo bản thử lên máy.
- Trên E-M1 II, so sánh với C17 ở mở/thoát menu, xoay dial nhanh, OK/Back, chuyển màn LCD/EVF và quay về live view. Kiểm tra tiếp tên look, lựa chọn look trên SD, cả hai tỷ lệ ảnh, chụp ảnh và khả năng khôi phục firmware gốc. Đo từ thao tác đến lúc khung hình ổn định để phân biệt độ trễ với giảm số thao tác điều hướng.

## Kết quả offline ngày 2026-11-30

- Kiểm tra vùng nạp đạt. Giả lập khởi động thấy bản kết hợp giữ phần nạp mở rộng S1 của C17 và S5 của DB. Các vùng đích không chồng lấn, thời hạn watchdog giữ nguyên. Bộ quét có 155 từ căn hàng trông giống địa chỉ vào phần S5 mới được nạp, giống bản DB riêng. Kết quả quét chưa xác định từ nào thực sự là con trỏ được đọc khi chạy.
- Color Creator, SD loader, aspect, AF (768 lượt, 0 lệch), giới hạn video, focus stacking, kiểm tra opcode của mã C17 và các harness SCP đều đạt. Bước bitmap SCP đối chiếu trực tiếp với stream và kích thước niêm phong trong manifest C17 bằng `--reference`. 12 bài kiểm tra release và các trường hợp từ chối asset sai hoặc thư mục đích có sẵn cũng đạt.
- Ba nhánh New UI đổi bảng đối tượng cho các mục 99–105. Giả lập 24 lượt trên C17 và bản kết hợp ở hai biên 98/99 và 105/106 cho đúng bảng cũ hoặc mới và quay về lệnh gốc. Kiểm tra này và các harness C17 chưa chạy một phiên điều hướng menu/SCP hoàn chỉnh.
- Trace độc lập thấy đường chọn Picture Mode 111/21 vẫn gọi group 18, key `0x13a9`; bản kết hợp giữ mục Create của C17 ở key này. Hai callback của view SCP cũ vẫn đi qua hàm vẽ chứa lệnh gọi đổi tên look của C17. Giả lập cả bốn sự kiện `0x9004`–`0x9007` trong trình xử lý New UI cho group 18 đều đi đến nhánh trả về luồng gốc. Chưa xác nhận đường kích hoạt SCP mới trên máy sẽ tạo đúng view đó và cho phép toàn bộ thao tác nút/dial.
- Review độc lập kiểm tra byte nguồn và cách công bố manifest. Công cụ đọc và xác minh cùng một bản sao dữ liệu, giữ chỗ thư mục đích bằng `mkdir`, sau đó công bố cặp manifest bằng một lần đổi tên thư mục con. Nếu quá trình dừng đột ngột lúc giữ chỗ, cặp manifest vẫn nguyên vẹn hoặc chưa xuất hiện, nhưng có thể cần chọn thư mục đầu ra khác.

## Menu và SCP trong OM-Emu trên Windows

- [OM-Emu](https://github.com/flatpanda/om-emu) `c28f641` dùng firmware stock E125 3.7 đã kiểm tra digest. Bản sao trong `out/om-emu` có hai chỉnh sửa chuyển URL `file:` sang đường dẫn Windows để CLI chạy được. `session.mjs --main` đọc main code từ gói đã đóng và dùng tài nguyên stock. Patch kết hợp chỉ sửa thành phần main.
- Phiên LCD so sánh C17 với C17 + New UI bằng cùng thao tác `MENU`, `RIGHT`, `MENU`, `OK`. Hai phiên mở menu, đổi mục được tô sáng, thoát menu và mở SCP. Ảnh bản kết hợp cho thấy menu tám tab ngang và SCP 4×6. Phiên EVF của bản kết hợp cũng qua các bước đó. Ảnh ở `out/om-emu-e125-session-c17/`, `out/om-emu-e125-session-new-ui/` và `out/om-emu-e125-verify-evf/`.
- Hai lệnh dial được nhận nhưng ảnh menu không đổi ở trạng thái đã thử. Nhấn `OK` trên Face Priority trong SCP làm OM-Emu dừng tại `0x60e5774e` với stock, C17, DB riêng và bản kết hợp. Vì vậy bài test này chưa xác nhận thao tác sâu trong SCP và chưa cô lập được hành vi trên máy thật. `--loaded on` và `--sec-ready` chưa được OM-Emu hỗ trợ cho E125. Các kết quả giả lập trình nạp MN103 ở phần trên vẫn áp dụng độc lập.
