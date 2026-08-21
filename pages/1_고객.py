import streamlit as st

st.set_page_config(layout="wide")

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.theme import (
    render_sidebar_footer, inject_kpi_style, kpi_card,
    SEGMENT_COLORS, SEG_ORDER, CHART_FONT, LEGEND_STYLE,
)
from utils.data_loader import load_csv, require_data, optional

render_sidebar_footer()
inject_kpi_style()
st.title("재구매율 분석을 위한 고객 클러스터링 대시보드")

HINT_CL = "olist_customer_clustering_4.ipynb 맨 아래 export 셀을 실행하세요."
HINT_FN = "olist_segment_funnel_retention.ipynb 맨 아래 export 셀을 실행하세요."

SEG_KO = {
    "Engaged-Premium": "적극형 우량",
    "Silent-Premium": "침묵형 우량",
    "Bulk-Buyer": "대량구매",
    "Budget-Regular": "실속형 일반",
    "Delivery-Disappointed": "배송실망 이탈위험군",
}
FEAT_KO = {
    "monetary": "결제액", "avg_review_score": "만족도", "avg_review_len": "리뷰 길이",
    "avg_delay": "배송지연일", "avg_freight_ratio": "배송비 부담률", "avg_item_count": "장바구니 상품수",
}

profile = load_csv("customer/segment_profile.csv")
repeat = load_csv("customer/repeat_rate.csv")
require_data(profile, HINT_FN)
require_data(repeat, HINT_FN)

profile["세그먼트"] = profile["Segment"].map(SEG_KO)
repeat["세그먼트"] = repeat["Segment"].map(SEG_KO)
COLORS_KO = {SEG_KO[k]: v for k, v in SEGMENT_COLORS.items()}
ORDER_KO = [SEG_KO[s] for s in SEG_ORDER if s in profile["Segment"].values]

radar = optional("customer/cluster_radar.csv")
pca = optional("customer/cluster_pca.csv")
cmap = optional("customer/cluster_map.csv")
monthly = optional("customer/monthly_revenue.csv")
monthly_share = optional("customer/monthly_share.csv")

hover_map = {}
for _, r in profile.iterrows():
    seg = r["세그먼트"]
    hover_map[seg] = (
        f"<b>{seg}</b><br>고객수 {int(r['고객수']):,}명<br>"
        f"매출기여 {r['매출기여도(%)']:.1f}%<br>1인당 매출 R$ {r['monetary']:,.0f}<br>"
        f"평균 지연 {r['avg_delay']:.1f}일<extra></extra>"
    )

total_customers = int(profile["고객수"].sum())
dis_n = int(profile.loc[profile["Segment"] == "Delivery-Disappointed", "고객수"].sum())
top2 = profile.sort_values("매출기여도(%)", ascending=False)["매출기여도(%)"].iloc[:2].sum()
top2_names = "·".join(profile.sort_values("매출기여도(%)", ascending=False)["세그먼트"].iloc[:2])

# ── KPI ──
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    kpi_card("분석된 고객 수", f"{total_customers:,}명")
with kpi2:
    kpi_card("고객의 평균 재구매율", f"{repeat['repeat_rate_all'].mean():.2f}%")
with kpi3:
    kpi_card("심각한 배송지연을 겪은 고객군", f"{dis_n:,}명",
             f"전체의 {dis_n/total_customers*100:.1f}%")
with kpi4:
    kpi_card("매출이 큰 2개 고객 군집이 차지하는 비중", f"{top2:.1f}%",
             f"5개 세그먼트 중 매출 기여도가 가장 큰 2개({top2_names})의 합")

st.divider()

# ── 전역 세그먼트 필터 (아래 5개 차트 전부에 적용) ──
st.markdown("**고객 군집 선택**")
show_only = st.pills(
    "세그먼트 선택", ORDER_KO, default=ORDER_KO, selection_mode="multi",
    label_visibility="collapsed",
)
if not show_only:
    st.info("고객 군집을 하나 이상 선택하세요.")
    st.stop()

show_only_en = [k for k, v in SEG_KO.items() if v in show_only]



# ── 1행: 레이더 | PCA ──
col_r, col_p = st.columns(2)

