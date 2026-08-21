import streamlit as st

st.set_page_config(layout="wide")

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.theme import (
    render_sidebar_footer, inject_kpi_style, kpi_card,
    CHART_FONT, LEGEND_STYLE, WARNING_COLOR,
)
from utils.data_loader import load_csv, require_data, optional

render_sidebar_footer()
inject_kpi_style()
st.title("매출 예측 대시보드")

HINT_V2 = "olist_forecast_v2.ipynb 맨 아래 export 셀을 실행하세요."
HINT_DS = "olist_daily_sales_forecasting.ipynb 맨 아래 export 셀을 실행하세요."

pacing = load_csv("sales/pacing_headline.csv")
forecast7 = load_csv("sales/forecast_7d.csv")
daily = load_csv("sales/daily_actual.csv")
require_data(pacing, HINT_V2)
require_data(forecast7, HINT_V2)
require_data(daily, HINT_V2)

cat_rev = optional("sales/category_revenue.csv")
seller_decile = optional("sales/seller_decile.csv")
seller_top10 = optional("sales/seller_top10_share.csv")
region_rev = optional("sales/region_revenue.csv")
calendar_effect = optional("sales/calendar_effect.csv")
bf_effect = optional("sales/black_friday_effect.csv")
reg_pacing = optional("sales/regional_pacing.csv")
reg_7d = optional("sales/regional_7d.csv")

p = pacing.iloc[0]

# ── KPI ──
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    kpi_card("이번 달 예상 매출", f"R$ {p['마감예상']:,.0f}", f"구간 {p['하한']:,.0f} ~ {p['상한']:,.0f}")
with kpi2:
    kpi_card("이번 달 누적 매출", f"R$ {p['MTD실적']:,.0f}", f"{int(p['경과일'])}일 경과 / 잔여 {int(p['잔여일'])}일")
with kpi3:
    kpi_card("전월 대비 매출 증가분", f"{p['목표대비(%)']:.1f}%", "목표는 직전월 실적으로 대체한 가정값")
with kpi4:
    kpi_card("향후 7일간 예측 매출 합계", f"R$ {forecast7['예측'].sum():,.0f}")

st.divider()

# ── 기준 선택 ──
st.markdown("**기준 선택**")
dimension = st.radio(
    "기준", ["월별", "일주일 예측", "지역별 일주일 예측"],
    horizontal=True, label_visibility="collapsed",
)

if dimension == "월별":
    col_a, col_b = st.columns([2, 3])
    with col_a:
        st.markdown("**월별 매출 추이**")
        daily["order_date"] = pd.to_datetime(daily["order_date"])
        monthly_rev = (
            daily.set_index("order_date")["daily_revenue"]
            .resample("MS").sum().reset_index()
        )
        monthly_rev["month_label"] = monthly_rev["order_date"].dt.strftime("%Y-%m")
        fig_month = go.Figure()
        fig_month.add_trace(go.Scatter(
            x=monthly_rev["month_label"], y=monthly_rev["daily_revenue"],
            mode="lines+markers", line=dict(color="#2C2C2A", width=2.5),
            marker=dict(size=6, color="#2C2C2A"),
            hovertemplate="%{x}<br>매출: R$ %{y:,.0f}<extra></extra>",
        ))
        fig_month.update_layout(template="plotly_white", font=CHART_FONT, height=340,
                                 yaxis_title="월 매출 (R$)", xaxis_title="",
                                 margin=dict(l=10, r=10, t=10, b=10),
                                 hoverlabel=dict(font=dict(size=13)))
        st.plotly_chart(fig_month, width='stretch')
    with col_b:
        st.markdown("**이번 달 예상매출**")
        remain = p["마감예상"] - p["MTD실적"]
        delta = p["목표대비(%)"] - 100
        direction = "증가" if delta >= 0 else "감소"
        fig_donut = go.Figure(go.Pie(
            labels=["이번 달 누적 매출", "잔여일 동안의 매출 예측"],
            values=[p["MTD실적"], remain],
            hole=0.55,
            marker=dict(colors=["#444441", WARNING_COLOR]),
            textinfo="label+percent",
            hovertemplate="%{label}<br>R$ %{value:,.0f} (%{percent})<extra></extra>",
        ))
        fig_donut.update_layout(
            template="plotly_white", font=CHART_FONT, height=340,
            annotations=[dict(
                text=f"이번달 예상매출<br>R$ {p['마감예상']:,.0f}<br>전월 대비 {abs(delta):.1f}% {direction}",
                x=0.5, y=0.5, font_size=14, showarrow=False,
            )],
            showlegend=True, legend=dict(orientation="h", y=-0.1, font=CHART_FONT),
            margin=dict(l=10, r=10, t=10, b=10),
            hoverlabel=dict(font=dict(size=15)),
        )
        st.plotly_chart(fig_donut, width='stretch')

        delta = p["목표대비(%)"] - 100
        direction = "증가" if delta >= 0 else "감소"



