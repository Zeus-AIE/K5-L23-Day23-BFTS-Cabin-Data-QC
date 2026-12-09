# Nhờ trợ lý AI viết quy tắc kiểm danh tính Hồ sơ (Day 23, Nhóm BFTS)

- Người thực hiện: Phan Lê Hoàng Phúc (2A202603180)
- Quy tắc xây dựng: Kiểm tra lộ thông tin định danh trên hoso/manifest.csv gồm bản cơ bản đã sửa bẫy GPS (hoso_danh_tinh_co_ban) và bản nâng cao (tuychon_danh_tinh_nang_cao) trong src/kiem_cabin.py.
- Lưu ý bảo mật: Không dán ảnh mặt, video hay dữ liệu thật vào trợ lý AI, chỉ cung cấp tên cột và các ví dụ giả lập.

## 1. Prompt 4 phần đã dùng

```text
Hãy viết 2 hàm Python hoso_danh_tinh_co_ban(L) và tuychon_danh_tinh_nang_cao(L) để kiểm tra lộ thông tin danh tính trong hồ sơ cabin theo 4 yêu cầu sau:

1. Dữ liệu vào:
   L["manifest"] là danh sách các dict đọc từ hoso/manifest.csv, gồm các cột: file, person_id, scenario, camera, light, source, consent_id, ghi_chu. Chỉ kiểm tra chuỗi văn bản ở hai cột file và ghi_chu, không đọc ảnh hay video.

2. Quy tắc theo guideline Day 23 Ô 2 và bảng mã QC docs/ma-quy-tac.md:
   - Bản cơ bản (hoso_danh_tinh_co_ban):
     Bắt tên thật dạng Ho_Ten viết hoa chữ cái đầu nối bằng dấu gạch dưới, gắn mã danh_tinh_ten.
     Bắt chuỗi có chữ GPS hoặc gps đi kèm cặp tọa độ vĩ độ và kinh độ hợp lệ (-90 <= lat <= 90, -180 <= lon <= 180), gắn mã danh_tinh_gps.
     Không gắn cờ nếu ghi_chu chỉ nhắc chữ GPS mà không có tọa độ, ví dụ GPS tắt.
   - Bản nâng cao (tuychon_danh_tinh_nang_cao):
     Bắt tên thật chữ thường có họ Việt Nam phổ biến nối bằng dấu chấm hoặc gạch dưới (như tran.thi.binh_dms03.mp4) mà bản cơ bản chưa bắt, gắn mã danh_tinh_ten_nang_cao.
     Bắt cặp tọa độ vĩ độ và kinh độ hợp lệ có từ 3 chữ số thập phân trở lên mà không kèm chữ GPS, gắn mã danh_tinh_gps_nang_cao.
     Bắt biển số xe Việt Nam dạng 30A-512.34 hoặc 51G-12345, gắn mã danh_tinh_bien_so.

3. Kết quả ra:
   Gọi hàm có sẵn flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet) để ghi dòng vào ket-qua/report_CAB-B01.csv với phan là hoso, doi_tuong là r["file"], vi_tri là tên cột bị bắt (file hoặc ghi_chu), quy_tac đúng mã ở mục 2, muc là cao, bai là Ô 2, chi_tiet mô tả rõ giá trị bị bắt.

4. Ràng buộc:
   Chỉ dùng thư viện chuẩn Python (re), ngắn gọn dưới 15 dòng mỗi hàm logic chính, không đọc ảnh hay video, và không phát cờ trùng giữa bản cơ bản và bản nâng cao trên cùng một cột.
```

## 2. Thử trước khi tin với 5 ca sai cố ý và 5 ca đúng đối chứng

Tất cả 10 ca thử dưới đây là dòng giả lập, được chạy trực tiếp qua hai hàm hoso_danh_tinh_co_ban và tuychon_danh_tinh_nang_cao trong src/kiem_cabin.py.

### Bộ 1: 5 ca sai cố ý (kỳ vọng ra đủ 5/5 cờ)

