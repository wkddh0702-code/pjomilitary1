import calendar
import io
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="군 복무 통합 관리",
    layout="wide"
)

# -------------------- 기본 설정 --------------------
DEFAULT_PAY = {
    "이병": 750_000,
    "일병": 900_000,
    "상병": 1_200_000,
    "병장": 1_500_000,
}

SERVICE_MONTHS = {
    "육군": 18,
    "해병대": 18,
    "해군": 20,
    "공군": 21,
}

if "theme" not in st.session_state:
    st.session_state.theme = "라이트"

if "vacations" not in st.session_state:
    st.session_state.vacations = []

if "total_leave_days" not in st.session_state:
    st.session_state.total_leave_days = 0

if "pay_by_rank" not in st.session_state:
    st.session_state.pay_by_rank = DEFAULT_PAY.copy()

# -------------------- 테마 --------------------
st.sidebar.title(" 군 복무 통합 관리")
theme_choice = st.sidebar.radio(
    "화면 테마",
    ["라이트", "다크"],
    index=0 if st.session_state.theme == "라이트" else 1,
    horizontal=True
)
st.session_state.theme = theme_choice


if theme_choice == "다크":
    st.markdown(
        """
        <style>
        .stApp, [data-testid="stHeader"] {
            background-color: #111827;
        }

        [data-testid="stSidebar"] {
            background-color: #1F2937;
        }

        /* 전체 글자색 */
        .stApp h1, .stApp h2, .stApp h3,
        .stApp h4, .stApp p, .stApp span,
        .stApp label, .stApp li,
        .stApp [data-testid="stMarkdownContainer"],
        .stApp [data-testid="stCaptionContainer"],
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] label {
            color: #F9FAFB !important;
        }

        /* 입력창 */
        .stApp input,
        .stApp textarea,
        .stApp [data-baseweb="select"] *,
        .stApp [data-baseweb="input"] * {
            color: #F9FAFB !important;
            background-color: #1F2937 !important;
        }

        /* 버튼 */
        .stApp button {
            color: #F9FAFB !important;
        }

        /* 통계 카드 */
        [data-testid="stMetric"] {
            background-color: #1F2937;
            border: 1px solid #374151;
            padding: 12px;
            border-radius: 10px;
        }

        [data-testid="stMetricValue"],
        [data-testid="stMetricLabel"] {
            color: #F9FAFB !important;
        }

        /* 안내 메시지 */
        [data-testid="stAlert"] * {
            color: #F9FAFB !important;
        }

        hr {
            border-color: #374151 !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


page = st.sidebar.radio(
    "메뉴",
    [
        "메인 대시보드",
        "입대 및 전역 계산기",
        "월급 계산기",
        "휴가 계획서",
    ]
)

# -------------------- 공통 함수 --------------------
def add_months(start_date, months):
    target_month = start_date.month + months
    year = start_date.year + (target_month - 1) // 12
    month = (target_month - 1) % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    anniversary = date(year, month, min(start_date.day, last_day))
    return anniversary - timedelta(days=1)


def get_discharge_date(enlistment_date, service_months):
    return add_months(enlistment_date, service_months)


def used_leave_days():
    return sum(
        (item["종료일"] - item["시작일"]).days + 1
        for item in st.session_state.vacations
    )


def vacation_dataframe():
    if not st.session_state.vacations:
        return pd.DataFrame(columns=["휴가명", "시작일", "종료일", "사용 일수", "메모"])
    rows = []
    for item in sorted(st.session_state.vacations, key=lambda x: x["시작일"]):
        days = (item["종료일"] - item["시작일"]).days + 1
        rows.append({
            "휴가명": item["휴가명"],
            "시작일": item["시작일"].strftime("%Y-%m-%d"),
            "종료일": item["종료일"].strftime("%Y-%m-%d"),
            "사용 일수": days,
            "메모": item["메모"],
        })
    return pd.DataFrame(rows)


# -------------------- 입대 정보 --------------------
with st.sidebar:
    st.divider()
    st.subheader("복무 기본 정보")
    military = st.selectbox("군종", list(SERVICE_MONTHS.keys()))
    enlistment = st.date_input(
        "입대일",
        value=date.today(),
        min_value=date(2000, 1, 1),
        max_value=date(2100, 12, 31),
        key="global_enlistment"
    )

today = date.today()
service_months = SERVICE_MONTHS[military]
discharge = get_discharge_date(enlistment, service_months)
total_service_days = (discharge - enlistment).days + 1
passed_service_days = max(0, min((today - enlistment).days + 1, total_service_days))
remaining_service_days = max(0, (discharge - today).days)
service_progress = passed_service_days / total_service_days if total_service_days else 0

# -------------------- 페이지: 대시보드 --------------------
if page == "메인 대시보드":
    st.title(" 군 복무 통합 관리")
    st.caption("입대부터 전역까지 복무 일정과 급여, 휴가를 한곳에서 관리하세요.")

    c1, c2, c3 = st.columns(3)
    c1.metric("복무 군종", military)
    c2.metric("복무 기간", f"{service_months}개월")
    c3.metric("전역 예정일", discharge.strftime("%Y-%m-%d"))

    st.subheader("복무 진행 현황")
    if today < enlistment:
        st.info(f"입대까지 D-{(enlistment - today).days}일")
    elif today <= discharge:
        st.metric("남은 복무 일수", f"{remaining_service_days}일")
        st.progress(service_progress)
        st.caption(
            f"복무 완료 {passed_service_days:,}일 / "
            f"전체 {total_service_days:,}일 ({service_progress * 100:.1f}%)"
        )
    else:
        st.success(f"전역한 지 {(today - discharge).days:,}일 되었습니다.")

    st.subheader("휴가 현황")
    used = used_leave_days()
    remaining_leave = max(0, st.session_state.total_leave_days - used)
    a, b, c = st.columns(3)
    a.metric("총 휴가 일수", f"{st.session_state.total_leave_days}일")
    b.metric("사용 휴가", f"{used}일")
    c.metric("잔여 휴가", f"{remaining_leave}일")

    st.subheader("예정된 휴가")
    upcoming = [
        item for item in st.session_state.vacations
        if item["종료일"] >= today
    ]
    if upcoming:
        next_vacation = min(upcoming, key=lambda x: x["시작일"])
        st.info(
            f"{next_vacation['휴가명']}: "
            f"{next_vacation['시작일']} ~ {next_vacation['종료일']}"
        )
    else:
        st.write("등록된 예정 휴가가 없습니다.")

    st.caption(
        "※ 계산 결과는 참고용입니다. 실제 전역일·급여·휴가 부여 기준은 "
        "소속 부대와 개인별 복무 상황에 따라 달라질 수 있습니다."
    )

# -------------------- 페이지: 입대 및 전역 --------------------
elif page == "입대 및 전역 계산기":
    st.title("입대 및 전역 계산기")
    st.write(f"선택한 군종: **{military}**")
    st.write(f"입대일: **{enlistment:%Y년 %m월 %d일}**")
    st.metric("예상 전역일", discharge.strftime("%Y년 %m월 %d일"))

    if today < enlistment:
        st.warning(f"입대까지 D-{(enlistment - today).days}일 남았습니다.")
    elif today <= discharge:
        x, y, z = st.columns(3)
        x.metric("복무 완료", f"{passed_service_days}일")
        y.metric("남은 복무", f"{remaining_service_days}일")
        z.metric("진행률", f"{service_progress * 100:.1f}%")
        st.progress(service_progress)
    else:
        st.success(f"전역을 축하합니다! 전역한 지 {(today - discharge).days}일 되었습니다.")

    st.caption(
        "예상 전역일은 선택한 입대일에 복무 개월 수를 더한 뒤 하루를 빼는 "
        "단순 참고 계산입니다. 공식 전역일과 다를 수 있습니다."
    )

# -------------------- 페이지: 월급 계산기 --------------------
elif page == "월급 계산기":
    st.title("군인 월급 계산기")
    st.write("계급별 월급을 기본값으로 제공하며, 금액을 직접 수정할 수 있습니다.")

    st.warning(
        "아래 기본 금액은 예시 입력값입니다. 실제 적용 급여표가 아니므로 "
        "해당 연도 공식 급여 기준을 확인한 뒤 수정해서 사용하세요."
    )

    st.subheader("계급별 월 급여 설정")
    edited_pay = {}
    cols = st.columns(4)
    for index, rank in enumerate(DEFAULT_PAY):
        with cols[index]:
            edited_pay[rank] = st.number_input(
                f"{rank} 월급 (원)",
                min_value=0,
                max_value=10_000_000,
                value=int(st.session_state.pay_by_rank.get(rank, DEFAULT_PAY[rank])),
                step=10_000,
                key=f"pay_{rank}"
            )
    st.session_state.pay_by_rank = edited_pay

    st.divider()
    st.subheader("계급별 복무 개월 수")
    st.caption(
        "아래 개월 수는 계산을 위한 기본 배분 예시입니다. "
        "실제 진급 시점에 맞게 수정할 수 있습니다."
    )

    rank_months = {}
    default_months = {
        "이병": 2,
        "일병": 6,
        "상병": 6,
        "병장": max(0, service_months - 14),
    }
    month_cols = st.columns(4)
    for index, rank in enumerate(DEFAULT_PAY):
        with month_cols[index]:
            rank_months[rank] = st.number_input(
                f"{rank} 복무 개월",
                min_value=0,
                max_value=service_months,
                value=min(default_months[rank], service_months),
                step=1,
                key=f"months_{rank}"
            )

    assigned_months = sum(rank_months.values())
    st.write(f"배분한 복무 개월 수: **{assigned_months}개월 / {service_months}개월**")
    if assigned_months != service_months:
        st.warning("계급별 개월 수 합계가 전체 복무 기간과 일치하지 않습니다. 개월 수를 조정해 주세요.")

    estimated_total = sum(
        edited_pay[rank] * rank_months[rank]
        for rank in DEFAULT_PAY
    )

    st.subheader("예상 급여")
    st.metric("총 예상 월급 합계", f"{estimated_total:,.0f}원")
    pay_rows = [
        {
            "계급": rank,
            "월 급여": f"{edited_pay[rank]:,}원",
            "복무 개월": f"{rank_months[rank]}개월",
            "예상 합계": f"{edited_pay[rank] * rank_months[rank]:,}원",
        }
        for rank in DEFAULT_PAY
    ]
    st.dataframe(pd.DataFrame(pay_rows), use_container_width=True, hide_index=True)
    st.caption(
        "이 계산은 입력한 월 급여와 계급별 개월 수를 곱한 단순 추정치입니다. "
        "수당, 공제, 진급일, 지급 기준 변경 등은 반영하지 않습니다."
    )

# -------------------- 페이지: 휴가 계획서 --------------------
elif page == "휴가 계획서":
    st.title("휴가 계획서")
    st.write("총 휴가 일수를 설정하고 휴가 일정을 등록해 잔여 일수를 관리할 수 있습니다.")

    st.number_input(
        "총 사용 가능한 휴가 일수",
        min_value=0,
        max_value=365,
        value=int(st.session_state.total_leave_days),
        step=1,
        key="total_leave_input",
        on_change=lambda: setattr(
            st.session_state, "total_leave_days",
            st.session_state.total_leave_input
        )
    )

    used = used_leave_days()
    remaining = st.session_state.total_leave_days - used
    m1, m2, m3 = st.columns(3)
    m1.metric("총 휴가", f"{st.session_state.total_leave_days}일")
    m2.metric("사용 휴가", f"{used}일")
    m3.metric("잔여 휴가", f"{remaining}일")

    st.divider()
    st.subheader("새 휴가 일정 등록")

    with st.form("vacation_form", clear_on_submit=True):
        vacation_name = st.text_input("휴가명", placeholder="예: 정기휴가")
        left, right = st.columns(2)
        with left:
            start_date = st.date_input("시작일", value=today, key="vacation_start")
        with right:
            end_date = st.date_input("종료일", value=today, key="vacation_end")
        memo = st.text_input("메모 (선택)", placeholder="예: 고향 방문")
        submitted = st.form_submit_button("휴가 일정 추가", use_container_width=True)

        if submitted:
            if not vacation_name.strip():
                st.error("휴가명을 입력해 주세요.")
            elif end_date < start_date:
                st.error("종료일은 시작일보다 빠를 수 없습니다.")
            else:
                new_days = (end_date - start_date).days + 1
                overlap = any(
                    not (end_date < item["시작일"] or start_date > item["종료일"])
                    for item in st.session_state.vacations
                )
                if overlap:
                    st.error("기존 휴가 일정과 날짜가 겹칩니다.")
                elif new_days > max(0, remaining):
                    st.error(f"잔여 휴가가 부족합니다. 현재 잔여 일수는 {max(0, remaining)}일입니다.")
                else:
                    st.session_state.vacations.append({
                        "휴가명": vacation_name.strip(),
                        "시작일": start_date,
                        "종료일": end_date,
                        "메모": memo.strip(),
                    })
                    st.success("휴가 일정이 추가되었습니다.")
                    st.rerun()

    st.divider()
    st.subheader("휴가 일정표")

    if st.session_state.vacations:
        vacation_df = vacation_dataframe()
        st.dataframe(vacation_df, use_container_width=True, hide_index=True)

        st.subheader("휴가 달력")
        selected_year = st.selectbox(
            "달력 연도",
            sorted(set(
                [today.year] +
                [item["시작일"].year for item in st.session_state.vacations] +
                [item["종료일"].year for item in st.session_state.vacations]
            ))
        )
        selected_month = st.selectbox("달력 월", list(range(1, 13)), index=today.month - 1)

        month_calendar = calendar.Calendar(firstweekday=6)
        weeks = month_calendar.monthdayscalendar(selected_year, selected_month)
        headers = ["일", "월", "화", "수", "목", "금", "토"]
        calendar_rows = []
        for week in weeks:
            row = {}
            for weekday, day_number in enumerate(week):
                if day_number == 0:
                    row[headers[weekday]] = ""
                else:
                    current_date = date(selected_year, selected_month, day_number)
                    names = [
                        item["휴가명"]
                        for item in st.session_state.vacations
                        if item["시작일"] <= current_date <= item["종료일"]
                    ]
                    row[headers[weekday]] = (
                        f"{day_number}\n {', '.join(names)}" if names
                        else str(day_number)
                    )
            calendar_rows.append(row)
        st.dataframe(
            pd.DataFrame(calendar_rows, columns=headers),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("일정 삭제")
        delete_options = [
            f"{i + 1}. {item['휴가명']} ({item['시작일']} ~ {item['종료일']})"
            for i, item in enumerate(st.session_state.vacations)
        ]
        selected_delete = st.selectbox("삭제할 일정", delete_options)
        if st.button("선택한 휴가 삭제", type="secondary"):
            delete_index = delete_options.index(selected_delete)
            st.session_state.vacations.pop(delete_index)
            st.rerun()

        csv_data = vacation_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "휴가 일정 CSV 다운로드",
            data=csv_data,
            file_name="vacation_plan.csv",
            mime="text/csv"
        )
    else:
        st.info("등록된 휴가 일정이 없습니다. 위에서 휴가를 추가해 주세요.")

    st.caption(
        "※ 휴가 일수는 시작일과 종료일을 모두 포함한 달력 일수로 계산합니다. "
        "실제 휴가 차감 방식과 부여 일수는 부대 규정에 따라 다를 수 있습니다."
    )

st.sidebar.divider()
st.sidebar.caption("군 복무 통합 관리 · 참고용 계산 도구")

