import streamlit as st

st.set_page_config(layout="wide")

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.theme import (
    render_sidebar_footer, inject_kpi_style, kpi_card,
    SEGMENT_COLORS, SEG_ORDER, CHART_FONT, LEGEND_STYLE, WARNING_COLOR,
)
from utils.data_loader import load_csv, require_data, optional

render_sidebar_footer()
inject_kpi_style()
st.title("배송 지연 원인 확인을 위한 대시보드")

HINT = "olist_segment_funnel_retention.ipynb 맨 아래 export 셀을 실행하세요."
STAGE_LABELS = ["Purchased", "Approved", "Shipped", "Delivered"]

SEG_KO = {
    "Engaged-Premium": "적극형 우량",
    "Silent-Premium": "침묵형 우량",
    "Bulk-Buyer": "대량구매",
    "Budget-Regular": "실속형 일반",
    "Delivery-Disappointed": "배송실망 이탈위험군",
}
COLORS_KO = {SEG_KO[k]: v for k, v in SEGMENT_COLORS.items()}
ORDER_KO = [SEG_KO[s] for s in SEG_ORDER]

sla = load_csv("delivery/sla_table_by_state.csv")
require_data(sla, HINT)
# 원본 CSV 헤더의 한글 인코딩이 깨져 있어(예: '평균소요일' 등이 손상된 바이트로 저장됨)
# 컬럼 이름이 아닌 위치(순서) 기준으로 이름을 다시 지정해 인코딩 문제를 우회
sla = sla.iloc[:, :5]
sla.columns = ["customer_state", "평균소요일", "주문의 80%가 배송 완료되는 시간", "주문건수", "초과율(%)"]

seg_reach = optional("delivery/seg_funnel_reach.csv")
seg_days = optional("delivery/seg_stage_days.csv")
cat_reach = optional("delivery/category_funnel_reach.csv")
cat_days = optional("delivery/category_cum_days.csv")
vol_reach = optional("delivery/volume_funnel_reach.csv")
vol_days = optional("delivery/volume_cum_days.csv")
state_reach = optional("delivery/state_funnel_reach.csv")
state_days = optional("delivery/state_cum_days.csv")
weight_delay = optional("delivery/weight_seller_delay.csv")

DAYS_COLS_KO = ["purchased까지_소요일", "approved까지_소요일", "shipped까지_소요일", "delivered까지_소요일"]

# ── KPI ──
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    kpi_card("전체 상품 배송 완료율", "97.02%", "99,441건 중 96,478건 배송완료")
with kpi2:
    kpi_card("평균 상품 배송 소요일", "12.56일", "중앙값 10.22일 / 주문의 80%가 배송 완료되는 시간 17.44일")
with kpi3:
    kpi_card("지역간 배송일 최대격차", "3.0배", "SP 8.76일 ↔ AM 26.43일")
with kpi4:
    kpi_card("배송 예정일 초과율", "8.11%",
             "약속한 배송 예정일보다 늦게 도착한 주문의 비율")

st.divider()

# ── 기준 선택 (배송 완료율/소요일 두 패널 모두에 적용) ──
st.markdown("**어느 구간에서 배송 지연이 심각해지는지 확인**")
dimension = st.radio(
    "기준", ["고객 군집별", "상품 카테고리별", "상품 부피별", "고객 거주지역별"],
    horizontal=True, label_visibility="collapsed",
)

seg_filter = ORDER_KO
if dimension == "세그먼트별":
    seg_filter = st.pills(
        "세그먼트 선택", ORDER_KO, default=ORDER_KO, selection_mode="multi",
        label_visibility="collapsed",
    )
    if not seg_filter:
        st.info("세그먼트를 하나 이상 선택하세요.")
        st.stop()

cat_highlight = None
if dimension == "상품 카테고리별" and cat_reach is not None:
    cat_highlight = st.multiselect(
        "표시할 카테고리", cat_reach["category"].tolist(),
        default=cat_reach["category"].tolist(),
    )

