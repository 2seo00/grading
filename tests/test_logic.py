import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from grading.logic import (
    calculate_attendance,
    get_student,
    import_file,
    initialize_database,
    prepare_data,
)


class GradeProcessingTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame(
            {
                "sid": ["s1", "s2", "s3", "s4", "s5"],
                "name": ["가", "나", "다", "라", "마"],
                "dept": ["CS"] * 5,
                "mid": [40, 36, 32, 28, 20],
                "fin": [40, 36, 32, 28, 20],
                "absent": [0, 2, 4, 6, 0],
                "hw": [10, 8, 6, 4, 0],
            }
        )

    def test_attendance_score_boundaries(self):
        self.assertEqual(calculate_attendance(0), 10)
        self.assertEqual(calculate_attendance(1), 10)
        self.assertEqual(calculate_attendance(2), 8)
        self.assertEqual(calculate_attendance(3), 8)
        self.assertEqual(calculate_attendance(4), 6)
        self.assertEqual(calculate_attendance(5), 6)
        self.assertEqual(calculate_attendance(6), 0)

    def test_totals_rank_and_mandatory_failure_grade(self):
        result = prepare_data(self.frame)
        self.assertEqual(result["total"].tolist(), [100, 88, 76, 60, 50])
        self.assertEqual(result["rank"].tolist(), [1, 2, 3, 4, 5])
        self.assertEqual(result.loc[result.sid == "s4", "grade"].item(), "F")
        self.assertEqual(result.loc[result.sid == "s5", "grade"].item(), "F")

    def test_tied_scores_share_rank_and_grade(self):
        tied = self.frame.iloc[:2].copy()
        tied.loc[tied.index[1], ["mid", "fin", "absent", "hw"]] = [40, 40, 0, 10]
        result = prepare_data(tied)
        self.assertEqual(result["rank"].tolist(), [1, 1])
        self.assertEqual(result["grade"].nunique(), 1)

    def test_grade_percentile_boundaries_use_ceil(self):
        frame = pd.DataFrame(
            {
                "sid": [f"s{i:02}" for i in range(20)],
                "name": [f"학생{i}" for i in range(20)],
                "dept": ["CS"] * 20,
                "mid": list(range(20)),
                "fin": [20] * 20,
                "absent": [0] * 20,
                "hw": [10] * 20,
            }
        )
        grades = prepare_data(frame)["grade"].value_counts().to_dict()
        self.assertEqual(grades, {"B": 8, "A": 6, "C": 5, "F": 1})

    def test_invalid_or_duplicate_student_data_is_rejected(self):
        invalid = self.frame.copy()
        invalid.loc[0, "mid"] = 41
        with self.assertRaises(ValueError):
            prepare_data(invalid)
        duplicate = pd.concat([self.frame, self.frame.iloc[[0]]], ignore_index=True)
        with self.assertRaises(ValueError):
            prepare_data(duplicate)

    def test_import_csv_and_lookup_requires_both_sid_and_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "scores.csv"
            database = Path(tmp) / "stat2030.db"
            self.frame.to_csv(source, index=False)
            initialize_database(database)
            imported = import_file(source, database)
            self.assertEqual(len(imported), 5)
            self.assertIsNotNone(get_student(database, "s1", "가"))
            self.assertIsNone(get_student(database, "s1", "다"))
            with sqlite3.connect(database) as connection:
                self.assertEqual(
                    connection.execute("SELECT COUNT(*) FROM students").fetchone()[0], 5
                )

    def test_import_excel(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "scores.xlsx"
            database = Path(tmp) / "stat2030.db"
            self.frame.to_excel(source, index=False)
            initialize_database(database)
            self.assertEqual(len(import_file(source, database)), 5)


if __name__ == "__main__":
    unittest.main()
