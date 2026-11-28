"""
Health System Resilience & Efficiency Engine
10Alytics Global Hackathon 2026 - Track 1: Health

Builds country indices (strain, recovery, efficiency), region-level hidden-capacity / waste
estimates, time series and headline numbers.

NOTE: all source data is synthetic (see DATA_DICTIONARY.md). Results are scenario findings,
not real-world evidence.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data"
OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)
ENC = "utf-8-sig"          # source files carry a byte-order mark

OCCUPANCY_ASSUMPTION = 0.75  # share of beds occupied; editable in the app
BENCH_Q = 0.25               # benchmark = best quartile of regions within the same country


def load():
    c = pd.read_csv(DATA / "country.csv", encoding=ENC)
    d = pd.read_csv(DATA / "date.csv", encoding=ENC)
    s = pd.read_csv(DATA / "health_system.csv", encoding=ENC)
    p = pd.read_csv(DATA / "fact_health_performance.csv", encoding=ENC)
    w = pd.read_csv(DATA / "workforce.csv", encoding=ENC)
    return c, d, s, p, w


def zscore(x):
    return (x - x.mean()) / x.std(ddof=0)


def build():
    c, d, s, p, w = load()
    perf = (
        p.merge(d[["date_id", "year", "quarter", "year_quarter", "pandemic_phase"]], on="date_id")
        .merge(c[["country_id", "country_name", "iso3", "who_region", "income_group",
                  "is_eu_member", "healthcare_model", "population_millions"]], on="country_id")
        .merge(s[["system_id", "system_name", "system_code", "area_type",
                  "population_thousands", "hospitals_count"]], on="system_id")
    )
    wk = w.merge(c[["country_id", "country_name", "income_group", "is_eu_member", "who_region"]],
                 on="country_id")

    # ---------- 1. SHOCK AND RECOVERY (country level) ----------
    base = (perf[perf.pandemic_phase == "Pre-Pandemic"].groupby("country_name")
            .agg(icu_base=("icu_occupancy_pct", "mean"),
                 ed_base=("ed_4hr_pct", "mean"),
                 wait_base=("elective_wait_weeks", "mean")))
    # Shock size uses NATIONAL quarterly averages (mean across regions), not single worst region-quarters,
    # so one extreme region cannot inflate a country's shock.
    cq = perf.groupby(["country_name", "date_id", "pandemic_phase"], as_index=False).agg(
        icu=("icu_occupancy_pct", "mean"), ed=("ed_4hr_pct", "mean"), wait=("elective_wait_weeks", "mean"))
    stress = (cq[cq.pandemic_phase.isin(["Acute Pandemic", "Recovery"])].groupby("country_name")
              .agg(icu_peak=("icu", "max"), ed_low=("ed", "min"), wait_peak=("wait", "max")))
    cur = (perf[perf.year == 2024].groupby("country_name")
           .agg(icu_now=("icu_occupancy_pct", "mean"), ed_now=("ed_4hr_pct", "mean"),
                wait_now=("elective_wait_weeks", "mean"), spend=("health_spend_per_capita_usd", "mean"),
                los=("avg_length_of_stay_days", "mean"), readm=("readmission_30d_pct", "mean"),
                beds=("beds_per_1000", "mean")))
    ctry = base.join(stress).join(cur)

    ctry["icu_shock"] = ctry.icu_peak - ctry.icu_base       # points up
    ctry["ed_shock"] = ctry.ed_base - ctry.ed_low           # points down
    ctry["wait_shock"] = ctry.wait_peak - ctry.wait_base    # weeks up

    def recovered_share(shock, remaining_gap):
        """1 = back to pre-pandemic level, 0 = no recovery from the worst point."""
        return (1 - remaining_gap / shock.replace(0, np.nan)).clip(-0.5, 1.0)

    ctry["icu_rec"] = recovered_share(ctry.icu_shock, ctry.icu_now - ctry.icu_base)
    ctry["ed_rec"] = recovered_share(ctry.ed_shock, ctry.ed_base - ctry.ed_now)
    ctry["wait_rec"] = recovered_share(ctry.wait_shock, ctry.wait_now - ctry.wait_base)
    ctry["recovery_score"] = (ctry[["icu_rec", "ed_rec", "wait_rec"]].mean(axis=1) * 100).round(1)

    wait19 = perf[perf.year == 2019].groupby("country_name").elective_wait_weeks.mean()
    ctry["wait_vs_2019_pct"] = ((ctry.wait_now / wait19 - 1) * 100).round(1)
    ctry["ed_gap_pts"] = (ctry.ed_base - ctry.ed_now).round(1)

    # ---------- 2. STRAIN INDEX (latest year) ----------
    wk24 = (wk[wk.survey_year == 2024].groupby("country_name")
            .agg(vacancy=("vacancy_rate_pct", "mean"), burnout=("burnout_index", "mean"),
                 docs=("doctors_per_1000", "mean"), nurses=("nurses_per_1000", "mean"),
                 intl=("international_recruit_pct", "mean")))
    ctry = ctry.join(wk24)
    parts = pd.DataFrame({
        "icu": zscore(ctry.icu_now), "ed": zscore(-ctry.ed_now), "wait": zscore(ctry.wait_now),
        "vacancy": zscore(ctry.vacancy), "burnout": zscore(ctry.burnout)})
    ctry["strain_index"] = (50 + 15 * zscore(parts.mean(axis=1))).round(1)   # 50 = average, higher = worse
    for k in parts:
        ctry[f"strain_{k}"] = parts[k].round(2)

    # ---------- 3. EFFICIENCY: outcomes relative to spend and workforce ----------
    # Outcome composite uses service metrics only (crude mortality is not age-standardised).
    ctry["outcome_z"] = pd.concat([zscore(ctry.ed_now), zscore(-ctry.wait_now),
                                   zscore(-ctry.readm), zscore(-ctry.icu_now)], axis=1).mean(axis=1)
    X = np.column_stack([np.ones(len(ctry)), np.log(ctry.spend), np.log(ctry.docs + ctry.nurses)])
    beta, *_ = np.linalg.lstsq(X, ctry.outcome_z.values, rcond=None)
    ctry["expected_outcome"] = X @ beta
    ctry["efficiency_resid"] = ctry.outcome_z - ctry.expected_outcome
    ctry["efficiency_index"] = (50 + 15 * zscore(ctry.efficiency_resid)).round(1)  # >50 = beats expectation

    # ---------- 4. REGION LEVEL: HIDDEN CAPACITY (waste) ESTIMATE, 2024 ----------
    r24 = (perf[perf.year == 2024]
           .groupby(["system_id", "system_name", "country_name", "who_region", "income_group", "area_type"],
                    as_index=False)
           .agg(pop_k=("population_thousands", "first"), beds=("beds_per_1000", "mean"),
                los=("avg_length_of_stay_days", "mean"), readm=("readmission_30d_pct", "mean"),
                icu=("icu_occupancy_pct", "mean"), ed=("ed_4hr_pct", "mean"),
                wait=("elective_wait_weeks", "mean"), spend=("health_spend_per_capita_usd", "mean")))
    r24["bed_days_year"] = r24.beds * r24.pop_k * 365           # beds/1000 * pop(thousands) = beds
    # Benchmark = best quartile of regions INSIDE THE SAME COUNTRY. Same case mix and definitions,
    # so the gap is recoverable, not an artefact of national differences in length-of-stay reporting.
    for col in ["los", "readm"]:
        r24[f"{col}_bench"] = r24.groupby("country_name")[col].transform(lambda x: x.quantile(BENCH_Q))
    r24["los_excess_share"] = ((r24.los - r24.los_bench) / r24.los).clip(lower=0)
    r24["readm_excess_share"] = ((r24.readm - r24.readm_bench) / 100).clip(lower=0)
    r24["avoidable_bed_days"] = r24.bed_days_year * OCCUPANCY_ASSUMPTION * (
        r24.los_excess_share + r24.readm_excess_share)
    r24["freed_beds_equiv"] = r24.avoidable_bed_days / 365 / OCCUPANCY_ASSUMPTION
    r24["freed_beds_per_100k"] = r24.freed_beds_equiv / r24.pop_k * 100
    r24["service_score"] = (50 + 15 * pd.concat([zscore(r24.ed), zscore(-r24.wait),
                                                 zscore(-r24.readm), zscore(-r24.icu)], axis=1).mean(axis=1)).round(1)

    # ---------- 5. TIME SERIES ----------
    ts = perf.groupby(["year", "quarter", "year_quarter", "pandemic_phase"], as_index=False).agg(
        icu=("icu_occupancy_pct", "mean"), ed=("ed_4hr_pct", "mean"), wait=("elective_wait_weeks", "mean"),
        resp=("respiratory_illness_pct", "mean"), excess_mort=("excess_mortality_per_100k", "mean"))
    ts_c = perf.groupby(["country_name", "year_quarter", "year"], as_index=False).agg(
        icu=("icu_occupancy_pct", "mean"), ed=("ed_4hr_pct", "mean"),
        wait=("elective_wait_weeks", "mean"), spend=("health_spend_per_capita_usd", "mean"))
    wk_ts = wk.groupby("survey_year", as_index=False).agg(
        burnout=("burnout_index", "mean"), vacancy=("vacancy_rate_pct", "mean"))
    wk_ts_c = wk.groupby(["country_name", "survey_year"], as_index=False).agg(
        burnout=("burnout_index", "mean"), vacancy=("vacancy_rate_pct", "mean"))

    meta = c.set_index("country_name")[["iso3", "who_region", "income_group", "is_eu_member",
                                        "healthcare_model", "population_millions"]]
    ctry = ctry.join(meta).reset_index()
    return dict(perf=perf, wk=wk, ctry=ctry, r24=r24, ts=ts, ts_c=ts_c,
                wk_ts=wk_ts, wk_ts_c=wk_ts_c, c=c)


def headlines(m):
    perf, wk, ctry, r24, ts = m["perf"], m["wk"], m["ctry"], m["r24"], m["ts"]
    pre = ts[ts.pandemic_phase == "Pre-Pandemic"]
    l24 = ts[ts.year == 2024]
    worst_ed = ts.loc[ts.ed.idxmin()]
    peak_wait = ts.loc[ts.wait.idxmax()]
    cidx = ctry.set_index("country_name")
    return {
        "icu_pre": round(pre.icu.mean(), 1),
        "icu_acute": round(ts[ts.pandemic_phase == "Acute Pandemic"].icu.mean(), 1),
        "icu_2024": round(l24.icu.mean(), 1),
        "ed_pre": round(pre.ed.mean(), 1), "ed_low": round(worst_ed.ed, 1), "ed_low_q": worst_ed.year_quarter,
        "ed_2024": round(l24.ed.mean(), 1),
        "wait_pre": round(pre.wait.mean(), 1), "wait_peak": round(peak_wait.wait, 1),
        "wait_peak_q": peak_wait.year_quarter, "wait_2024": round(l24.wait.mean(), 1),
        "burnout_peak_year": int(m["wk_ts"].loc[m["wk_ts"].burnout.idxmax(), "survey_year"]),
        "burnout_peak": round(m["wk_ts"].burnout.max(), 1),
        "burnout_2024": round(float(m["wk_ts"].set_index("survey_year").burnout[2024]), 1),
        "vac_burn_corr": round(wk[["vacancy_rate_pct", "burnout_index"]].corr().iloc[0, 1], 2),
        "uk_wait_vs_2019_pct": float(cidx.loc["United Kingdom", "wait_vs_2019_pct"]),
        "eu_wait_vs_2019_pct": round(ctry[ctry.is_eu_member].wait_vs_2019_pct.mean(), 1),
        "uk_spend": int(round(perf[perf.country_name == "United Kingdom"].health_spend_per_capita_usd.mean())),
        "eu_spend": int(round(perf[perf.is_eu_member].health_spend_per_capita_usd.mean())),
        "freed_beds_total": int(r24.freed_beds_equiv.sum()),
        "avoidable_bed_days_total": int(r24.avoidable_bed_days.sum()),
        "n_ed_gap_over_5pts": int((ctry.ed_gap_pts > 5).sum()),
        "n_countries": int(len(ctry)),
    }


def workforce_model(m):
    """Within-region (fixed-effects) model: how do ED 4-hour performance and elective waits move with
    burnout and vacancy once each region's own level is removed? Used by the what-if simulator."""
    perf, wk = m["perf"], m["wk"]
    q4 = perf[perf.quarter == 4][["system_id", "year", "ed_4hr_pct", "elective_wait_weeks", "icu_occupancy_pct"]]
    pan = q4.merge(wk[["system_id", "survey_year", "vacancy_rate_pct", "burnout_index"]],
                   left_on=["system_id", "year"], right_on=["system_id", "survey_year"])
    cols = ["ed_4hr_pct", "elective_wait_weeks", "icu_occupancy_pct", "vacancy_rate_pct", "burnout_index"]
    dm = pan[cols] - pan.groupby("system_id")[cols].transform("mean")
    out = {}
    for tgt in ["ed_4hr_pct", "elective_wait_weeks", "icu_occupancy_pct"]:
        X = dm[["burnout_index", "vacancy_rate_pct"]].values
        y = dm[tgt].values
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        r2 = 1 - ((y - X @ b) ** 2).sum() / (y ** 2).sum()
        out[tgt] = {"per_burnout_pt": round(float(b[0]), 3), "per_vacancy_pt": round(float(b[1]), 3), "within_r2": round(float(r2), 2)}
    out["corr_within_ed_burnout"] = round(float(dm[["ed_4hr_pct", "burnout_index"]].corr().iloc[0, 1]), 2)
    out["corr_within_icu_burnout"] = round(float(dm[["icu_occupancy_pct", "burnout_index"]].corr().iloc[0, 1]), 2)
    return out


if __name__ == "__main__":
    m = build()
    for k in ["ctry", "r24", "ts", "ts_c", "wk_ts", "wk_ts_c"]:
        m[k].to_csv(OUT / f"{k}.csv", index=False)
    h = headlines(m)
    h["workforce_model"] = workforce_model(m)
    json.dump(h, open(OUT / "headlines.json", "w"), indent=2, default=str)
    print(json.dumps(h, indent=2, default=str))
    cols = ["country_name", "strain_index", "recovery_score", "efficiency_index", "ed_gap_pts", "wait_vs_2019_pct"]
    print(m["ctry"][cols].sort_values("strain_index", ascending=False).round(1).to_string())
