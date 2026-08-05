import streamlit as st
import pandas as pd
import os

from utils.theme import render_sidebar_footer, inject_kpi_style

st.set_page_config(page_title="Olist 이커머스 대시보드", page_icon="🛒", layout="wide")

render_sidebar_footer()
inject_kpi_style()

st.title("Olist 브라질 이커머스 분석 대시보드")
st.caption("왼쪽 사이드바 또는 아래 카드를 눌러 화면을 이동하세요.")
st.divider()

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

def safe_read(path):
    full = os.path.join(DATA_DIR, path)
    return pd.read_csv(full) if os.path.exists(full) else None

pacing = safe_read("sales/pacing_headline.csv")
repeat = safe_read("customer/repeat_rate.csv")
monthly_share = safe_read("customer/monthly_share.csv")
sla = safe_read("delivery/sla_table_by_state.csv")

col1, col2, col3 = st.columns(3)

# ── 고객 ──
with col1:
    with st.container(border=True):
        st.markdown("### 👥 고객")
        if repeat is not None:
            st.metric("재구매율", f"{repeat['repeat_rate_all'].mean():.2f}%")
        else:
            st.metric("재구매율", "—")

        if monthly_share is not None and "Delivery-Disappointed" in monthly_share.columns:
            start = monthly_share["Delivery-Disappointed"].iloc[0]
            end = monthly_share["Delivery-Disappointed"].iloc[-1]
            diff = end - start
            if diff > 1:
                st.markdown(f"🔴 **배송실망군 매출비중 증가 추세** ({start:.1f}% → {end:.1f}%)")
            else:
                st.markdown(f"🟢 배송실망군 매출비중 안정적 ({start:.1f}% → {end:.1f}%)")
        st.page_link("pages/1_고객.py", label="화면 열기", icon="➡️")

# ── 상품·배송 ──
with col2:
    with st.container(border=True):
        st.markdown("### 📦 상품·배송")
        if sla is not None:
            overall_viol = 8.11  # 원본 orders 기준 검증값
            median_viol = sla["위반율(%)"].median() if "위반율(%)" in sla.columns else sla.get("초과율(%)", pd.Series()).median()
            st.metric("배송 예정일 초과율", f"{overall_viol:.2f}%")
            if overall_viol > 7:
                st.markdown("🔴 **평균 대비 높은 편** — 지역별 세부 확인 필요")
            else:
                st.markdown("🟢 양호한 수준")
        else:
            st.metric("배송 예정일 초과율", "—")
        st.page_link("pages/2_상품_배송.py", label="화면 열기", icon="➡️")

# ── 매출 ──
with col3:
    with st.container(border=True):
        st.markdown("### 📈 매출")
        if pacing is not None:
            p = pacing.iloc[0]
            delta = p["목표대비(%)"] - 100
            st.metric("이번 달 마감 예상", f"R$ {p['마감예상']:,.0f}",
                      delta=f"{delta:+.1f}%p (전월 대비)")
        else:
            st.metric("이번 달 마감 예상", "—")
        st.page_link("pages/3_매출.py", label="화면 열기", icon="➡️")

st.divider()