elif dimension == "일주일 예측":
    daily["order_date"] = pd.to_datetime(daily["order_date"])
    forecast7["target_date"] = pd.to_datetime(forecast7["target_date"])
    recent = daily[daily["order_date"] >= forecast7["target_date"].min() - pd.Timedelta(days=40)]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=list(forecast7["target_date"]) + list(forecast7["target_date"][::-1]),
        y=list(forecast7["상한"]) + list(forecast7["하한"][::-1]),
        fill="toself", fillcolor="rgba(226,75,74,0.15)", line=dict(width=0),
        name="80% 예측구간", hoverinfo="skip",
    ))

    fig.add_trace(go.Scatter(x=recent["order_date"], y=recent["daily_revenue"],
                              mode="lines", name="실적", line=dict(color="#444441", width=1.8),
                              hovertemplate="%{x|%Y-%m-%d}<br>실적: R$ %{y:,.0f}<extra></extra>"))

    if not recent.empty and not forecast7.empty:
        last_actual_date = recent["order_date"].iloc[-1]
        last_actual_value = recent["daily_revenue"].iloc[-1]
        first_pred_date = forecast7["target_date"].iloc[0]
        first_pred_value = forecast7["예측"].iloc[0]
        fig.add_trace(go.Scatter(
            x=[last_actual_date, first_pred_date],
            y=[last_actual_value, first_pred_value],
            mode="lines", line=dict(color=WARNING_COLOR, width=2.5),
            showlegend=False, hoverinfo="skip",
        ))

    fig.add_trace(go.Scatter(x=forecast7["target_date"], y=forecast7["예측"],
                              mode="lines+markers", name="예측", line=dict(color=WARNING_COLOR, width=2.5),
                              hovertemplate="%{x|%Y-%m-%d}<br>예측: R$ %{y:,.0f}<extra></extra>"))

    fig.update_layout(template="plotly_white", font=CHART_FONT, height=460,
                       yaxis_title="일 매출 (R$)",
                       legend=dict(**LEGEND_STYLE),
                       margin=dict(l=10, r=10, t=10, b=70),
                       hoverlabel=dict(font=dict(size=15)))
    st.plotly_chart(fig, width='stretch')

else:  # 지역별 일주일 예측
    reg_daily = optional("sales/regional_daily_actual.csv")

    if reg_7d is not None:
        reg_7d["target_date"] = pd.to_datetime(reg_7d["target_date"])
        regions = reg_7d["지역"].unique().tolist()
        pick = st.pills("지역 선택", regions, default=regions[0], selection_mode="single")
        r = reg_7d[reg_7d["지역"] == pick]

        figr = go.Figure()

        figr.add_trace(go.Scatter(
            x=list(r["target_date"]) + list(r["target_date"][::-1]),
            y=list(r["상한"]) + list(r["하한"][::-1]),
            fill="toself", fillcolor="rgba(226,75,74,0.15)", line=dict(width=0),
            name="80% 예측구간", hoverinfo="skip"))

        if reg_daily is not None:
            rd = reg_daily[reg_daily["지역"] == pick].copy()
            rd["order_date"] = pd.to_datetime(rd["order_date"])
            recent_rd = rd[rd["order_date"] >= r["target_date"].min() - pd.Timedelta(days=40)]

            figr.add_trace(go.Scatter(
                x=recent_rd["order_date"], y=recent_rd["daily_revenue"],
                mode="lines", name="실적", line=dict(color="#444441", width=1.8),
                hovertemplate="%{x|%Y-%m-%d}<br>실적: R$ %{y:,.0f}<extra></extra>"))

            if not recent_rd.empty:
                figr.add_trace(go.Scatter(
                    x=[recent_rd["order_date"].iloc[-1], r["target_date"].iloc[0]],
                    y=[recent_rd["daily_revenue"].iloc[-1], r["예측"].iloc[0]],
                    mode="lines", line=dict(color=WARNING_COLOR, width=2.5),
                    showlegend=False, hoverinfo="skip"))
        else:
            figr.add_trace(go.Scatter(x=r["target_date"], y=r["실제"], name="실적",
                                       line=dict(color="#444441", width=2)))

        figr.add_trace(go.Scatter(x=r["target_date"], y=r["예측"], name="예측",
                                   line=dict(color=WARNING_COLOR, width=2.5, dash="dot")))
        figr.update_layout(template="plotly_white", font=CHART_FONT, height=420,
                            yaxis_title="일 매출 (R$)",
                            legend=dict(**LEGEND_STYLE),
                            margin=dict(l=10, r=10, t=10, b=70),
                            hoverlabel=dict(font=dict(size=15)))
        st.plotly_chart(figr, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_V2}")



st.divider()

# ── 매출 구성 ──
st.markdown("**매출 구성**")
col_c, col_s, col_r = st.columns(3)

