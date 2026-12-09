# Hồ sơ gói dữ liệu cabin GĐ2 - Ô 4: QC tự động (lô CAB-B01)

- Người lập: Lã Thái Hòa (2A202603069)
- Người kiểm chéo số liệu: Phan Lê Hoàng Phúc (2A202603180)
- Nhóm: BFTS (Level 2, Lớp A)
- Ngày: 2026-12-09
- Guideline áp dụng: Day21-DMS Gán nhãn và kiểm tra, Day22-OMS và kiểm tra, Day23 Hồ sơ và QC

Toàn bộ số liệu trong báo cáo này đã được đối chiếu khớp hoàn toàn với tệp ket-qua/report_CAB-B01.csv tái tạo từ phiên bản src/kiem_cabin.py đã ghép đủ TODO-1 đến TODO-7 cùng 4 nhóm quy tắc nâng cao. Bộ kiểm thử tests/test_qc.py đạt 20/20 test pass. Trên lô luyện luyen/CAB-L01, script đạt precision bắt buộc 100,0%, recall bắt buộc 100,0% (26/26 lỗi, 40/40 điểm) và recall phần điểm cộng đạt 100,0% (5/5 lỗi).

## 1. Máy quét gì

| Phần | Số mục quét | Tổng số cờ | Cờ mức cao | Cờ mức tb | Cờ mức thap |
|---|---|---:|---:|---:|---:|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest (300 thật, 54 synthetic), 110 người, 56 phiếu, 354 dòng chia_tap.csv, 15 ô ma trận | 29 | 26 | 3 | 0 |
| DMS (frame, sự kiện, EAR/MAR, kịch bản, Bài 3) | 8 clip, 2.880 frame, 11 sự kiện | 21 | 13 | 5 | 3 |
| OMS (Bài 1 box, Bài 2 mặt nạ, Bài 4 pose) | 40 ảnh, 264 nhãn, 96 pose | 20 | 10 | 5 | 5 |
| Tổng toàn lô CAB-B01 | Đủ 3 phần (Hồ sơ, DMS, OMS) | 70 | 49 | 13 | 8 |

## 2. Người xem gì

Cách chọn mẫu và phạm vi xác nhận của nhóm:
- Ở phần OMS, nhóm mở trực tiếp 100% (10/10) cờ OMS mức cao bằng src/xem.py oms (gồm 4 cờ Bài 4 Pose I-007 đến I-010 và 6 cờ Bài 1 và Bài 2 I-020 đến I-025), đồng thời mở thêm toàn bộ 8 cờ OMS nâng cao từ I-026 đến I-033 (trong đó có 5 cờ ứng viên ghe_tre_khong_tre mức thấp).
- Ở phần DMS, nhóm mở trực tiếp 15 frame bằng src/xem.py dms, gồm 6/6 cờ Bài 3 (I-001 đến I-006) và 9 cờ đại diện cho các nhóm lỗi sự kiện, ngoài tập giá trị, chồng lấn, EAR và MAR (I-011 đến I-019).
- Ở phần Hồ sơ, nhóm đối chiếu trực tiếp toàn bộ 29/29 cờ trên 5 bảng CSV và JSON gốc trong lo/CAB-B01/hoso/, gom theo nguyên nhân gốc thành 14 issue từ I-034 đến I-047 (mỗi phiếu lỗi đều ghi đầy đủ danh sách clip bị ảnh hưởng).

Kết quả xác nhận trong ket-qua/issue_list.csv gồm 47 issue (I-001 đến I-047):
- Có 43 lỗi thật (Hồ sơ 14, DMS 15, OMS 14) và 4 ca hợp lệ (đều thuộc OMS mức thấp ghe_tre_khong_tre cho các ghế trẻ em trống thật là I-029 ở oms_0037, I-031 ở oms_0010, I-032 ở oms_0018 và I-033 ở oms_0039).
- Tỉ lệ precision trên 47 issue đã xác nhận đạt 43/47 (91,5%); riêng các cờ mức cao và phần bắt buộc đạt 100,0%.
- Ghi nhận 1 ca cờ đúng nhưng sửa khác chỗ tại I-017 (cab_1003 frame 162, quy tắc ear_vs_nhan): mở ảnh thấy cả hai mắt tài xế đều mở rõ nên nhãn eye=open là đúng, nguyên nhân tụt EAR là do vệt lóa kính bên trái ảnh làm sụp điểm landmark mattrai, vì vậy cần sửa điểm Bài 3 thay vì đổi nhãn mắt.

