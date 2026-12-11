"""Predictive IT Service Desk Analytics - live dashboard (Streamlit).

Reads the CSVs exported by the pipeline in data/exports/ (committed to the repo), so the
deployed app needs no raw data and no dbt run. Every figure is computed from those files.

Run locally from the project root:  streamlit run app/streamlit_app.py
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

EXPORTS = Path(__file__).resolve().parents[1] / "data" / "exports"
REPO = "https://github.com/vedantdubey2407/Predictive-IT-Service-Desk-Analytics"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9c9c9c"

st.set_page_config(page_title="IT Service Desk SLA Analytics", page_icon="📊", layout="wide")


# ---------------------------------------------------------------- data
@st.cache_data
def load():
    fct = pd.read_csv(EXPORTS / "fct_incidents.csv", parse_dates=["opened_at", "resolved_at", "closed_at"])
    fct["opened_date"] = pd.to_datetime(fct["opened_date"]).dt.date
    for c in ["sla_breached", "is_reassigned", "is_first_contact_resolution", "is_resolved",
              "is_business_hours", "is_core_period"]:
        fct[c] = fct[c].astype(str).str.lower().eq("true")
    backlog = pd.read_csv(EXPORTS / "mart_backlog.csv", parse_dates=["date_day"])
    backlog["is_core_period"] = backlog["is_core_period"].astype(str).str.lower().eq("true")
    risk = pd.read_csv(EXPORTS / "at_risk_tickets.csv", parse_dates=["opened_at"])
    whatif = pd.read_csv(EXPORTS / "whatif_routing.csv")
    importance = pd.read_csv(EXPORTS / "model_feature_importance.csv")
    return fct, backlog, risk, whatif, importance


fct, backlog, risk, whatif, importance = load()


def rate(s):
    return float(s.mean()) if len(s) else float("nan")


def pct(x, d=1):
    return "–" if pd.isna(x) else f"{100 * x:.{d}f}%"


def by(df, col, min_n=1):
    """Breach rate, volume and median resolution per segment."""
    g = (df.groupby(col)
         .agg(tickets=("incident_id", "count"),
              breach_rate=("sla_breached", "mean"),
              median_hours=("resolution_hours", "median"),
              mttr_hours=("resolution_hours", "mean"))
         .reset_index())
    return g[g.tickets >= min_n]


def bar(df, x, y, title, sort="-y", horizontal=False, fmt=".0%", ref=None, color=BLUE, height=300):
    if horizontal and sort == "-y":
        sort = "-x"   # horizontal bars: longest on top
    enc_val = alt.X(f"{y}:Q", title=None, axis=alt.Axis(format=fmt)) if horizontal else \
        alt.Y(f"{y}:Q", title=None, axis=alt.Axis(format=fmt))
    enc_cat = alt.Y(f"{x}:N", sort=sort, title=None) if horizontal else alt.X(f"{x}:N", sort=sort, title=None, axis=alt.Axis(labelAngle=0))
    base = alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=3).encode(
        enc_cat, enc_val,
        tooltip=[alt.Tooltip(f"{x}:N"), alt.Tooltip(f"{y}:Q", format=fmt)]
        + ([alt.Tooltip("tickets:Q", format=",")] if "tickets" in df.columns else []))
    layers = [base]
    if ref is not None:
        rule = alt.Chart(pd.DataFrame({"v": [ref]}))
        enc = {"x": "v:Q"} if horizontal else {"y": "v:Q"}
        layers.append(rule.mark_rule(color=GREY, strokeDash=[4, 4]).encode(**enc))
    return alt.layer(*layers).properties(title=title, height=height)


# ---------------------------------------------------------------- sidebar filters
st.sidebar.header("Filters")
dmin, dmax = fct.opened_date.min(), fct.opened_date.max()
core_only = st.sidebar.toggle("Core period only (Mar–May 2016)", value=False,
                              help="98% of tickets were opened March–May 2016; the log is sparse afterwards.")
dates = st.sidebar.date_input("Opened between", (dmin, dmax), min_value=dmin, max_value=dmax)
prio = st.sidebar.multiselect("Priority", sorted(fct.priority.unique()))
cats = st.sidebar.multiselect("Category", sorted(fct.category.unique(), key=lambda s: (len(s), s)))
grps = st.sidebar.multiselect("Assignment group", sorted(fct.assignment_group.unique(), key=lambda s: (len(s), s)))

f = fct
if isinstance(dates, tuple) and len(dates) == 2:
    f = f[(f.opened_date >= dates[0]) & (f.opened_date <= dates[1])]
if core_only:
    f = f[f.is_core_period]
if prio:
    f = f[f.priority.isin(prio)]
if cats:
    f = f[f.category.isin(cats)]
if grps:
    f = f[f.assignment_group.isin(grps)]

st.sidebar.caption(f"{len(f):,} of {len(fct):,} tickets selected")
st.sidebar.markdown(f"[Source code & method]({REPO}) · Data: UCI ServiceNow incident event log")

# ---------------------------------------------------------------- header
st.title("IT Service Desk: why SLAs are breached, and which tickets are at risk")
st.caption("ServiceNow incident log (UCI), 141,712 events → 24,918 tickets. "
           "Pipeline: dbt + DuckDB star schema → Python analysis → early-warning model.")

if f.empty:
    st.warning("No tickets match these filters.")
    st.stop()

tab1, tab2, tab3, tab4 = st.tabs(["Overview", "SLA Health", "Group Workload", "At-Risk Tickets"])

# ---------------------------------------------------------------- 1. Overview
with tab1:
    resolved = f[f.is_resolved]
    c = st.columns(6)
    c[0].metric("Tickets", f"{len(f):,}")
    c[1].metric("SLA breach rate", pct(rate(f.sla_breached)))
    c[2].metric("MTTR", f"{f.resolution_hours.mean():,.1f} h")
    c[3].metric("Median resolution", f"{f.resolution_hours.median():,.1f} h")
    c[4].metric("First-contact resolution*", pct(rate(resolved.is_first_contact_resolution)))
    c[5].metric("Reassignment rate", pct(rate(f.is_reassigned)))
    st.caption("*Proxy: resolved with no reassignment and no reopen. MTTR uses resolved tickets only.")

    daily = (f.groupby("opened_date").agg(tickets=("incident_id", "count"), breach_rate=("sla_breached", "mean"))
             .reset_index())
    daily["opened_date"] = pd.to_datetime(daily.opened_date)
    # the log is sparse after May 2016, so trend charts show the core period
    CORE_END = pd.Timestamp("2016-05-31")
    daily = daily[daily.opened_date <= CORE_END]
    left, right = st.columns([2, 1])
    with left:
        st.altair_chart(alt.Chart(daily).mark_line(color=BLUE, strokeWidth=2).encode(
            alt.X("opened_date:T", title=None), alt.Y("tickets:Q", title=None),
            tooltip=[alt.Tooltip("opened_date:T"), alt.Tooltip("tickets:Q", format=",")])
            .properties(title="Tickets opened per day (Mar–May 2016)", height=260), width="stretch")
        st.altair_chart(alt.Chart(daily[daily.tickets >= 20]).mark_line(color=BLUE, strokeWidth=2).encode(
            alt.X("opened_date:T", title=None), alt.Y("breach_rate:Q", title=None, axis=alt.Axis(format=".0%")),
            tooltip=[alt.Tooltip("opened_date:T"), alt.Tooltip("breach_rate:Q", format=".1%")])
            .properties(title="SLA breach rate by day opened (days with 20+ tickets, Mar–May 2016)", height=220),
            width="stretch")
    with right:
        st.altair_chart(bar(by(f, "priority"), "priority", "breach_rate", "Breach rate by priority",
                            sort="x", ref=rate(f.sla_breached), height=260), width="stretch")
        bl = backlog[backlog.date_day <= CORE_END]
        st.altair_chart(alt.Chart(bl).mark_area(color=BLUE, opacity=0.25, line={"color": BLUE}).encode(
            alt.X("date_day:T", title=None), alt.Y("open_incidents:Q", title=None),
            tooltip=[alt.Tooltip("date_day:T"), alt.Tooltip("open_incidents:Q", format=","),
                     alt.Tooltip("avg_age_days:Q", title="avg age (days)")])
            .properties(title="Open backlog at end of day", height=220), width="stretch")

# ---------------------------------------------------------------- 2. SLA Health
with tab2:
    st.subheader("Every extra hand-off makes a breach more likely")
    pp = f.assign(reassignments=f.reassignment_count.clip(upper=6).map(lambda v: "6+" if v >= 6 else str(v)))
    ppg = by(pp, "reassignments")
    a, b = st.columns(2)
    a.altair_chart(bar(ppg, "reassignments", "breach_rate", "Breach rate by number of reassignments",
                       sort="x", ref=rate(f.sla_breached)), width="stretch")
    b.altair_chart(bar(ppg, "reassignments", "median_hours", "Median hours to resolve", sort="x", fmt=",.0f"),
                   width="stretch")
    r0, r1 = f[~f.is_reassigned], f[f.is_reassigned]
    st.info(f"In this selection, tickets kept by one group breached **{pct(rate(r0.sla_breached))}** "
            f"(median {r0.resolution_hours.median():.1f} h); reassigned tickets breached "
            f"**{pct(rate(r1.sla_breached))}** (median {r1.resolution_hours.median():.1f} h). "
            "Association, not proof of cause: harder tickets are also passed around more.")

    top_cat = f.category.value_counts().head(10).index
    top_grp = f.assignment_group.value_counts().head(10).index
    a, b = st.columns(2)
    a.altair_chart(bar(by(f[f.category.isin(top_cat)], "category"), "category", "breach_rate",
                       "Breach rate – 10 busiest categories", horizontal=True, ref=rate(f.sla_breached)),
                   width="stretch")
    b.altair_chart(bar(by(f[f.assignment_group.isin(top_grp)], "assignment_group"), "assignment_group",
                       "breach_rate", "Breach rate – 10 busiest groups", horizontal=True, ref=rate(f.sla_breached)),
                   width="stretch")
    a, b = st.columns(2)
    a.altair_chart(bar(by(f, "opened_hour"), "opened_hour", "breach_rate", "Breach rate by hour opened",
                       sort="x", ref=rate(f.sla_breached), height=240), width="stretch")
    wk = by(f.assign(weekday=f.opened_weekday_num.astype(str) + " " + f.opened_weekday.str[:3]), "weekday")
    b.altair_chart(bar(wk, "weekday", "breach_rate", "Breach rate by weekday opened", sort="x",
                       ref=rate(f.sla_breached), height=240), width="stretch")

# ---------------------------------------------------------------- 3. Workload
with tab3:
    g = (f.groupby("assignment_group")
         .agg(tickets=("incident_id", "count"), breach_rate=("sla_breached", "mean"),
              mttr_hours=("resolution_hours", "mean"), median_hours=("resolution_hours", "median"),
              avg_reassignments=("reassignment_count", "mean"))
         .reset_index().sort_values("tickets", ascending=False))
    g["share"] = g.tickets / g.tickets.sum()
    named = g[g.assignment_group != "Unknown"]
    if len(named):
        top = named.iloc[0]
        rest = f[f.assignment_group != top.assignment_group]
        st.info(f"**{top.assignment_group}** handled **{pct(top.share)}** of the selected tickets with a breach rate "
                f"of **{pct(top.breach_rate)}** (everyone else: {pct(rate(rest.sla_breached))}).")
    sc = g[(g.tickets >= 50) & (g.assignment_group != "Unknown")]
    st.altair_chart(alt.Chart(sc).mark_circle(color=BLUE, opacity=0.75, stroke="white", strokeWidth=1).encode(
        alt.X("tickets:Q", scale=alt.Scale(type="log"), title="Tickets handled (log scale)"),
        alt.Y("breach_rate:Q", axis=alt.Axis(format=".0%"), title="SLA breach rate"),
        alt.Size("median_hours:Q", title="Median hours", scale=alt.Scale(range=[30, 600])),
        tooltip=["assignment_group", alt.Tooltip("tickets:Q", format=","), alt.Tooltip("breach_rate:Q", format=".1%"),
                 alt.Tooltip("median_hours:Q", format=",.1f"), alt.Tooltip("avg_reassignments:Q", format=".2f")])
        .properties(title="Volume vs breach rate per group (50+ tickets; size = median hours)", height=380),
        width="stretch")
    a, b = st.columns(2)
    a.altair_chart(bar(named.head(15), "assignment_group", "tickets", "Tickets – 15 busiest groups",
                       horizontal=True, fmt=","), width="stretch")
    b.altair_chart(bar(named.head(15), "assignment_group", "mttr_hours", "MTTR (hours) – same groups",
                       horizontal=True, fmt=",.0f", sort=list(named.head(15).assignment_group)),
                   width="stretch")
    st.dataframe(g.head(25).style.format({"breach_rate": "{:.1%}", "share": "{:.1%}", "mttr_hours": "{:,.1f}",
                                         "median_hours": "{:,.1f}", "avg_reassignments": "{:.2f}"}),
                 width="stretch", hide_index=True)

# ---------------------------------------------------------------- 4. At-risk + what-if
with tab4:
    base = risk.actual_breached.mean()
    hi = risk[risk.risk_band == "High (top 10%)"]
    c = st.columns(4)
    c[0].metric("Tickets scored (test period)", f"{len(risk):,}")
    c[1].metric("Flagged high risk (top 10%)", f"{len(hi):,}")
    c[2].metric("…of which actually breached", pct(hi.actual_breached.mean()))
    c[3].metric("Lift vs random ticket", f"{hi.actual_breached.mean() / base:.1f}x", help=f"Test base rate {pct(base)}")
    st.caption(f"Model scored tickets opened {risk.opened_at.min():%d %b %Y} – {risk.opened_at.max():%d %b %Y}, "
               "using only information available when the ticket was created (no reassignment counts, "
               "no resolution times). Trained on earlier tickets.")

    a, b = st.columns([3, 2])
    with a:
        bands = st.multiselect("Risk band", list(risk.risk_band.unique()), default=["High (top 10%)"])
        view = risk[risk.risk_band.isin(bands)] if bands else risk
        st.dataframe(view[["incident_id", "opened_at", "priority", "category", "initial_assignment_group",
                           "risk_score", "risk_band", "actual_breached"]].head(500),
                     column_config={"risk_score": st.column_config.ProgressColumn("risk score", min_value=0,
                                                                                  max_value=1, format="%.2f")},
                     width="stretch", hide_index=True, height=360)
    with b:
        st.altair_chart(alt.Chart(risk).mark_bar(color=BLUE).encode(
            alt.X("risk_score:Q", bin=alt.Bin(step=0.05), title="Risk score"),
            alt.Y("count():Q", title=None), tooltip=[alt.Tooltip("count():Q", title="tickets")])
            .properties(title="Risk score distribution", height=170), width="stretch")
        top_imp = importance.head(8)
        st.altair_chart(bar(top_imp, "feature", "pr_auc_drop_mean", "Most important features (PR-AUC drop)",
                            horizontal=True, fmt=".3f", height=200), width="stretch")

    st.divider()
    st.subheader("What-if: route tickets to the right group first time")
    st.caption("ESTIMATE with assumptions: a misrouted ticket (reassigned into its category's usual resolver) is "
               "assumed to breach like a non-reassigned ticket of the same category and priority. Likely an "
               "upper bound. Whole dataset; sidebar filters do not apply here.")
    fixed = st.slider("% of misrouted tickets routed correctly", 0, 100, 50, step=5)
    total, breaches = len(fct), int(fct.sla_breached.sum())
    avoided = whatif.avoidable_breaches.sum() * fixed / 100
    hops = whatif.avoidable_reassignments.sum() * fixed / 100
    c = st.columns(4)
    c[0].metric("Reassignments avoided", f"{hops:,.0f}",
                help=f"{pct(hops / fct.reassignment_count.sum())} of all reassignments")
    c[1].metric("Breaches avoided", f"{avoided:,.0f}")
    c[2].metric("Breach rate today", pct(breaches / total))
    c[3].metric("Breach rate in scenario", pct((breaches - avoided) / total),
                delta=f"{-100 * avoided / total:.1f} pp", delta_color="inverse")
    st.altair_chart(bar(whatif.head(10).assign(avoidable=whatif.avoidable_breaches * fixed / 100), "category",
                        "avoidable", "Breaches avoided by category (top 10)", horizontal=True, fmt=",.0f"),
                    width="stretch")

st.caption(f"Built by Vedant · [GitHub repo]({REPO}) · Every number is computed from the pipeline's "
           "exported tables.")
