import streamlit as st
import plotly.graph_objects as go
import numpy as np
import pandas as pd
import uuid

# ============================================================
# 페이지 설정
# ============================================================
st.set_page_config(
    layout="wide",
    page_title="MACC Chart Generator",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
/* 사이드바 설정 */
section[data-testid="stSidebar"] {
    min-width: 200px !important;
    max-width: 1200px !important;
}
section[data-testid="stSidebar"] > div {
    width: 100% !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    width: 100% !important;
}
/* 메인 영역 설정 */
.main .block-container {
    padding: 1rem 2rem !important;
    max-width: 100% !important;
}
/* 앱 배경색 */
.stApp {
    background-color: #ffffff !important;
}
/* 헤더 레벨별 스타일 */
.header-level1 {
    background-color: #1e3a5f;
    color: white;
    padding: 15px 20px;
    border-radius: 8px;
    margin-bottom: 15px;
    font-size: 20px;
    font-weight: 600;
}
.header-level2 {
    background-color: #2c5f7d;
    color: white;
    padding: 12px 18px;
    border-radius: 8px;
    margin-top: 15px;
    margin-bottom: 12px;
    font-size: 18px;
    font-weight: 500;
}
.main-title {
    background-color: #1e3a5f;
    color: white;
    padding: 20px 30px;
    border-radius: 8px;
    margin-top: 0px;
    margin-bottom: 10px;
    font-size: 32px;
    font-weight: 600;
}
.subtitle {
    color: #666;
    font-size: 18px;
    margin-top: 5px;
    margin-bottom: 20px;
}
/* 통계 카드 스타일 */
.stats-card {
    background: #4a90e2;
    border-radius: 12px;
    padding: 10px 12px;
    margin: 0;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    color: white;
}
.stats-card h3 {
    font-size: 16px;
    font-weight: 500;
    margin: 0 0 4px 0;
    opacity: 0.9;
}
.stats-card .value-container {
    display: flex;
    align-items: baseline;
    gap: 8px;
}
.stats-card .value {
    font-size: 30px;
    font-weight: 700;
    margin: 0;
    line-height: 1;
}
.stats-card .unit {
    font-size: 16px;
    opacity: 0.8;
}
</style>
""", unsafe_allow_html=True)

# JavaScript for responsive chart resizing
st.markdown("""
<script>
window.addEventListener('load', function() {
    // Function to resize all Plotly charts
    function resizeCharts() {
        const charts = document.querySelectorAll('.js-plotly-plot');
        charts.forEach(chart => {
            if (window.Plotly) {
                window.Plotly.Plots.resize(chart);
            }
        });
    }
    
    // Watch for sidebar toggle
    const targetNode = document.querySelector('section[data-testid="stSidebar"]');
    if (targetNode) {
        const config = { attributes: true, attributeFilter: ['aria-expanded'] };
        const callback = function(mutationsList, observer) {
            setTimeout(resizeCharts, 300);
        };
        const observer = new MutationObserver(callback);
        observer.observe(targetNode, config);
    }
    
    // Listen for window resize
    window.addEventListener('resize', function() {
        setTimeout(resizeCharts, 100);
    });
});
</script>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">MACC (Marginal Abatement Cost Curve)</div>', unsafe_allow_html=True)

# ============================================================
# 세션 상태 초기화
# ============================================================
if "default_data" not in st.session_state:
    st.session_state.default_data = pd.DataFrame({
        "Measure": [
            "Energy Efficiency", 
            "Solar", 
            "Wind", 
            "Carbon Capture", 
            "Electric Vehicles",
            "Geothermal",
            "Nuclear",
            "Biomass",
            "Hydropower",
            "Energy Storage"
        ],
        "Emissions_Reduction_Mt": [50, 20, 10, 80, 30, 15, 40, 25, 35, 20],
        "Energy_Usage_TWh": [100, 150, 80, 500, 200, 120, 300, 180, 250, 150],
        "Total_Investment_M": [-1000, -300, 100, 7200, -300, 400, 2800, 200, -175, 500]
    })
    # 단위 투자비 자동 계산
    st.session_state.default_data['Unit_Cost_per_ton'] = (
        st.session_state.default_data['Total_Investment_M'] / 
        st.session_state.default_data['Emissions_Reduction_Mt']
    )
    # 단위 투자비로 정렬
    st.session_state.default_data = st.session_state.default_data.sort_values('Unit_Cost_per_ton').reset_index(drop=True)

# ============================================================
# 사이드바 - 데이터 설정 + 차트 설정
# ============================================================
with st.sidebar:
    st.markdown('<div class="header-level1">데이터 설정</div>', unsafe_allow_html=True)
    
    # 데이터 에디터
    st.markdown('<div class="header-level2">감축 수단 데이터</div>', unsafe_allow_html=True)
    
    # 데이터 에디터 표시를 위해 단위 투자비 계산
    display_data = st.session_state.default_data.copy()
    display_data['Unit_Cost_per_ton'] = display_data['Total_Investment_M'] / display_data['Emissions_Reduction_Mt']
    
    # 행 수에 따라 높이 계산 (헤더 35px + 각 행 35px + 여유 40px for add/delete buttons)
    calculated_height = 35 + (len(display_data) * 35) + 40
    
    df_edited = st.data_editor(
        display_data,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        height=calculated_height,
        key="macc_data_editor",
        column_config={
            "Measure": st.column_config.TextColumn(
                "감축 수단",
                help="CO₂ 감축 기술/방법",
                width="small"
            ),
            "Emissions_Reduction_Mt": st.column_config.NumberColumn(
                "감축량 (Mt)",
                help="Million Tons CO₂ 감축량",
                format="%.1f",
                width="small"
            ),
            "Energy_Usage_TWh": st.column_config.NumberColumn(
                "에너지 (TWh)",
                help="연간 에너지 사용량 (Terawatt-hours)",
                format="%.0f",
                width="small"
            ),
            "Total_Investment_M": st.column_config.NumberColumn(
                "투자비 ($M)",
                help="총 투자 비용 (Million USD, 음수는 이익)",
                format="%.0f",
                width="small"
            ),
            "Unit_Cost_per_ton": st.column_config.NumberColumn(
                "단위비용 ($/t)",
                help="톤당 투자 비용 (자동 계산)",
                format="%.1f",
                disabled=True,
                width="small"
            )
        },
        column_order=["Measure", "Emissions_Reduction_Mt", "Energy_Usage_TWh", "Total_Investment_M", "Unit_Cost_per_ton"]
    )
    
    # 저장 버튼
    col_save1, col_save2 = st.columns(2)
    with col_save1:
        if st.button("💾 저장", use_container_width=True, type="primary"):
            # 단위 투자비 재계산
            df_edited['Unit_Cost_per_ton'] = df_edited['Total_Investment_M'] / df_edited['Emissions_Reduction_Mt']
            st.session_state.default_data = df_edited.copy()
            st.success("✅ 저장됨!")
            st.rerun()
    
    with col_save2:
        if st.button("↩️ 취소", use_container_width=True):
            st.rerun()
    
    st.divider()
    
    # 감축 목표선 설정
    st.markdown('<div class="header-level2">감축 목표선</div>', unsafe_allow_html=True)
    
    if "target_enabled" not in st.session_state:
        st.session_state.target_enabled = True
    if "target_value" not in st.session_state:
        st.session_state.target_value = 200.0
    
    col_target1, col_target2 = st.columns([1, 2])
    with col_target1:
        if st.button(
            "🎯 목표선",
            key="toggle_target",
            use_container_width=True,
            type="primary" if st.session_state.target_enabled else "secondary"
        ):
            st.session_state.target_enabled = not st.session_state.target_enabled
            st.rerun()
    
    with col_target2:
        if st.session_state.target_enabled:
            st.session_state.target_value = st.number_input(
                "Mt CO₂",
                min_value=0.0,
                max_value=1000.0,
                value=st.session_state.target_value,
                step=10.0,
                key="target_input",
                label_visibility="collapsed"
            )
    
    st.divider()
    
    # 리셋 버튼
    if st.button("🔄 데이터 초기화", use_container_width=True):
        st.session_state.default_data = pd.DataFrame({
            "Measure": [
                "Energy Efficiency", 
                "Solar", 
                "Wind", 
                "Carbon Capture", 
                "Electric Vehicles",
                "Geothermal",
                "Nuclear",
                "Biomass",
                "Hydropower",
                "Energy Storage"
            ],
            "Emissions_Reduction_Mt": [50, 20, 10, 80, 30, 15, 40, 25, 35, 20],
            "Energy_Usage_TWh": [100, 150, 80, 500, 200, 120, 300, 180, 250, 150],
            "Total_Investment_M": [-1000, -300, 100, 7200, -300, 400, 2800, 200, -175, 500]
        })
        st.session_state.default_data['Unit_Cost_per_ton'] = (
            st.session_state.default_data['Total_Investment_M'] / 
            st.session_state.default_data['Emissions_Reduction_Mt']
        )
        # 단위 투자비로 정렬
        st.session_state.default_data = st.session_state.default_data.sort_values('Unit_Cost_per_ton').reset_index(drop=True)
        st.rerun()
    
    st.divider()
    
    # 차트 설정
    st.markdown('<div class="header-level2">차트 설정</div>', unsafe_allow_html=True)
    
    chart_title = ""
    
    show_values = st.checkbox("값 표시", value=True)
    show_grid = st.checkbox("그리드 표시", value=True)
    
    st.divider()
    
    # 탄소가격 설정
    st.markdown('<div class="header-level2">탄소가격 기준선</div>', unsafe_allow_html=True)
    
    carbon_prices = {
        "한국": {"price": 12, "color": "blue", "symbol": "🇰🇷"},
        "미국": {"price": 32, "color": "green", "symbol": "🇺🇸"},
        "EU": {"price": 85, "color": "red", "symbol": "🇪🇺"}
    }
    
    # 각 지역별 토글 버튼과 가격 조정
    if "carbon_enabled" not in st.session_state:
        st.session_state.carbon_enabled = {region: True for region in carbon_prices.keys()}
    
    adjusted_prices = {}
    for region, info in carbon_prices.items():
        col1, col2 = st.columns([1, 3])
        with col1:
            if st.button(
                f"{info['symbol']} {region}",
                key=f"toggle_{region}",
                use_container_width=True,
                type="primary" if st.session_state.carbon_enabled[region] else "secondary"
            ):
                st.session_state.carbon_enabled[region] = not st.session_state.carbon_enabled[region]
                st.rerun()
        
        with col2:
            if st.session_state.carbon_enabled[region]:
                adjusted_prices[region] = st.number_input(
                    "$/ton",
                    min_value=0.0,
                    max_value=500.0,
                    value=float(info["price"]),
                    step=1.0,
                    key=f"price_{region}",
                    label_visibility="collapsed"
                )

# ============================================================
# 메인 영역 - 차트 및 통계
# ============================================================

# 차트에 사용할 데이터는 저장된 데이터
df = st.session_state.default_data.copy()

# 데이터가 비어있으면 경고 표시
if df.empty or len(df) == 0:
    st.warning("데이터를 입력해주세요.")
    st.stop()

# 통계 카드 (차트 위)
st.markdown("<br>", unsafe_allow_html=True)
stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4, gap="small")