with col_r:
    st.markdown("**고객 군집별 특성 비교**")
    if radar is not None:
        radar["세그먼트"] = radar["Segment"].map(SEG_KO)
        radar_f = radar[radar["세그먼트"].isin(show_only)]
        radar_f["세그먼트"] = pd.Categorical(radar_f["세그먼트"], categories=ORDER_KO, ordered=True)
        radar_f = radar_f.sort_values("세그먼트")
        feats = [c for c in radar.columns if c not in ("Segment", "세그먼트")]
        feats_ko = [FEAT_KO.get(f, f) for f in feats]

        fig_radar = go.Figure()
        for _, row in radar_f.iterrows():
            seg = row["세그먼트"]
            vals = [row[f] for f in feats]
            feat_lines = []
            for fk, f, v in zip(feats_ko, feats, vals):
                if f == "monetary":
                    feat_lines.append(f"{fk}: R$ {v:.2f}")
                else:
                    feat_lines.append(f"{fk}: {v:.2f}")
            hover_text = f"<b>{seg}</b><br>" + "<br>".join(feat_lines) + "<extra></extra>"
            fig_radar.add_trace(go.Scatterpolar(
                r=vals + [vals[0]], theta=feats_ko + [feats_ko[0]],
                name=seg, fill="toself", opacity=0.55,
                line=dict(color=COLORS_KO.get(seg, "#888"), width=2.5),
                hovertemplate=hover_text,
            ))
        fig_radar.update_layout(
            template="plotly_white", font=CHART_FONT,
            polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
            height=400, margin=dict(l=30, r=30, t=10, b=70),
            legend=dict(**LEGEND_STYLE, itemsizing="constant", itemwidth=40),
            hoverlabel=dict(font=dict(size=20)),
        )
        st.plotly_chart(fig_radar, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_CL}")

with col_p:
    st.markdown("**고객 군집별 PCA 분포**")
    if pca is not None:
        pca["세그먼트"] = pca["Segment"].map(SEG_KO)
        pca["hover"] = pca["세그먼트"].map(hover_map)
        pca_f = pca[pca["세그먼트"].isin(show_only)]
        fig_pca = px.scatter(
            pca_f, x="PC1", y="PC2", color="세그먼트",
            color_discrete_map=COLORS_KO,
            category_orders={"세그먼트": ORDER_KO},
            custom_data=["hover"],
        )
        fig_pca.update_traces(marker=dict(size=5, opacity=0.8,
                               line=dict(width=0.4, color="white")),
                               hovertemplate="%{customdata[0]}")
        fig_pca.update_layout(
            template="plotly_white", font=CHART_FONT, height=400,
            margin=dict(l=30, r=20, t=10, b=70),
            legend=dict(**LEGEND_STYLE, itemsizing="constant", itemwidth=40),
            hoverlabel=dict(font=dict(size=20)),
        )
        st.plotly_chart(fig_pca, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_CL}")



# ── 2행: 지도(+상위도시) | 세그먼트별 매출 추이(통합) ──
col_m, col_gap, col_t = st.columns([1.2, 0.06, 1.2])

with col_m:
    st.markdown("**고객 군집들의 분포**")
    if cmap is not None:
        cmap["세그먼트"] = cmap["Segment"].map(SEG_KO)
        plot_df = cmap[cmap["세그먼트"].isin(show_only)]

        fig_map = px.scatter_geo(
            plot_df, lat="lat", lon="lng", color="세그먼트",
            color_discrete_map=COLORS_KO,
            scope="south america", category_orders={"세그먼트": ORDER_KO},
            hover_name="customer_city",
        )
        fig_map.update_traces(marker=dict(size=4, opacity=0.85))
        fig_map.update_geos(fitbounds="locations", showcountries=True)
        fig_map.update_layout(template="plotly_white", font=CHART_FONT, height=430,
                              margin=dict(l=0, r=0, t=10, b=0), showlegend=False,
                              hoverlabel=dict(font=dict(size=15)))
        st.plotly_chart(fig_map, width='stretch')

        st.caption("도시별 고객 군집들이 차지하는 비율 비교")
        city_seg = (
            plot_df.groupby(["customer_city", "세그먼트"]).size()
            .reset_index(name="고객수")
        )
        top_city_order = (
            city_seg.groupby("customer_city")["고객수"].sum()
            .sort_values(ascending=False).head(15).index.tolist()
        )
        city_seg = city_seg[city_seg["customer_city"].isin(top_city_order)]

        fig_city = px.bar(
            city_seg, x="고객수", y="customer_city", color="세그먼트",
            orientation="h", color_discrete_map=COLORS_KO,
            category_orders={"customer_city": top_city_order[::-1], "세그먼트": ORDER_KO},
        )
        fig_city.update_traces(
            hovertemplate="<b>%{y}</b><br>%{fullData.name}: %{x:,.0f}명<extra></extra>"
        )
        fig_city.update_layout(
            template="plotly_white", font=CHART_FONT, height=300,
            yaxis_title="", xaxis_title="고객 수",
            legend=dict(**LEGEND_STYLE, itemsizing="constant", itemwidth=40),
            margin=dict(l=10, r=10, t=10, b=70),
            hoverlabel=dict(font=dict(size=15)),
        )
        st.plotly_chart(fig_city, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_CL}")

