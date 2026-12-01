---
phase: 4
title: "SCP và trang chỉnh màu"
status: completed
priority: P1
effort: "1-3d"
dependencies: [1]
---

# Phase 04: SCP và trang chỉnh màu

## Bối cảnh
DB New UI đổi SCP sang lưới 4×6 kiểu OM-1. Tester thấy rối, giống bản mod gốc của DB. Manifest DB (`em1iii-new-ui-patches.json`, target `em1ii-3.7`) có 131 patch không nhãn: một cave 142 490 byte ở `0xba77e0`, nhiều lệnh gọi 3 byte được chuyển hướng, cụm lớn quanh `0x11c2618–0x11cc8db`. Chưa biết patch nào thuộc menu, patch nào thuộc SCP.

## Quyết định (2026-12-01)
Chủ repo chọn **giữ menu ngang, trả SCP về bản gốc E-M1 II**. Dự phòng nếu không tách sạch được: bỏ New UI khỏi bản phát hành, chỉ phát hành C17 UI gốc tiếng Việt (`stock-vi`), sau khi hỏi lại chủ repo.

## Việc cần làm
1. Phân loại 131 patch bằng trace OM-Emu: ghi các hook trong cave chạy khi mở menu, khi mở SCP, khi đổi ô SCP. Gắn nhãn từng patch vào một bảng trong report.
2. Dựng biến thể `menu-only`: bỏ các patch chỉ thuộc SCP, giữ phần dùng chung. Builder kiểm lại số patch và byte đã chọn.
3. Chạy `scp-color`, `new-ui-tabs`, `new-ui-pages` trên biến thể; SCP phải khớp ảnh C17 stock UI từng điểm ảnh, menu ngang giữ nguyên.
4. Nếu không tách sạch được (patch dùng chung cả hai), dừng và báo lại trước khi chuyển sang phương án dự phòng.

## Tệp
- Sửa: `tools/omdem1mk2_new_ui.py` (tùy chọn bỏ nhóm patch SCP)
- Tạo: report phân loại patch ở `plans/reports/`

## Đạt khi
- [x] Mọi patch DB có nhãn menu / SCP / dùng chung, kèm bằng chứng trace (96 bản vá không thấy dùng ở menu hay SCP được giữ nguyên).
- [x] SCP biến thể khớp stock trong OM-Emu; bộ chọn WB / Chế độ màu ghi rõ là chưa giả lập được vì vẫn dừng ở `0x60e5774e`.

## Kết quả (2026-12-01)

### Phân loại bản vá
Theo dõi trên OM-Emu (bản C17 + New UI tiếng Anh) những bản vá DB nào được dùng khi mở menu (đổi tab, đổi trang, vào menu con) và khi mở SCP (đi qua các ô). Bản vá nằm trong code thì theo dõi theo PC, bản vá nằm trong dữ liệu thì theo dõi theo lần đọc. Không tính khối code lớn ở `0x60bc8800`.

| Nhóm | Số bản vá | Ví dụ |
|---|---|---|
| Chỉ SCP dùng | 5 | `0x6117b214`: con trỏ hàm vẽ SCP, đổi sang lưới 4×6 của DB ở `0x60bc99a0`. `0x611ed370`, `0x611ed76c`, `0x611ed7c0`, `0x611ed820`: bảng màu riêng của SCP |
| Chỉ menu dùng | 19 | Ba lệnh gọi trong code gốc, các bảng `0x610dc98c…0x610dd19c`, `0x611e4…` |
| Cả hai cùng dùng | 10 | `0x61060ae0` (bỏ đi thì hỏng menu), `0x611643d4`, các ô bảng màu `0x611e3…` |
| Không thấy dùng ở hai luồng trên | 96 | Giữ nguyên |

Bỏ 5 bản vá chỉ-SCP thì bố cục và thứ tự con trỏ về gốc, nhưng chữ tiêu đề và chữ ô đang chọn vẫn trắng. Thu hẹp tự động trên 125 bản vá nhỏ (bỏ hết rồi trả dần từng nhóm, mỗi lượt so SCP với C17 và menu với New UI) chỉ ra thêm 2 bản vá đổi số màu chữ trong code vẽ SCP. Trace theo PC không bắt được 2 bản vá này vì byte được sửa nằm giữa lệnh:
- `0x60e0e7fb`: số màu tiêu đề, 28 → 25.
- `0x60e10c7c`: số màu chữ ô đang chọn, 27 → 31.

### Sửa
`tools/omdem1mk2_new_ui.py` bỏ 7 bản vá SCP (5 bản vá vẽ và bảng màu, 2 bản vá số màu chữ) khỏi mọi bản C17 + New UI (`without_db_scp`). Mỗi bản vá được kiểm bằng SHA-256 phần byte DB ghi, nên một bản DB khác sẽ bị từ chối chứ không bị bỏ nhầm. `db-new-ui.edits.json` vẫn giữ đủ 131 bản vá của DB để đối chiếu.

### Kiểm
- `new-ui-scp` so với `stock-scp` (cùng thao tác `OK`, 12 lần phải, 2 lần xuống) trên LCD và EVF, tiếng Anh và tiếng Việt: 15/15 ảnh trùng từng điểm ảnh trong cả 4 tổ hợp. Bản tiếng Anh cũng trùng với C17 không có New UI.
- `new-ui-tabs`, `new-ui-pages`, `new-ui-info` trên LCD: ảnh trùng từng byte với bản chỉ có sửa INFO. `new-ui-language`, `new-ui-aspect-scp` đạt. Trên EVF, `new-ui-tabs` và `new-ui-info` đạt.
- `python -m unittest tools.test_caduceus_releases`: 14/14.
- Gói ở `out/e125-scp-stock/manifests/`. SHA-256 `c17-new-ui-vi.pkg.bin` là `051750d2…6236`, `c17-new-ui.pkg.bin` là `84241a2f…b32d`.

### Còn lại
- Bộ chọn sâu (WB, Chế độ màu, Color Creator) mở từ SCP vẫn dừng OM-Emu tại `0x60e5774e`, kể cả trên firmware gốc, nên **chưa giả lập được**. Phần này phải thử trên thân máy.

## Rủi ro
Patch trong cave dùng chung giữa menu và SCP; bỏ nhầm có thể treo máy khi mở SCP. Mọi biến thể phải qua OM-Emu và gói `restore/` phải khớp stock trước khi lên máy.
