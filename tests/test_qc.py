"""Tests for the Day 23 grading and viewer regressions."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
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


if __name__ == "__main__":
    unittest.main()