Mẫu đối chứng hợp lệ (kiểm chứng không báo nhầm):
- Hồ sơ: dòng cab_2019.mp4 có ghi chú GPS tắt khi thu và 54 dòng source=synth để trống consent_id đều có 0 cờ nhầm.
- DMS: cab_1006 frame 150 (ngửa đầu head=up dưới camera táp-lô), cab_1007 frame 200 (đeo khẩu trang có môi outside=1 và occluded=0) và cab_1005 (nói chuyện mouth=talk có MAR tối đa 0,29) đều có 0 cờ nhầm.
- OMS: oms_0022 (mặt nạ dây chéo cắt làm 2 polygon né bàn tay) và oms_0034 (che chân nhưng thấy rõ hai vai và dây chéo) đều có 0 cờ nhầm.

Mẫu kiểm tay ngoài cờ (những mục không bị script gắn cờ):
- Hồ sơ: kiểm tay 5 dòng manifest không bị cờ là cab_1001.mp4 đến cab_1005.mp4, đối chiếu chéo với phieu_dong_y.csv và chia_tap.csv, thấy 0/5 lỗi.
- DMS: kiểm tay 3 frame ngoài cờ Bài 3 là cab_1003 frame 160, cab_1004 frame 100 và cab_1008 frame 150, thấy 0/3 lỗi Bài 3 (hai dấu hiệu lệch nhãn DMS ghi nhận khi xem ảnh sau đó đã được TODO-4 và mar_vs_nhan bắt ở I-018 và I-019).
- Ước lượng tỉ lệ lỗi lọt trên 8 mẫu ngoài cờ đã xem là 0/8 đối với các nhóm lỗi đã có quy tắc bao phủ.

## 3. Rủi ro đã biết (phần có thể còn lọt)

Các loại lỗi script không tự phát hiện được:
- Ở mảng Hồ sơ: trường hợp nhân viên ký hộ trên phiếu giấy nhưng nhập liệu vẫn ghi nguoi_tick=nguoi_tham_gia; tên thật viết tắt hoặc biệt danh không thuộc nhóm họ phổ biến; thông tin định danh như biển số xe hoặc thẻ tên xuất hiện trực tiếp trong ảnh và video chứ không nằm trên bảng CSV.
- Ở mảng DMS và Bài 3: điểm landmark lệch nhẹ không quá 10% bề rộng mặt và vẫn nằm trong hộp mặt; điểm occluded=1 ước lượng lệch nhẹ; lỗi gắn eye=closed khi mắt mở thật ở đoạn ngắn dưới 16 frame không có sự kiện; sai nhãn head hoặc gaze (ví dụ gaze=mirror ghi nhầm thành road) không có thước đo hình học trực tiếp như EAR hay MAR.
- Ở mảng OMS: mặt nạ dây an toàn phủ lên cẳng tay hoặc ngón tay nhưng không đi qua đúng điểm cổ tay (pose 10, 11) hoặc khi cổ tay bị occluded=1; mặt nạ vẽ lệch nhẹ khỏi biên dây thật; hai mặt nạ chồng nhau từ 30% trở xuống; khung person vẽ lỏng hoặc bỏ sót hoàn toàn cả person lẫn child_seat.

Các quy tắc dễ báo nhầm và cách nhóm đã xử lý:
- Hồ sơ: chỉ gắn cờ GPS khi có cặp số tọa độ hợp lệ trong miền kinh vĩ độ, không kiểm phiếu cho dữ liệu synthetic, và siết regex họ 2 chữ cái để tránh bắt nhầm các cụm từ thông thường như ho_so.
- DMS và Bài 3: dùng ngưỡng EAR thích nghi bằng 45% trung vị EAR lúc mở của từng clip để không báo nhầm người đeo kính (cab_1003); dùng ngưỡng MAR 0,50 liên tục từ 10 frame trở lên để lọc nhiễu khi nói chuyện (cab_1005); bỏ qua cặp mắt và mũi trong thu_tu_doc khi head=up (cab_1006) và lọc điểm ngoài hộp cùng frame hồi về baseline ở nhay_diem.
- OMS: không dùng cổ tay để kiểm đảo trái phải vì khoanh tay là hợp lệ; tách riêng thieu_mat_na với belt_khong_can_cu và seat_theo_hong; đặt ghe_tre_khong_tre ở mức thấp để bắt buộc người kiểm mở ảnh xác nhận.

## 4. Quyết định lô: Hold / Rework (không Release)

