"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict
import numpy as np
from PIL import Image, ImageDraw

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco, kc)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
_RE_TEN_CO_BAN = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+")
_RE_GPS_CO_BAN = re.compile(r"(?i)\bgps\b[^0-9\-+]*([-+]?\d{1,2}\.\d+)\s*,\s*([-+]?\d{1,3}\.\d+)")
_RE_TOA_DO = re.compile(r"(?<![\d.])([-+]?\d{1,2}\.\d{3,})\s*,\s*([-+]?\d{1,3}\.\d{3,})(?![\d.])")
_RE_TEN_NANG_CAO = re.compile(
    r"(?<![a-z0-9])(?:"
    r"(?:nguyen|tran|le|pham|hoang|huynh|phan|vu|vo|dang|bui|do|ho|ngo|duong|ly|truong|dinh|trinh|doan|mai|dao|luong|thai|cao)"
    r"(?:\.[a-z]{2,}){1,3}"
    r"|(?:nguyen|tran|le|pham|hoang|huynh|phan|vu|vo|dang|bui|do|ho|ngo|duong|ly|truong|dinh|trinh|doan|mai|dao|luong|thai|cao)"
    r"(?:_[a-z]{2,}){2,3}"
    r"|(?:nguyen|tran|pham|hoang|huynh|phan|dang|bui|ngo|duong|truong|dinh|trinh|doan|luong|thai)"
    r"_[a-z]{2,}"
    r")(?![a-z])"
)
_RE_BIEN_SO = re.compile(r"(?<![A-Za-z0-9])\d{2}[A-Z]{1,2}\d?-\d{3,5}(?:\.\d{2})?(?![A-Za-z0-9])")
O_TICK_PHIEU = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")

def _la_toa_do_hop_le(match):
    if not match:
        return False
    lat, lon = float(match.group(1)), float(match.group(2))
    return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0

