# Báo cáo cá nhân · Day 23

- MSSV: 2A202603167
- Họ và tên: Trịnh Đức Mạnh
- Tên nhóm: BFTS (Level 2 · Lớp A)

## Phần việc và bằng chứng

1. **Hoàn thành `TODO-6` (Bài 2 mặt nạ dây an toàn) và phần `Tuỳ chọn OMS nâng cao` (dây/ghế trẻ) trong `src/kiem_cabin.py`**:
   - **`todo6_bai2_mat_na`**:
     - `thieu_mat_na` (mức `cao`): phát hiện `person` có `belt=fastened` nhưng không có mặt nạ `seatbelt` loại `part=diagonal` ở cùng ghế; tách nhiễu các ca có hai vai (pose 6, 7) không Visible (thuộc `belt_khong_can_cu`) và các ca đã có polygon `diagonal` nằm ngay trong bbox của người (do gán sai `seat`, thuộc `seat_theo_hong`).
     - `mat_na_phu_tay` (mức `cao`): vẽ toàn bộ polygon của từng annotation `seatbelt` ra ảnh nhị phân bằng `PIL.ImageDraw.polygon` + `numpy`, kiểm tra cổ tay (pose 10, 11) ở trạng thái Visible có rơi vào pixel mặt nạ `diagonal` hay không (hỗ trợ đúng mặt nạ đa polygon cắt né tay).
     - `mat_na_trung` (mức `cao`): tính tỉ lệ giao nhau trên diện tích mặt nạ nhỏ hơn giữa từng cặp mặt nạ trong cùng ảnh và gắn cờ khi `> 30%`.
   - **`tuychon_oms_nang_cao`** (tích hợp cùng `seat_theo_hong` của Nguyễn Thế Phách):
     - `belt_khong_can_cu` (mức `tb`): cờ `person` có `belt=fastened` khi có pose nhưng cả hai vai 6 và 7 đều không Visible (không đủ căn cứ nhìn thấy dây).
     - `ghe_tre_lech` (mức `tb`): cờ `person` có tâm bbox nằm trong box `child_seat` nhưng `seat` khác với `child_seat`.
     - `ghe_tre_khong_tre` (mức `thap`): cờ `child_seat` không có `person` `age=child` nào cùng `seat` hoặc nằm trong khung ghế để người kiểm mở ảnh phân biệt ghế trống hợp lệ hay bỏ sót nhãn trẻ.
   - Bổ sung bộ unit test `Bai2AndOmsAdvancedTest` trong `tests/test_qc.py` phủ đủ cả ca lỗi và ca đối chứng hợp lệ. Chạy `python -m unittest discover -s tests -p test_qc.py`: **17/17 test pass** (sau khi tích hợp với `DmsChecksTest` của Nguyễn Huy Vượng).

2. **Kiểm chứng trên lô luyện `luyen/CAB-L01` qua `src/cham_report.py`**:
   - Phần **OMS bắt buộc (Bài 1, 2, 4)** đạt **7/7 (100% recall, 0 cờ nhầm)**: riêng `TODO-6` bắt đúng `that_day_khong_mask` (`1/1`, ảnh 8 `ann=43`) và `mask_phu_tay` (`1/1`, ảnh 9 `ann=49;48`), không báo nhầm ca cắt 2 polygon né tay ở ảnh 11 (`ann=64`).
   - Phần **OMS nâng cao (điểm cộng)** bắt đủ **3/3 lỗi** trên lô luyện (`belt_doan` ở ảnh 13 `ann=73`, `seat_theo_dau` ở ảnh 3 `ann=19`, `thieu_tre` ở ảnh 15 `ann=83`), đồng thời bỏ qua đúng ca đối chứng bị che chân nhưng thấy dây ở ảnh 14 (`ann=77`).
   - Toàn script ở snapshot đã ghép `TODO-3..7` (chỉ còn chờ `TODO-1..2` và fix bẫy GPS của Phan Lê Hoàng Phúc) đạt **45,0% precision / 69,2% recall (18/26)** phần bắt buộc (riêng DMS + OMS bắt buộc đạt **15/15 = 100% recall, 0 cờ nhầm**) và **100,0% recall (5/5)** phần điểm cộng; sẽ chạy lại tích hợp cuối ngay sau khi Phúc push code.

