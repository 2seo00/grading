"""Student score lookup dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from grading.logic import DB_PATH, get_student, load_students

MESSAGES = {
    "A": "꾸준한 노력이 좋은 결과로 이어졌어요. 지금의 학습 습관을 이어가며 다음 목표에도 도전해 보세요!",
    "B": "잘 해냈어요! 지금까지 쌓은 실력을 바탕으로 한 걸음씩 더 성장해 갈 수 있어요.",
    "C": "결과에 너무 낙담하지 마세요. 이번 경험을 발판 삼아 자신에게 맞는 방법으로 다시 도전해 봐요.",
    "F": "점수 하나가 여러분의 가능성을 정하지 않아요. 잠시 쉬어가도 괜찮으니, 작은 목표부터 다시 시작해 봐요.",
}

st.set_page_config(page_title="학생 성적 조회", page_icon="📚", layout="centered")

if "lookup_result" not in st.session_state:
    st.session_state.lookup_result = None


def clear_lookup() -> None:
    st.session_state.lookup_result = None
    st.session_state.lookup_sid = ""
    st.session_state.lookup_name = ""


st.title("학생 성적 조회")

try:
    scores = load_students(DB_PATH)
except Exception:
    st.error("성적 데이터베이스를 읽을 수 없습니다. 관리자에게 문의해 주세요.")
    st.stop()

if scores.empty:
    st.info("등록된 성적이 없습니다. 관리자에게 성적 CSV 또는 엑셀 파일 등록을 요청해 주세요.")
else:
    st.subheader("전체 성적 분포")
    counts = scores["grade"].value_counts().reindex(["A", "B", "C", "F"], fill_value=0)
    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.caption("등급별 학생 수")
        st.bar_chart(counts)
    with chart_right:
        st.caption("총점 분포")
        bins = pd.cut(scores["total"], bins=10, include_lowest=True)
        histogram = scores["total"].groupby(bins, observed=False).size()
        histogram.index = histogram.index.astype(str)
        histogram.index.name = "score_range"
        histogram.name = "count"
        st.bar_chart(histogram)

    st.divider()
    if st.session_state.lookup_result is None:
        st.subheader("개별 성적 확인")
        with st.form("lookup_form"):
            sid = st.text_input("학번", key="lookup_sid")
            name = st.text_input("이름", key="lookup_name")
            submitted = st.form_submit_button("성적 조회", type="primary")
        if submitted:
            if not sid.strip() or not name.strip():
                st.warning("학번과 이름을 모두 입력해 주세요.")
            else:
                student = get_student(DB_PATH, sid, name)
                if student is None:
                    st.error("입력한 학번과 이름이 일치하는 학생을 찾을 수 없습니다.")
                else:
                    st.session_state.lookup_result = student
                    st.rerun()
    else:
        student = st.session_state.lookup_result
        st.subheader("성적 조회 결과")
        st.write(f"**학번:** {student['sid']}　 **이름:** {student['name']}")
        st.write(
            f"**중간:** {student['mid']:g}　 **기말:** {student['fin']:g}　 "
            f"**출석:** {student['att']}　 **과제:** {student['hw']:g}"
        )
        st.write(
            f"**총점:** {student['total']:g}　 **순위:** {student['rank']}　 "
            f"**등급:** {student['grade']}"
        )
        st.info(MESSAGES[student["grade"]])
        st.button("조회 완료", on_click=clear_lookup)