vol_filter = None
if dimension == "상품 부피별" and vol_reach is not None:
    vol_options = vol_reach["volume_bin"].tolist()
    vol_filter = st.pills(
        "부피 구간 선택", vol_options, default=vol_options, selection_mode="multi",
        label_visibility="collapsed",
    )
    if not vol_filter:
        st.info("부피 구간을 하나 이상 선택하세요.")
        st.stop()

region_highlight = None
if dimension == "고객 거주지역별" and state_reach is not None:
    region_highlight = st.multiselect(
        "강조할 지역", state_reach["customer_state"].tolist(),
        default=[s for s in ["SP", "RJ", "AM"] if s in state_reach["customer_state"].values],
    )




def draw_reach_chart(df, key_col, cols, label_map=None, color_map=None, highlight=None, dim_others=True):
    fig = go.Figure()
    y_min = 100
    for _, row in df.iterrows():
        name = row[key_col]
        label = label_map.get(name, name) if label_map else name
        is_hl = highlight is None or label in highlight or name in (highlight or [])
        vals = [row[c] for c in cols]
        y_min = min(y_min, vals[-1])
        line_kwargs = dict(width=3 if (highlight is None or is_hl) else 1)
        if color_map and is_hl:
            line_kwargs["color"] = color_map.get(label)
        elif highlight is not None and not is_hl and dim_others:
            line_kwargs["color"] = "rgba(150,150,150,0.3)"
        fig.add_trace(go.Scatter(
            x=STAGE_LABELS, y=vals, mode="lines+markers", name=label,
            showlegend=(highlight is None) or is_hl,
            line=line_kwargs,
            hovertemplate=f"<b>{label}</b><br>%{{x}}: %{{y:.2f}}%<extra></extra>",
        ))
    fig.update_layout(
        template="plotly_white", font=CHART_FONT, height=440,
        yaxis_title="상품 배송완료율 (%)", yaxis_range=[y_min - (100 - y_min) * 0.3, 100.5],
        legend=dict(**{**LEGEND_STYLE, "font": dict(size=11)}),
        margin=dict(l=10, r=10, t=10, b=100),
        hoverlabel=dict(font=dict(size=15)),
    )
    return fig


def draw_days_chart(df, key_col, cols, label_map=None, color_map=None, highlight=None, dim_others=True):
    fig = go.Figure()
    for _, row in df.iterrows():
        name = row[key_col]
        label = label_map.get(name, name) if label_map else name
        is_hl = highlight is None or label in highlight or name in (highlight or [])
        vals = [row[c] for c in cols]
        line_kwargs = dict(width=3 if (highlight is None or is_hl) else 1)
        if color_map and is_hl:
            line_kwargs["color"] = color_map.get(label)
        elif highlight is not None and not is_hl and dim_others:
            line_kwargs["color"] = "rgba(150,150,150,0.3)"
        fig.add_trace(go.Scatter(
            x=STAGE_LABELS, y=vals, mode="lines+markers", name=label,
            showlegend=(highlight is None) or is_hl,
            line=line_kwargs,
            hovertemplate=f"<b>{label}</b><br>%{{x}}: %{{y:.2f}}일<extra></extra>",
        ))
    fig.update_layout(
        template="plotly_white", font=CHART_FONT, height=440,
        yaxis_title="구매 시점부터 걸린 일",
        legend=dict(**{**LEGEND_STYLE, "font": dict(size=11)}),
        margin=dict(l=10, r=10, t=10, b=100),
        hoverlabel=dict(font=dict(size=15)),
    )
    return fig


col_reach, col_days = st.columns(2)

