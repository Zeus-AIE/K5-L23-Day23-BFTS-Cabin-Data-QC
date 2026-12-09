# Báo cáo cá nhân Day 23

- MSSV: 2A202603180
- Họ và tên: Phan Lê Hoàng Phúc
- Tên nhóm: BFTS (Level 2, Lớp A)

## Phần việc và bằng chứng

1. Hoàn thiện phần kiểm tra Hồ sơ trong src/kiem_cabin.py:
   - Sửa bẫy GPS trong hoso_danh_tinh_co_ban: tách riêng kiểm tra tên dạng Ho_Ten với mã danh_tinh_ten và kiểm tra tọa độ đi kèm chữ GPS với mã danh_tinh_gps (có kiểm tra miền vĩ độ từ -90 đến 90 và kinh độ từ -180 đến 180). Nhờ vậy script không còn báo nhầm các ghi chú kiểu GPS tắt khi thu.
   - Viết xong todo1_hoso_phieu và bỏ lời gọi hoso_thieu_phieu_co_ban trong main(): chỉ kiểm tra phiếu đối với các clip có source bằng real, bỏ qua dữ liệu synthetic. Hàm kiểm đủ bốn nhóm lỗi gồm thieu_phieu, phieu_khong_ton_tai, phieu_sai_nguoi và phieu_khong_hop_le (thiếu bất kỳ ô nào trong 6 ô tick, nguoi_tick khác nguoi_tham_gia, hoặc trang_thai khác hieu_luc).
   - Viết xong todo2_hoso_chia_tap_ma_tran: kiểm tra dữ liệu không phải real bị đưa vào tập test (synth_trong_test), kiểm tra cùng một person_id xuất hiện ở cả train và test (ro_ri_nguoi), và đếm số clip thật theo cặp phụ kiện và ánh sáng để báo các ô nhỏ hơn mục tiêu trong muc_tieu.json (o_thieu).
   - Viết xong phần nâng cao tuychon_danh_tinh_nang_cao: bắt tên thật chữ thường có họ Việt Nam phổ biến nối bằng dấu chấm hoặc gạch dưới như tran.thi.binh_dms03.mp4 (danh_tinh_ten_nang_cao), cặp tọa độ hợp lệ không kèm chữ GPS (danh_tinh_gps_nang_cao) và biển số xe Việt Nam dạng 30A-512.34 (danh_tinh_bien_so), đồng thời tránh phát cờ trùng với bản cơ bản.
   - Thêm lớp HoSoChecksTest gồm 3 bài test vào tests/test_qc.py. Sau khi ghép đủ code của cả 5 thành viên, chạy unittest đạt 20/20 test pass.

2. Kiểm chứng trên lô luyện luyen/CAB-L01 bằng src/cham_report.py:
   - Phần Hồ sơ bắt đủ 11/11 lỗi bắt buộc, đạt 100% recall và 100% precision, không có cờ nhầm nào ở hai ca đối chứng là cab_2019.mp4 (GPS tắt) và 21 dòng synthetic không có mã phiếu.
   - Kết quả chung của cả nhóm trên lô luyện sau khi tích hợp đủ TODO-1 đến TODO-7 đạt precision bắt buộc 100,0%, recall bắt buộc 100,0% (26/26 lỗi, 40/40 điểm) và recall phần điểm cộng đạt 100,0% (5/5 lỗi).

3. Phụ trách viết và kiểm thử ket-qua/prompt_ai.md:
   - Soạn prompt đủ 4 phần theo đúng mẫu mau/prompt_ai.md cho quy tắc kiểm danh tính Hồ sơ, chỉ dùng tên cột và ví dụ giả lập, không đưa dữ liệu thật hay hình ảnh vào công cụ AI.
   - Tự tạo và chạy thử 5 dòng sai cố ý (ra đủ 5/5 cờ đúng mã và đúng cột) cùng 5 dòng đúng đối chứng (ra 0/5 cờ), ghi lại các điểm đã phải chỉnh sửa từ đoạn code AI gợi ý ban đầu.

4. Xác nhận cờ Hồ sơ trên lô chấm lo/CAB-B01 và kiểm chéo Ô 4 (report/team/group_report.md):
   - Chạy lại script tích hợp ra ket-qua/report_CAB-B01.csv với tổng cộng 70 cờ, trong đó mảng Hồ sơ có 29 cờ (26 mức cao, 3 mức tb), DMS có 21 cờ và OMS có 20 cờ.
   - Đối chiếu toàn bộ 29 cờ Hồ sơ trên 5 bảng trong lo/CAB-B01/hoso/, tổng hợp thành 14 dòng issue từ I-034 đến I-047 trong ket-qua/issue_list.csv. Cả 14 issue đều là lỗi thật, có ghi rõ tên bảng, khóa dòng và tên cột cần sửa.
   - Kiểm tra thêm ca đối chứng cab_2019.mp4 (GPS tắt khi thu), 54 dòng synthetic (đều 0 cờ nhầm) và kiểm tay 5 dòng ngoài cờ là cab_1001.mp4 đến cab_1005.mp4 (không phát hiện lỗi Hồ sơ nào bị lọt).
   - Kiểm chéo số liệu toàn nhóm và hoàn thiện nội dung Ô 4 trong report/team/group_report.md khớp hoàn toàn với ket-qua/report_CAB-B01.csv và 47 issue trong ket-qua/issue_list.csv.

## Điều rút ra

1. Nếu viết quy tắc kiểm tra chuỗi quá đơn giản thì rất dễ báo nhầm hàng loạt. Ở bản gốc, việc bắt mọi dòng có chữ GPS hoặc để trống consent_id khiến script báo nhầm toàn bộ 54 dòng synthetic trên CAB-B01 và dòng ghi chú GPS tắt khi thu ở cab_2019.mp4. Khi làm QC cho bảng hồ sơ, cần bám đúng bản chất dữ liệu là chỉ clip thật mới cần phiếu và chỉ chuỗi có cặp số tọa độ hợp lệ mới bị lộ vị trí, đồng thời luôn kiểm chứng lại bằng các ca đối chứng hợp lệ.

2. Các lỗi ở mảng Hồ sơ có ảnh hưởng trực tiếp đến quyết định giữ hay trả lô dữ liệu. Dù phần nhãn hình ảnh có tốt đến đâu, chỉ cần còn 5 clip của P021 đã rút đồng ý từ ngày 2026-12-01 nhưng chưa xóa (I-042), hay còn 3 ảnh synthetic lọt vào tập test (I-045) và P002 xuất hiện ở cả train lẫn test (I-046), thì lô vẫn buộc phải Hold hoặc Rework vì liên quan đến quyền riêng tư và làm sai lệch kết quả đánh giá mô hình.

3. Script kiểm tra tự động vẫn có những giới hạn không thể tự phát hiện trên bảng CSV. Ví dụ nếu nhân viên ký hộ trên phiếu giấy nhưng khi nhập liệu vẫn điền nguoi_tick là nguoi_tham_gia, hoặc tên người viết tắt lạ không khớp danh sách họ phổ biến, hay biển số và thẻ tên hiện trực tiếp trong khung hình video chứ không nằm trong cột ghi chú, thì máy sẽ bỏ lọt. Do đó luôn cần kết hợp chạy script với kiểm tay ngẫu nhiên ngoài cờ và đối chiếu hồ sơ gốc trước khi giao lô.