Lý do không thể Release lô CAB-B01 (dẫn theo mã issue trong ket-qua/issue_list.csv):
1. Mảng Hồ sơ có 14/14 lỗi thật liên quan trực tiếp đến pháp lý, quyền riêng tư và tính sạch của tập dữ liệu:
   - Rút đồng ý chưa xóa (I-042): người tham gia P021 (phiếu C021) đã rút đồng ý ngày 2026-12-01 nhưng 5 clip vẫn nằm trong manifest.csv.
   - Phiếu thiếu, sai người hoặc không hợp lệ: thiếu phiếu ở I-039 (cab_2033.mp4) và I-040 (cab_2275.mp4 chỉ có đồng ý miệng); gắn sai mã phiếu ở I-041 (cab_2094.mp4 của P002 nhưng ghi C001 của P001); thiếu tick mục rut_lai ở I-043 (phiếu C026, 5 clip); nhân viên tick hộ ở I-044 (phiếu C045, 4 clip).
   - Lộ danh tính trong metadata: tên thật ở I-034 (Nguyen_Van_An_ngap.mp4) và I-035 (tran.thi.binh_dms03.mp4); tọa độ vị trí ở I-036 (cab_2252.mp4) và I-037 (cab_2078.mp4); biển số xe ở I-038 (cab_2276.mp4).
   - Rò rỉ tập kiểm thử và thiếu độ phủ: 3 ảnh synthetic lọt vào tập test (I-045), P002 xuất hiện ở cả train và test (I-046), và 3 ô ma trận khẩu trang chưa đạt mục tiêu 10 clip thật (I-047, riêng ô khau_trang|nang_gat mới có 0/10 clip).
2. Mảng DMS và Bài 3 có 15/15 lỗi thật trên toàn bộ 8 clip:
   - Bài 3: đảo trái phải (I-001), lặp point_id (I-002), thiếu skeleton (I-003), đồng thời occluded và outside (I-004), nhảy điểm (I-005), điểm ngoài hộp mặt (I-006).
   - Sự kiện DMS và EAR/MAR: đảo start và end (I-011), sự kiện quá ngắn (I-012), sự kiện lệch đoạn (I-013), thiếu sự kiện (I-014), thiếu giá trị gaze (I-015), chồng lấn sự kiện (I-016), lóa kính làm sụp landmark (I-017), sai nhãn eye=open khi mắt nhắm (I-018), bỏ sót ngáp (I-019).
3. Mảng OMS có 14 lỗi thật, gồm đủ 10/10 cờ mức cao:
   - Pose Bài 4: đảo trái phải (I-007), đồng thời occluded và outside (I-008), thiếu UNCERTAIN_SCOPE (I-009), thiếu pose (I-010).
   - Box và mặt nạ Bài 1 và Bài 2: trùng ghế (I-020), trẻ ở ghế lái (I-021), thiếu belt (I-022), thiếu mặt nạ dây chéo (I-023), mặt nạ trùng 91,6% (I-024), mặt nạ phủ tay (I-025), ghế trẻ em lệch seat (I-026), đoán belt=fastened khi bị che ngực (I-027), bỏ sót nhãn trẻ trong ghế trẻ em (I-028), sai seat theo đầu nghiêng (I-030).

Các việc bắt buộc phải làm xong trước khi gửi khách hoặc chuyển team model:
1. Xử lý ngay các vấn đề pháp lý và ẩn danh: xóa toàn bộ 5 clip cùng nhãn của P021 (I-042), ghi log xóa và báo cho team model; tạm giữ các clip thuộc I-039, I-040, I-043 và I-044 chờ bổ sung phiếu hợp lệ; sửa mã phiếu ở I-041; đổi tên file ẩn danh và xóa tọa độ, biển số ở I-034 đến I-038.
2. Làm sạch chia tập và thu bổ sung: chuyển 3 ảnh synthetic về tập train (I-045), gom 6 clip của P002 về cùng một tập (I-046) và lên kế hoạch thu thêm 15 clip thật đeo khẩu trang cho 3 ô ma trận thiếu (I-047).
3. Rework nhãn DMS và OMS: sửa đủ 15 issue DMS (I-001 đến I-006 và I-011 đến I-019) cùng 14 issue OMS lỗi thật (I-007 đến I-010, I-020 đến I-028 và I-030), giữ nguyên 4 ghế trẻ em trống hợp lệ (I-029, I-031, I-032, I-033).
4. Chạy lại script QC nghiệm thu: chạy lại python src/kiem_cabin.py lo/CAB-B01 để xác nhận không còn cờ mức cao nào, đồng thời lấy thêm mẫu kiểm tay ngoài cờ trước khi chuyển trạng thái sang Release.