def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py (đã sửa bẫy 'GPS tắt': chỉ cờ khi có toạ độ)."""
    for r in L["manifest"]:
        for col in ("file", "ghi_chu"):
            val = r.get(col, "")
            if not val:
                continue
            if _RE_TEN_CO_BAN.search(val):
                flag("hoso", r["file"], col, "danh_tinh_ten", "cao", "Ô 2", f"tên thật trong {col}: {val}")
            if _la_toa_do_hop_le(_RE_GPS_CO_BAN.search(val)):
                flag("hoso", r["file"], col, "danh_tinh_gps", "cao", "Ô 2", f"toạ độ GPS trong {col}: {val}")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Thay hoso_thieu_phieu_co_ban bằng kiểm phiếu thật sự:
    - chỉ clip source=real mới cần phiếu (synthetic không có người thật);
    - consent_id phải có trong phieu_dong_y.csv và đúng person_id của clip;
    - phiếu hợp lệ: đủ 6 ô tick (muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi),
      nguoi_tick = nguoi_tham_gia (tự nguyện), trang_thai khác da_rut.
    Gợi ý: báo theo từng file của manifest, doi_tuong = tên file.
    """
    for r in L["manifest"]:
        if r.get("source") != "real":
            continue
        cid = (r.get("consent_id") or "").strip()
        if not cid:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "clip thật thiếu mã phiếu đồng ý")
            continue
        p = L["phieu"].get(cid)
        if p is None:
            flag("hoso", r["file"], "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2",
                 f"mã phiếu {cid} không có trong phieu_dong_y.csv")
            continue
        if p.get("person_id") != r.get("person_id"):
            flag("hoso", r["file"], "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"phiếu {cid} của {p.get('person_id')}, manifest ghi {r.get('person_id')}")
        ly_do = []
        thieu_tick = [k for k in O_TICK_PHIEU if p.get(k) != "1"]
        if thieu_tick:
            ly_do.append("thiếu tick " + ",".join(thieu_tick))
        if p.get("nguoi_tick") != "nguoi_tham_gia":
            ly_do.append(f"nguoi_tick={p.get('nguoi_tick')}")
        if p.get("trang_thai") != "hieu_luc":
            ly_do.append(f"trang_thai={p.get('trang_thai')}")
        if ly_do:
            flag("hoso", r["file"], "consent_id", "phieu_khong_hop_le", "cao", "Ô 2",
                 f"phiếu {cid}: " + "; ".join(ly_do))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3).
    a) chia_tap.csv: synthetic không được nằm ở test; một person_id không được có clip ở cả train và test
       (báo doi_tuong = person_id).
    b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light). Phụ kiện lấy từ nguoi_tham_gia.csv
       qua person_id. Ô nào < muc_tieu.json["muc_tieu_moi_o"] -> flag("hoso", "ma_tran", "kinh|ham", "o_thieu", ...).
    """
    tap_theo_nguoi = defaultdict(set)
    dem_ma_tran = Counter()
    for r in L["manifest"]:
        sp = L["chia_tap"].get(r["file"])
        if r.get("source") != "real":
            if sp == "test":
                flag("hoso", r["file"], "split", "synth_trong_test", "cao", "Ô 3",
                     f"dữ liệu {r.get('source')} nằm trong tập test")
            continue
        pid = r.get("person_id")
        if pid and sp:
            tap_theo_nguoi[pid].add(sp)
        nguoi = L["nguoi"].get(pid)
        if nguoi:
            dem_ma_tran[(nguoi["phu_kien"], r["light"])] += 1

    for pid, taps in sorted(tap_theo_nguoi.items()):
        if "train" in taps and "test" in taps:
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 3",
                 f"{pid} xuất hiện ở cả train và test")

    muc_tieu = L["muc_tieu"]["muc_tieu_moi_o"]
    for hang in L["muc_tieu"]["hang"]:
        for cot in L["muc_tieu"]["cot"]:
            n = dem_ma_tran[(hang, cot)]
            if n < muc_tieu:
                flag("hoso", "ma_tran", f"{hang}|{cot}", "o_thieu", "tb", "Ô 1",
                     f"ô {hang} × {cot}: {n} clip thật < mục tiêu {muc_tieu}")

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện.
    Hàm runs() trong cabin_chuan trả về các đoạn liên tiếp.
    Sau giờ thực hành, bổ sung nhãn frame ngoài GIA_TRI và hai sự kiện cùng loại chồng nhau.
    Dùng các mã quy tắc trong bảng mã QC để report được chấm đúng loại lỗi.
    """
    anh_xa = (("eyes_closed", "eye", "closed"), ("yawn", "mouth", "yawn"), ("phone", "gaze", "phone"))
    for clip in sorted(L["frames"]):
        frs = L["frames"][clip]
        by_f = {int(fr["frame"]): fr for fr in frs}
        evs = L["events"][clip]

        # 1) Nhãn frame ngoài GIA_TRI
        sai_gt = {}
        for fr in frs:
            f = int(fr["frame"])
            loi_cot = [f"{k}={fr.get(k, '')}" for k, ds in GIA_TRI.items() if fr.get(k) not in ds]
            if loi_cot:
                sai_gt[f] = loi_cot
        for a, b in gop_frame(sai_gt):
            ct = sorted({x for f in range(a, b + 1) for x in sai_gt.get(f, ())})
            flag("dms", clip, f"{a}-{b}", "gia_tri_khong_hop_le", "cao", "DMS",
                 f"nhãn ngoài GIA_TRI: {', '.join(ct)}")

        # 2) Hai sự kiện cùng loại chồng nhau
        theo_loai = defaultdict(list)
        for e in evs:
            s, t = int(e["start"]), int(e["end"])
            if s <= t:
                theo_loai[e["event"]].append((s, t, e["row"]))
        for ten, ds in theo_loai.items():
            ds.sort()
            for i in range(len(ds)):
                s1, t1, r1 = ds[i]
                for j in range(i + 1, len(ds)):
                    s2, t2, r2 = ds[j]
                    if s2 > t1:
                        break
                    flag("dms", clip, f"{max(s1, s2)}-{min(t1, t2)}", "chong_lan", "cao", "DMS",
                         f"{ten} chồng nhau (dòng {r1}: {s1}-{t1} và dòng {r2}: {s2}-{t2})")

        # 3) Sự kiện -> nhãn frame
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s or t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                continue
            ev_frs = [by_f[f] for f in range(s, t + 1) if f in by_f]
            if not ev_frs:
                continue
            if ten == "eyes_closed":
                n_open = sum(1 for fr in ev_frs if fr["eye"] == "open")
                if n_open > 0:
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']} eyes_closed có {n_open}/{len(ev_frs)} frame eye=open")
            elif ten == "yawn":
                n_ok = sum(1 for fr in ev_frs if fr["mouth"] == "yawn")
                if n_ok < len(ev_frs) / 2:
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']} yawn chỉ có {n_ok}/{len(ev_frs)} frame mouth=yawn")
            elif ten == "phone":
                n_ok = sum(1 for fr in ev_frs if fr["gaze"] == "phone")
                if n_ok < len(ev_frs) / 2:
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']} phone chỉ có {n_ok}/{len(ev_frs)} frame gaze=phone")

        # 4) Nhãn frame -> thiếu sự kiện
        for ten, col, val in anh_xa:
            min_len = SO_FRAME_TOI_THIEU[ten]
            ev_khoang = [tuple(sorted((int(e["start"]), int(e["end"]))))
                         for e in evs if e["event"] == ten]
            for i_s, i_e in runs([fr[col] == val for fr in frs]):
                dai = i_e - i_s + 1
                if dai < min_len:
                    continue
                f_s, f_e = int(frs[i_s]["frame"]), int(frs[i_e]["frame"])
                phu = any(max(0, min(f_e, et) - max(f_s, es) + 1) >= dai / 2 for es, et in ev_khoang)
                if not phu:
                    flag("dms", clip, f"{f_s}-{f_e}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{col}={val} liên tục {dai} frame nhưng thiếu sự kiện {ten}")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Đừng dùng một ngưỡng chung 0,2 cho mọi người: thử rồi xem clip đeo kính trong lô luyện.
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip in sorted(L["frames"]):
        frs = L["frames"][clip]
        pts_list = [diem_dung_duoc(L, clip, int(fr["frame"])) for fr in frs]
        co_theo_f = defaultdict(set)
        nguong_mat = {}
        for mat in ("mattrai", "matphai"):
            ears = [ear_mat(pts, mat) for pts in pts_list]
            open_ears = [v for fr, v in zip(frs, ears) if fr["eye"] == "open" and v is not None]
            if not open_ears:
                continue
            med = statistics.median(open_ears)
            nguong = 0.45 * med
            nguong_mat[mat] = (med, nguong)
            bat = [fr["eye"] == "open" and v is not None and v < nguong for fr, v in zip(frs, ears)]
            for i_s, i_e in runs(bat):
                if i_e - i_s + 1 >= 5:
                    for idx in range(i_s, i_e + 1):
                        co_theo_f[int(frs[idx]["frame"])].add(mat)
        for a, b in gop_frame(co_theo_f):
            mats = sorted({m for f in range(a, b + 1) for m in co_theo_f.get(f, ())})
            mo_ta = ", ".join(f"{m} (<{nguong_mat[m][1]:.3f}, med={nguong_mat[m][0]:.3f})" for m in mats)
            flag("dms", clip, f"{a}-{b}", "ear_vs_nhan", "tb", "DMS×Bài 3",
                 f"eye=open nhưng EAR < 45% trung vị clip: {mo_ta}")