# 원본 데이터의 절댓값 사용
total_reduction = df['Emissions_Reduction_Mt'].abs().sum()
avg_unit_cost = (df['Unit_Cost_per_ton'] * df['Emissions_Reduction_Mt'].abs()).sum() / total_reduction
profitable_measures = len(df[df['Unit_Cost_per_ton'] < 0])
total_investment = df['Total_Investment_M'].sum()

with stat_col1:
    st.markdown(f"""
    <div class="stats-card">
        <h3>총 감축량</h3>
        <div class="value-container">
            <div class="value">{total_reduction:.1f}</div>
            <div class="unit">Mt CO₂</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with stat_col2:
    st.markdown(f"""
    <div class="stats-card">
        <h3>평균 단위비용</h3>
        <div class="value-container">
            <div class="value">${avg_unit_cost:.1f}</div>
            <div class="unit">/ton (가중 평균)</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with stat_col3:
    st.markdown(f"""
    <div class="stats-card">
        <h3>이익 창출 수단</h3>
        <div class="value-container">
            <div class="value">{profitable_measures}</div>
            <div class="unit">/ {len(df)}개 수단</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with stat_col4:
    st.markdown(f"""
    <div class="stats-card">
        <h3>총 투자비</h3>
        <div class="value-container">
            <div class="value">{total_investment:.0f}</div>
            <div class="unit">Million USD</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# 차트 타입 선택 (Pills 스타일)
col1, col2 = st.columns([1, 4])
with col1:
    if "chart_mode" not in st.session_state:
        st.session_state.chart_mode = "탄소"
    
    chart_mode = st.pills(
        "차트 기준",
        ["탄소", "에너지"],
        default=st.session_state.chart_mode,
        label_visibility="collapsed",
        key="chart_mode_selector"
    )
    
    # 선택이 변경되면 세션 상태 업데이트
    if chart_mode != st.session_state.chart_mode:
        st.session_state.chart_mode = chart_mode
        st.rerun()

# 차트 타입 결정
chart_type = "탄소 기준" if st.session_state.chart_mode == "탄소" else "에너지 기준"

# 단위 투자비 재계산 (편집 반영)
df['Unit_Cost_per_ton'] = df['Total_Investment_M'] / df['Emissions_Reduction_Mt']

# 에너지 기준 단위 비용 계산 (결측값 처리)
df['Energy_Usage_TWh'] = df['Energy_Usage_TWh'].fillna(1)  # 0으로 나누는 것을 방지
df['Unit_Cost_per_TWh'] = df['Total_Investment_M'] / df['Energy_Usage_TWh']

# 차트 타입에 따라 정렬 기준과 X축 값 선택
if chart_type == "탄소 기준":
    sort_column = 'Unit_Cost_per_ton'
    x_column = 'Emissions_Reduction_Mt'
    y_column = 'Unit_Cost_per_ton'
    x_label = "Emissions Reduction (Million Tons CO₂)"
    y_label = "Cost per Ton of CO₂ Reduced ($)"
else:  # 에너지 기준
    sort_column = 'Unit_Cost_per_TWh'
    x_column = 'Energy_Usage_TWh'
    y_column = 'Unit_Cost_per_TWh'
    x_label = "Energy Usage (Terawatt-hours)"
    y_label = "Cost per TWh ($M)"

# 데이터 정렬 - 선택된 기준으로
df_sorted = df.sort_values(sort_column, ascending=True).reset_index(drop=True).copy()

# 감축량/에너지 절댓값 확인 (결측값이 있으면 0으로 대체)
if x_column in df_sorted.columns:
    df_sorted[x_column] = df_sorted[x_column].fillna(0).abs()
else:
    st.error(f"컬럼 '{x_column}'을 찾을 수 없습니다.")
    st.stop()

# X 위치 계산 (누적)
x_positions = []
cumulative = 0
for i, row in df_sorted.iterrows():
    x_positions.append(cumulative)
    cumulative += row[x_column]

# 막대 중간점 계산
bar_midpoints = [x_positions[i] + df_sorted.iloc[i][x_column]/2 
                 for i in range(len(df_sorted))]

# 색상 맵 생성
unit_costs = df_sorted[y_column].values
colors = unit_costs

# Plotly Figure 생성 (완전히 새로운 객체)
fig = go.Figure()
fig_id = str(uuid.uuid4())  # 고유 ID 생성

# Y 위치 계산 (모든 막대는 0에서 시작)
y_positions = []

for i in range(len(df_sorted)):
    unit_cost = df_sorted.iloc[i][y_column]
    
    # 모든 막대는 y=0에서 시작해서 unit_cost만큼 위/아래로
    y_positions.append((0, unit_cost))

# MACC 막대 추가
for i in range(len(df_sorted)):
    measure = df_sorted.iloc[i]['Measure']
    x_value = df_sorted.iloc[i][x_column]  # 이미 절댓값 적용됨
    unit_cost = df_sorted.iloc[i][y_column]
    total_cost = df_sorted.iloc[i]['Total_Investment_M']
    x_start = x_positions[i]
    x_end = x_start + x_value
    y_base, y_top = y_positions[i]  # 튜플로 받기
    
    # None 값 처리
    unit_cost = unit_cost if unit_cost is not None else 0
    total_cost = total_cost if total_cost is not None else 0
    x_value = x_value if x_value is not None else 0
    
    # 호버 텍스트 (차트 타입에 따라 다르게)
    if chart_type == "탄소 기준":
        hover_text = (
            f"<b>{measure}</b><br>"
            f"탄소감축: {x_value:.1f} Mt CO₂<br>"
            f"단위 투자비: ${unit_cost:.1f}/ton<br>"
            f"총 투자비: ${total_cost:.0f}M"
        )
    else:  # 에너지 기준
        hover_text = (
            f"<b>{measure}</b><br>"
            f"에너지절감: {x_value:.0f} TWh<br>"
            f"단위 투자비: ${unit_cost:.1f}M/TWh<br>"
            f"총 투자비: ${total_cost:.0f}M"
        )
    
    # 막대 색상 결정 (단위 비용 기반)
    if unit_cost < 0:
        color = 'rgba(67, 147, 195, 0.85)'  # 파란색 (이익)
    elif unit_cost < 30:
        color = 'rgba(115, 209, 139, 0.85)'  # 녹색 (저비용)
    elif unit_cost < 60:
        color = 'rgba(168, 120, 195, 0.85)'  # 보라색 (중간비용)
    else:
        color = 'rgba(241, 128, 73, 0.85)'   # 주황색 (고비용)
    
    # 채워진 사각형 영역 그리기 (Shape 사용)
    # y0는 항상 작은 값, y1은 큰 값이어야 함
    fig.add_shape(
        type="rect",
        x0=x_start,
        y0=min(y_base, y_top),
        x1=x_end,
        y1=max(y_base, y_top),
        fillcolor=color,
        line=dict(color='rgba(255,255,255,0.8)', width=2),
        layer='below'
    )
    
    # 호버 정보를 위한 투명한 scatter 추가
    fig.add_trace(go.Scatter(
        x=[bar_midpoints[i]],
        y=[(y_base + y_top) / 2],
        mode='markers',
        marker=dict(size=1, color='rgba(0,0,0,0)'),
        hovertemplate=hover_text + '<extra></extra>',
        showlegend=False,
        name=measure
    ))
    
    # 값 표시
    if show_values:
        # 막대 중앙에 레이블 표시
        label_y = (y_base + y_top) / 2
        fig.add_annotation(
            x=bar_midpoints[i],
            y=label_y,
            text=f"<b>{measure}</b>",
            showarrow=False,
            font=dict(size=9, color='white', family='Arial Black'),
            bgcolor='rgba(0,0,0,0.5)',
            bordercolor='rgba(255,255,255,0.3)',
            borderwidth=1,
            borderpad=3
        )

# 탄소가격 기준선 추가 (탄소 기준일 때만)
if adjusted_prices and chart_type == "탄소 기준":
    # 주석 위치를 분산시키기 위한 오프셋
    annotation_offsets = {"한국 K-ETS": 0, "미국 California": 1, "EU ETS": 2}
    
    for idx, (region, price) in enumerate(adjusted_prices.items()):
        color = carbon_prices[region]["color"]
        symbol = carbon_prices[region]["symbol"]
        
        # 기준선 그리기
        fig.add_hline(
            y=price,
            line_dash="dash",
            line_color=color,
            line_width=2.5
        )
        
        # 기준선 이름 레이블 (왼쪽)
        fig.add_annotation(
            x=0,
            y=price,
            text=f"<b>{symbol} {region}</b>",
            showarrow=False,
            xanchor="left",
            yanchor="middle",
            xshift=5,
            font=dict(size=11, color=color, family="Arial"),
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor=color,
            borderwidth=1,
            borderpad=4
        )
        
        # 가격 레이블 (오른쪽)
        fig.add_annotation(
            x=1,
            xref="paper",
            y=price,
            text=f"<b>${price}/ton</b>",
            showarrow=False,
            xanchor="right",
            yanchor="middle",
            xshift=-5,
            font=dict(size=10, color=color),
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor=color,
            borderwidth=1,
            borderpad=3
        )

# 감축 목표선 추가 (탄소 기준일 때만)
if st.session_state.target_enabled and chart_type == "탄소 기준":
    fig.add_vline(
        x=st.session_state.target_value,
        line_dash="dash",
        line_color="purple",
        line_width=3,
        annotation_text=f"목표: {st.session_state.target_value:.0f} Mt CO₂",
        annotation_position="top",
        annotation=dict(
            font=dict(size=12, color="purple", family="Arial"),
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="purple",
            borderwidth=2,
            borderpad=4
        )
    )

# 레이아웃 설정
# Y축 범위 계산 (차트 타입에 따라 다르게)
if chart_type == "탄소 기준":
    y_min = min(df_sorted[y_column].min() - 5, -25)
    y_max = max(df_sorted[y_column].max() + 10, 100)
else:  # 에너지 기준
    y_range = df_sorted[y_column].max() - df_sorted[y_column].min()
    y_min = df_sorted[y_column].min() - y_range * 0.1
    y_max = df_sorted[y_column].max() + y_range * 0.1

fig.update_layout(
    title=dict(
        text="",
        font=dict(size=1)
    ),
    xaxis=dict(
        title=dict(
            text=x_label,
            font=dict(size=14)
        ),
        tickfont=dict(size=12),
        showgrid=show_grid,
        gridcolor='rgba(200,200,200,0.3)',
        tickangle=-45
    ),
    yaxis=dict(
        title=dict(
            text=y_label,
            font=dict(size=14)
        ),
        tickfont=dict(size=12),
        showgrid=show_grid,
        gridcolor='rgba(200,200,200,0.3)',
        zeroline=True,
        zerolinewidth=2,
        zerolinecolor='rgba(0,0,0,0.5)',
        range=[y_min, y_max]
    ),
    plot_bgcolor='rgba(245,245,245,0.8)',
    paper_bgcolor='white',
    height=600,
    hovermode='closest',
    showlegend=False,
    barmode='overlay',
    autosize=True,
    margin=dict(t=20)
)

# 차트 표시
# 데이터와 figure ID를 키로 사용
chart_key = f"macc_{fig_id}_{abs(hash(df.to_json()))}"
st.plotly_chart(fig, use_container_width=True, key=chart_key, config={'responsive': True})

# ============================================================
# 사용 가이드
# ============================================================
with st.expander("📖 사용 가이드"):
    st.markdown("""
    ### MACC (Marginal Abatement Cost Curve) 차트란?
    
    **한계 감축 비용 곡선**은 다양한 CO₂ 감축 수단의 효과와 비용을 시각화한 차트입니다.
    
    #### 차트 해석:
    - **X축**: CO₂ 감축량 (Million Tons)
    - **Y축**: 톤당 감축 비용 ($)
    - **막대 너비**: 각 수단의 감축량
    - **막대 높이**: 톤당 비용 (음수는 이익 창출)
    
    #### 색상 의미:
    - 🟢 **녹색**: 이익 창출 (비용 < $0)
    - 🟡 **노란색**: 저비용 ($0-30)
    - 🟠 **주황색**: 중간비용 ($30-60)
    - 🔴 **빨간색**: 고비용 (> $60)
    
    #### 데이터 입력:
    1. 우측 데이터 설정 패널에서 데이터를 직접 편집하세요
    2. 행 추가/삭제가 가능합니다
    3. 차트 설정을 변경하여 원하는 스타일로 조정하세요
    
    #### 팁:
    - 음수 비용은 해당 수단이 비용 절감 효과가 있음을 의미합니다
    - 비용 기준으로 자동 정렬되어 효율적인 순서로 표시됩니다
    """)

# ============================================================
# 데이터 테이블 (정렬된 데이터) - 전체 너비
# ============================================================
st.divider()
st.markdown('<div class="header-level2">정렬된 데이터 (단위 투자비 순)</div>', unsafe_allow_html=True)

# 정렬된 데이터에 추가 계산 컬럼 추가
df_display = df_sorted.copy()
df_display['Cumulative_Reduction'] = df_display['Emissions_Reduction_Mt'].abs().cumsum()

st.dataframe(
    df_display,
    column_config={
        "Measure": "감축 수단",
        "Emissions_Reduction_Mt": st.column_config.NumberColumn(
            "감축량 (Mt)",
            format="%.1f"
        ),
        "Energy_Usage_TWh": st.column_config.NumberColumn(
            "에너지사용량 (TWh)",
            format="%.0f"
        ),
        "Total_Investment_M": st.column_config.NumberColumn(
            "총 투자비 ($M)",
            format="%.0f"
        ),
        "Unit_Cost_per_ton": st.column_config.NumberColumn(
            "단위 투자비 ($/ton)",
            format="%.1f"
        ),
        "Cumulative_Reduction": st.column_config.NumberColumn(
            "누적 감축량 (Mt)",
            format="%.1f"
        )
    },
    use_container_width=True,
    hide_index=True
)

# ============================================================
# 디버그: 정렬된 순서 확인
# ============================================================
with st.expander("🔍 정렬 확인 (디버그)", expanded=False):
    st.write("**원본 입력 데이터:**")
    st.dataframe(df)
    
    st.write(f"**{chart_type} 순서로 정렬된 데이터:**")
    debug_df = df_sorted[['Measure', sort_column, 'Total_Investment_M', x_column]].copy()
    
    # X 위치 미리 계산하여 표시
    debug_x_positions = []
    debug_cumulative = 0
    for idx in range(len(debug_df)):
        debug_x_positions.append(debug_cumulative)
        debug_cumulative += df_sorted.iloc[idx][x_column]
    
    debug_df['X_Start'] = debug_x_positions
    debug_df['X_End'] = [debug_x_positions[i] + df_sorted.iloc[i][x_column] for i in range(len(debug_df))]
    
    # Y 위치 미리 계산하여 표시
    debug_y_positions = []
    
    for idx in range(len(debug_df)):
        unit_cost = df_sorted.iloc[idx][y_column]
        # 모든 막대는 0에서 시작
        y_start = 0
        y_end = unit_cost
        debug_y_positions.append((y_start, y_end))
    
    debug_df['Y_Start'] = [y[0] for y in debug_y_positions]
    debug_df['Y_End'] = [y[1] for y in debug_y_positions]
    
    st.dataframe(debug_df)
    
    st.write(f"**Y축 범위: {df_sorted[y_column].min():.1f} ~ {df_sorted[y_column].max():.1f}**")
