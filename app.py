"""
Health System Resilience Dashboard - 10Alytics Global Hackathon 2026 (Track 1: Health, SDG 12)
Run:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import pipeline as pl

st.set_page_config(page_title="Health System Resilience Engine", page_icon="🏥", layout="wide")

FOOTER = "Synthetic data: simulated for a training challenge. Not real-world evidence."
ORANGE, TEAL, GREY, RED = "#E8710A", "#0F9D8A", "#8A94A6", "#D64545"
PHASE_COLORS = {"Pre-Pandemic": "#E8F1FB", "Acute Pandemic": "#FDE7E7",
                "Recovery": "#FFF4D6", "Post-Pandemic": "#E6F6EF"}


@st.cache_data(show_spinner="Crunching 5,936 region-quarters...")
def get_data():
    m = pl.build()
    return m, pl.headlines(m), pl.workforce_model(m)


m, H, WM = get_data()
perf, wk, ctry, r24, ts = m["perf"], m["wk"], m["ctry"], m["r24"], m["ts"]


def foot():
    st.caption(f"📌 {FOOTER}")


def shade_phases(fig, ts_df):
    """Add pandemic phase bands on a categorical year_quarter axis."""
    qs = list(ts_df.year_quarter)
    for ph, g in ts_df.groupby("pandemic_phase", sort=False):
        fig.add_vrect(x0=qs.index(g.year_quarter.iloc[0]) - 0.5, x1=qs.index(g.year_quarter.iloc[-1]) + 0.5,
                      fillcolor=PHASE_COLORS[ph], opacity=0.6, layer="below", line_width=0)
    return fig


# ------------------------------------------------------------------ sidebar
st.sidebar.title("🏥 Resilience Engine")
st.sidebar.caption("Which health systems are strained, who recovered, and who gets the most from their spend?")
regions = st.sidebar.multiselect("WHO region", sorted(ctry.who_region.unique()), default=[])
incomes = st.sidebar.multiselect("Income group", ["High income", "Upper middle income", "Lower middle income",
                                                  "Low income"], default=[])
cf = ctry.copy()
if regions:
    cf = cf[cf.who_region.isin(regions)]
if incomes:
    cf = cf[cf.income_group.isin(incomes)]
st.sidebar.markdown(f"**{len(cf)} of {len(ctry)} countries selected**")
st.sidebar.caption("Filters apply to tabs 1, 2, 3 and 5. Tabs 4, 6 and 7 always show all countries. "
                   "Choosing both a region and an income group shows only countries in both.")
st.sidebar.divider()
st.sidebar.caption("SDG 12 lens: serve more patients from the beds, staff and money we already use, "
                   "so fewer new beds, consumables and emissions are needed.")
st.sidebar.caption(f"📌 {FOOTER}")

if len(cf) == 0:
    st.warning("No country matches this combination of filters (for example, European Region + Low income). "
               "Clear one of the filters in the sidebar.")
    st.stop()

st.title("Health System Resilience Engine")
st.markdown("**32 countries · 212 regions · 2018 to 2024.** Strain, recovery and efficiency in one place, "
            "plus an estimate of the hospital capacity we could unlock without building anything.")

tabs = st.tabs(["1 · The story", "2 · Country scorecard", "3 · Efficiency frontier", "4 · Workforce",
                "5 · Hidden capacity", "6 · UK spotlight", "7 · Disease trends", "8 · Method"])

# ================================================================== 1. STORY
with tabs[0]:
    names = set(cf.country_name)
    pf = perf[perf.country_name.isin(names)]
    wf = wk[wk.country_name.isin(names)]
    tsf = pf.groupby(["year", "quarter", "year_quarter", "pandemic_phase"], as_index=False).agg(
        icu=("icu_occupancy_pct", "mean"), ed=("ed_4hr_pct", "mean"), wait=("elective_wait_weeks", "mean"))
    pre_f = tsf[tsf.pandemic_phase == "Pre-Pandemic"]
    last_f = tsf[tsf.year == 2024]
    icu_pre, ed_pre, w_pre = pre_f.icu.mean(), pre_f.ed.mean(), pre_f.wait.mean()
    icu_24, ed_24, w_24 = last_f.icu.mean(), last_f.ed.mean(), last_f.wait.mean()
    icu_acute = tsf[tsf.pandemic_phase == "Acute Pandemic"].icu.mean()
    ed_low_row, w_peak_row = tsf.loc[tsf.ed.idxmin()], tsf.loc[tsf.wait.idxmax()]
    wb = wf.groupby("survey_year").burnout_index.mean()
    back = tsf[(tsf.year >= 2021) & (tsf.icu <= icu_pre + 0.5)]
    back_txt = back.year_quarter.iloc[0] if len(back) else "not yet"
    scope = "all 32 countries" if len(cf) == len(ctry) else f"{len(cf)} selected countries"

    st.subheader("The ICU bounced back. The front door did not.")
    st.caption(f"Showing: {scope}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ICU occupancy", f"{icu_24:.1f}%", f"{icu_24 - icu_pre:+.1f} pts vs pre-pandemic", delta_color="inverse")
    c2.metric("ED 4-hour target met", f"{ed_24:.1f}%", f"{ed_24 - ed_pre:+.1f} pts vs pre-pandemic")
    c3.metric("Elective wait (weeks)", f"{w_24:.1f}", f"{w_24 - w_pre:+.1f} wks vs pre-pandemic", delta_color="inverse")
    c4.metric("Staff burnout (0-100)", f"{wb[2024]:.1f}", f"peak {wb.max():.1f} in {int(wb.idxmax())}", delta_color="off")

    idx = tsf.assign(ICU=tsf.icu / icu_pre * 100, ED=tsf.ed / ed_pre * 100, WAIT=tsf.wait / w_pre * 100)
    fig = go.Figure()
    shade_phases(fig, idx)
    for col, name, color in [("ICU", "ICU occupancy", RED), ("ED", "ED 4-hour performance", TEAL),
                             ("WAIT", "Elective wait", ORANGE)]:
        fig.add_trace(go.Scatter(x=idx.year_quarter, y=idx[col], name=name, mode="lines+markers",
                                 line=dict(color=color, width=3), marker=dict(size=5)))
    fig.add_hline(y=100, line_dash="dot", line_color=GREY, annotation_text="pre-pandemic = 100")
    fig.update_layout(height=430, yaxis_title="Index (pre-pandemic average = 100)", xaxis_title=None,
                      legend=dict(orientation="h", y=1.1), margin=dict(t=30))
    st.plotly_chart(fig, use_container_width=True)
    n_gap = int(((cf.ed_base - cf.ed_now) > 5).sum())
    st.markdown(
        f"- **ICU** peaked in the acute phase ({icu_acute:.1f}% average) and was **back to baseline by {back_txt}**.\n"
        f"- **Emergency 4-hour performance** hit its low of **{ed_low_row.ed:.1f}% in {ed_low_row.year_quarter}** "
        f"and is still **{ed_pre - ed_24:.1f} points below** pre-pandemic. "
        f"**{n_gap} of {len(cf)} countries** remain more than 5 points short.\n"
        f"- **Elective waits** peaked at **{w_peak_row.wait:.1f} weeks in {w_peak_row.year_quarter}** "
        f"(+{(w_peak_row.wait / w_pre - 1) * 100:.0f}%) and are still {(w_24 / w_pre - 1) * 100:.0f}% above baseline.")
    st.info("**So what:** the shock moved from intensive care to the flow of patients through the hospital. "
            "That is a staffing and throughput problem (see tabs 4 and 5), not a bed-count problem.")
    foot()

# ================================================================== 2. SCORECARD
with tabs[1]:
    st.subheader("Strain vs recovery: who is under pressure, who bounced back")
    st.caption("Strain index: equal-weight average of ICU occupancy, ED 4-hour miss, elective wait, vacancy and burnout "
               "in 2024 (50 = average, higher = worse). Recovery score: share of the pandemic shock clawed back "
               "across ICU, ED and elective waits (100 = fully back to the 2018-Q1-2020 level).")
    fig = px.scatter(cf, x="strain_index", y="recovery_score", size="population_millions", color="efficiency_index",
                     hover_name="country_name", text="iso3", color_continuous_scale="RdYlGn", size_max=48,
                     labels={"strain_index": "Strain index (2024)  →  more strained",
                             "recovery_score": "Recovery score  ↑  more recovered",
                             "efficiency_index": "Efficiency"})
    fig.update_traces(textposition="middle center", textfont_size=9)
    fig.add_vline(x=50, line_dash="dot", line_color=GREY)
    fig.add_hline(y=cf.recovery_score.median(), line_dash="dot", line_color=GREY)
    fig.add_annotation(x=cf.strain_index.max(), y=cf.recovery_score.min(), text="Strained & slow", showarrow=False,
                       font=dict(color=RED, size=13), xanchor="right", yanchor="bottom")
    fig.add_annotation(x=cf.strain_index.min(), y=cf.recovery_score.max(), text="Resilient", showarrow=False,
                       font=dict(color=TEAL, size=13), xanchor="left", yanchor="top")
    fig.update_layout(height=520, margin=dict(t=20))
    st.plotly_chart(fig, use_container_width=True)
    tbl = cf[["country_name", "who_region", "income_group", "strain_index", "recovery_score", "efficiency_index",
              "ed_gap_pts", "wait_vs_2019_pct"]].sort_values("strain_index", ascending=False)
    tbl.columns = ["Country", "WHO region", "Income", "Strain", "Recovery", "Efficiency", "ED gap (pts)",
                   "Wait vs 2019 (%)"]
    st.dataframe(tbl.round(1), use_container_width=True, hide_index=True, height=360)
    foot()

# ================================================================== 3. EFFICIENCY
with tabs[2]:
    st.subheader("Efficiency frontier: outcomes relative to spend and workforce")
    st.caption("Service-outcome score (ED 4-hour, elective wait, readmissions, ICU load) is regressed on log spend "
               "per head and log doctors+nurses per 1,000. Countries above the line deliver more than their "
               "resources predict. Crude mortality is excluded because it is not age-standardised.")
    fig = px.scatter(cf, x="spend", y="outcome_z", color="efficiency_index", hover_name="country_name",
                     text="iso3", log_x=True, color_continuous_scale="RdYlGn",
                     labels={"spend": "Health spend per person, USD (log scale, 2024)",
                             "outcome_z": "Service outcome score (z)", "efficiency_index": "Efficiency"})
    xs = np.linspace(np.log(ctry.spend.min()), np.log(ctry.spend.max()), 50)
    fit = np.polyfit(np.log(ctry.spend), ctry.outcome_z, 1)
    fig.add_trace(go.Scatter(x=np.exp(xs), y=np.polyval(fit, xs), mode="lines", name="Cross-country trend",
                             line=dict(color=GREY, dash="dash")))
    fig.update_traces(textposition="top center", selector=dict(mode="markers+text"))
    fig.update_layout(height=500, margin=dict(t=20))
    st.plotly_chart(fig, use_container_width=True)
    a, b = st.columns(2)
    top = cf.sort_values("efficiency_index", ascending=False).head(5)
    bot = cf.sort_values("efficiency_index").head(5)
    a.markdown("**Most efficient (beat expectation)**")
    a.dataframe(top[["country_name", "efficiency_index", "spend"]].rename(
        columns={"country_name": "Country", "efficiency_index": "Efficiency", "spend": "Spend $"}).round(0),
        hide_index=True, use_container_width=True)
    b.markdown("**Least efficient (below expectation)**")
    b.dataframe(bot[["country_name", "efficiency_index", "spend"]].rename(
        columns={"country_name": "Country", "efficiency_index": "Efficiency", "spend": "Spend $"}).round(0),
        hide_index=True, use_container_width=True)
    st.warning("Money alone does not buy performance. Spend explains only part of the outcome score "
               "(see Method). High spenders such as the United States and Switzerland sit at very different "
               "efficiency levels.")
    foot()

# ================================================================== 4. WORKFORCE
with tabs[3]:
    st.subheader("The workforce is the lever")
    c1, c2 = st.columns(2)
    wt = m["wk_ts"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=wt.survey_year, y=wt.burnout, name="Burnout index", line=dict(color=RED, width=3),
                             mode="lines+markers"))
    fig.add_trace(go.Scatter(x=wt.survey_year, y=wt.vacancy, name="Vacancy rate %", yaxis="y2",
                             line=dict(color=ORANGE, width=3, dash="dot"), mode="lines+markers"))
    fig.update_layout(height=380, title="Burnout and vacancies peaked in 2022",
                      yaxis=dict(title="Burnout (0-100)"), yaxis2=dict(title="Vacancy %", overlaying="y", side="right"),
                      legend=dict(orientation="h", y=1.12), margin=dict(t=60))
    c1.plotly_chart(fig, use_container_width=True)
    samp = wk.sample(min(900, len(wk)), random_state=1)
    fig = px.scatter(samp, x="vacancy_rate_pct", y="burnout_index", color="income_group", opacity=0.6,
                     labels={"vacancy_rate_pct": "Vacancy rate %", "burnout_index": "Burnout index"},
                     title=f"Vacancy vs burnout (r = {H['vac_burn_corr']})")
    fit_v = np.polyfit(wk.vacancy_rate_pct, wk.burnout_index, 1)
    xv = np.linspace(wk.vacancy_rate_pct.min(), wk.vacancy_rate_pct.max(), 30)
    fig.add_trace(go.Scatter(x=xv, y=np.polyval(fit_v, xv), mode="lines", name="Trend", line=dict(color="black")))
    fig.update_layout(height=380, margin=dict(t=60), legend=dict(orientation="h", y=-0.25))
    c2.plotly_chart(fig, use_container_width=True)
    st.markdown(
        f"Within the same region over time, **ED 4-hour performance falls about {abs(WM['ed_4hr_pct']['per_burnout_pt']):.1f} "
        f"point for every 1-point rise in burnout** (within-region r = {WM['corr_within_ed_burnout']}, "
        f"R² = {WM['ed_4hr_pct']['within_r2']}). ICU occupancy shows almost no link "
        f"(within-region R² = {WM['icu_occupancy_pct']['within_r2']}): **an honest null result**, not every metric moves with staffing.")

    st.markdown("#### What-if: reduce burnout")
    s1, s2 = st.columns([1, 2])
    country = s1.selectbox("Country", sorted(ctry.country_name), index=sorted(ctry.country_name).index("United Kingdom"))
    cut = s1.slider("Burnout reduction (index points)", 0, 15, 5)
    row = ctry.set_index("country_name").loc[country]
    d_ed = -WM["ed_4hr_pct"]["per_burnout_pt"] * cut
    d_w = WM["elective_wait_weeks"]["per_burnout_pt"] * cut
    k1, k2, k3 = s2.columns(3)
    k1.metric("Burnout", f"{row.burnout - cut:.1f}", f"-{cut}", delta_color="inverse")
    k2.metric("ED 4-hour %", f"{min(row.ed_now + d_ed, 100):.1f}", f"+{d_ed:.1f} pts")
    k3.metric("Elective wait (wks)", f"{max(row.wait_now - d_w, 0):.1f}", f"-{d_w:.1f} wks", delta_color="inverse")
    s2.caption("Associations from within-region changes 2018-2024, not proven causation. Treat as a planning "
               "estimate, to be validated with a pilot.")
    foot()

# ================================================================== 5. HIDDEN CAPACITY
with tabs[4]:
    st.subheader("Hidden capacity: bed-days we can unlock without building a bed")
    st.caption("Each region is benchmarked against the best quartile of regions in its own country on length of stay "
               "and 30-day readmissions. The gap, times occupied bed-days, is capacity currently consumed by "
               "avoidable stay. It is an estimate, and the assumptions below are yours to change.")
    s1, s2, s3, s4 = st.columns(4)
    bench = s1.slider("Benchmark: best X% of regions", 10, 50, 25, step=5) / 100
    occ = s2.slider("Bed occupancy assumption", 0.5, 0.95, 0.75, step=0.05)
    capture = s3.slider("Share of gap realistically captured", 10, 100, 50, step=10) / 100
    co2 = s4.number_input("kg CO2e per occupied bed-day (your own figure)", min_value=0.0, value=0.0, step=5.0,
                          help="Not in the dataset. Enter a figure from your own hospital or national source. "
                               "Left at 0 so no emissions number is shown without a real input.")
    r = r24.copy()
    for col in ["los", "readm"]:
        r[f"{col}_b"] = r.groupby("country_name")[col].transform(lambda x: x.quantile(bench))
    r["gap_share"] = ((r.los - r.los_b) / r.los).clip(lower=0) + ((r.readm - r.readm_b) / 100).clip(lower=0)
    r["avoid_bd"] = r.bed_days_year * occ * r.gap_share * capture
    r["freed_beds"] = r.avoid_bd / 365 / occ
    r["extra_adm"] = r.avoid_bd / r.los
    if regions or incomes:
        keep = ctry[ctry.country_name.isin(cf.country_name)].country_name
        r = r[r.country_name.isin(keep)]
    tot_bd = (r.bed_days_year * occ).sum()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Bed-days unlocked / year", f"{r.avoid_bd.sum() / 1e6:,.1f} M")
    k2.metric("Share of occupied bed-days", f"{r.avoid_bd.sum() / tot_bd * 100:.1f}%")
    k3.metric("Beds you did not need to build", f"{r.freed_beds.sum() / 1e3:,.0f} k")
    k4.metric("Extra admissions possible", f"{r.extra_adm.sum() / 1e6:,.1f} M")
    if co2 > 0:
        st.success(f"At {co2:g} kg CO2e per bed-day, that is about {r.avoid_bd.sum() * co2 / 1e9:,.2f} Mt CO2e a year "
                   "avoided, using your assumption.")
    by = r.groupby("country_name", as_index=False).agg(bd=("avoid_bd", "sum"), tot=("bed_days_year", "sum"))
    by["pct"] = by.bd / (by.tot * occ) * 100
    fig = px.bar(by.sort_values("pct", ascending=False).head(15), x="pct", y="country_name", orientation="h",
                 labels={"pct": "% of occupied bed-days recoverable", "country_name": ""},
                 color="pct", color_continuous_scale="Oranges")
    fig.update_layout(height=470, yaxis=dict(autorange="reversed"), margin=dict(t=20), coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Top 10 regions to target first**")
    st.dataframe(r.sort_values("avoid_bd", ascending=False).head(10)[
        ["system_name", "country_name", "los", "los_b", "readm", "readm_b", "avoid_bd", "freed_beds"]].rename(
        columns={"system_name": "Region", "country_name": "Country", "los": "LOS (d)", "los_b": "LOS bench",
                 "readm": "Readmit %", "readm_b": "Readmit bench", "avoid_bd": "Bed-days / yr",
                 "freed_beds": "Beds freed"}).round(1), hide_index=True, use_container_width=True)
    st.info("Length of stay and readmissions did not change through the pandemic (flat at about 7.3 days and 13.2%), "
            "so this is a persistent efficiency gap between regions, not a pandemic side-effect.")
    foot()

# ================================================================== 6. UK SPOTLIGHT
with tabs[5]:
    st.subheader("United Kingdom vs EU members")
    eu_names = ctry[ctry.is_eu_member].country_name
    yr = perf.assign(grp=np.where(perf.country_name == "United Kingdom", "United Kingdom",
                                  np.where(perf.is_eu_member, "EU members (avg)", "other")))
    yr = yr[yr.grp != "other"]
    k1, k2, k3, k4 = st.columns(4)
    uk = ctry.set_index("country_name").loc["United Kingdom"]
    k1.metric("UK elective wait vs 2019", f"+{H['uk_wait_vs_2019_pct']:.0f}%", f"EU avg +{H['eu_wait_vs_2019_pct']:.0f}%",
              delta_color="off")
    k2.metric("UK spend per head (avg 2018-24)", f"${H['uk_spend']:,}",
              f"{(H['uk_spend'] / H['eu_spend'] - 1) * 100:.0f}% vs EU ${H['eu_spend']:,}", delta_color="off")
    eu24 = wk[(wk.survey_year == 2024) & wk.is_eu_member].vacancy_rate_pct.mean()
    k3.metric("UK vacancy rate 2024", f"{uk.vacancy:.1f}%", f"EU avg {eu24:.1f}%", delta_color="off")
    k4.metric("UK strain rank", f"#1 of {len(ctry)}", f"index {uk.strain_index:.0f}", delta_color="off")
    metric = st.radio("Metric", ["Elective wait (weeks)", "ED 4-hour %", "Spend per head ($)"], horizontal=True)
    col = {"Elective wait (weeks)": "elective_wait_weeks", "ED 4-hour %": "ed_4hr_pct",
           "Spend per head ($)": "health_spend_per_capita_usd"}[metric]
    g = yr.groupby(["year", "grp"], as_index=False)[col].mean()
    fig = px.line(g, x="year", y=col, color="grp", markers=True,
                  color_discrete_map={"United Kingdom": RED, "EU members (avg)": TEAL},
                  labels={col: metric, "grp": ""})
    fig.update_layout(height=400, margin=dict(t=20), legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Fast recoverers:** Sweden, Norway, Denmark, Finland and Germany all peaked in 2021 and were "
                "back within about 3% of their 2019 elective wait by 2024. The UK was still rising in 2023.")
    nd = perf[perf.country_name.isin(["Sweden", "Norway", "Denmark", "Finland", "Germany", "United Kingdom"])]
    g2 = nd.groupby(["year", "country_name"], as_index=False).elective_wait_weeks.mean()
    fig = px.line(g2, x="year", y="elective_wait_weeks", color="country_name", markers=True,
                  labels={"elective_wait_weeks": "Elective wait (weeks)", "country_name": ""})
    fig.update_layout(height=380, margin=dict(t=20))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("The data shows what happened, not why. Differences in spend and vacancies are consistent with the gap "
               "but do not prove it.")
    foot()

# ================================================================== 7. DISEASE TRENDS
with tabs[6]:
    st.subheader("Long-running disease trends")
    c1, c2 = st.columns(2)
    for col, ttl, holder in [("cardiovascular_prevalence_pct", "Recorded cardiovascular disease (%)", c1),
                             ("diabetes_prevalence_pct", "Recorded diabetes (%, age-adjusted)", c2)]:
        g = perf.groupby(["year", "who_region"], as_index=False)[col].mean()
        fig = px.line(g, x="year", y=col, color="who_region", markers=True, labels={col: ttl, "who_region": ""})
        fig.update_layout(height=380, title=ttl, legend=dict(orientation="h", y=-0.3), margin=dict(t=50))
        holder.plotly_chart(fig, use_container_width=True)
    g = perf[perf.income_group.isin(["High income", "Low income"])].groupby(["year", "income_group"],
                                                                          as_index=False).cancer_incidence_per_100k.mean()
    fig = px.line(g, x="year", y="cancer_incidence_per_100k", color="income_group", markers=True,
                  labels={"cancer_incidence_per_100k": "Recorded cancer incidence /100k", "income_group": ""})
    fig.update_layout(height=380, title="Recorded cancer incidence: high vs low income")
    st.plotly_chart(fig, use_container_width=True)
    st.warning("**'Recorded' is not the same as 'true'.** High-income countries show recorded cancer rising slowly while "
               "low-income countries show it falling. That more likely reflects who gets diagnosed and registered "
               "than a real decline, and points to a diagnostic-capacity gap.")
    foot()

# ================================================================== 8. METHOD
with tabs[7]:
    st.subheader("Method, definitions and caveats")
    st.markdown(f"""
