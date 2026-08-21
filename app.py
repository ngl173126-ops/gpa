import math
import numpy as np
import pandas as pd
import streamlit as st

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="FTU GPA Calculator",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

GRADE_COLUMNS = ["Tên môn", "Tín chỉ", "Điểm hệ 10"]

SAMPLE_DF = pd.DataFrame(
    [
        ["Kinh tế vi mô", 3, 8.7],
        ["Kinh tế vĩ mô", 3, 7.8],
        ["Toán cao cấp", 3, 6.6],
        ["Pháp luật đại cương", 2, 9.0],
        ["Marketing căn bản", 3, 8.4],
        ["Nguyên lý kế toán", 3, 7.2],
        ["Xác suất thống kê", 3, 6.8],
        ["Tin học đại cương", 3, 9.1],
    ],
    columns=GRADE_COLUMNS,
)

SIM_SAMPLE_DF = pd.DataFrame(
    [
        ["Marketing", 3, 8.8],
        ["Finance", 3, 9.0],
        ["Business Law", 3, 7.6],
    ],
    columns=GRADE_COLUMNS,
)


# ============================================================
# GPA LOGIC
# ============================================================
def score_to_grade(score):
    """Convert FTU 10-point score to letter grade and 4.0 GPA point."""
    try:
        s = float(score)
    except (TypeError, ValueError):
        return "—", np.nan

    if np.isnan(s) or s < 0 or s > 10:
        return "Không hợp lệ", np.nan
    if s <= 3.9:
        return "F", 0.0
    if s <= 5.4:
        return "D", 1.0
    if s <= 6.9:
        return "C", 2.0
    if s <= 8.4:
        return "B", 3.0
    return "A", 4.0


def classification(gpa):
    """Return degree classification according to the rules supplied by the user."""
    if gpa is None or pd.isna(gpa):
        return "Chưa có dữ liệu"
    if gpa >= 3.6:
        return "Xuất sắc"
    if gpa >= 3.2:
        return "Giỏi"
    if gpa >= 2.5:
        return "Khá"
    if gpa >= 2.2:
        return "Trung bình khá"
    if gpa >= 2.0:
        return "Trung bình"
    return "Chưa đạt ngưỡng tốt nghiệp"


def next_milestone(gpa):
    levels = [
        (2.0, "Trung bình"),
        (2.2, "Trung bình khá"),
        (2.5, "Khá"),
        (3.2, "Giỏi"),
        (3.6, "Xuất sắc"),
    ]
    if gpa is None or pd.isna(gpa):
        return "Thêm môn học để xem mục tiêu tiếp theo."

    for threshold, name in levels:
        if gpa < threshold:
            return f"Còn {threshold - gpa:.2f} GPA để đạt {name}."
    return "Bạn đang ở mức Xuất sắc 🎉"


def normalize_df(df):
    if df is None:
        return pd.DataFrame(columns=GRADE_COLUMNS)

    if not isinstance(df, pd.DataFrame):
        df = pd.DataFrame(df, columns=GRADE_COLUMNS)

    result = df.copy()
    for col in GRADE_COLUMNS:
        if col not in result.columns:
            result[col] = np.nan

    return result[GRADE_COLUMNS]


def calculate_courses(df):
    """
    Return:
      detail dataframe,
      weighted GPA,
      total credits counted,
      passed credits,
      failed credits
    """
    df = normalize_df(df)

    rows = []
    total_credits = 0.0
    weighted = 0.0
    passed_credits = 0.0
    failed_credits = 0.0

    for _, row in df.iterrows():
        name = "" if pd.isna(row["Tên môn"]) else str(row["Tên môn"]).strip()

        try:
            credits = float(row["Tín chỉ"])
            score = float(row["Điểm hệ 10"])
        except (TypeError, ValueError):
            continue

        if (
            pd.isna(credits)
            or pd.isna(score)
            or credits <= 0
            or score < 0
            or score > 10
        ):
            continue

        letter, point = score_to_grade(score)
        if pd.isna(point):
            continue

        total_credits += credits
        weighted += credits * point

        if letter == "F":
            failed_credits += credits
        else:
            passed_credits += credits

        rows.append(
            [
                name,
                credits,
                score,
                letter,
                point,
                credits * point,
            ]
        )

    detail = pd.DataFrame(
        rows,
        columns=[
            "Tên môn",
            "Tín chỉ",
            "Điểm hệ 10",
            "Điểm chữ",
            "Hệ 4",
            "Điểm × TC",
        ],
    )

    gpa = weighted / total_credits if total_credits > 0 else np.nan
    return detail, gpa, total_credits, passed_credits, failed_credits


