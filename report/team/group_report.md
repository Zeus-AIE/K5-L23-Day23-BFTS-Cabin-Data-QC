# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Lã Thái Hòa (2A202603069) · Nhóm BFTS   Ngày: 2026-12-09   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

> Ghi chú hiện trạng: Bản nháp Ô 4 đã cập nhật đầy đủ số liệu quét, kết quả xác nhận **mảng Bài 3 (Facial Landmark 50)** và mẫu đối chứng do Lã Thái Hòa phụ trách. Các phần phụ thuộc code `TODO-1..4`, `TODO-6..7` và tuỳ chọn của các thành viên khác được đánh dấu `[CHỜ CẬP NHẬT SAU KHI NHÓM GHÉP ĐỦ TODO-1..7]`.

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest (300 thật, 54 synthetic), 110 người, 56 phiếu | `[CHỜ CẬP NHẬT SAU KHI NHÓM GHÉP ĐỦ TODO-1..7]` | `[CHỜ CẬP NHẬT]` |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2.880 frame / 11 sự kiện · Bài 3 đã chạy: 8 clip / 2.880 frame | Bài 3: 6 cờ *(tổng DMS đầy đủ: `[CHỜ TODO-3, TODO-4]`)* | Bài 3: 4 cờ cao *(2 cờ mức `tb`)* |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn / 96 pose | `[CHỜ CẬP NHẬT SAU KHI NHÓM GHÉP ĐỦ TODO-6, TODO-7]` | `[CHỜ CẬP NHẬT — BẮT BUỘC MỞ 100%]` |

## 2. Người xem gì
- Đã mở ảnh/video: **11 frame DMS** bằng `src/xem.py dms` (gồm **6/6 cờ Bài 3** do `todo5_bai3_cau_truc` + `tuychon_bai3_vi_tri` sinh ra, **2 mẫu đối chứng hợp lệ**, và **3 mẫu ngoài cờ Bài 3**). *(Tổng nhóm sẽ bổ sung đủ ≥ 20 cờ gồm 100% cờ OMS mức `cao` và mẫu Hồ sơ + DMS còn lại sau khi ghép code.)*
- Trong số cờ Bài 3 đã mở (`6` cờ: `I-001`..`I-006` trong `ket-qua/issue_list.csv`): **6 lỗi thật**, **0 hợp lệ** -> **precision phần Bài 3 = 100,0%** *(precision toàn bộ sau ghép code: `[CHỜ CẬP NHẬT]`)*.
- Mẫu đối chứng hợp lệ (kiểm tra giảm báo nhầm): **2 mục** (`cab_1006` f150 mặt ngửa `head=up` dưới camera táp-lô; `cab_1007` f200 đeo khẩu trang môi `outside=1, occluded=0`), thấy **0 lỗi Bài 3** và **0 cờ nhầm**.
- Mẫu kiểm tay ngoài cờ (ảnh/clip KHÔNG bị cờ Bài 3): **3 mục** (`cab_1003` f160, `cab_1004` f100, `cab_1008` f150), thấy **0 lỗi Bài 3** -> ước lượng lỗi lọt Bài 3 ≈ **0/3** trên mẫu đã xem *(lưu ý: khi xem ảnh `cab_1004` f100 và `cab_1008` f150 thấy nhãn DMS `eye=open` khi mắt nhắm và `mouth=closed` khi miệng mở lớn — đã chuyển sang bảng theo dõi cho `TODO-4` và `mar_vs_nhan` xử lý)*.

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- **Loại lỗi script không thấy được (mảng Bài 3)**:
  - Sai lệch vị trí landmark nhỏ `<= 10%` bề rộng mặt (vẫn nằm trong hộp mặt), hoặc rung nhẹ dưới ngưỡng khi bị lóa kính.
  - Điểm bị đánh dấu `occluded=1` nhưng tọa độ ước lượng đặt lệch nhẹ trên vùng bị che không thể kiểm tự động bằng ngưỡng ngoài hộp.
  - `[CHỜ BỔ SUNG SAU KHI GHÉP CODE: giới hạn mảng Hồ sơ, DMS sự kiện/EAR và OMS box lỏng/nhãn thiếu hẳn]`
- **Quy tắc dễ báo nhầm & cách khắc phục đã áp dụng ở Bài 3**:
  - `thu_tu_doc`: với camera táp-lô khi người lái ngửa đầu nhìn trần (`head=up`, đối chứng thực tế trên `cab_1006` đoạn f122–188), giá trị `y` trung bình của mắt hơi thấp hơn sống mũi (`391.9 px > 379.9 px` tại f150). Script đã loại trừ cặp mắt–mũi khi `head == "up"` và đặt mức `thap` để bắt buộc mở video kiểm tay.
  - `nhay_diem`: có thể bị kéo nhầm bởi một điểm đơn lẻ văng ra ngoài hộp mặt hoặc do đoạn đảo trái/phải. Đã lọc chỉ xét các điểm trong hộp mặt, lấy `median` khoảng cách theo `point_id`, bỏ qua frame hồi về baseline sau 1 frame nhảy đơn lẻ và bỏ qua skeleton đang `dao_trai_phai`.
  - `[CHỜ BỔ SUNG SAU KHI GHÉP CODE: EAR khi đeo kính ở TODO-4, pose khoanh tay ở TODO-7, mặt nạ trẻ/ghế ở TODO-6]`

## 4. Quyết định lô: Release / Hold / Rework
- Quyết định dự kiến *(chốt cuối cùng sau khi ghép đủ TODO-1..7)*: **Hold / Rework** (không thể Release với hiện trạng Bài 3; cần Rework các nhãn lỗi trước khi giao).
- Lý do (dẫn mã issue đã xác nhận ở Bài 3): Đã xác nhận **4 lỗi mức `cao`** và **2 lỗi mức `tb`** trên 4/8 clip DMS của `lo/CAB-B01`:
  - `I-001` (`cab_1002` 30–60, `dao_trai_phai`): đảo trái/phải 2 mắt và 2 lông mày theo ảnh.
  - `I-002` (`cab_1005` 200–209, `trung_point_id`): lặp `point_id=20` hai lần, thiếu `21` trong `mattrai`.
  - `I-003` (`cab_1006` 20–80, `thieu_skeleton`): thiếu hoàn toàn skeleton `longmayphai`.
  - `I-004` (`cab_1006` 220–230, `occ_va_out`): `point_id=27` vừa `occluded=1` vừa `outside=1`.
  - `I-005` (`cab_1001` 180–180, `nhay_diem`): `moingoai` nhảy `18.2%` bề rộng mặt khỏi viền môi thật.
  - `I-006` (`cab_1007` 90–90, `diem_ngoai_hop`): `point_id=11` nằm ngoài hộp mặt `78.3 px`.
  - *(Bổ sung thêm mã issue Hồ sơ, DMS sự kiện/EAR và 100% OMS mức `cao` sau khi nhóm ghép script.)*
- Việc phải xong trước khi gửi khách:
  1. Sửa toàn bộ 6 issue Bài 3 (`I-001`..`I-006`) trong `dms/face_points.csv`.
  2. Ghép xong `TODO-1..4`, `TODO-6..7` và các phần tuỳ chọn, xuất `ket-qua/report_CAB-B01.csv`, xác nhận đủ ≥ 20 cờ (gồm 100% OMS mức `cao`) và xử lý toàn bộ issue `loi_that` còn lại trước khi chạy lại QC nghiệm thu.