| STT | file | ghi_chu | Loại lỗi cố ý | Kết quả chạy thực tế |
|---|---|---|---|---|
| 1 | Le_Van_Minh_dms01.mp4 | trống | Tên thật dạng Ho_Ten trong tên file | 1 cờ: danh_tinh_ten ở cột file |
| 2 | cab_8001.mp4 | GPS 21.0285, 105.8542 khu thu | Tọa độ có kèm chữ GPS | 1 cờ: danh_tinh_gps ở cột ghi_chu |
| 3 | tran.thi.binh_dms03.mp4 | trống | Tên thật chữ thường nối bằng dấu chấm | 1 cờ: danh_tinh_ten_nang_cao ở cột file |
| 4 | cab_8002.mp4 | bai thu 10.7769,106.7009 | Tọa độ không kèm chữ GPS | 1 cờ: danh_tinh_gps_nang_cao ở cột ghi_chu |
| 5 | cab_8003.mp4 | xe 30A-512.34, cua trai | Biển số xe Việt Nam | 1 cờ: danh_tinh_bien_so ở cột ghi_chu |

Tổng kết bộ sai: đạt 5/5 cờ, đúng mã quy tắc và đúng cột vị trí.

### Bộ 2: 5 ca đúng đối chứng (kỳ vọng ra 0/5 cờ)

| STT | file | ghi_chu | Tình huống hợp lệ đối chứng | Kết quả chạy thực tế |
|---|---|---|---|---|
| 1 | cab_8011.mp4 | GPS tat, khong luu vi tri | Bẫy có chữ GPS nhưng không có tọa độ | 0 cờ |
| 2 | cab_8012.mp4 | trống | Tên file mã hóa đúng chuẩn | 0 cờ |
| 3 | syn_0009.png | anh synthetic | Tệp dữ liệu synthetic | 0 cờ |
| 4 | cab_8013.mp4 | toc do 30.5 km/h, 29.97 fps | Chứa nhiều số thập phân thông thường | 0 cờ |
| 5 | cab_8014.mp4 | kich ban DMS-01, ma P012, ho_so du | Chứa mã kịch bản có dấu gạch ngang và cụm ho_so | 0 cờ |

Tổng kết bộ đúng: đạt 0/5 cờ, không có cờ nhầm.

## 3. Các chỗ đã phải tự chỉnh sửa từ code AI viết ban đầu

1. Chặn báo nhầm ở các cụm từ tiếng Việt thông thường có dấu gạch dưới: đoạn regex AI gợi ý lúc đầu ghép các họ 2 chữ cái như ho, do, le với một từ phía sau qua dấu gạch dưới nên sẽ bắt nhầm cụm ho_so hoặc do_sang trong ghi chú. Mình đã sửa lại để với họ 2 chữ cái nối bằng gạch dưới thì phải có ít nhất 2 âm tiết theo sau, còn dạng 2 phần chỉ áp dụng cho họ dài từ 3 chữ cái trở lên hoặc khi nối bằng dấu chấm.

2. Loại bỏ cờ trùng giữa bản cơ bản và bản nâng cao: code AI viết ban đầu để hai hàm chạy độc lập nên một dòng có GPS 21.0285,105.8542 bị gắn cả danh_tinh_gps lẫn danh_tinh_gps_nang_cao. Mình thêm điều kiện kiểm tra bản cơ bản chưa khớp trên cùng cột trước khi phát cờ nâng cao.

3. Bổ sung kiểm tra miền tọa độ hợp lệ: thêm hàm _la_toa_do_hop_le kiểm tra vĩ độ trong khoảng -90 đến 90 và kinh độ trong khoảng -180 đến 180, đồng thời yêu cầu tối thiểu 3 chữ số thập phân đối với tọa độ không có chữ GPS để tránh nhầm với các thông số kỹ thuật thông thường.

4. Đối chiếu lại trên dữ liệu của khóa học: trên lô luyện CAB-L01, script bắt đúng 2/2 lỗi danh tính (Le_Thi_Hoa_dms02.mp4 và cab_2006.mp4) và không báo nhầm cab_2019.mp4 có ghi chú GPS tắt. Trên lô chấm CAB-B01, script bắt đủ 5/5 trường hợp lộ danh tính gồm Nguyen_Van_An_ngap.mp4, cab_2252.mp4, tran.thi.binh_dms03.mp4, cab_2078.mp4 và cab_2276.mp4 với 0 cờ nhầm.