with col_c:
    st.caption("카테고리별 매출 (상위 10개 + 기타)")
    if cat_rev is not None:
        total_rev = cat_rev["revenue"].sum()
        cat_rev["비중(%)"] = (cat_rev["revenue"] / total_rev * 100).round(1)
        fig_cat = go.Figure()
        fig_cat.add_trace(go.Bar(
            x=cat_rev["category"], y=cat_rev["revenue"],
            marker_color="#378ADD",
            customdata=cat_rev["비중(%)"],
            hovertemplate="<b>%{x}</b><br>매출: R$ %{y:,.0f}<br>비중: %{customdata:.1f}%<extra></extra>",
        ))
        fig_cat.update_layout(template="plotly_white", font=CHART_FONT, height=380,
                               yaxis_title="매출 (R$)", xaxis_title="",
                               margin=dict(l=10, r=10, t=10, b=100),
                               hoverlabel=dict(font=dict(size=13)))
        st.plotly_chart(fig_cat, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_V2}")

with col_s:
    st.caption("상위 판매자가 매출을 얼마나 차지하나")
    if seller_decile is not None:
        fig_sel = go.Figure()
        fig_sel.add_trace(go.Bar(
            x=seller_decile["구간"], y=seller_decile["매출비중(%)"],
            marker_color="#378ADD",
            hovertemplate="상위 %{x} 판매자<br>매출비중: %{y:.1f}%<extra></extra>",
        ))
        fig_sel.update_layout(template="plotly_white", font=CHART_FONT, height=380,
                               xaxis_title="판매자 그룹 (매출 높은 순 10%씩)", yaxis_title="매출비중(%)",
                               margin=dict(l=10, r=10, t=10, b=70),
                               hoverlabel=dict(font=dict(size=13)))
        st.plotly_chart(fig_sel, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_V2}")

with col_r:
    st.caption("매출 상위 도시들의 매출은 얼마일까")
    if region_rev is not None:
        top_region = region_rev.head(10)
        fig_reg = px.bar(top_region, x="customer_state", y="revenue",
                          color_discrete_sequence=["#378ADD"],
                          custom_data=["비중(%)"])
        fig_reg.update_traces(
            hovertemplate="<b>%{x}</b><br>매출: R$ %{y:,.0f}<br>비중: %{customdata[0]:.1f}%<extra></extra>"
        )
        fig_reg.update_layout(template="plotly_white", font=CHART_FONT, height=380,
                               xaxis_title="", yaxis_title="매출 (R$)",
                               margin=dict(l=10, r=10, t=10, b=10),
                               hoverlabel=dict(font=dict(size=13)))
        st.plotly_chart(fig_reg, width='stretch')
    else:
        st.info(f"데이터 없음. {HINT_V2}")

st.divider()

# ── 캘린더 효과 ──
st.markdown("**날짜에 따라 매출이 얼마나 다른가**")
if calendar_effect is not None:
    col_w, col_h, col_bf = st.columns(3)

    with col_w:
        st.caption("평일 vs 주말 매출")
        sub = calendar_effect[calendar_effect["그룹"] == "요일"]
        fig_w = go.Figure()
        fig_w.add_trace(go.Bar(
            x=sub["구분"], y=sub["매출"],
            marker_color=["#378ADD", "#B4B2A9"],
            hovertemplate="%{x}<br>평균 매출: R$ %{y:,.0f}<extra></extra>",
        ))
        fig_w.update_layout(template="plotly_white", font=CHART_FONT, height=340,
                             yaxis_title="하루 평균 매출(R$)",
                             margin=dict(l=10, r=10, t=10, b=10),
                             hoverlabel=dict(font=dict(size=15)))
        st.plotly_chart(fig_w, width='stretch')

    with col_h:
        st.caption("평소 vs 공휴일 매출")
        sub = calendar_effect[calendar_effect["그룹"] == "공휴일"]
        fig_h = go.Figure()
        fig_h.add_trace(go.Bar(
            x=sub["구분"], y=sub["매출"],
            marker_color=["#378ADD", "#B4B2A9"],
            hovertemplate="%{x}<br>평균 매출: R$ %{y:,.0f}<extra></extra>",
        ))
        fig_h.update_layout(template="plotly_white", font=CHART_FONT, height=340,
                             yaxis_title="하루 평균 매출(R$)",
                             margin=dict(l=10, r=10, t=10, b=10),
                             hoverlabel=dict(font=dict(size=15)))
        st.plotly_chart(fig_h, width='stretch')

    with col_bf:
        st.caption("평소 vs 블랙프라이데이 매출")
        if bf_effect is not None:
            b = bf_effect.iloc[0]
            fig_bf = go.Figure()
            fig_bf.add_trace(go.Bar(
                x=["평소", "블랙프라이데이"],
                y=[b["평소매출"], b["블랙프라이데이매출"]],
                marker_color=["#B4B2A9", WARNING_COLOR],
                hovertemplate="%{x}<br>평균 매출: R$ %{y:,.0f}<extra></extra>",
            ))
            fig_bf.update_layout(template="plotly_white", font=CHART_FONT, height=340,
                                  yaxis_title="하루 평균 매출(R$)",
                                  margin=dict(l=10, r=10, t=10, b=10),
                                  hoverlabel=dict(font=dict(size=15)))
            st.plotly_chart(fig_bf, width='stretch')
else:
    st.info(f"데이터 없음. {HINT_DS}")