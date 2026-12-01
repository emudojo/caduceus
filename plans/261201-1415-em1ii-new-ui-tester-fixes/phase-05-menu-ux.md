---
phase: 5
title: "Điểm menu cụ thể"
status: pending
priority: P2
effort: "3h"
dependencies: [1]
---

# Phase 05: Menu

## Phạm vi
Cấu trúc 8 tab / 40 trang là của DB và nằm ngoài phạm vi. Phase này chỉ sửa điểm cụ thể tester chỉ ra.

## Việc cần làm
1. Xin tester danh sách mục khó hiểu hoặc khó tìm, kèm ảnh.
2. Rà tiêu đề trang dài chạm vạch tab (ảnh tester: `1. Cài đặt cơ bản / Chất lượng ảnh`). Rút gọn trong `VI_PAGE_TITLES` (`tools/omdem1mk2_new_ui.py`) nếu tràn.
3. Lập bảng thuật ngữ (SCP, WB, Chế độ màu, Lấy nét, …) và kiểm `tools/omdem1mk2-vi.json` dùng nhất quán.
4. Chạy lại `new-ui-pages` LCD và EVF.

## Đạt khi
- [ ] Mọi điểm tester nêu đã sửa hoặc ghi lý do không sửa.
- [ ] Không tiêu đề nào chạm vạch tab trên LCD và EVF.