def _cap_dao_lr_bai3(pts):
    """Trả về tên các skeleton bị đảo trái/phải theo trục x của ảnh ở một frame."""
    dao = set()
    for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
        xt = [pts[p][0] for p in SKELETON[trai] if p in pts]
        xp = [pts[p][0] for p in SKELETON[phai] if p in pts]
        if xt and xp and statistics.mean(xt) >= statistics.mean(xp):
            dao.update((trai, phai))
    return dao

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    for clip in sorted(L["frames"]):
        trung_theo_f = {}
        thieu_theo_skel = defaultdict(list)
        occ_out_theo_f = {}
        dao_theo_f = {}
        for fr in L["frames"][clip]:
            f = int(fr["frame"])
            dong = L["diem"][(clip, f)]
            theo_nhom = defaultdict(list)
            skels_co = set()
            oo = []
            for p in dong:
                theo_nhom[p["group"]].append(int(p["point_id"]))
                skels_co.add(p["skeleton"])
                if p["occluded"] == "1" and p["outside"] == "1":
                    oo.append(int(p["point_id"]))
            pid_trung = sorted({pid for pids in theo_nhom.values()
                                for pid, n in Counter(pids).items() if n > 1})
            if pid_trung:
                trung_theo_f[f] = pid_trung
            for s in SKELETON:
                if s not in skels_co:
                    thieu_theo_skel[s].append(f)
            if oo:
                occ_out_theo_f[f] = sorted(oo)
            dao = _cap_dao_lr_bai3(diem_dung_duoc(L, clip, f))
            if dao:
                dao_theo_f[f] = sorted(dao)

        for a, b in gop_frame(trung_theo_f):
            pids = sorted({p for f in range(a, b + 1) for p in trung_theo_f.get(f, ())})
            flag("dms", clip, f"{a}-{b}", "trung_point_id", "cao", "Bài 3", f"lặp point_id {pids}")
        for s, fs in thieu_theo_skel.items():
            for a, b in gop_frame(fs):
                flag("dms", clip, f"{a}-{b}", "thieu_skeleton", "cao", "Bài 3", f"thiếu skeleton {s}")
        for a, b in gop_frame(occ_out_theo_f):
            pids = sorted({p for f in range(a, b + 1) for p in occ_out_theo_f.get(f, ())})
            flag("dms", clip, f"{a}-{b}", "occ_va_out", "cao", "Bài 3", f"vừa occluded vừa outside: {pids}")
        for a, b in gop_frame(dao_theo_f):
            nhom = sorted({s for f in range(a, b + 1) for s in dao_theo_f.get(f, ())})
            flag("dms", clip, f"{a}-{b}", "dao_trai_phai", "cao", "Bài 3", f"đảo trái/phải ảnh: {','.join(nhom)}")