def degree_after_retake(current_class, retake_pct):
    order = [
        "Chưa đạt ngưỡng tốt nghiệp",
        "Trung bình",
        "Trung bình khá",
        "Khá",
        "Giỏi",
        "Xuất sắc",
    ]
    if retake_pct <= 5 or current_class not in order:
        return current_class

    index = order.index(current_class)
    return order[max(0, index - 1)]


def calculate_target(current_gpa, current_credits, target_gpa, future_credits):
    cg = float(current_gpa)
    cc = float(current_credits)
    tg = float(target_gpa)
    fc = float(future_credits)

    required = (tg * (cc + fc) - cg * cc) / fc
    max_gpa = (cg * cc + 4.0 * fc) / (cc + fc) if cc + fc > 0 else 0

    return required, max_gpa


# ============================================================
# CSS
# ============================================================
st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(circle at 12% -10%, rgba(99,102,241,.10), transparent 30%),
            radial-gradient(circle at 90% 4%, rgba(14,165,233,.08), transparent 25%),
            #f8fafc;
    }

    .block-container {
        max-width: 1180px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }

    h1, h2, h3 {
        letter-spacing: -0.025em;
    }

    .app-subtitle {
        color: #64748b;
        margin-top: -8px;
        margin-bottom: 22px;
    }

    .hero {
        background: linear-gradient(135deg, #0f172a 0%, #111827 55%, #1e293b 100%);
        color: white;
        border-radius: 28px;
        padding: 28px;
        display: grid;
        grid-template-columns: 1.05fr 1.45fr;
        gap: 24px;
        box-shadow: 0 18px 55px rgba(15, 23, 42, .18);
        margin: 12px 0 22px 0;
    }

    .eyebrow {
        font-size: 12px;
        letter-spacing: .12em;
        opacity: .68;
        font-weight: 800;
    }

    .gpa-number {
        font-size: 72px;
        line-height: 1;
        font-weight: 850;
        margin: 12px 0 10px;
        letter-spacing: -.055em;
    }

    .gpa-number span {
        font-size: 22px;
        opacity: .55;
        margin-left: 8px;
        letter-spacing: 0;
        font-weight: 650;
    }

    .class-badge {
        display: inline-block;
        padding: 8px 14px;
        border-radius: 999px;
        background: rgba(255,255,255,.12);
        border: 1px solid rgba(255,255,255,.08);
        font-weight: 750;
    }

    .milestone {
        margin-top: 14px;
        color: #dbeafe;
        font-size: 15px;
    }

    .hero-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 12px;
    }

    .metric-box {
        background: rgba(255,255,255,.08);
        border: 1px solid rgba(255,255,255,.09);
        border-radius: 20px;
        padding: 18px;
        backdrop-filter: blur(8px);
    }

    .metric-label {
        font-size: 13px;
        opacity: .68;
    }

    .metric-value {
        font-size: 32px;
        font-weight: 820;
        margin-top: 3px;
    }

    .metric-sub {
        font-size: 12px;
        opacity: .72;
        margin-top: 4px;
        line-height: 1.4;
    }

    .result-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 22px;
        padding: 22px;
        box-shadow: 0 8px 26px rgba(15, 23, 42, .05);
        margin-top: 10px;
    }

    .result-big {
        font-size: 38px;
        font-weight: 850;
        letter-spacing: -.04em;
        color: #0f172a;
    }

    .muted {
        color: #64748b;
    }

    .warning-box {
        background: #fff7ed;
        border: 1px solid #fed7aa;
        color: #9a3412;
        border-radius: 16px;
        padding: 14px 16px;
        margin-top: 8px;
    }

    .ok-box {
        background: #f0fdf4;
        border: 1px solid #bbf7d0;
        color: #166534;
        border-radius: 16px;
        padding: 14px 16px;
        margin-top: 8px;
    }

    div[data-testid="stDataEditor"] {
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        overflow: hidden;
        background: white;
    }

    div[data-testid="stTabs"] button {
        font-weight: 700;
    }

    @media (max-width: 760px) {
        .hero {
            grid-template-columns: 1fr;
            padding: 20px;
            border-radius: 22px;
        }

        .gpa-number {
            font-size: 58px;
        }

        .hero-grid {
            grid-template-columns: 1fr 1fr;
        }

        .metric-box {
            padding: 14px;
        }

        .metric-value {
            font-size: 26px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# HEADER
# ============================================================
st.title("🎓 FTU GPA Calculator")
st.markdown(
    '<div class="app-subtitle">Tính GPA hệ 4.0, đặt mục tiêu và giả lập kỳ tới — dành cho sinh viên FTU.</div>',
    unsafe_allow_html=True,
)

tab_overview, tab_target, tab_sim, tab_rules = st.tabs(
    ["📊 Tổng quan", "🎯 Mục tiêu GPA", "🔮 Giả lập kỳ tới", "ℹ️ Quy đổi FTU"]
)


# ============================================================
# TAB 1 — OVERVIEW
# ============================================================
with tab_overview:
    settings_col1, settings_col2, settings_col3 = st.columns(3)

    with settings_col1:
        total_program_credits = st.number_input(
            "Tổng tín chỉ chương trình",
            min_value=0,
            value=130,
            step=1,
            key="total_program_credits",
        )

    with settings_col2:
        retaken_credits = st.number_input(
            "Tín chỉ đã học lại",
            min_value=0,
            value=0,
            step=1,
            key="retaken_credits",
        )

    with settings_col3:
        target_gpa = st.number_input(
            "GPA mục tiêu",
            min_value=0.0,
            max_value=4.0,
            value=3.60,
            step=0.01,
            format="%.2f",
            key="overview_target_gpa",
        )

    st.subheader("Danh sách môn học")
    st.caption("Thêm, sửa hoặc xóa dòng trực tiếp trong bảng. GPA cập nhật ngay sau khi chỉnh sửa.")

    edited_courses = st.data_editor(
        SAMPLE_DF,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Tên môn": st.column_config.TextColumn("Tên môn", width="large"),
            "Tín chỉ": st.column_config.NumberColumn(
                "Tín chỉ", min_value=0.5, step=0.5, format="%.1f"
            ),
            "Điểm hệ 10": st.column_config.NumberColumn(
                "Điểm hệ 10", min_value=0.0, max_value=10.0, step=0.1, format="%.1f"
            ),
        },
        key="courses_editor",
    )

    detail, current_gpa, total_credits, passed_credits, failed_credits = calculate_courses(
        edited_courses
    )

    if pd.isna(current_gpa):
        gpa_text = "—"
        current_class = "Chưa có dữ liệu"
        milestone = "Thêm môn học để bắt đầu tính GPA."
    else:
        gpa_text = f"{current_gpa:.2f}"
        current_class = classification(current_gpa)
        milestone = next_milestone(current_gpa)

    retake_pct = (
        (retaken_credits / total_program_credits * 100)
        if total_program_credits > 0
        else 0.0
    )
    adjusted_class = degree_after_retake(current_class, retake_pct)

    if pd.isna(current_gpa):
        target_message = "Chưa đủ dữ liệu để so với mục tiêu."
    elif current_gpa >= target_gpa:
        target_message = f"Đã đạt mục tiêu {target_gpa:.2f}"
    else:
        target_message = f"Còn {target_gpa - current_gpa:.2f} GPA"

    st.markdown(
        f"""
        <div class="hero">
            <div>
                <div class="eyebrow">GPA TÍCH LŨY HIỆN TẠI</div>
                <div class="gpa-number">{gpa_text}<span>/4.00</span></div>
                <div class="class-badge">{current_class}</div>
                <div class="milestone">{milestone}</div>
            </div>
            <div class="hero-grid">
                <div class="metric-box">
                    <div class="metric-label">Tổng tín chỉ</div>
                    <div class="metric-value">{total_credits:g}</div>
                    <div class="metric-sub">đang tính GPA</div>
                </div>
                <div class="metric-box">
                    <div class="metric-label">Đã qua</div>
                    <div class="metric-value">{passed_credits:g}</div>
                    <div class="metric-sub">tín chỉ</div>
                </div>
                <div class="metric-box">
                    <div class="metric-label">Điểm F</div>
                    <div class="metric-value">{failed_credits:g}</div>
                    <div class="metric-sub">tín chỉ</div>
                </div>
                <div class="metric-box">
                    <div class="metric-label">Mục tiêu</div>
                    <div class="metric-value">{target_gpa:.2f}</div>
                    <div class="metric-sub">{target_message}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_goal, col_retake = st.columns(2)

    with col_goal:
        st.markdown("### 🎯 Tiến độ mục tiêu")
        if pd.isna(current_gpa):
            st.info("Chưa đủ dữ liệu để so với mục tiêu.")
        elif current_gpa >= target_gpa:
            st.success(f"Bạn đã đạt mục tiêu **{target_gpa:.2f}**.")
        else:
            st.info(
                f"Còn **{target_gpa - current_gpa:.2f} GPA** để đạt mục tiêu **{target_gpa:.2f}**."
            )

    with col_retake:
        st.markdown("### ♻️ Tín chỉ học lại")
        if total_program_credits <= 0:
            st.info("Nhập tổng tín chỉ chương trình để theo dõi ngưỡng học lại 5%.")
        else:
            st.progress(min(retake_pct / 5.0, 1.0))
            if retake_pct > 5:
                st.warning(
                    f"**{retake_pct:.2f}%** tín chỉ học lại "
                    f"({retaken_credits:g}/{total_program_credits:g} TC). "
                    f"Đã vượt ngưỡng 5%. Xếp loại dự kiến: **{adjusted_class}** "
                    f"(từ {current_class})."
                )
            elif retake_pct >= 4:
                st.warning(
                    f"**{retake_pct:.2f}%** tín chỉ học lại "
                    f"({retaken_credits:g}/{total_program_credits:g} TC). "
                    "Đang khá gần ngưỡng 5%."
                )
            else:
                st.success(
                    f"**{retake_pct:.2f}%** tín chỉ học lại "
                    f"({retaken_credits:g}/{total_program_credits:g} TC). "
                    "Đang dưới ngưỡng 5%."
                )

    st.subheader("Chi tiết quy đổi")
    st.dataframe(
        detail,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Tín chỉ": st.column_config.NumberColumn(format="%.1f"),
            "Điểm hệ 10": st.column_config.NumberColumn(format="%.1f"),
            "Hệ 4": st.column_config.NumberColumn(format="%.1f"),
            "Điểm × TC": st.column_config.NumberColumn(format="%.1f"),
        },
    )


# ============================================================
# TAB 2 — TARGET GPA
# ============================================================
with tab_target:
    st.header("Muốn lên GPA X thì kỳ tới cần bao nhiêu?")
    st.caption("Tính GPA trung bình cần đạt trong số tín chỉ sắp học.")

    col1, col2 = st.columns(2)

    with col1:
        target_current_gpa = st.number_input(
            "GPA hiện tại",
            min_value=0.0,
            max_value=4.0,
            value=3.20,
            step=0.01,
            format="%.2f",
            key="target_current_gpa",
        )
        target_current_credits = st.number_input(
            "Tín chỉ đã tích lũy",
            min_value=0,
            value=80,
            step=1,
            key="target_current_credits",
        )

    with col2:
        desired_gpa = st.number_input(
            "GPA mục tiêu",
            min_value=0.0,
            max_value=4.0,
            value=3.60,
            step=0.01,
            format="%.2f",
            key="desired_gpa",
        )
        future_credits = st.number_input(
            "Tín chỉ sắp học",
            min_value=1,
            value=30,
            step=1,
            key="future_credits",
        )

    required_gpa, max_possible_gpa = calculate_target(
        target_current_gpa,
        target_current_credits,
        desired_gpa,
        future_credits,
    )

    if desired_gpa <= target_current_gpa:
        st.success(
            f"### ✅ Bạn đã đạt hoặc vượt mục tiêu {desired_gpa:.2f}\n"
            f"GPA hiện tại của bạn là **{target_current_gpa:.2f}**."
        )

    elif required_gpa > 4:
        denominator = 4 - desired_gpa
        if denominator > 0:
            needed_credits = math.ceil(
                ((desired_gpa - target_current_gpa) * target_current_credits)
                / denominator
            )
        else:
            needed_credits = None

        st.error(
            f"### ⚠️ Chưa thể đạt trong {future_credits:g} tín chỉ\n\n"
            f"Bạn sẽ cần GPA trung bình **{required_gpa:.2f}/4.00**.\n\n"
            f"Ngay cả khi toàn A, GPA tối đa sau {future_credits:g} tín chỉ "
            f"sẽ khoảng **{max_possible_gpa:.2f}**."
        )

        if needed_credits:
            st.info(
                f"Nếu giữ toàn A (4.0), bạn cần khoảng **{needed_credits} tín chỉ** "
                f"để chạm **{desired_gpa:.2f}**."
            )

    else:
        if required_gpa >= 3.7:
            advice = "Bạn sẽ cần phần lớn môn đạt **A**, có thể xen một số môn **B**."
        elif required_gpa >= 3.2:
            advice = "Bạn cần kết quả khá cao, thiên về **A/B**."
        elif required_gpa >= 2.5:
            advice = (
                "Bạn cần duy trì mức trung bình quanh **B**, "
                "có thể xen một số A/C tùy tín chỉ."
            )
        else:
            advice = "Mục tiêu này tương đối dễ đạt nếu duy trì kết quả ổn định."

        st.markdown(
            f"""
            <div class="result-card">
                <div class="muted">GPA TRUNG BÌNH CẦN ĐẠT</div>
                <div class="result-big">{required_gpa:.2f}</div>
                <p>trong <b>{future_credits:g} tín chỉ tiếp theo</b> để từ
                <b>{target_current_gpa:.2f}</b> lên <b>{desired_gpa:.2f}</b>.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.info(advice)


# ============================================================
# TAB 3 — WHAT IF
# ============================================================
with tab_sim:
    st.header("Nếu kỳ tới mình được...")
    st.caption("Nhập các môn dự kiến để xem GPA tích lũy có thể thay đổi thế nào.")

    sim_col1, sim_col2 = st.columns(2)

    with sim_col1:
        sim_current_gpa = st.number_input(
            "GPA hiện tại",
            min_value=0.0,
            max_value=4.0,
            value=3.42,
            step=0.01,
            format="%.2f",
            key="sim_current_gpa",
        )

    with sim_col2:
        sim_current_credits = st.number_input(
            "Tín chỉ hiện tại",
            min_value=0,
            value=86,
            step=1,
            key="sim_current_credits",
        )

    simulated_courses = st.data_editor(
        SIM_SAMPLE_DF,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Tên môn": st.column_config.TextColumn("Tên môn", width="large"),
            "Tín chỉ": st.column_config.NumberColumn(
                "Tín chỉ", min_value=0.5, step=0.5, format="%.1f"
            ),
            "Điểm hệ 10": st.column_config.NumberColumn(
                "Điểm hệ 10", min_value=0.0, max_value=10.0, step=0.1, format="%.1f"
            ),
        },
        key="sim_courses_editor",
    )

    sim_detail, future_gpa, sim_future_credits, _, _ = calculate_courses(
        simulated_courses
    )

    if sim_future_credits <= 0:
        st.info("Thêm ít nhất một môn giả lập.")
    else:
        projected_gpa = (
            sim_current_gpa * sim_current_credits + future_gpa * sim_future_credits
        ) / (sim_current_credits + sim_future_credits)

        change = projected_gpa - sim_current_gpa
        change_text = f"+{change:.2f}" if change >= 0 else f"{change:.2f}"

        st.markdown(
            f"""
            <div class="result-card">
                <div class="muted">GPA DỰ KIẾN</div>
                <div class="result-big">{projected_gpa:.2f}</div>
                <p>
                    Hiện tại: <b>{sim_current_gpa:.2f}</b>
                    &nbsp;→&nbsp;
                    Dự kiến: <b>{projected_gpa:.2f}</b>
                    &nbsp;(<b>{change_text}</b>)
                </p>
                <p>Xếp loại dự kiến: <b>{classification(projected_gpa)}</b></p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Chi tiết giả lập")
    st.dataframe(
        sim_detail,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Tín chỉ": st.column_config.NumberColumn(format="%.1f"),
            "Điểm hệ 10": st.column_config.NumberColumn(format="%.1f"),
            "Hệ 4": st.column_config.NumberColumn(format="%.1f"),
            "Điểm × TC": st.column_config.NumberColumn(format="%.1f"),
        },
    )


# ============================================================
# TAB 4 — RULES
# ============================================================
with tab_rules:
    st.header("Quy đổi điểm FTU")

    rules_df = pd.DataFrame(
        [
            ["8.5 – 10.0", "A", 4],
            ["7.0 – 8.4", "B", 3],
            ["5.5 – 6.9", "C", 2],
            ["4.0 – 5.4", "D", 1],
            ["0.0 – 3.9", "F", 0],
        ],
        columns=["Hệ 10", "Điểm chữ", "Hệ 4"],
    )

    st.dataframe(rules_df, use_container_width=True, hide_index=True)
    st.latex(r"GPA = \frac{\sum(\text{Điểm hệ 4} \times \text{Tín chỉ})}{\sum \text{Tín chỉ}}")

    st.subheader("Xếp loại")
    st.markdown(
        """
        - **3.60 – 4.00:** Xuất sắc
        - **3.20 – 3.59:** Giỏi
        - **2.50 – 3.19:** Khá
        - **2.20 – 2.49:** Trung bình khá
        - **2.00 – 2.19:** Trung bình
        """
    )

    st.warning(
        "Theo thông tin bạn cung cấp: nếu tín chỉ học lại vượt 5% tổng tín chỉ "
        "chương trình, xếp loại tốt nghiệp có thể bị giảm một bậc."
    )