with col_t:
    st.markdown("**고객 군집별 매출 변화 추이**")
    if monthly is not None and monthly_share is not None:
        monthly["month"] = pd.to_datetime(monthly["month"])
        monthly_share["month"] = pd.to_datetime(monthly_share["month"])

        fig_combo = go.Figure()
        for seg_en in SEG_ORDER:
            if seg_en not in monthly.columns or seg_en not in show_only_en:
                continue
            seg = SEG_KO[seg_en]
            share_vals = monthly_share[seg_en] if seg_en in monthly_share.columns else pd.Series([None] * len(monthly))
            fig_combo.add_trace(go.Scatter(
                x=monthly["month"], y=monthly[seg_en], name=seg,
                stackgroup="one", mode="lines",
                line=dict(width=0.5, color=COLORS_KO[seg]),
                fillcolor=COLORS_KO[seg],
                customdata=share_vals,
                hovertemplate=f"<b>{seg}</b><br>매출: R$ %{{y:,.0f}}<br>비중: %{{customdata:.1f}}%<extra></extra>",
            ))
        if "Delivery-Disappointed" in show_only_en:
            fig_combo.add_trace(go.Scatter(
                x=monthly_share["month"], y=monthly_share["Delivery-Disappointed"],
                name="배송실망군 비중(%)", yaxis="y2", mode="lines+markers",
                line=dict(color="#791F1F", width=2.5, dash="dot"),
                hovertemplate="배송실망군 비중: %{y:.1f}%<extra></extra>",
            ))
        fig_combo.update_layout(
            template="plotly_white", font=CHART_FONT, height=800,
            yaxis=dict(title="매출 (R$)"),
            yaxis2=dict(title="배송실망군 비중(%)", overlaying="y", side="right", range=[0, 30]),
            legend=dict(**LEGEND_STYLE, itemsizing="constant", itemwidth=40),
            margin=dict(l=10, r=10, t=10, b=70),
            hoverlabel=dict(font=dict(size=15)),
        )
        st.plotly_chart(fig_combo, width='stretch')
    else:
        st.info("데이터 없음. olist_segment_funnel_retention.ipynb export 셀을 실행하세요.")

st.divider()

# ── 3행: 신규 고객 | 만족도 ──
st.markdown("**신규 고객 유입 · 만족도 추이**")

new_cust = optional("customer/new_customers_monthly.csv")
satisfaction = optional("customer/satisfaction_monthly.csv")

col_n, col_s = st.columns(2)

with col_n:
    st.caption("월별 신규 고객 수")
    if new_cust is not None:
        new_cust["month"] = pd.to_datetime(new_cust["month"])
        fig_n = go.Figure()
        fig_n.add_trace(go.Bar(
            x=new_cust["month"], y=new_cust["신규고객수"],
            marker_color="#378ADD",
            hovertemplate="%{x|%Y년 %m월}<br>신규 고객 수: %{y:,.0f}명<extra></extra>",
        ))
        fig_n.update_layout(template="plotly_white", font=CHART_FONT, height=340,
                             yaxis_title="신규 고객 수",
                             margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_n, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_CL}")

with col_s:
    st.caption("월별 만족도 (평균 리뷰 점수)")
    if satisfaction is not None:
        satisfaction["month"] = pd.to_datetime(satisfaction["month"])
        fig_s = go.Figure()
        fig_s.add_trace(go.Scatter(x=satisfaction["month"], y=satisfaction["평균만족도"],
                                    name="전체", mode="lines+markers",
                                    line=dict(color="#444441", width=2.5),
                                    hovertemplate="전체: %{y:.2f}점<extra></extra>"))
        fig_s.add_trace(go.Scatter(x=satisfaction["month"], y=satisfaction["배송실망군_평균만족도"],
                                    name="배송실망군", mode="lines+markers",
                                    line=dict(color="#E24B4A", width=2, dash="dot"),
                                    hovertemplate="배송실망군: %{y:.2f}점<extra></extra>"))
        fig_s.update_layout(template="plotly_white", font=CHART_FONT, height=340,
                             yaxis_title="평균 리뷰 점수 (1~5점)", yaxis_range=[1, 5],
                             legend=dict(orientation="h", y=1.15, font=CHART_FONT),
                             margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_s, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_CL}")