def _diem_pose_visible(row):
    """Kiểm tra một điểm pose có tọa độ và ở trạng thái Visible."""
    return (row is not None and row.get("x", "") != "" and row.get("y", "") != ""
            and row.get("occluded") == "0" and row.get("outside") == "0")

def _kich_thuoc_anh(L, img, anns):
    """Lấy (width, height) của image_id từ COCO; dự phòng nếu dữ liệu thử thiếu mục images."""
    for info in L.get("coco", {}).get("images", ()):
        if info["id"] == img:
            return int(info["width"]), int(info["height"])
    mx, my = 1, 1
    for a in anns:
        for poly in a.get("segmentation", ()):
            for i in range(0, len(poly) - 1, 2):
                mx = max(mx, int(math.ceil(poly[i])) + 2)
                my = max(my, int(math.ceil(poly[i + 1])) + 2)
    return mx, my

def _ve_mat_na(ann, w, h):
    """Vẽ tất cả polygon của một annotation mặt nạ ra mảng bool (h, w)."""
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for poly in ann.get("segmentation", ()):
        if len(poly) >= 6:
            pts = [(poly[i], poly[i + 1]) for i in range(0, len(poly) - 1, 2)]
            dr.polygon(pts, fill=1)
    return np.asarray(im, dtype=bool)