with col_reach:
    st.markdown(f"**구간별 상품 배송 완료율 ({dimension})**")
    if dimension == "세그먼트별":
        if seg_reach is not None:
            seg_reach["세그먼트"] = seg_reach["Segment"].map(SEG_KO)
            df = seg_reach[seg_reach["세그먼트"].isin(seg_filter)]
            fig = draw_reach_chart(df, "세그먼트", ["s1_purchased", "s2_approved", "s3_shipped", "s4_delivered"],
                                    color_map=COLORS_KO)
            st.plotly_chart(fig, width='stretch')
        else:
            st.info(f"데이터 없음. {HINT}")
    elif dimension == "상품 카테고리별":
        if cat_reach is not None:
            if not cat_highlight:
                st.info("카테고리를 하나 이상 선택하세요.")
            else:
                df = cat_reach[cat_reach["category"].isin(cat_highlight)].sort_values("delivered")
                fig = draw_reach_chart(df, "category", ["purchased", "approved", "shipped", "delivered"])
                st.plotly_chart(fig, width='stretch')
        else:
            st.info(f"데이터 없음. {HINT}")
    elif dimension == "상품 부피별":
        if vol_reach is not None:
            df = vol_reach[vol_reach["volume_bin"].isin(vol_filter)]
            fig = draw_reach_chart(df, "volume_bin", ["purchased", "approved", "shipped", "delivered"])
            st.plotly_chart(fig, width='stretch')
        else:
            st.info(f"데이터 없음. {HINT}")
    else:
        if state_reach is not None:
            fig = draw_reach_chart(state_reach, "customer_state",
                                    ["purchased", "approved", "shipped", "delivered"],
                                    highlight=region_highlight)
            st.plotly_chart(fig, width='stretch')
        else:
            st.info(f"데이터 없음. {HINT}")

with col_days:
    st.markdown(f"**구간별 평균 배송 소요일 ({dimension})**")
    if dimension == "고객 군집별":
        if seg_days is not None:
            seg_days["세그먼트"] = seg_days["Segment"].map(SEG_KO)
            df = seg_days[seg_days["세그먼트"].isin(seg_filter)]
            fig = draw_days_chart(df, "세그먼트",
                                   ["days_purchased", "days_approved", "days_shipped", "days_delivered"],
                                   color_map=COLORS_KO)
            st.plotly_chart(fig, width='stretch')
        else:
            st.info(f"데이터 없음. {HINT}")
    elif dimension == "상품 카테고리별":
        if cat_days is not None:
            if not cat_highlight:
                st.info("카테고리를 하나 이상 선택하세요.")
            else:
                df = cat_days[cat_days["category"].isin(cat_highlight)]
                fig = draw_days_chart(df, "category", DAYS_COLS_KO)
                st.plotly_chart(fig, width='stretch')
        else:
            st.info(f"데이터 없음. {HINT}")
    elif dimension == "상품 부피별":
        if vol_days is not None:
            df = vol_days[vol_days["volume_bin"].isin(vol_filter)]
            fig = draw_days_chart(df, "volume_bin", DAYS_COLS_KO)
            st.plotly_chart(fig, width='stretch')
        else:
            st.info("데이터 없음. export 셀 (6) 부피별 소요일을 실행하세요.")
    else:
        if state_days is not None:
            fig = draw_days_chart(state_days, "customer_state", DAYS_COLS_KO, highlight=region_highlight)
            st.plotly_chart(fig, width='stretch')
        else:
            st.info(f"데이터 없음. {HINT}")

if dimension == "고객 군집멸":
    st.caption("shipped → delivered에서 고객 군집 간 배송소요일이 크게 벌어짐.")
elif dimension == "상품 카테고리별":
    st.caption("상품 카테고리 간 배송 완료율·소요일 차이는 지역 간 차이에 비해 미미함.")
elif dimension == "상품 부피별":
    st.caption("부피가 클수록 상품 배송완료율이 떨어지고 배송 소요일도 길어지는 경향.")
else:
    st.caption("동북부 벨트(SE·CE·MA·AL·PI·BA·PE 등)가 상품 배송완료율 하위권을 장악. "
               "배송 소요일 격차는 delivered 구간에서 폭발적으로 벌어짐. "
               "SP 인접 대도시인 RJ가 하위권인 특이사항 발생.")

st.divider()