**Data:** 5 CSV tables (32 countries, 212 fictional regions, 28 quarters, annual staff survey). All performance, workforce and
spending values are **simulated**. Country names and reference attributes are real, regions are fictional.

**Periods:** Pre-Pandemic 2018 Q1-2020 Q1 · Acute 2020 Q2-2021 Q3 · Recovery 2021 Q4-2022 Q4 · Post 2023 Q1-2024 Q4.

**Strain index (country, 2024):** z-scores of ICU occupancy, (minus) ED 4-hour %, elective wait, vacancy rate, burnout; equal weights;
rescaled to mean 50, SD 15.

**Recovery score:** for ICU, ED and elective wait, `1 - (remaining gap vs pre-pandemic) / (worst gap in acute+recovery phases)`, using national quarterly averages,
clipped to [-0.5, 1], averaged, ×100.

**Efficiency index:** residual from `outcome_z ~ log(spend) + log(doctors+nurses)` across countries, rescaled to mean 50, SD 15.
Outcome score = mean z of ED 4-hour, (minus) elective wait, (minus) readmission, (minus) ICU occupancy. n = 32 countries, so treat
as a ranking aid, not a causal estimate.

**Hidden capacity:** `avoidable bed-days = beds × population × 365 × occupancy × [(LOS - LOS_bench)/LOS + (readm - readm_bench)/100]`,
benchmark = best quartile of regions in the same country (adjustable), × share captured. Extra admissions = avoidable bed-days ÷ LOS.
Beds freed = avoidable bed-days ÷ 365 ÷ occupancy. The dataset has **no** supplies, procurement, energy or waste-tonnage fields,
so supply waste and emissions are not measured here; the emissions line only appears if you enter your own factor.

**Workforce what-if:** within-region fixed-effects regression of ED % and wait on burnout and vacancy, 2018-2024.
Within-region R²: ED {WM['ed_4hr_pct']['within_r2']}, elective wait {WM['elective_wait_weeks']['within_r2']}, ICU {WM['icu_occupancy_pct']['within_r2']}.

**Not found:** length of stay and readmissions did not move with the pandemic. A cross-country random-forest for elective waits
did not generalise to unseen countries (group-CV R² below zero), so we do not claim a predictive model for it.
""")
    foot()
