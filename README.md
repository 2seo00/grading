# grading

학생 성적을 CSV 또는 Excel 파일에서 읽어 Pandas로 검증·계산하고 SQLite에 저장한 뒤, Streamlit 웹앱에서 분포와 본인 성적을 확인하는 프로젝트입니다.

## 환경 설정 (WSL2 Ubuntu)

프로젝트 폴더에서 `uv sync`를 실행하면 `pyproject.toml`과 `uv.lock`에 지정된 의존성이 `.venv`에 설치됩니다. `uv`는 프로젝트 가상환경을 `.venv`로 관리합니다. 별도의 `uv venv grading`을 만들면 프로젝트가 자동 인식하는 `.venv`와 다른 환경이 되므로 사용하지 마세요.

```bash
cd /home/kilroy/prj/grading
uv sync
```

Streamlit, pandas, CSV 외 Excel을 위한 openpyxl/xlrd가 프로젝트 의존성에 포함되어 있습니다. SQLite는 Python 표준 라이브러리 `sqlite3`를 사용하므로 `uv add sqlite3`로 설치하면 안 됩니다.

## 데이터 형식 및 가져오기

기본 입력 경로는 `data/scr.csv`입니다. `.csv`, `.xls`, `.xlsx`를 지원합니다. 필수 열은 `sid`, `name`, `dept`, `mid`, `fin`, `absent`, `hw`이며, 점수 상한은 중간/기말 40, 과제 10입니다. 학번·이름·학과·숫자 입력의 결측/유효 범위/중복 학번을 검증합니다. 출석점수 `att`는 결석 횟수로 계산하며, 입력 파일의 `att` 값은 사용하지 않습니다.

가져오기 전에 모든 행의 검증을 마칩니다. 정상 파일은 기존 `students` 데이터를 교체하여 재실행 시 중복되지 않게 저장합니다. 잘못된 파일은 기존 데이터 교체 전에 오류를 발생시킵니다.

```bash
uv run python -m grading --import data/scr.csv
```

대체 경로를 지정할 수도 있습니다.

```bash
uv run python -m grading --import /path/to/scores.xlsx
```

DB는 `data/stat2030.db`에 생성됩니다. 원본 파일이 아직 없으면 테이블만 만들려면 다음 명령을 사용합니다.

```bash
uv run python -m grading --init-db
```

`app.py`는 DB가 없으면 빈 DB/테이블을 생성하고, 데이터가 없으면 안내를 표시합니다. 원본 성적 파일은 앱 시작만으로 자동 반영되지 않습니다. 변경된 성적 파일을 배포하려면 먼저 import 명령을 실행하세요.

## 등급·순위 정책

- `att`: 결석 0~1회 10점, 2~3회 8점, 4~5회 6점, 6회 이상 0점.
- `total = mid + fin + att + hw`.
- 총점 내림차순 순위를 사용하고, 동점자는 동일한 최소 순위(`1, 1, 3`)를 부여합니다. 같은 순위인 동점자는 같은 등급 구간에 속합니다.
- 학생 수를 `N`이라 할 때 A 경계는 `ceil(0.30N)`, B 경계는 `ceil(0.70N)`, C 경계는 `ceil(0.95N)`입니다. 해당 경계 순위까지 각각 A/B/C를 부여하고 나머지는 F입니다.
- 위 백분율 경계는 “상위 30/70/95% 이내”로 해석했습니다. 학생 수가 작거나 동점자가 있으면 실제 비율이 정확한 백분율과 다를 수 있습니다. 동점 등급을 나누지 않으므로 최대 비율을 보장할 수 없고, 출석 0 또는 과제 0으로 인한 강제 F 때문에 A/B/C의 목표 분포도 달라질 수 있습니다. 강제 F를 최우선으로 적용합니다.

## 앱 실행

```bash
cd /home/kilroy/prj/grading
uv run streamlit run app.py
```

WSL2 내부 브라우저에서 `http://localhost:8501`을 엽니다. 학생 조회는 학번과 이름이 모두 정확히 일치해야 합니다. 조회 화면에서 조회 완료를 클릭하면 입력란과 결과가 초기화됩니다.

## 테스트

```bash
uv run python -m unittest discover -s tests -v
```
