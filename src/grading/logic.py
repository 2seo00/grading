"""Import, validate, grade, and query student scores."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = {"sid", "name", "dept", "mid", "fin", "absent", "hw"}
SCORE_LIMITS = {"mid": 40, "fin": 40, "hw": 10}
DB_PATH = Path(__file__).resolve().parents[2] / "data" / "stat2030.db"


def calculate_attendance(absent: int) -> int:
    """Return attendance points for a non-negative absence count."""
    if isinstance(absent, bool) or int(absent) != absent or absent < 0:
        raise ValueError("결석 횟수는 0 이상의 정수여야 합니다.")
    if absent <= 1:
        return 10
    if absent <= 3:
        return 8
    if absent <= 5:
        return 6
    return 0


def prepare_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate source rows and calculate attendance, total, rank, and grade."""
    result = frame.copy()
    result.columns = [str(column).strip().lower() for column in result.columns]
    if len(result.columns) != len(set(result.columns)):
        raise ValueError("중복된 컬럼명이 있습니다.")
    missing = REQUIRED_COLUMNS - set(result.columns)
    if missing:
        raise ValueError("필수 컬럼이 누락되었습니다: " + ", ".join(sorted(missing)))

    for column in ("sid", "name", "dept"):
        result[column] = result[column].astype("string").str.strip()
        if result[column].isna().any() or result[column].eq("").any():
            raise ValueError(f"{column} 컬럼에 비어 있는 값이 있습니다.")
    if result["sid"].duplicated().any():
        raise ValueError("중복 학번이 있습니다. 원본 파일을 확인해 주세요.")

    for column in (*SCORE_LIMITS, "absent"):
        result[column] = pd.to_numeric(result[column], errors="coerce")
        if result[column].isna().any():
            raise ValueError(f"{column} 컬럼에 숫자가 아니거나 비어 있는 값이 있습니다.")
    for column, maximum in SCORE_LIMITS.items():
        if not result[column].between(0, maximum).all():
            raise ValueError(f"{column} 점수는 0~{maximum} 범위여야 합니다.")
    if (result["absent"] < 0).any() or not result["absent"].mod(1).eq(0).all():
        raise ValueError("결석 횟수는 0 이상의 정수여야 합니다.")

    result["absent"] = result["absent"].astype(int)
    result["att"] = result["absent"].map(calculate_attendance).astype(int)
    result["total"] = result[["mid", "fin", "att", "hw"]].sum(axis=1)
    result["rank"] = result["total"].rank(method="min", ascending=False).astype(int)

    count = len(result)
    a_limit = int(count * 0.30 + 0.999999999)
    b_limit = int(count * 0.70 + 0.999999999)
    c_limit = int(count * 0.95 + 0.999999999)
    result["grade"] = "F"
    result.loc[result["rank"] <= c_limit, "grade"] = "C"
    result.loc[result["rank"] <= b_limit, "grade"] = "B"
    result.loc[result["rank"] <= a_limit, "grade"] = "A"
    result.loc[(result["att"] == 0) | (result["hw"] == 0), "grade"] = "F"
    return result.sort_values(["rank", "sid"], kind="stable").reset_index(drop=True)


def initialize_database(database: str | Path = DB_PATH) -> None:
    """Create the SQLite database and students table if needed."""
    path = Path(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS students (
                sid TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                dept TEXT NOT NULL,
                mid REAL NOT NULL,
                fin REAL NOT NULL,
                absent INTEGER NOT NULL,
                att INTEGER NOT NULL,
                hw REAL NOT NULL,
                total REAL NOT NULL,
                rank INTEGER NOT NULL,
                grade TEXT NOT NULL CHECK (grade IN ('A', 'B', 'C', 'F'))
            )"""
        )


def read_score_file(source: str | Path) -> pd.DataFrame:
    """Read CSV or Excel scores using the file extension."""
    path = Path(source)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        try:
            return pd.read_csv(path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            return pd.read_csv(path, encoding="cp949")
    if suffix in {".xls", ".xlsx"}:
        return pd.read_excel(path)
    raise ValueError("지원 파일 형식은 CSV, XLS, XLSX입니다.")


def import_file(source: str | Path, database: str | Path = DB_PATH) -> pd.DataFrame:
    """Validate the full source before replacing saved student rows."""
    prepared = prepare_data(read_score_file(source))
    initialize_database(database)
    columns = ["sid", "name", "dept", "mid", "fin", "absent", "att", "hw", "total", "rank", "grade"]
    records = prepared[columns].itertuples(index=False, name=None)
    with sqlite3.connect(database) as connection:
        connection.execute("DELETE FROM students")
        connection.executemany(
            "INSERT INTO students (sid, name, dept, mid, fin, absent, att, hw, total, rank, grade) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            records,
        )
    return prepared


def load_students(database: str | Path = DB_PATH) -> pd.DataFrame:
    """Load all imported rows for aggregate dashboard charts."""
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        return pd.read_sql_query("SELECT * FROM students ORDER BY rank, sid", connection)


def get_student(database: str | Path, sid: str, name: str) -> dict | None:
    """Return a student only when both the identifier and name match."""
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT sid, name, dept, mid, fin, absent, att, hw, total, rank, grade "
            "FROM students WHERE sid = ? AND name = ?",
            (sid.strip(), name.strip()),
        ).fetchone()
    return dict(row) if row else None