# ── 판매자 지연 비중별 무게·부피 ──
st.markdown("**상품의 평균 무게, 부피가 클수록 배송 지연에서 택배사보다 판매사의 배송 시간 비중이 큼**")
if weight_delay is not None:
    fig_h = go.Figure()
    fig_h.add_trace(go.Bar(x=weight_delay["ratio_group"], y=weight_delay["평균무게_g"],
                            name="평균 무게(g)", marker_color="#378ADD"))
    fig_h.add_trace(go.Scatter(x=weight_delay["ratio_group"], y=weight_delay["평균부피_cm3"],
                                name="평균 부피(cm³)", yaxis="y2",
                                line=dict(color=WARNING_COLOR, width=2.5), mode="lines+markers"))
    fig_h.update_layout(
        template="plotly_white", font=CHART_FONT, height=420,
        xaxis=dict(title="배송 시간에서 판매자가 차지하는 비중 (1=비중 최고 → 10=최저)",
                   tickmode="linear", dtick=1),
        yaxis=dict(title="평균 무게(g)"),
        yaxis2=dict(title="평균 부피(cm³)", overlaying="y", side="right"),
        legend=dict(**LEGEND_STYLE, itemsizing="constant", itemwidth=40),
        margin=dict(l=10, r=10, t=10, b=70),
        hoverlabel=dict(font=dict(size=15)),
    )
    fig_h.add_vline(x=3.5, line_dash="dash", line_color="gray")
    st.plotly_chart(fig_h, width='stretch')
else:
    st.info(f"데이터 없음. {HINT}")

st.divider()

# ── 지역별 배송 완료 예정일 초과율 참고 테이블 ──
st.markdown("**지역별 배송 완료 예정일 초과율 확인**")

med_days = sla["평균소요일"].median()
med_viol = sla["초과율(%)"].median()

def classify(row):
    slow = row["평균소요일"] > med_days
    high = row["초과율(%)"] > med_viol
    if slow and not high:
        return "배송속도 느림 · 배송예정시간 지킴 양호"
    if not slow and high:
        return "배송속도 양호 · 배송예정시간 지킴 미흡"
    if slow and high:
        return "배송속도 느림 · 배송예정시간 지킴 미흡"
    return "배송속도 양호 · 배송예정시간 지킴 양호"

sla["유형"] = sla.apply(classify, axis=1)
type_colors = {
    "배송속도 느림 · 배송예정시간 지킴 양호": "#5DCAA5",
    "배송속도 양호 · 배송예정시간 지킴 미흡": "#EF9F27",
    "배송속도 느림 · 배송예정시간 지킴 미흡": WARNING_COLOR,
    "배송속도 양호 · 배송예정시간 지킴 양호": "#B4B2A9",
}

fig_i = px.scatter(sla, x="평균소요일", y="초과율(%)", size="주문건수",
                    color="유형", color_discrete_map=type_colors,
                    text="customer_state", hover_data=["주문의 80%가 배송 완료되는 시간", "주문건수"],
                    size_max=70)
fig_i.update_traces(marker=dict(sizemin=10, line=dict(width=0.5, color="white")),
                     textfont=dict(size=13))
fig_i.add_vline(x=med_days, line_dash="dash", line_color="gray", opacity=0.4)
fig_i.add_hline(y=med_viol, line_dash="dash", line_color="gray", opacity=0.4)
fig_i.update_traces(textposition="top center")
fig_i.update_layout(template="plotly_white", font=CHART_FONT, height=520,
                     legend=dict(**LEGEND_STYLE, itemsizing="constant", itemwidth=40),
                     margin=dict(l=10, r=10, t=10, b=70),
                     hoverlabel=dict(font=dict(size=15)))
st.plotly_chart(fig_i, width='stretch')

tf = st.multiselect("유형 필터", sla["유형"].unique().tolist(),
                     default=sla["유형"].unique().tolist())
disp = sla[sla["유형"].isin(tf)].sort_values("초과율(%)", ascending=False)
st.dataframe(disp[["customer_state", "평균소요일", "주문의 80%가 배송 완료되는 시간", "초과율(%)", "주문건수", "유형"]],
             width='stretch', hide_index=True)
st.download_button("CSV 다운로드", disp.to_csv(index=False).encode("utf-8-sig"),
                    "sla_table.csv", "text/csv")