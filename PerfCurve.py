import streamlit as st
import numpy as np
import pandas as pd
import altair as alt
from functools import lru_cache

# ============================================================
# 기본 설정 (최적화)
# ============================================================
st.set_page_config(
    layout="wide",
    page_title="Compressor Performance Curve",
    initial_sidebar_state="collapsed"
)

st.markdown("######## 🔧 Compressor Performance Curve")

# 최소 CSS — 레이아웃 안정 + 제목 잘림 방지 + 컴팩트 포맷
st.markdown("""
<style>
    h1 {
        margin-bottom: 0.1rem !important;
    }
    html, body {
        background-color: #ffffff !important;
    }
    .block-container {
        background-color: #ffffff !important;
        font-size: 15px !important;
        padding: 1rem 0.3rem 0.1rem 1rem !important;
    }
    h1 {
        font-size: 1.5rem !important;
        margin-bottom: 0.3rem !important;
    }
    h2, h3, h4 {
        margin-top: 0.15rem !important;
        margin-bottom: 0.15rem !important;
        font-size: 1.3rem !important;
        white-space: nowrap;
    }
    .element-container { margin-bottom: 0.1rem !important; }
    .stDataFrame, .stTable, .stMarkdown, .stTextInput, .stNumberInput, .stSelectbox, .stButton, .stMetric {
        font-size: 15px !important;
    }
    
    /* 테두리 스타일 */
    .bordered-section {
        border: 1px solid #cccccc;
        border-radius: 6px;
        padding: 0.3rem;
        margin-bottom: 0.3rem;
        margin-top: 0.3rem;
    }
    
    /* 컨테이너 배경 흰색 */
    [data-testid="stContainer"] {
        background-color: white !important;
    }
    div[data-testid="stVerticalBlock"] > div > div {
        background-color: white !important;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# 초기화: 기본 데이터프레임을 session_state에 캐시
# ============================================================
if "default_df" not in st.session_state:
    st.session_state.default_df = pd.DataFrame({
        "Model": [
            "Atlas", "Atlas", "Atlas", "Atlas", "Atlas",
            "Techwin", "Techwin", "Techwin", "Techwin", "Techwin"
        ],
        "Pressure_kgcm2": [
            8.5, 8.0, 7.5, 7.0, 6.5,
            8.5, 8.0, 7.5, 7.0, 6.5
        ],
        "Flow_Nm3hr": [
            12800, 13800, 14700, 15200, 15800,
            13000, 14000, 14800, 15300, 15900
        ],
        "Power_kW": [
            1430, 1450, 1470, 1490, 1510,
            1390, 1410, 1430, 1450, 1470
        ]
    })

# 범위 설정값 초기화
_temp_df = st.session_state.default_df
if "range_defaults" not in st.session_state:
    st.session_state.range_defaults = {
        "pf_flow_min": float(_temp_df["Flow_Nm3hr"].min() * 0.95),
        "pf_flow_max": float(_temp_df["Flow_Nm3hr"].max() * 1.05),
        "pf_p_min": float(_temp_df["Pressure_kgcm2"].min() * 0.95),
        "pf_p_max": float(_temp_df["Pressure_kgcm2"].max() * 1.05),
        "pw_flow_min": float(_temp_df["Flow_Nm3hr"].min() * 0.95),
        "pw_flow_max": float(_temp_df["Flow_Nm3hr"].max() * 1.05),
        "pw_power_min": float(_temp_df["Power_kW"].min() * 0.95),
        "pw_power_max": float(_temp_df["Power_kW"].max() * 1.05),
    }

# 컬럼 너비 비율 세션 상태 초기화
if "col_ratio" not in st.session_state:
    st.session_state.col_ratio = [1, 2, 1]  # LEFT, MID, RIGHT 비율

# 스플리터 CSS 추가
st.markdown("""
<style>
    /* 스플리터 스타일 */
    .splitter {
        width: 4px;
        background: linear-gradient(90deg, #ddd 0%, #999 50%, #ddd 100%);
        cursor: col-resize;
        user-select: none;
        border-left: 1px solid #e0e0e0;
        border-right: 1px solid #e0e0e0;
        transition: background 0.2s;
        display: inline-block;
        height: 100%;
        vertical-align: top;
    }
    
    .splitter:hover {
        background: linear-gradient(90deg, #aaa 0%, #666 50%, #aaa 100%);
    }
    
    .splitter.active {
        background: linear-gradient(90deg, #66b3ff 0%, #0066ff 50%, #66b3ff 100%);
    }
    
    /* 컬럼 컨테이너 */
    .col-container {
        display: flex;
        gap: 0;
        width: 100%;
    }
    
    .col-left {
        flex: 1;
        overflow-y: auto;
        padding-right: 8px;
    }
    
    .col-mid {
        flex: 2;
        overflow-y: auto;
        padding: 0 4px;
    }
    
    .col-right {
        flex: 1;
        overflow-y: auto;
        padding-left: 8px;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# REACTIVE LAYOUT (반응형) - 균형 잡힌 3단 레이아웃
# LEFT(입력:25%) | MID(차트:50%) | RIGHT(설정:25%)
# ============================================================
colL, colM, colR = st.columns([1, 2, 1], gap="medium")


# ============================================================
# ◀ LEFT COLUMN : 1) 데이터 입력 + 2) 압력 계산
# ============================================================
with colL:

    with st.container(border=True):
        st.subheader("📊 데이터 입력")

        df = st.data_editor(
            st.session_state.default_df,
            num_rows="dynamic",
            key="table_input",
            use_container_width=True,
            height=200
        )

        # 타입 변환 한 번만 수행
        df["Model"] = df["Model"].astype(str)
        df["Pressure_kgcm2"] = df["Pressure_kgcm2"].astype(float)
        df["Flow_Nm3hr"] = df["Flow_Nm3hr"].astype(float)
        df["Power_kW"] = df["Power_kW"].astype(float)

    st.divider()
    models = df["Model"].unique().tolist()

    with st.container(border=True):
        st.subheader("⚙️ 압력 입력 및 계산")

        # ----------------------------------------------------------
        # 보간 함수 (캐시됨)
        # ----------------------------------------------------------
        @st.cache_data
        def interp_cached(pressure_col, flow_col, power_col, model, target_press):
            """캐시된 보간 계산"""
            d = df[df["Model"] == model].sort_values(pressure_col)
            return np.interp(target_press, d[pressure_col].values, d[flow_col].values)

        c1, c2 = st.columns(2)
        with c1:
            ref_model = st.selectbox("기준 모델", models, key="ref_model_select")
        with c2:
            cmp_model = st.selectbox("비교 모델", models, key="cmp_model_select")

        target_pressure = st.number_input(
            "Pressure (kg/cm²)", min_value=1.0, max_value=20.0,
            value=8.0, step=0.1, key="target_pressure_input"
        )

        # 보간 값 계산
        d_ref = df[df["Model"] == ref_model].sort_values("Pressure_kgcm2")
        d_cmp = df[df["Model"] == cmp_model].sort_values("Pressure_kgcm2")
        
        ref_flow = np.interp(target_pressure, d_ref["Pressure_kgcm2"].values, d_ref["Flow_Nm3hr"].values)
        cmp_flow = np.interp(target_pressure, d_cmp["Pressure_kgcm2"].values, d_cmp["Flow_Nm3hr"].values)

        d_ref_flow = df[df["Model"] == ref_model].sort_values("Flow_Nm3hr")
        d_cmp_flow = df[df["Model"] == cmp_model].sort_values("Flow_Nm3hr")
        
        ref_power = np.interp(ref_flow, d_ref_flow["Flow_Nm3hr"].values, d_ref_flow["Power_kW"].values)
        cmp_power = np.interp(cmp_flow, d_cmp_flow["Flow_Nm3hr"].values, d_cmp_flow["Power_kW"].values)

        cols_result = st.columns(2)
        with cols_result[0]:
            st.metric(f"📊 {ref_model}", f"{ref_flow:,.0f}", "Flow: Nm³/hr")
            st.metric(f"⚡ {ref_model}", f"{ref_power:,.0f}", "Power: kW")
        with cols_result[1]:
            st.metric(f"📊 {cmp_model}", f"{cmp_flow:,.0f}", "Flow: Nm³/hr")
            st.metric(f"⚡ {cmp_model}", f"{cmp_power:,.0f}", "Power: kW")




@st.cache_data
def make_pf_chart(df_hash):
    """캐시된 Pressure vs Flow 차트 (해시 기반)"""
    return alt.Chart(df).mark_line(point=True).encode(
        x="Flow_Nm3hr:Q",
        y="Pressure_kgcm2:Q",
        color="Model:N",
        tooltip=["Model", "Pressure_kgcm2", "Flow_Nm3hr"]
    ).properties(height=360)


@st.cache_data
def make_pw_chart(df_hash):
    """캐시된 Flow vs Power 차트 (해시 기반)"""
    return alt.Chart(df).mark_line(point=True).encode(
        x="Flow_Nm3hr:Q",
        y="Power_kW:Q",
        color="Model:N",
        tooltip=["Model", "Flow_Nm3hr", "Power_kW"]
    ).properties(height=360)


# ============================================================
# ▶ RIGHT COLUMN (RANGE 설정)
# ============================================================
with colR:
    with st.container(border=True):
        st.subheader("⚙️ 설정")
        
        # Feature toggles
        show_cmp_lines = st.checkbox("비교 모델 표시", value=True, key="show_cmp_lines")
        show_deltas = st.checkbox("값 표시", value=True, key="show_deltas")
        
        st.divider()

        # Pressure vs Flow ranges
        _pf_flow_min = float(df["Flow_Nm3hr"].min()*0.95)
        _pf_flow_max = float(df["Flow_Nm3hr"].max()*1.05)
        _pf_p_min = float(df["Pressure_kgcm2"].min()*0.95)
        _pf_p_max = float(df["Pressure_kgcm2"].max()*1.05)

        st.markdown("**📉 Pressure vs Flow**", help="압력-유량 그래프 범위")
        pf_col1, pf_col2 = st.columns(2)
        with pf_col1:
            p_flow_min = st.number_input(
                "Flow Min",
                value=_pf_flow_min,
                min_value=0.0,
                max_value=_pf_flow_max * 10,
                step=1.0,
                key="pf_flow_min"
            )
        with pf_col2:
            p_flow_max = st.number_input(
                "Flow Max",
                value=_pf_flow_max,
                min_value=0.0,
                max_value=_pf_flow_max * 10,
                step=1.0,
                key="pf_flow_max"
            )
        
        pp_col1, pp_col2 = st.columns(2)
        with pp_col1:
            p_min = st.number_input(
                "Pressure Min",
                value=_pf_p_min,
                min_value=0.0,
                max_value=_pf_p_max * 2,
                step=0.1,
                key="pf_p_min"
            )
        with pp_col2:
            p_max = st.number_input(
                "Pressure Max",
                value=_pf_p_max,
                min_value=0.0,
                max_value=_pf_p_max * 2,
                step=0.1,
                key="pf_p_max"
            )

        st.divider()

        # Flow vs Power ranges
        _pw_flow_min = float(df["Flow_Nm3hr"].min()*0.95)
        _pw_flow_max = float(df["Flow_Nm3hr"].max()*1.05)
        _pw_power_min = float(df["Power_kW"].min()*0.95)
        _pw_power_max = float(df["Power_kW"].max()*1.05)

        st.markdown("**⚡ Flow vs Power**", help="유량-전력 그래프 범위")
        pwf_col1, pwf_col2 = st.columns(2)
        with pwf_col1:
            pw_flow_min = st.number_input(
                "Flow Min",
                value=_pw_flow_min,
                min_value=0.0,
                max_value=_pw_flow_max * 10,
                step=1.0,
                key="pw_flow_min"
            )
        with pwf_col2:
            pw_flow_max = st.number_input(
                "Flow Max",
                value=_pw_flow_max,
                min_value=0.0,
                max_value=_pw_flow_max * 10,
                step=1.0,
                key="pw_flow_max"
            )
        
        pwp_col1, pwp_col2 = st.columns(2)
        with pwp_col1:
            pw_power_min = st.number_input(
                "Power Min",
                value=_pw_power_min,
                min_value=0.0,
                max_value=_pw_power_max * 2,
                step=0.1,
                key="pw_power_min"
            )
        with pwp_col2:
            pw_power_max = st.number_input(
                "Power Max",
                value=_pw_power_max,
                min_value=0.0,
                max_value=_pw_power_max * 2,
                step=0.1,
                key="pw_power_max"
            )

        st.divider()
        
        # Reset button - clear widget keys to reset values
        if st.button("🔄 범위 초기화", key="reset_ranges", use_container_width=True):
            keys_to_clear = ["pf_flow_min", "pf_flow_max", "pf_p_min", "pf_p_max",
                           "pw_flow_min", "pw_flow_max", "pw_power_min", "pw_power_max"]
            for key in keys_to_clear:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()


# ============================================================
# ◀ MID COLUMN : 4) Pressure vs Flow / 5) Flow vs Power
# ============================================================
with colM:
    # 동적 차트 크기 설정
    chart_height = 350

    with st.container(border=True):
        st.subheader("📉 Pressure vs Flow")

        chart1 = make_pf_chart(hash(df.values.tobytes()))

        vline1 = alt.Chart(pd.DataFrame({"Flow_Nm3hr": [ref_flow]})).mark_rule(
            strokeDash=[3,3], color="red"
        ).encode(x="Flow_Nm3hr:Q")

        hline1 = alt.Chart(pd.DataFrame({"Pressure_kgcm2": [target_pressure]})).mark_rule(
            strokeDash=[3,3], color="red"
        ).encode(y="Pressure_kgcm2:Q")

        # comparison model guide lines (optional)
        vline_cmp1 = None
        if show_cmp_lines:
            vline_cmp1 = alt.Chart(pd.DataFrame({"Flow_Nm3hr": [cmp_flow]})).mark_rule(
                strokeDash=[4,2], color="blue"
            ).encode(x="Flow_Nm3hr:Q")

        # apply range (values come from colR inputs)
        chart1 = chart1.encode(
            x=alt.X("Flow_Nm3hr:Q").scale(domain=[p_flow_min, p_flow_max]),
            y=alt.Y("Pressure_kgcm2:Q").scale(domain=[p_min, p_max])
        )

        # build final layered chart (include cmp vertical line when requested)
        final_pf = chart1 + vline1 + hline1
        if show_cmp_lines and vline_cmp1 is not None:
            final_pf = final_pf + vline_cmp1

        st.altair_chart(final_pf.properties(height=chart_height, padding={"left": 40, "right": 40, "top": 10, "bottom": 10}), use_container_width=True)

        if show_deltas:
            flow_diff = cmp_flow - ref_flow
            flow_pct = (flow_diff / ref_flow * 100) if ref_flow != 0 else 0.0
            power_diff = cmp_power - ref_power
            power_pct = (power_diff / ref_power * 100) if ref_power != 0 else 0.0

            mm1, mm2 = st.columns([1,1])
            mm1.metric(label="Flow Δ", value=f"{cmp_flow:,.0f}", delta=f"{flow_diff:+,.0f} ({flow_pct:+.1f}%)")
            mm2.metric(label="Power Δ", value=f"{cmp_power:,.0f}", delta=f"{power_diff:+.0f} ({power_pct:+.1f}%)")

    with st.container(border=True):
        st.subheader("⚡ Flow vs Power")

        chart2 = make_pw_chart(hash(df.values.tobytes()))

        vline2 = alt.Chart(pd.DataFrame({"Flow_Nm3hr": [ref_flow]})).mark_rule(
            strokeDash=[3,3], color="red"
        ).encode(x="Flow_Nm3hr:Q")

        hline2 = alt.Chart(pd.DataFrame({"Power_kW": [ref_power]})).mark_rule(
            strokeDash=[3,3], color="red"
        ).encode(y="Power_kW:Q")

        # comparison model guide lines (optional)
        vline_cmp2 = None
        hline_cmp2 = None
        if show_cmp_lines:
            vline_cmp2 = alt.Chart(pd.DataFrame({"Flow_Nm3hr": [cmp_flow]})).mark_rule(
                strokeDash=[4,2], color="blue"
            ).encode(x="Flow_Nm3hr:Q")

            hline_cmp2 = alt.Chart(pd.DataFrame({"Power_kW": [cmp_power]})).mark_rule(
                strokeDash=[4,2], color="blue"
            ).encode(y="Power_kW:Q")

        chart2 = chart2.encode(
            x=alt.X("Flow_Nm3hr:Q").scale(domain=[pw_flow_min, pw_flow_max]),
            y=alt.Y("Power_kW:Q").scale(domain=[pw_power_min, pw_power_max])
        )

        final_pw = chart2 + vline2 + hline2
        if show_cmp_lines and vline_cmp2 is not None:
            final_pw = final_pw + vline_cmp2
            if hline_cmp2 is not None:
                final_pw = final_pw + hline_cmp2

        st.altair_chart(final_pw.properties(height=chart_height, padding={"left": 40, "right": 40, "top": 10, "bottom": 10}), use_container_width=True)

        if show_deltas:
            mm1, mm2 = st.columns([1,1])
            mm1.metric(label="Flow Δ", value=f"{cmp_flow:,.0f}", delta=f"{(cmp_flow-ref_flow):+.0f} ({((cmp_flow-ref_flow)/ref_flow*100) if ref_flow!=0 else 0:+.1f}%)")
            mm2.metric(label="Power Δ", value=f"{cmp_power:,.0f}", delta=f"{(cmp_power-ref_power):+.0f} ({((cmp_power-ref_power)/ref_power*100) if ref_power!=0 else 0:+.1f}%)")
