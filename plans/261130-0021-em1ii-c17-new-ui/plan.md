---
title: "New UI trên nền Caduceus E-M1 II v0.4c17"
status: in-progress
created: 2026-11-30
---

# New UI trên nền Caduceus E-M1 II v0.4c17

Dùng patch E-M1 II 3.7 của db firmware v0.4.7 để thử menu ngang kiểu OM trên máy. C17 được ghi nhận chạy được trên máy. Bản kết hợp cần kiểm tra riêng vì New UI cũng thay đổi SCP và điều khiển.

| Phase | Kết quả | Trạng thái |
|---|---|---|
| [01](phase-01-trace.md) | Xác định cùng firmware gốc và kiểm tra vùng ghi | Hoàn thành |
| [02](phase-02-build-candidate.md) | Tạo bản kiểm thử cục bộ với New UI và C17 | Hoàn thành |
| [03](phase-03-verify.md) | Review, chạy giả lập và xác nhận trên máy | Đã kiểm offline, chờ máy thật |
| [04](phase-04-vietnamese-review.md) | Rà bản tiếng Việt và chụp đối chiếu | Chưa đạt điều kiện thử máy thật |

Bản ứng viên dùng asset do DB phát hành và stock 3.7 khớp SHA-256 của C17. [DB v0.4.7](https://github.com/azqeurio/om-c-firmware/releases/tag/dbv0.4.7) · [Mô tả và trạng thái kiểm tra New UI](https://db-firmware-support.vercel.app/en)

Chấp nhận khi bản kết hợp giữ được thao tác và tính năng C17, chạy qua kiểm tra luồng khởi động, mở menu và SCP, và chuyển được giữa các màn hình chính. Đánh giá độ mượt dựa trên thử nghiệm A/B trên E-M1 II thật.

Bản tiếng Việt dùng bảng 2.072 chuỗi trong `tools/omdem1mk2-vi.json` và slot Bulgaria. Lượt rà 2026-11-30 sửa 178 mục, kiểm tra glyph và biểu tượng, rồi chụp 50 cặp ảnh trong OM-Emu. Còn vướng chuyển tab New UI và nhãn trong hộp chọn ngôn ngữ. Xem kết quả và cách tái tạo trong [lượt rà tiếng Việt](phase-04-vietnamese-review.md).

Gói kiểm thử và gói khôi phục ở `out/em1ii-c17-new-ui-candidate/`. OM-Emu E125 đã hiển thị menu ngang và SCP trên LCD lẫn EVF giả lập. Một số hộp thoại SCP gặp lỗi giả lập ngay cả với stock. Chưa đo được độ trễ trên E-M1 II thật.
