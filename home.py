import streamlit as st
import pandas as pd
import os

from utils.theme import render_sidebar_footer, inject_kpi_style

st.set_page_config(page_title="Olist 이커머스 대시보드", page_icon="🛒", layout="wide")

render_sidebar_footer()
inject_kpi_style()

st.markdown("""
<style>
div[data-testid="column"] { display: flex; }
div[data-testid="column"] > div { width: 100%; }
div[data-testid="stVerticalBlockBorderWrapper"] {
    height: 100%;
    display: flex;
}
div[data-testid="stVerticalBlockBorderWrapper"] > div {
    width: 100%;
    display: flex;
    flex-direction: column;
}
div.stAlert {
    min-height: 108px;
}
</style>
""", unsafe_allow_html=True)

st.title("Olist 브라질 이커머스 분석 대시보드")
st.caption("왼쪽 사이드바 또는 아래 카드를 눌러 화면을 이동하세요.")
st.divider()

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

def safe_read(path):
    full = os.path.join(DATA_DIR, path)
    if not os.path.exists(full):
        return None
    try:
        return pd.read_csv(full)
    except UnicodeDecodeError:
        return pd.read_csv(full, encoding="cp949")

pacing = safe_read("sales/pacing_headline.csv")
repeat = safe_read("customer/repeat_rate.csv")
monthly_share = safe_read("customer/monthly_share.csv")
sla = safe_read("delivery/sla_table_by_state.csv")

col1, col2, col3 = st.columns(3)

# ── 고객 ──
with col1:
    with st.container(border=True):
        st.markdown("### 👥 고객")
        st.markdown(f"""
            <div style="min-height:98px;">
                <div style="font-size:0.875rem; color:rgba(49,51,63,0.6); margin-bottom:2px;">재구매율</div>
                <div style="font-size:2.25rem; font-weight:600; line-height:1.2; margin-bottom:8px;">
                    {f"{repeat['repeat_rate_all'].mean():.2f}%" if repeat is not None else "—"}
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.error("🚨 **문제: 낮은 재구매율**\n\n전체 고객 재구매율이 3.01%로 매우 낮은 문제를 확인")
        st.page_link("pages/1_고객.py", label="화면 열기", icon="➡️")

# ── 상품·배송 ──
with col2:
    with st.container(border=True):
        st.markdown("### 📦 상품·배송")
        overall_viol = 8.11  # 원본 orders 기준 검증값
        st.markdown(f"""
            <div style="min-height:98px;">
                <div style="font-size:0.875rem; color:rgba(49,51,63,0.6); margin-bottom:2px;">배송 예정일 초과율</div>
                <div style="font-size:2.25rem; font-weight:600; line-height:1.2; margin-bottom:8px;">
                    {f"{overall_viol:.2f}%" if sla is not None else "—"}
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.error("🚨 **문제: 배송 지연 → 만족도 하락**\n\n배송 지연이 만족도를 낮추고, 지연된 건의 매출 비중이 커지는 추세를 확인")
        st.page_link("pages/2_상품_배송.py", label="화면 열기", icon="➡️")

# ── 매출 ──
with col3:
    with st.container(border=True):
        st.markdown("### 📈 매출")
        if pacing is not None:
            p = pacing.iloc[0]
            revenue_text = f"R$ {p['마감예상']:,.0f}"
        else:
            revenue_text = "—"
        st.markdown(f"""
            <div style="min-height:98px;">
                <div style="font-size:0.875rem; color:rgba(49,51,63,0.6); margin-bottom:2px;">이번 달 예상 매출</div>
                <div style="font-size:2.25rem; font-weight:600; line-height:1.2; margin-bottom:8px;">{revenue_text}</div>
            </div>
        """, unsafe_allow_html=True)

        st.error("🚨 **문제: 매출 변동성 커 목표 가늠 어려움**\n\n주말 매출이 평일의 74%로 변동성이 커 월말 목표 달성 여부 확인 어려움")
        st.page_link("pages/3_매출.py", label="화면 열기", icon="➡️")

st.divider()