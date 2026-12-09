# Báo cáo cá nhân · Day 23

- MSSV: 2A202603045
- Họ và tên: Nguyễn Thế Phách
- Tên nhóm: BFTS (Level 2 · Lớp A)

## Phần việc và bằng chứng

1. **Hoàn thành TODO-7 — kiểm tra pose 17 điểm** trong `src/kiem_cabin.py`:
   - Phát hiện person không có skeleton (`thieu_pose`), điểm đồng thời `occluded=1` và `outside=1` (`pose_occ_out`), pose có dưới 6 điểm Visible khi còn mốc đầu 1–5 nhưng không có `UNCERTAIN_SCOPE` (`pose_thieu_scope`), và đảo trái/phải ở vai hoặc hông theo tọa độ ảnh (`pose_dao_lr`).
   - Chỉ so sánh từng cặp vai 6/7 và hông 12/13 khi cả hai điểm đều Visible; không dùng cổ tay để kết luận trái/phải vì tư thế khoanh tay là hợp lệ.
   - Bổ sung kiểm thử các trường hợp trên trong `tests/test_qc.py`. Chạy `python -m unittest discover -s tests -p test_qc.py`: **12/12 test pass**.
2. **Kiểm chứng trên CAB-B01 và xác nhận cờ bằng ảnh overlay**:
   - Script phát hiện `pose_dao_lr` tại ảnh 23, ann=160; `pose_occ_out` tại ảnh 26, ann=180; `pose_thieu_scope` tại ảnh 28, ann=194; và `thieu_pose` tại ảnh 31, ann=206.
   - Đã mở ảnh bằng `src/xem.py oms` và ghi bốn issue này vào `ket-qua/issue_list.csv` (I-007 đến I-010), kèm ảnh nguồn, annotation và điểm cần kiểm.
3. **Hỗ trợ quy tắc tùy chọn `seat_theo_hong`** trong `tuychon_oms_nang_cao`: tính trung điểm pose 12–13, so với vùng ghế từ `so_do_ghe.json`, rồi đối chiếu seat đã gán. Trên CAB-B01, quy tắc tạo 3 cờ ứng viên; đây là cờ cần mở ảnh xác nhận, không phải kết luận tự động.

## Điều rút ra

- Trái/phải của pose phải xét theo vị trí trên ảnh: vai trái là điểm 7 và hông trái là điểm 13. Không nên áp dụng cùng kiểm tra cho cổ tay vì người ngồi có thể khoanh tay.
- Cờ ít điểm Visible cần xem cả `scope` và các mốc đầu 1–5; trường hợp `UNCERTAIN_SCOPE` không nên bị kết luận là lỗi chỉ dựa vào số điểm.
- Quy tắc ghế theo hông còn báo một cờ không khớp đáp án trên lô luyện. Vì vậy, cần người xem ảnh xác nhận các cờ này trước khi kết luận hoặc sửa nhãn.
- Tại lần kiểm tra này, grader CAB-L01 của toàn script đạt precision **37,1%** và recall **50,0%**, chưa đạt mục tiêu của bài. Trong snapshot code đã kiểm tra, TODO-1 đến TODO-4 và TODO-6 còn chưa hoàn thành nên kết quả này chưa đại diện cho phiên bản tích hợp cuối cùng; cần chạy lại grader sau khi nhóm ghép đủ TODO-1 đến TODO-7.