def _tam_trong_hop(con_bbox, cha_bbox):
    """Kiểm tra tâm của con_bbox [x, y, w, h] nằm trong cha_bbox [x, y, w, h]."""
    if not con_bbox or not cha_bbox:
        return False
    cx, cy = con_bbox[0] + con_bbox[2] / 2, con_bbox[1] + con_bbox[3] / 2
    return (cha_bbox[0] <= cx <= cha_bbox[0] + cha_bbox[2]
            and cha_bbox[1] <= cy <= cha_bbox[1] + cha_bbox[3])

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    Gợi ý: vẽ polygon ra ảnh nhị phân bằng PIL.ImageDraw.polygon rồi so pixel (numpy).
    """
    ten = L["ten_lop"]
    for img, anns in sorted(L["anh"].items()):
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        belts = [a for a in anns if ten[a["category_id"]] == "seatbelt"]
        diags = [b for b in belts if b.get("attributes", {}).get("part") == "diagonal"]
        diag_seats = {b.get("attributes", {}).get("seat") for b in diags if b.get("attributes", {}).get("seat")}

        # 1) person belt=fastened thiếu mặt nạ dây chéo (loại trừ ca che cả hai vai hoặc đã có mask chéo nằm ngay trên bbox do sai nhãn seat)
        for p in persons:
            at = p.get("attributes", {})
            if at.get("belt") != "fastened":
                continue
            seat = at.get("seat")
            if seat in diag_seats:
                continue
            if any(_tam_trong_hop(d.get("bbox"), p.get("bbox")) for d in diags):
                continue
            pose = L["pose"].get(int(p["id"]), {})
            if pose and not _diem_pose_visible(pose.get(6)) and not _diem_pose_visible(pose.get(7)):
                continue
            flag("oms", img, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                 f"ghế {seat or '?'} belt=fastened nhưng thiếu mặt nạ diagonal")

        if not belts:
            continue

        w, h = _kich_thuoc_anh(L, img, anns)
        masks = {b["id"]: _ve_mat_na(b, w, h) for b in belts}

        # 2) cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo
        for p in persons:
            pose = L["pose"].get(int(p["id"]), {})
            co_tay = [
                (pt, int(round(float(pose[pt]["x"]))), int(round(float(pose[pt]["y"]))))
                for pt in (10, 11) if _diem_pose_visible(pose.get(pt))
            ]
            if not co_tay:
                continue
            for d in diags:
                mask = masks[d["id"]]
                trung_pt = [pt for pt, x, y in co_tay if 0 <= x < w and 0 <= y < h and mask[y, x]]
                if trung_pt:
                    flag("oms", img, f"ann={d['id']};{p['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                         f"mặt nạ diagonal #{d['id']} phủ cổ tay pose {','.join(map(str, trung_pt))} của person #{p['id']}")

        # 3) hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn
        for i in range(len(belts)):
            for j in range(i + 1, len(belts)):
                a, b = belts[i], belts[j]
                ma, mb = masks[a["id"]], masks[b["id"]]
                min_area = min(int(ma.sum()), int(mb.sum()))
                if min_area <= 0:
                    continue
                inter = int(np.logical_and(ma, mb).sum())
                ty_le = inter / min_area
                if ty_le > 0.30:
                    flag("oms", img, f"ann={a['id']};{b['id']}", "mat_na_trung", "cao", "Bài 2",
                         f"hai mặt nạ #{a['id']} và #{b['id']} trùng {ty_le:.1%} (>30% diện tích mặt nạ nhỏ hơn)")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        for ann in anns:
            if ten[ann["category_id"]] != "person":
                continue

            ann_id = int(ann["id"])
            points = L["pose"].get(ann_id, {})
            if not points:
                flag("oms", img, f"ann={ann_id}", "thieu_pose", "cao", "Bài 4",
                     "person không có dòng pose nào")
                continue

            occ_out = [point for point, row in points.items()
                       if row["occluded"] == "1" and row["outside"] == "1"]
            if occ_out:
                flag("oms", img, f"ann={ann_id}", "pose_occ_out", "cao", "Bài 4",
                     "điểm vừa occluded vừa outside: " + ",".join(map(str, sorted(occ_out))))

            visible = {
                point for point, row in points.items()
                if row["x"] != "" and row["y"] != ""
                and row["occluded"] == "0" and row["outside"] == "0"
            }
            scope_uncertain = any(row["scope"] == "UNCERTAIN_SCOPE" for row in points.values())
            if (len(visible) < NGUONG_POSE_VISIBLE
                    and visible.intersection(MOC_DAU)
                    and not scope_uncertain):
                flag("oms", img, f"ann={ann_id}", "pose_thieu_scope", "cao", "Bài 4",
                     f"chỉ có {len(visible)} điểm Visible dù còn mốc đầu 1–5")

            bi_dao = []
            for left, right, name in ((7, 6, "vai 7/6"), (13, 12, "hông 13/12")):
                if (left in visible and right in visible
                        and float(points[left]["x"]) >= float(points[right]["x"])):
                    bi_dao.append(name)
            if bi_dao:
                flag("oms", img, f"ann={ann_id}", "pose_dao_lr", "cao", "Bài 4",
                     "đảo trái/phải theo ảnh: " + ", ".join(bi_dao))

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    for r in L["manifest"]:
        for col in ("file", "ghi_chu"):
            val = r.get(col, "")
            if not val:
                continue
            if not _RE_TEN_CO_BAN.search(val) and _RE_TEN_NANG_CAO.search(val):
                flag("hoso", r["file"], col, "danh_tinh_ten_nang_cao", "cao", "Ô 2",
                     f"nghi tên thật (chữ thường) trong {col}: {val}")
            if not _la_toa_do_hop_le(_RE_GPS_CO_BAN.search(val)) and _la_toa_do_hop_le(_RE_TOA_DO.search(val)):
                flag("hoso", r["file"], col, "danh_tinh_gps_nang_cao", "cao", "Ô 2",
                     f"toạ độ không kèm chữ GPS trong {col}: {val}")
            m_bs = _RE_BIEN_SO.search(val)
            if m_bs:
                flag("hoso", r["file"], col, "danh_tinh_bien_so", "cao", "Ô 2",
                     f"biển số xe {m_bs.group(0)} trong {col}: {val}")

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    scen_clip = {r["file"].rsplit(".", 1)[0]: r["scenario"] for r in L["manifest"]}
    for clip in sorted(L["frames"]):
        frs = L["frames"][clip]
        mars = [mar(diem_dung_duoc(L, clip, int(fr["frame"]))) for fr in frs]
        cao = [fr["mouth"] not in ("yawn", "occluded") and v is not None and v >= 0.50
               for fr, v in zip(frs, mars)]
        for i_s, i_e in runs(cao):
            if i_e - i_s + 1 >= 10:
                f_s, f_e = int(frs[i_s]["frame"]), int(frs[i_e]["frame"])
                vals = [mars[i] for i in range(i_s, i_e + 1) if mars[i] is not None]
                flag("dms", clip, f"{f_s}-{f_e}", "mar_vs_nhan", "tb", "DMS×Bài 3",
                     f"MAR cao >= 0.50 ({i_e - i_s + 1} frame, med={statistics.median(vals):.2f}) nhưng mouth != yawn")

        scen = scen_clip.get(clip)
        if scen and scen in L["kich_ban"]:
            ky_vong_str = L["kich_ban"][scen].get("su_kien_ky_vong", "").strip()
            ky_vong = Counter()
            if ky_vong_str and ky_vong_str != "-":
                for muc in ky_vong_str.split(";"):
                    if "=" in muc:
                        k, v = muc.split("=", 1)
                        ky_vong[k.strip()] = int(v.strip())
            thuc_te = Counter(e["event"] for e in L["events"][clip])
            if thuc_te != ky_vong:
                flag("dms", clip, "", "lech_kich_ban", "thap", "DMS",
                     f"kịch bản {scen} kỳ vọng {dict(ky_vong) or '-'}, thực tế {dict(thuc_te) or '-'}")

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    ten = L["ten_lop"]
    for img, anns in sorted(L["anh"].items()):
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        child_seats = [a for a in anns if ten[a["category_id"]] == "child_seat"]

        for ann in persons:
            at = ann.get("attributes", {})
            points = L["pose"].get(int(ann["id"]), {})

            # 1) belt=fastened mà hai vai (pose 6, 7) không Visible
            if at.get("belt") == "fastened" and points:
                if not _diem_pose_visible(points.get(6)) and not _diem_pose_visible(points.get(7)):
                    flag("oms", img, f"ann={ann['id']}", "belt_khong_can_cu", "tb", "Bài 1",
                         f"seat={at.get('seat', '?')} belt=fastened nhưng hai vai 6,7 không Visible")

            # 2) seat theo hông (trung điểm pose 12–13)
            hips = (points.get(12), points.get(13))
            if any(not _diem_pose_visible(row) for row in hips):
                continue

            x = sum(float(row["x"]) for row in hips) / 2
            y = sum(float(row["y"]) for row in hips) / 2
            seat_from_hips = next(
                (seat for seat, box in L["vung_ghe"].items()
                 if box[0] <= x <= box[2] and box[1] <= y <= box[3]),
                None,
            )
            seat_label = at.get("seat")
            if seat_from_hips and seat_label and seat_from_hips != seat_label:
                flag("oms", img, f"ann={ann['id']}", "seat_theo_hong", "tb", "Bài 4",
                     f"seat={seat_label}, trung điểm hông nằm trong {seat_from_hips}")

        # 3) person nằm trong box child_seat nhưng khác seat & 4) child_seat không có trẻ
        for cs in child_seats:
            cs_seat = cs.get("attributes", {}).get("seat")
            co_tre = False
            for p in persons:
                p_at = p.get("attributes", {})
                p_seat = p_at.get("seat")
                trong_ghe = _tam_trong_hop(p.get("bbox"), cs.get("bbox"))
                if trong_ghe and cs_seat and p_seat and p_seat != cs_seat:
                    flag("oms", img, f"ann={p['id']};{cs['id']}", "ghe_tre_lech", "tb", "Bài 1",
                         f"person #{p['id']} nằm trong child_seat #{cs['id']} ({cs_seat}) nhưng seat={p_seat}")
                if p_at.get("age") == "child" and ((cs_seat and p_seat == cs_seat) or trong_ghe):
                    co_tre = True
            if not co_tre:
                flag("oms", img, f"ann={cs['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"child_seat #{cs['id']} ({cs_seat or '?'}) không có person age=child — mở ảnh xác nhận")

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    for clip in sorted(L["frames"]):
        ngoai_hop_theo_f = {}
        nhay_theo_skel = defaultdict(list)
        thu_tu_doc_f = []
        # Theo dõi 2 frame gần nhất để bỏ qua nhịp hồi về baseline sau 1 frame nhảy đơn lẻ
        prev = prev2 = None
        prev_dao = set()
        prev_nhay = set()
        for fr in L["frames"][clip]:
            f = int(fr["frame"])
            x1, y1, x2, y2 = (float(fr[k]) for k in ("face_x1", "face_y1", "face_x2", "face_y2"))
            fw = x2 - x1
            pts = diem_dung_duoc(L, clip, f)
            trong_hop = {pid: xy for pid, xy in pts.items() if x1 <= xy[0] <= x2 and y1 <= xy[1] <= y2}
            ngoai = sorted(pid for pid in pts if pid not in trong_hop)
            if ngoai:
                ngoai_hop_theo_f[f] = ngoai

            dao = _cap_dao_lr_bai3(pts)
            cur_nhay = set()
            if prev is not None and f - prev[0] == 1 and fw > 0:
                prev_f, prev_pts = prev
                for s, pids in SKELETON.items():
                    if s in dao or s in prev_dao:
                        continue
                    chung = [p for p in pids if p in trong_hop and p in prev_pts]
                    if not chung:
                        continue
                    do_nhay = statistics.median(kc(trong_hop[p], prev_pts[p]) for p in chung)
                    if do_nhay > 0.10 * fw:
                        quay_lai = False
                        if s in prev_nhay and prev2 is not None and f - prev2[0] == 2:
                            chung2 = [p for p in pids if p in trong_hop and p in prev2[1]]
                            if chung2 and statistics.median(kc(trong_hop[p], prev2[1][p]) for p in chung2) <= 0.10 * fw:
                                quay_lai = True
                        if not quay_lai:
                            nhay_theo_skel[s].append(f)
                            cur_nhay.add(s)

            eye_y = [trong_hop[p][1] for p in SKELETON["mattrai"] + SKELETON["matphai"] if p in trong_hop]
            nose_y = [trong_hop[p][1] for p in SKELETON["songmui"] if p in trong_hop]
            mouth_y = [trong_hop[p][1] for p in SKELETON["moingoai"] + SKELETON["moitrong"] if p in trong_hop]
            ey = statistics.mean(eye_y) if eye_y else None
            ny = statistics.mean(nose_y) if nose_y else None
            my = statistics.mean(mouth_y) if mouth_y else None
            if ((ey is not None and ny is not None and ey >= ny and fr["head"] != "up")
                    or (ny is not None and my is not None and ny >= my)
                    or (ey is not None and my is not None and ey >= my)):
                thu_tu_doc_f.append(f)

            prev2 = prev
            prev = (f, trong_hop)
            prev_dao = dao
            prev_nhay = cur_nhay

        for a, b in gop_frame(ngoai_hop_theo_f):
            pids = sorted({p for f in range(a, b + 1) for p in ngoai_hop_theo_f.get(f, ())})
            flag("dms", clip, f"{a}-{b}", "diem_ngoai_hop", "tb", "Bài 3", f"điểm ngoài hộp mặt: {pids}")
        for s, fs in nhay_theo_skel.items():
            for a, b in gop_frame(fs):
                flag("dms", clip, f"{a}-{b}", "nhay_diem", "tb", "Bài 3", f"skeleton {s} nhảy > 10% bề rộng mặt")
        for a, b in gop_frame(thu_tu_doc_f):
            flag("dms", clip, f"{a}-{b}", "thu_tu_doc", "thap", "Bài 3", "thứ tự dọc mắt < mũi < miệng bất thường")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    for fn in (hoso_danh_tinh_co_ban, dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