3. **Xuất `ket-qua/report_CAB-B01.csv`, xác nhận 100% cờ OMS Bài 1–2 và OMS nâng cao trên `lo/CAB-B01`**:
   - Chạy `python src/kiem_cabin.py lo/CAB-B01 --out ket-qua/report_CAB-B01.csv` thu được **100 cờ**, trong đó mảng OMS có **20 cờ** (**10 mức `cao`**, 5 mức `tb`, 5 mức `thap`).
   - Mở toàn bộ ảnh bằng `src/xem.py oms`, lưu 14 ảnh cắt minh chứng (`ket-qua/issue/I-020_*.png` … `I-033_*.png`) và ghi nhận vào `ket-qua/issue_list.csv`:
     - **6/6 cờ OMS mức `cao` Bài 1 & Bài 2 đều là `loi_that`**: `I-020` (`oms_0003`, `ann=15;18`, `trung_ghe`), `I-021` (`oms_0009`, `ann=51`, `tre_ghe_lai`), `I-022` (`oms_0012`, `ann=85`, `thieu_thuoc_tinh` thiếu `belt`), `I-023` (`oms_0017`, `ann=117`, `thieu_mat_na` S2), `I-024` (`oms_0019`, `ann=131;132`, `mat_na_trung` 91,6%), `I-025` (`oms_0021`, `ann=146;145`, `mat_na_phu_tay` phủ pose 10).
     - **8 cờ OMS nâng cao**: phân loại rõ **4 `loi_that`** (`I-026` `oms_0015` `ghe_tre_lech`, `I-027` `oms_0033` `belt_khong_can_cu`, `I-028` `oms_0036` trẻ ngồi trong `child_seat #237` bị bỏ sót box `person` + pose, `I-030` `oms_0038` `seat_theo_hong`) và **4 `hop_le`** (`I-029` `oms_0037`, `I-031` `oms_0010`, `I-032` `oms_0018`, `I-033` `oms_0039` — ghế trẻ em trống thật).
     - **2 mẫu đối chứng hợp lệ**: `oms_0022` (`#154/#155` dây chéo cắt 2 polygon né bàn tay đặt trên dây) và `oms_0034` (`#223` che chân nhưng thấy rõ hai vai và dây chéo) đều đạt **0 cờ nhầm**.
   - Tích hợp sạch `ket-qua/issue_list.csv` giữ đủ phần của Hòa (`I-001`..`I-006`), Phách (`I-007`..`I-010`), Vượng (`I-011`..`I-019`) và Mạnh (`I-020`..`I-033`) — tổng **33 dòng** hợp lệ, phủ **10/10 (100%) cờ OMS mức `cao`**.

## Điều rút ra

1. **Cờ ứng viên mức `thap` bắt buộc phải mở ảnh mới quyết định (`ghe_tre_khong_tre`)**:
   - Chỉ nhìn JSON COCO, script không thể phân biệt một `child_seat` không có box `person` là **ghế trống hợp lệ** hay **lỗi bỏ sót nhãn trẻ**. Trên `lo/CAB-B01`, trong 5 cờ `ghe_tre_khong_tre`, mở ảnh phát hiện đúng **1 lỗi thật rất nghiêm trọng** (`oms_0036`, `I-028`: có trẻ ngồi rõ trong ghế S3 nhưng mất hoàn toàn box `person` và pose) và **4 ca hợp lệ** (`I-029`, `I-031`, `I-032`, `I-033`). Điều này chứng minh rõ nguyên tắc "report là câu hỏi, người nhìn ảnh mới kết luận".
2. **Tách nhiễu giữa các quy tắc OMS để giữ precision cao ở phần bắt buộc**:
   - Nếu `thieu_mat_na` kiểm tra máy móc chỉ theo `seat`, các ca bị che kín ngực (`oms_0033` / `CAB-L01` ảnh 13) hay người bị gán sai `seat` (`oms_0038` / `CAB-L01` ảnh 3) sẽ đồng thời bắn cờ nhầm `thieu_mat_na` làm tụt precision phần bắt buộc. Kết hợp điều kiện kiểm tra vùng vai Visible và kiểm tra mặt nạ `diagonal` nằm ngay trên bbox giúp tách đúng từng nguyên nhân lỗi (`thieu_mat_na` vs `belt_khong_can_cu` vs `seat_theo_hong`) và loại bỏ cờ trùng giữa `ghe_tre_lech` với `ghe_tre_khong_tre`.
3. **Lỗi có thể bỏ lọt ở Bài 2 và hướng xử lý**:
   - Quy tắc `mat_na_phu_tay` dựa vào tọa độ điểm cổ tay (pose 10, 11), nên nếu mặt nạ phủ lên **cẳng tay, khuỷu tay hoặc ngón tay** không đi qua đúng pixel cổ tay (hoặc cổ tay bị gán `occluded=1`) thì script vẫn có thể bỏ lọt. Tương tự, mặt nạ vẽ lệch biên nhẹ so với dây thật hoặc hai mặt nạ trùng nhau dưới 30% sẽ không bị cờ. Khi kiểm lô thực tế, cần kết hợp quét tự động với lấy mẫu kiểm tay ngẫu nhiên trên các ảnh không bị cờ để ước lượng tỉ lệ lọt.
