"""Tests for the Day 23 grading and viewer regressions."""

import csv
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cabin_chuan as cc
import cham_report as grade
import kiem_cabin as qc
import xem


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.truth = [
            {"ma": "a", "phan": "dms", "doi_tuong": "test", "vi_tri": "12-16",
             "loai": "nhan_mat_sai", "la_loi": "1", "mo_ta": "test"},
            {"ma": "b", "phan": "dms", "doi_tuong": "test", "vi_tri": "13-18",
             "loai": "trung_point_id", "la_loi": "1", "mo_ta": "test"},
        ]

    def flag(self, rule, position="14"):
        return {"phan": "dms", "doi_tuong": "test", "vi_tri": position, "quy_tac": rule}

    def test_overlapping_location_does_not_match_other_type(self):
        result = grade.cham([self.flag("unknown")], self.truth)
        self.assertFalse(result[2])
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        result = grade.cham([self.flag("ear_vs_nhan")], self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)

    def test_duplicate_and_clip_warning_do_not_increase_recall(self):
        result = grade.cham([self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan", "")],
                            self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        self.assertEqual(result[-1], 1)

    def test_optional_false_positive_does_not_lower_required_precision(self):
        result = grade.cham([self.flag("ear_vs_nhan"), {"phan": "oms", "doi_tuong": "99", "vi_tri": "ann=99", "quy_tac": "ghe_tre_khong_tre"},
                             self.flag("mar_vs_nhan", "99")], self.truth)
        self.assertEqual(result[5][grade.BAT_BUOC], 0)
        self.assertEqual(result[5][grade.DIEM_CONG], 2)

    def test_csv_bom_and_invalid_position(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "report.csv"
            with file.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=sorted(grade.COT_REPORT))
                writer.writeheader()
                writer.writerow(self.flag("ear_vs_nhan"))
            self.assertEqual(grade.doc_bang(file, grade.COT_REPORT), [self.flag("ear_vs_nhan")])
            file.write_text("phan,doi_tuong,vi_tri,quy_tac\ndms,test,bad,ear_vs_nhan\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "khoảng a-b"):
                grade.doc_bang(file, grade.COT_REPORT)

    def test_report_comparison_ignores_order_and_preserves_counts_and_evidence(self):
        a = {**self.flag("ear_vs_nhan"), "muc": "cao", "bai": "Day 23", "chi_tiet": "a"}
        b = {**a, "vi_tri": "16"}
        self.assertEqual(grade.doi_chieu_report([a, b], [b, a]), (0, 0))
        self.assertEqual(grade.doi_chieu_report([a, b], [a, a]), (1, 1))
        self.assertEqual(grade.doi_chieu_report([a], [{**a, "muc": "tb"}]), (1, 1))

    def test_thresholds_are_closed_at_lower_bound(self):
        for recall, precision, points in ((.85, .75, 40), (.7, .6, 28), (.5, .4, 15), (.499, .399, 0)):
            self.assertEqual(grade.diem_script(recall, precision), points)


class StudentToolsTest(unittest.TestCase):
    @staticmethod
    def pose_row(point, x, y, occluded="0", outside="0", scope=""):
        return {
            "point": str(point), "x": str(x), "y": str(y),
            "occluded": occluded, "outside": outside, "scope": scope,
        }

    def test_pose_checks_missing_sparse_occluded_and_reversed_points(self):
        sparse = {point: self.pose_row(point, point, point) for point in range(1, 6)}
        uncertain = {
            point: self.pose_row(point, point, point, scope="UNCERTAIN_SCOPE")
            for point in range(1, 6)
        }
        reversed_pose = {
            point: self.pose_row(point, 100 - point, point)
            for point in range(1, 18)
        }
        reversed_pose[6] = self.pose_row(6, 10, 6)
        reversed_pose[7] = self.pose_row(7, 20, 7)
        reversed_pose[12] = self.pose_row(12, 30, 12)
        reversed_pose[13] = self.pose_row(13, 20, 13)
        reversed_pose[14] = self.pose_row(14, 86, 14, occluded="1", outside="1")
        # Crossed wrists are valid and must not trigger the left/right check.
        reversed_pose[10] = self.pose_row(10, 10, 10)
        reversed_pose[11] = self.pose_row(11, 20, 11)
        hips_reversed = {
            point: self.pose_row(point, 100 - point, point)
            for point in range(1, 18)
        }
        hips_reversed[6] = self.pose_row(6, 6, 6, occluded="1")
        hips_reversed[12] = self.pose_row(12, 30, 12)
        hips_reversed[13] = self.pose_row(13, 40, 13)
        people = [{"id": ann_id, "category_id": 1} for ann_id in range(1, 6)]
        data = {
            "ten_lop": {1: "person"},
            "anh": {7: people},
            "pose": {2: sparse, 3: uncertain, 4: reversed_pose, 5: hips_reversed},
        }

        with patch.object(qc, "FLAGS", []):
            qc.todo7_bai4_pose(data)
            by_ann = {}
            for item in qc.FLAGS:
                by_ann.setdefault(item["vi_tri"], set()).add(item["quy_tac"])

        self.assertEqual(by_ann["ann=1"], {"thieu_pose"})
        self.assertEqual(by_ann["ann=2"], {"pose_thieu_scope"})
        self.assertNotIn("ann=3", by_ann)
        self.assertEqual(by_ann["ann=4"], {"pose_occ_out", "pose_dao_lr"})
        self.assertEqual(by_ann["ann=5"], {"pose_dao_lr"})

    def test_optional_hip_seat_rule_flags_only_visible_mismatch(self):
        people = [
            {"id": 1, "category_id": 1, "attributes": {"seat": "S2"}},
            {"id": 2, "category_id": 1, "attributes": {"seat": "S1"}},
        ]
        pose = {
            1: {
                12: self.pose_row(12, 20, 20),
                13: self.pose_row(13, 40, 40),
            },
            2: {
                12: self.pose_row(12, 200, 200),
                13: self.pose_row(13, 220, 220),
            },
        }
        data = {
            "ten_lop": {1: "person"},
            "anh": {9: people},
            "pose": pose,
            "vung_ghe": {"S1": [0, 0, 100, 100]},
        }

        with patch.object(qc, "FLAGS", []):
            qc.tuychon_oms_nang_cao(data)
            flags = list(qc.FLAGS)

        self.assertEqual([(item["doi_tuong"], item["vi_tri"], item["quy_tac"])
                          for item in flags],
                         [("9", "ann=1", "seat_theo_hong")])

    def test_missing_age_can_be_reported_alongside_duplicate_seat(self):
        with patch.object(qc, "FLAGS", []):
            qc.oms_bai1_co_ban({"ten_lop": {1: "person"}, "anh": {1: [
                {"id": 1, "category_id": 1, "attributes": {"seat": "S1", "belt": "fastened"}},
                {"id": 2, "category_id": 1, "attributes": {"seat": "S1", "age": "adult", "belt": "fastened"}},
            ]}})
            self.assertEqual({flag["quy_tac"] for flag in qc.FLAGS}, {"thieu_thuoc_tinh", "trung_ghe"})

    def test_ffmpeg_no_output_is_an_error(self):
        with patch.dict(sys.modules, {"cv2": None}), patch.object(
            xem.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        ):
            with self.assertRaisesRegex(ValueError, "Không đọc được frame 9999"):
                xem.doc_frame("test.mp4", 9999)


def _mau_frame_bai3(frame, head="front", khau_trang=False):
    """Tạo 50 điểm Bài 3 hợp lệ nằm trong hộp mặt [100, 100, 300, 300]."""
    toa_do = {}
    for i, p in enumerate(cc.SKELETON["longmaytrai"]):
        toa_do[p] = (140.0 + i * 5, 130.0)
    for i, p in enumerate(cc.SKELETON["longmayphai"]):
        toa_do[p] = (230.0 + i * 5, 130.0)
    for i, p in enumerate(cc.SKELETON["songmui"]):
        toa_do[p] = (200.0, 150.0 + i * 10)
    for i, p in enumerate(cc.SKELETON["mattrai"]):
        toa_do[p] = (145.0 + i * 3, 150.0)
    for i, p in enumerate(cc.SKELETON["matphai"]):
        toa_do[p] = (235.0 + i * 3, 150.0)
    for i, p in enumerate(cc.SKELETON["moingoai"] + cc.SKELETON["moitrong"]):
        toa_do[p] = (180.0 + (i % 6) * 8, 220.0 + (i // 6) * 5)

    rows = []
    for pid in range(50):
        skel = cc.SKELETON_CUA_DIEM[pid]
        outside = "1" if (khau_trang and skel in ("moingoai", "moitrong")) else "0"
        x, y = ("", "") if outside == "1" else (str(toa_do[pid][0]), str(toa_do[pid][1]))
        rows.append({
            "clip": "test_clip", "frame": str(frame), "group": "F1", "skeleton": skel,
            "point_id": str(pid), "x": x, "y": y, "occluded": "0", "outside": outside,
        })
    frame_row = {
        "clip": "test_clip", "frame": str(frame),
        "face_x1": "100", "face_y1": "100", "face_x2": "300", "face_y2": "300",
        "eye": "open", "mouth": "occluded" if khau_trang else "closed",
        "head": head, "gaze": "road", "can_review": "0",
    }
    return frame_row, rows


def _tao_lo_bai3(frame_specs):
    frames = []
    diem = defaultdict(list)
    for idx, spec in enumerate(frame_specs):
        fr, rows = _mau_frame_bai3(idx, head=spec.get("head", "front"), khau_trang=spec.get("khau_trang", False))
        if spec.get("mutate"):
            spec["mutate"](fr, rows)
        frames.append(fr)
        diem[("test_clip", idx)] = rows
    return {"frames": {"test_clip": frames}, "diem": diem}


class Bai3ChecksTest(unittest.TestCase):
    def test_todo5_detects_all_four_errors_and_ignores_valid_mask(self):
        def dup_id(_, rows):
            rows[21]["point_id"] = "20"

        def drop_brow(_, rows):
            rows[:] = [r for r in rows if r["skeleton"] != "longmayphai"]

        def occ_and_out(_, rows):
            rows[33]["occluded"] = "1"
            rows[33]["outside"] = "1"

        def swap_lr(_, rows):
            for r in rows:
                if r["skeleton"] in ("mattrai", "matphai", "longmaytrai", "longmayphai"):
                    r["x"] = str(400.0 - float(r["x"]))

        lot = _tao_lo_bai3([
            {"khau_trang": True},
            {"mutate": dup_id},
            {"mutate": drop_brow},
            {"mutate": occ_and_out},
            {"mutate": swap_lr},
        ])
        with patch.object(qc, "FLAGS", []):
            qc.todo5_bai3_cau_truc(lot)
            got = [(f["quy_tac"], f["vi_tri"]) for f in qc.FLAGS]
        self.assertEqual(
            set(got),
            {("trung_point_id", "1-1"), ("thieu_skeleton", "2-2"), ("occ_va_out", "3-3"), ("dao_trai_phai", "4-4")},
        )

    def test_bai3_position_errors_and_valid_controls(self):
        def out_of_box(_, rows):
            rows[12]["x"] = "350.0"

        def jump_eye(_, rows):
            for r in rows:
                if r["skeleton"] == "mattrai":
                    r["x"] = str(float(r["x"]) + 40.0)

        def swap_lr(_, rows):
            for r in rows:
                if r["skeleton"] in ("mattrai", "matphai", "longmaytrai", "longmayphai"):
                    r["x"] = str(400.0 - float(r["x"]))

        def eyes_at_y(y):
            def _apply(_, rows):
                for r in rows:
                    if r["skeleton"] in ("mattrai", "matphai"):
                        r["y"] = str(y)
            return _apply

        lot = _tao_lo_bai3([
            {},
            {"mutate": out_of_box},
            {},
            {"mutate": jump_eye},
            {},
            {"mutate": swap_lr},
            {},
            {"head": "up", "mutate": eyes_at_y(168.0)},
            {"head": "up", "mutate": eyes_at_y(185.0)},
            {"head": "front", "mutate": eyes_at_y(185.0)},
        ])
        with patch.object(qc, "FLAGS", []):
            qc.tuychon_bai3_vi_tri(lot)
            got = [(f["quy_tac"], f["vi_tri"]) for f in qc.FLAGS]
        self.assertEqual(
            set(got),
            {("diem_ngoai_hop", "1-1"), ("nhay_diem", "3-3"), ("thu_tu_doc", "9-9")},
        )


class Bai2AndOmsAdvancedTest(unittest.TestCase):
    @staticmethod
    def _pose_row(point, x, y, occluded="0", outside="0", scope=""):
        return {
            "point": str(point), "x": str(x), "y": str(y),
            "occluded": occluded, "outside": outside, "scope": scope,
        }

    def test_todo6_detects_missing_mask_hand_cover_and_overlap_with_controls(self):
        # Image 1: person #1 fastened missing diagonal (only lap #2); person #3 fastened with occluded shoulders (skipped here)
        # Image 2: person #10 wrist 10 inside diagonal #11; person #12 crossed wrists in gap of split 2-poly diagonal #13
        # Image 3: two overlapping lap masks #20 & #21 (>30%), plus normal diagonal #22 + lap #20 (~10%)
        data = {
            "coco": {"images": [
                {"id": 1, "width": 200, "height": 200},
                {"id": 2, "width": 200, "height": 200},
                {"id": 3, "width": 200, "height": 200},
            ]},
            "ten_lop": {1: "person", 2: "child_seat", 4: "seatbelt"},
            "anh": {
                1: [
                    {"id": 1, "category_id": 1, "bbox": [10, 10, 60, 80],
                     "attributes": {"seat": "S1", "age": "adult", "belt": "fastened"}},
                    {"id": 2, "category_id": 4, "bbox": [15, 70, 50, 10],
                     "segmentation": [[15, 70, 65, 70, 65, 80, 15, 80]],
                     "attributes": {"part": "lap", "seat": "S1"}},
                    {"id": 3, "category_id": 1, "bbox": [110, 10, 60, 80],
                     "attributes": {"seat": "S2", "age": "adult", "belt": "fastened"}},
                ],
                2: [
                    {"id": 10, "category_id": 1, "bbox": [10, 10, 60, 80],
                     "attributes": {"seat": "S1", "age": "adult", "belt": "fastened"}},
                    {"id": 11, "category_id": 4, "bbox": [20, 20, 40, 60],
                     "segmentation": [[20, 20, 60, 20, 60, 80, 20, 80]],
                     "attributes": {"part": "diagonal", "seat": "S1"}},
                    {"id": 12, "category_id": 1, "bbox": [110, 10, 60, 80],
                     "attributes": {"seat": "S2", "age": "adult", "belt": "fastened"}},
                    # Split diagonal mask cut around wrist at (140, 50)
                    {"id": 13, "category_id": 4, "bbox": [120, 20, 40, 60],
                     "segmentation": [
                         [120, 20, 160, 20, 160, 40, 120, 40],
                         [120, 60, 160, 60, 160, 80, 120, 80],
                     ],
                     "attributes": {"part": "diagonal", "seat": "S2"}},
                ],
                3: [
                    {"id": 20, "category_id": 4, "bbox": [20, 100, 100, 20],
                     "segmentation": [[20, 100, 120, 100, 120, 120, 20, 120]],
                     "attributes": {"part": "lap", "seat": "S1"}},
                    {"id": 21, "category_id": 4, "bbox": [25, 100, 100, 20],
                     "segmentation": [[25, 100, 125, 100, 125, 120, 25, 120]],
                     "attributes": {"part": "lap", "seat": "S1"}},
                    {"id": 22, "category_id": 4, "bbox": [20, 10, 15, 105],
                     "segmentation": [[20, 10, 35, 10, 35, 115, 20, 115]],
                     "attributes": {"part": "diagonal", "seat": "S1"}},
                ],
            },
            "pose": {
                1: {6: self._pose_row(6, 55, 20), 7: self._pose_row(7, 25, 20)},
                3: {6: self._pose_row(6, 155, 20, occluded="1"), 7: self._pose_row(7, 125, 20, occluded="1")},
                10: {6: self._pose_row(6, 55, 20), 7: self._pose_row(7, 25, 20), 10: self._pose_row(10, 40, 50)},
                12: {6: self._pose_row(6, 155, 20), 7: self._pose_row(7, 125, 20), 10: self._pose_row(10, 140, 50)},
            },
        }
        with patch.object(qc, "FLAGS", []):
            qc.todo6_bai2_mat_na(data)
            got = [(f["doi_tuong"], f["vi_tri"], f["quy_tac"], f["muc"]) for f in qc.FLAGS]
        self.assertEqual(
            set(got),
            {
                ("1", "ann=1", "thieu_mat_na", "cao"),
                ("2", "ann=11;10", "mat_na_phu_tay", "cao"),
                ("3", "ann=20;21", "mat_na_trung", "cao"),
            },
        )

    def test_oms_advanced_belt_and_child_seat_rules(self):
        data = {
            "ten_lop": {1: "person", 2: "child_seat"},
            "anh": {
                1: [
                    # Chest occluded -> belt_khong_can_cu
                    {"id": 1, "category_id": 1, "bbox": [10, 10, 50, 70],
                     "attributes": {"seat": "S4", "age": "adult", "belt": "fastened"}},
                    # Legs occluded, shoulders visible -> valid control (no flag)
                    {"id": 2, "category_id": 1, "bbox": [100, 10, 50, 70],
                     "attributes": {"seat": "S5", "age": "adult", "belt": "fastened", "occluded": True}},
                ],
                2: [
                    # Child in child_seat but wrong seat -> ghe_tre_lech (must NOT also trigger ghe_tre_khong_tre)
                    {"id": 10, "category_id": 2, "bbox": [50, 50, 80, 120], "attributes": {"seat": "S4"}},
                    {"id": 11, "category_id": 1, "bbox": [55, 65, 70, 90],
                     "attributes": {"seat": "S5", "age": "child", "belt": "unknown"}},
                    # Empty child_seat -> ghe_tre_khong_tre (muc=thap)
                    {"id": 12, "category_id": 2, "bbox": [200, 50, 80, 120], "attributes": {"seat": "S3"}},
                    # Valid child_seat with matching child -> no flag
                    {"id": 13, "category_id": 2, "bbox": [350, 50, 80, 120], "attributes": {"seat": "S5"}},
                    {"id": 14, "category_id": 1, "bbox": [355, 65, 70, 90],
                     "attributes": {"seat": "S5", "age": "child", "belt": "unknown"}},
                ],
            },
            "pose": {
                1: {6: self._pose_row(6, 45, 20, occluded="1"), 7: self._pose_row(7, 20, 20, occluded="1")},
                2: {6: self._pose_row(6, 135, 20), 7: self._pose_row(7, 110, 20)},
            },
            "vung_ghe": {},
        }
        with patch.object(qc, "FLAGS", []):
            qc.tuychon_oms_nang_cao(data)
            got = [(f["doi_tuong"], f["vi_tri"], f["quy_tac"], f["muc"]) for f in qc.FLAGS]
        self.assertEqual(
            set(got),
            {
                ("1", "ann=1", "belt_khong_can_cu", "tb"),
                ("2", "ann=11;10", "ghe_tre_lech", "tb"),
                ("2", "ann=12", "ghe_tre_khong_tre", "thap"),
            },
        )


def _tao_diem_ear_mar(frame, ear_val=0.30, mar_val=0.06):
    """Tạo điểm mắt (mattrai/matphai) và môi trong (42,44,46,48) có EAR và MAR xác định."""
    rows = []
    # mattrai: khoe (14,18) cách nhau 20px; cặp đứng (15,21), (17,19) cao = ear_val * 20
    # matphai: khoe (22,26) cách nhau 20px; cặp đứng (23,29), (25,27) cao = ear_val * 20
    dy_e = ear_val * 20.0
    for base, x0, skel in ((14, 140.0, "mattrai"), (22, 220.0, "matphai")):
        pts = {
            base: (x0, 150.0),
            base + 4: (x0 + 20.0, 150.0),
            base + 1: (x0 + 6.0, 150.0 - dy_e / 2),
            base + 7: (x0 + 6.0, 150.0 + dy_e / 2),
            base + 3: (x0 + 14.0, 150.0 - dy_e / 2),
            base + 5: (x0 + 14.0, 150.0 + dy_e / 2),
        }
        for pid, (x, y) in pts.items():
            rows.append({
                "clip": "c1", "frame": str(frame), "group": "F1", "skeleton": skel,
                "point_id": str(pid), "x": str(x), "y": str(y), "occluded": "0", "outside": "0",
            })
    # moitrong: khoe (42,46) cách nhau 40px; giữa (44,48) cao = mar_val * 40
    dy_m = mar_val * 40.0
    for pid, (x, y) in (
        (42, (180.0, 220.0)), (46, (220.0, 220.0)),
        (44, (200.0, 220.0 - dy_m / 2)), (48, (200.0, 220.0 + dy_m / 2)),
    ):
        rows.append({
            "clip": "c1", "frame": str(frame), "group": "F1", "skeleton": "moitrong",
            "point_id": str(pid), "x": str(x), "y": str(y), "occluded": "0", "outside": "0",
        })
    return rows


class DmsChecksTest(unittest.TestCase):
    def test_todo3_events_frames_invalid_and_overlap(self):
        frames = []
        for f in range(120):
            eye = "closed" if 10 <= f <= 29 else ("open" if f != 5 else "blink_invalid")
            mouth = "yawn" if 40 <= f <= 75 else "closed"
            frames.append({
                "clip": "c1", "frame": str(f), "eye": eye, "mouth": mouth,
                "head": "front", "gaze": "road", "can_review": "0",
            })
        events = [
            {"row": "2", "clip": "c1", "event": "yawn", "start": "80", "end": "115"},      # lệch -> su_kien_vs_frame
            {"row": "3", "clip": "c1", "event": "eyes_closed", "start": "10", "end": "28"},
            {"row": "4", "clip": "c1", "event": "eyes_closed", "start": "20", "end": "35"},  # chồng + có eye=open
            {"row": "5", "clip": "c1", "event": "eyes_closed", "start": "0", "end": "4"},    # quá ngắn -> bỏ qua ở TODO-3
        ]
        lot = {"frames": {"c1": frames}, "events": {"c1": events}}
        with patch.object(qc, "FLAGS", []):
            qc.todo3_dms_su_kien_vs_frame(lot)
            got = {(f["quy_tac"], f["vi_tri"]) for f in qc.FLAGS}
        self.assertIn(("gia_tri_khong_hop_le", "5-5"), got)
        self.assertIn(("chong_lan", "20-28"), got)
        self.assertIn(("su_kien_vs_frame", "80-115"), got)
        self.assertIn(("su_kien_vs_frame", "20-35"), got)
        self.assertIn(("frame_thieu_su_kien", "40-75"), got)
        self.assertNotIn(("su_kien_vs_frame", "0-4"), got)

    def test_todo4_ear_per_clip_and_glasses_control(self):
        frames_a, frames_b = [], []
        diem = defaultdict(list)
        for f in range(40):
            # Clip A: mắt mở EAR=0.30, đoạn 10..16 ghi open nhưng EAR=0.05 -> phải cờ
            frames_a.append({"clip": "ca", "frame": str(f), "eye": "open", "mouth": "closed", "head": "front", "gaze": "road"})
            diem[("ca", f)] = _tao_diem_ear_mar(f, ear_val=0.05 if 10 <= f <= 16 else 0.30)
            # Clip B (đeo kính): mắt mở EAR=0.19 ổn định -> KHÔNG được cờ
            frames_b.append({"clip": "cb", "frame": str(f), "eye": "open", "mouth": "closed", "head": "front", "gaze": "road"})
            diem[("cb", f)] = _tao_diem_ear_mar(f, ear_val=0.19)
        lot = {"frames": {"ca": frames_a, "cb": frames_b}, "diem": diem}
        with patch.object(qc, "FLAGS", []):
            qc.todo4_dms_ear(lot)
            got = [(f["doi_tuong"], f["quy_tac"], f["vi_tri"]) for f in qc.FLAGS]
        self.assertEqual(got, [("ca", "ear_vs_nhan", "10-16")])

    def test_tuychon_mar_and_scenario(self):
        frames_yawn, frames_talk = [], []
        diem = defaultdict(list)
        for f in range(40):
            # Clip 1: MAR=0.95 đoạn 10..24 nhưng mouth=closed -> mar_vs_nhan
            frames_yawn.append({"clip": "c1", "frame": str(f), "eye": "open", "mouth": "closed", "head": "front", "gaze": "road"})
            diem[("c1", f)] = _tao_diem_ear_mar(f, mar_val=0.95 if 10 <= f <= 24 else 0.06)
            # Clip 2: đang nói (MAR=0.28) -> không cờ mar_vs_nhan
            frames_talk.append({"clip": "c2", "frame": str(f), "eye": "open", "mouth": "talk", "head": "front", "gaze": "road"})
            diem[("c2", f)] = _tao_diem_ear_mar(f, mar_val=0.28)
        lot = {
            "frames": {"c1": frames_yawn, "c2": frames_talk},
            "diem": diem,
            "events": {"c1": [], "c2": []},
            "manifest": [
                {"file": "c1.mp4", "scenario": "DMS-01"},
                {"file": "c2.mp4", "scenario": "DMS-05"},
            ],
            "kich_ban": {
                "DMS-01": {"su_kien_ky_vong": "yawn=2"},
                "DMS-05": {"su_kien_ky_vong": "-"},
            },
        }
        with patch.object(qc, "FLAGS", []):
            qc.tuychon_dms_mar_kich_ban(lot)
            got = {(f["doi_tuong"], f["quy_tac"], f["vi_tri"]) for f in qc.FLAGS}
        self.assertEqual(got, {("c1", "mar_vs_nhan", "10-24"), ("c1", "lech_kich_ban", "")})


class HoSoChecksTest(unittest.TestCase):
    def test_todo1_consent_checks_and_synthetic_control(self):
        phieu_ok = {
            "consent_id": "C001", "person_id": "P001", "phien_ban": "v2",
            "muc_dich": "1", "du_lieu": "1", "thoi_han": "1", "rut_lai": "1",
            "lien_he": "1", "don_vi": "1", "nguoi_tick": "nguoi_tham_gia",
            "trang_thai": "hieu_luc", "ngay_rut": "",
        }
        lot = {
            "manifest": [
                {"file": "ok.mp4", "person_id": "P001", "source": "real", "consent_id": "C001"},
                {"file": "syn_01.png", "person_id": "", "source": "synth", "consent_id": ""},
                {"file": "missing.mp4", "person_id": "P002", "source": "real", "consent_id": ""},
                {"file": "ghost.mp4", "person_id": "P003", "source": "real", "consent_id": "C999"},
                {"file": "wrong_p.mp4", "person_id": "P004", "source": "real", "consent_id": "C001"},
                {"file": "withdrawn.mp4", "person_id": "P005", "source": "real", "consent_id": "C005"},
                {"file": "missing_tick.mp4", "person_id": "P006", "source": "real", "consent_id": "C006"},
                {"file": "staff_tick.mp4", "person_id": "P007", "source": "real", "consent_id": "C007"},
            ],
            "phieu": {
                "C001": phieu_ok,
                "C005": {**phieu_ok, "consent_id": "C005", "person_id": "P005", "trang_thai": "da_rut"},
                "C006": {**phieu_ok, "consent_id": "C006", "person_id": "P006", "rut_lai": "0"},
                "C007": {**phieu_ok, "consent_id": "C007", "person_id": "P007", "nguoi_tick": "nhan_vien"},
            },
        }
        with patch.object(qc, "FLAGS", []):
            qc.todo1_hoso_phieu(lot)
            got = {(f["doi_tuong"], f["quy_tac"]) for f in qc.FLAGS}
        self.assertEqual(got, {
            ("missing.mp4", "thieu_phieu"),
            ("ghost.mp4", "phieu_khong_ton_tai"),
            ("wrong_p.mp4", "phieu_sai_nguoi"),
            ("withdrawn.mp4", "phieu_khong_hop_le"),
            ("missing_tick.mp4", "phieu_khong_hop_le"),
            ("staff_tick.mp4", "phieu_khong_hop_le"),
        })

    def test_todo2_splits_and_coverage_matrix(self):
        lot = {
            "manifest": [
                {"file": "r1.mp4", "person_id": "P001", "source": "real", "light": "ngay"},
                {"file": "r2.mp4", "person_id": "P001", "source": "real", "light": "ngay"},
                {"file": "r3.mp4", "person_id": "P002", "source": "real", "light": "ham"},
                {"file": "s1.png", "person_id": "", "source": "synth", "light": "ham"},
                {"file": "s2.png", "person_id": "", "source": "synth", "light": "ham"},
            ],
            "chia_tap": {
                "r1.mp4": "train", "r2.mp4": "test", "r3.mp4": "train",
                "s1.png": "test", "s2.png": "train",
            },
            "nguoi": {
                "P001": {"person_id": "P001", "phu_kien": "kinh"},
                "P002": {"person_id": "P002", "phu_kien": "kinh"},
            },
            "muc_tieu": {"muc_tieu_moi_o": 2, "hang": ["kinh"], "cot": ["ngay", "ham"]},
        }
        with patch.object(qc, "FLAGS", []):
            qc.todo2_hoso_chia_tap_ma_tran(lot)
            got = {(f["doi_tuong"], f["vi_tri"], f["quy_tac"]) for f in qc.FLAGS}
        self.assertEqual(got, {
            ("s1.png", "split", "synth_trong_test"),
            ("P001", "split", "ro_ri_nguoi"),
            ("ma_tran", "kinh|ham", "o_thieu"),
        })

    def test_identity_basic_and_advanced_with_gps_trap_control(self):
        lot = {
            "manifest": [
                {"file": "Nguyen_Van_An.mp4", "ghi_chu": ""},
                {"file": "cab_01.mp4", "ghi_chu": "GPS 21.0285,105.8542 bãi thử"},
                {"file": "tran.thi.binh_dms03.mp4", "ghi_chu": ""},
                {"file": "cab_02.mp4", "ghi_chu": "bãi thử 21.0131, 105.7768"},
                {"file": "cab_03.mp4", "ghi_chu": "xe 30A-512.34, cửa trái"},
                {"file": "cab_04.mp4", "ghi_chu": "GPS tắt, không lưu vị trí"},
                {"file": "cab_05.mp4", "ghi_chu": "tốc độ 30.5 km/h, không lỗi"},
            ],
        }
        with patch.object(qc, "FLAGS", []):
            qc.hoso_danh_tinh_co_ban(lot)
            qc.tuychon_danh_tinh_nang_cao(lot)
            got = {(f["doi_tuong"], f["vi_tri"], f["quy_tac"]) for f in qc.FLAGS}
        self.assertEqual(got, {
            ("Nguyen_Van_An.mp4", "file", "danh_tinh_ten"),
            ("cab_01.mp4", "ghi_chu", "danh_tinh_gps"),
            ("tran.thi.binh_dms03.mp4", "file", "danh_tinh_ten_nang_cao"),
            ("cab_02.mp4", "ghi_chu", "danh_tinh_gps_nang_cao"),
            ("cab_03.mp4", "ghi_chu", "danh_tinh_bien_so"),
        })


if __name__ == "__main__":
    unittest.main()
