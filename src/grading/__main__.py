"""Command-line entry point for the grading project."""

import argparse
from pathlib import Path

from grading.logic import DB_PATH, import_file, initialize_database


def main() -> None:
    parser = argparse.ArgumentParser(description="학생 성적 데이터를 SQLite에 등록합니다.")
    parser.add_argument("--import", dest="source", type=Path, help="가져올 CSV/XLS/XLSX 파일")
    parser.add_argument("--init-db", action="store_true", help="DB와 테이블만 초기화")
    args = parser.parse_args()
    if args.source:
        imported = import_file(args.source, DB_PATH)
        print(f"성적 데이터 {len(imported)}건을 {DB_PATH}에 저장했습니다.")
    else:
        initialize_database(DB_PATH)
        print(f"데이터베이스를 준비했습니다: {DB_PATH}")
        if not args.init_db:
            print("성적 파일을 가져오려면 --import 경로를 지정하세요.")


if __name__ == "__main__":
    main()
