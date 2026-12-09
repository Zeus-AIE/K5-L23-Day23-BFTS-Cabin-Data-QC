# Báo cáo cá nhân · Day 23

- MSSV: 2A202603133
- Họ và tên: Nguyễn Huy Vượng
- Tên nhóm: BFTS (Level 2 · Lớp A)

## Phần việc và bằng chứng

1. **Code quy tắc QC mảng DMS trong `src/kiem_cabin.py`**:
   - Hoàn thiện **`todo3_dms_su_kien_vs_frame`**: đối chiếu hai chiều giữa `dms/events.csv` và `dms/frames.csv` (`su_kien_vs_frame`, `frame_thieu_su_kien`), kiểm nhãn ngoài `GIA_TRI` (`gia_tri_khong_hop_le`) và hai sự kiện cùng loại chồng nhau (`chong_lan`). Bỏ qua sự kiện đã đảo `start/end` hoặc quá ngắn (< ngưỡng `SO_FRAME_TOI_THIEU`) khi kiểm `su_kien_vs_frame` để tránh cờ nhầm kép, đồng thời chuẩn hóa khoảng `[min, max]` khi kiểm độ phủ ở `frame_thieu_su_kien`.
   - Hoàn thiện **`todo4_dms_ear`**: tính EAR riêng từng mắt (`mattrai`, `matphai`), hiệu chỉnh ngưỡng **45% trung vị EAR lúc `eye=open` của từng clip** và cờ đoạn ≥ 5 frame (`ear_vs_nhan`), gộp đoạn bằng `gop_frame()`.
   - Hoàn thiện phần nâng cao **`tuychon_dms_mar_kich_ban`**: bắt `mar_vs_nhan` (MAR môi trong ≥ 0.50 liên tục ≥ 10 frame khi `mouth` không phải `yawn`/`occluded`) và `lech_kich_ban` (đối chiếu số lượng từng loại sự kiện với cột `su_kien_ky_vong` trong `hoso/kich_ban.csv`, cờ cấp clip `vi_tri` trống).
   - Bổ sung 3 bài unit test trong `DmsChecksTest` (`tests/test_qc.py`); toàn bộ **13/13 tests pass**.
2. **Kiểm chứng trên lô luyện `luyen/CAB-L01` qua `src/cham_report.py`**:
   - Bắt đúng **100% lỗi DMS bắt buộc** (`8/8`: `end_nho_hon_start`, `su_kien_qua_ngan`, `ngap_lech`, `nham_khong_su_kien`, `nhan_mat_sai` cùng 3 lỗi Bài 3 của Hòa) với **0 cờ nhầm** ở mảng DMS bắt buộc.
   - Không báo nhầm ca đối chứng đeo kính `cab_9002` (`ear_thap_do_kinh`, trung vị EAR lúc mở ~0.21) và ca đeo khẩu trang `cab_9004` (`khau_trang_outside`).
3. **Xác nhận cờ DMS trên lô chấm `lo/CAB-B01`**:
   - Chạy `src/kiem_cabin.py lo/CAB-B01` tạo **15 cờ DMS** thuộc phần phụ trách (`1 end_nho_hon_start`, `1 su_kien_qua_ngan`, `3 su_kien_vs_frame`, `2 frame_thieu_su_kien`, `1 gia_tri_khong_hop_le`, `1 chong_lan`, `2 ear_vs_nhan`, `1 mar_vs_nhan`, `3 lech_kich_ban`).
   - Đã mở trực tiếp **9 frame** bằng `src/xem.py dms`, xác nhận toàn bộ **9/9 là `loi_that`**, lưu ảnh minh chứng `ket-qua/issue/I-007_cab_1002_f195.png` … `I-015_cab_1008_f150.png` và ghi đầy đủ `I-007`..`I-015` vào `ket-qua/issue_list.csv`.
   - Đối chứng thêm mẫu hợp lệ nói chuyện `cab_1005` (`DMS-05`, MAR `talk` tối đa `0.29`): script `mar_vs_nhan` (ngưỡng `0.50`) cho **0 cờ nhầm**.
   - Hoàn thiện tệp tự chấm Ô 5 tại `local/tu_cham_2A202603133.csv` (nộp riêng trên LMS).

## Điều rút ra

1. **Ca "cờ đúng nhưng sửa khác chỗ" (`I-013`, `cab_1003` f154–171, `ear_vs_nhan`)**:
   - Script gắn cờ `ear_vs_nhan` chỉ ở riêng `mattrai` (`EAR < 0.094`, tức < 45% trung vị `0.210` của người đeo kính). Khi mở frame `f162` bằng `xem.py dms`, cả hai mắt tài xế đều **mở rõ** (`eye=open` là đúng), nhưng tròng kính bên trái ảnh có vệt lóa trắng khiến các điểm landmark `mattrai` (14–21) bị sụp gần nhau. Khác hẳn với `I-014` (`cab_1004` f100, cả hai mắt đều nhắm kín nhưng ghi `eye=open`), ca `I-013` phải giữ nguyên nhãn `eye=open` và sửa tọa độ landmark Bài 3. Điều này khẳng định nguyên tắc: **cờ chỉ là câu hỏi, bắt buộc mở video rồi mới quyết định sửa nhãn hay sửa điểm**.
2. **Tầm quan trọng của ngưỡng thích nghi theo clip và phân tách lỗi sự kiện**:
   - Người đeo kính (`cab_9002`, `cab_1003`) có trung vị EAR lúc mở chỉ ~0.21 so với ~0.30 ở người không đeo kính; nếu dùng ngưỡng cứng 0.20 sẽ báo nhầm hàng loạt. Tương tự ở MAR, người nói chuyện (`cab_1005`, `talk`) có MAR tới `0.29`, còn ngáp thật (`cab_1008`, `I-015`) có MAR ~`0.95`, nên ngưỡng `0.50` liên tục ≥ 10 frame lọc sạch tiếng ồn nói chuyện.
3. **Lỗi có thể bỏ lọt ở mảng DMS**:
   - Cờ `ear_vs_nhan` chỉ kiểm chiều `eye=open` nhưng mắt nhắm (hoặc landmark sụp); trường hợp ngược lại (`eye=closed` nhưng mắt mở thật) nếu xảy ra ở đoạn ngắn < 16 frame không có sự kiện, hoặc sai nhãn `head`/`gaze` (ví dụ `gaze=mirror` bị ghi `road`) không có thước đo hình học trực tiếp như EAR/MAR nên vẫn cần kiểm mẫu tay ngẫu nhiên ngoài cờ.
