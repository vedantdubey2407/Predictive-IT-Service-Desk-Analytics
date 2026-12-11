"""Phase 3 - Why are SLAs breached?

Queries the dbt marts with DuckDB SQL, runs a Mann-Whitney U test, saves charts to
reports/figures/ and writes the findings section of reports/results.md.

Run from the project root (after `dbt build`):  python analysis/sla_drivers.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import mannwhitneyu

from common import EXPORTS, FIGURES, connect, md_table, pct, write_section

BLUE, ORANGE, GREY, INK, INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#eeeeee",
    "axes.axisbelow": True, "figure.dpi": 110,
})

con = connect()

# ---------------------------------------------------------------------------
# 1 + 2. Breach rate and MTTR by each dimension (one reusable SQL template)
# ---------------------------------------------------------------------------
BREAKDOWN_SQL = """
WITH base AS (
    SELECT {expr} AS segment, sla_breached, resolution_hours
    FROM fct_incidents
    {where}
)
SELECT segment,
       count(*)                                              AS incidents,
       round(avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END), 4) AS breach_rate,
       round(avg(resolution_hours), 1)                       AS mttr_hours,
       round(median(resolution_hours), 1)                    AS median_hours
FROM base
GROUP BY segment
ORDER BY {order}
"""

# top-10 lists are picked with a CTE + window rank so the filter lives in SQL
TOP10 = """WHERE {col} IN (
    SELECT {col} FROM (SELECT {col}, rank() OVER (ORDER BY count(*) DESC) r
                       FROM fct_incidents GROUP BY 1) WHERE r <= 10)"""

DIMENSIONS = {
    "priority":          ("priority", "", "segment"),
    "category_top10":    ("category", TOP10.format(col="category"), "incidents DESC"),
    "group_top10":       ("assignment_group", TOP10.format(col="assignment_group"), "incidents DESC"),
    "contact_type":      ("contact_type", "", "incidents DESC"),
    "hour_opened":       ("opened_hour", "", "segment"),
    "weekday":           ("opened_weekday_num || ' ' || opened_weekday", "", "segment"),
    "reassignment_bucket": ("CASE WHEN reassignment_count >= 3 THEN '3+' "
                            "ELSE CAST(reassignment_count AS VARCHAR) END", "", "segment"),
}

tables = {}
for name, (expr, where, order) in DIMENSIONS.items():
    tables[name] = con.execute(BREAKDOWN_SQL.format(expr=expr, where=where, order=order)).df()
    tables[name].to_csv(EXPORTS / f"breakdown_{name}.csv", index=False)

overall = con.execute("""
    SELECT count(*) AS incidents,
           avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END) AS breach_rate,
           avg(resolution_hours) AS mttr, median(resolution_hours) AS median_h,
           avg(CASE WHEN is_first_contact_resolution THEN 1.0 ELSE 0 END)
               FILTER (WHERE is_resolved) AS fcr,
           avg(CASE WHEN is_reassigned THEN 1.0 ELSE 0 END) AS reassign_rate,
           avg(reassignment_count) AS avg_reassign,
           count(*) FILTER (WHERE resolution_hours IS NOT NULL) AS n_resolved
    FROM fct_incidents""").df().iloc[0]
backlog = con.execute("""
    SELECT avg(open_incidents) AS avg_open, avg(avg_age_days) AS avg_age
    FROM mart_backlog WHERE is_core_period""").df().iloc[0]

# ---------------------------------------------------------------------------
# 3. Reassignment "ping-pong": each extra hand-off (window fn for the step change)
# ---------------------------------------------------------------------------
pingpong = con.execute("""
    WITH per_count AS (
        SELECT least(reassignment_count, 6) AS reassignments,     -- 6 = "6 or more"
               count(*) AS incidents,
               avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END) AS breach_rate,
               median(resolution_hours) AS median_hours
        FROM fct_incidents GROUP BY 1)
    SELECT CASE WHEN reassignments = 6 THEN '6+' ELSE CAST(reassignments AS VARCHAR) END AS reassignments,
           incidents,
           round(breach_rate, 4) AS breach_rate,
           round(median_hours, 1) AS median_hours,
           round(breach_rate - lag(breach_rate) OVER (ORDER BY reassignments), 4) AS breach_rate_change_vs_previous,
           round(median_hours - lag(median_hours) OVER (ORDER BY reassignments), 1) AS median_hours_change_vs_previous
    FROM per_count ORDER BY per_count.reassignments""").df()
pingpong.to_csv(EXPORTS / "reassignment_effect.csv", index=False)

# ---------------------------------------------------------------------------
# 4. Hypothesis test: are reassigned tickets slower? (Mann-Whitney U, one-sided)
# ---------------------------------------------------------------------------
res = con.execute("""SELECT is_reassigned, resolution_hours FROM fct_incidents
                     WHERE resolution_hours IS NOT NULL""").df()
a = res.loc[res.is_reassigned, "resolution_hours"]
b = res.loc[~res.is_reassigned, "resolution_hours"]
u_stat, p_value = mannwhitneyu(a, b, alternative="greater")
rank_biserial = 2 * u_stat / (len(a) * len(b)) - 1   # effect size, -1..1
mw = {"n_reassigned": len(a), "n_not": len(b), "median_reassigned": a.median(),
      "median_not": b.median(), "U": u_stat, "p": p_value, "r_rb": rank_biserial}

# ---------------------------------------------------------------------------
# 5. Workload: volume and backlog vs breach rate
# ---------------------------------------------------------------------------
workload = con.execute("""
    SELECT assignment_group, tickets, share_of_tickets, sla_breach_rate,
           median_resolution_hours, avg_reassignments, avg_open_backlog, peak_open_backlog
    FROM mart_group_workload ORDER BY tickets DESC""").df()
named = workload[workload.assignment_group != "Unknown"]
top_group = named.iloc[0]
rest = con.execute("""
    SELECT avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END)
    FROM fct_incidents WHERE assignment_group <> ?""", [top_group.assignment_group]).fetchone()[0]
total_backlog = workload.avg_open_backlog.sum()
top10 = named.head(10)
worst10 = top10.sort_values("sla_breach_rate", ascending=False).iloc[0]
unknown = workload[workload.assignment_group == "Unknown"].iloc[0]

# ---------------------------------------------------------------------------
# 6. Charts
# ---------------------------------------------------------------------------
def bar_chart(df, x, y, title, fname, ylabel="SLA breach rate", as_pct=True, ref=None, rotate=0):
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    vals = df[y] * (100 if as_pct else 1)
    ax.bar(df[x].astype(str), vals, color=BLUE, width=0.6)
    if ref is not None:
        ax.axhline(ref * (100 if as_pct else 1), color=GREY, lw=1, ls="--")
        ax.text(len(df) - 0.5, ref * (100 if as_pct else 1), " overall", color=INK2, va="bottom", ha="right", fontsize=9)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.set_ylabel(ylabel + (" (%)" if as_pct else ""))
    ax.grid(axis="x", visible=False)
    plt.xticks(rotation=rotate, ha="right" if rotate else "center")
    fig.tight_layout()
    fig.savefig(FIGURES / fname)
    plt.close(fig)


br = overall.breach_rate
bar_chart(tables["priority"], "segment", "breach_rate", "SLA breach rate by priority", "breach_by_priority.png", ref=br)
bar_chart(tables["category_top10"], "segment", "breach_rate", "SLA breach rate - top 10 categories by volume", "breach_by_category.png", ref=br, rotate=30)
bar_chart(tables["group_top10"], "segment", "breach_rate", "SLA breach rate - top 10 assignment groups by volume", "breach_by_group.png", ref=br, rotate=30)
bar_chart(tables["hour_opened"], "segment", "breach_rate", "SLA breach rate by hour opened", "breach_by_hour.png", ref=br)
wk = tables["weekday"].assign(segment=lambda d: d.segment.str.split(" ").str[1].str[:3])
bar_chart(wk, "segment", "breach_rate", "SLA breach rate by weekday opened", "breach_by_weekday.png", ref=br)

# ping-pong: two measures with different scales -> two panels, never a dual axis
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.6))
ax1.bar(pingpong.reassignments, pingpong.breach_rate * 100, color=BLUE, width=0.6)
ax1.set_title("SLA breach rate (%)", loc="left", color=INK, fontsize=11)
ax2.bar(pingpong.reassignments, pingpong.median_hours, color=BLUE, width=0.6)
ax2.set_title("Median hours to resolve", loc="left", color=INK, fontsize=11)
for ax in (ax1, ax2):
    ax.set_xlabel("Number of reassignments")
    ax.grid(axis="x", visible=False)
fig.suptitle("Every extra hand-off makes a breach more likely", x=0.01, ha="left", color=INK)
fig.tight_layout()
fig.savefig(FIGURES / "reassignment_effect.png")
plt.close(fig)

# workload scatter: volume vs breach rate, dot area = average open backlog
fig, ax = plt.subplots(figsize=(7.5, 4.2))
sc = named[named.tickets >= 50]
ax.scatter(sc.tickets, sc.sla_breach_rate * 100, s=12 + sc.avg_open_backlog, color=BLUE,
           alpha=0.75, edgecolor="white", linewidth=1)
for _, r in sc.head(6).iterrows():
    ax.annotate(r.assignment_group, (r.tickets, r.sla_breach_rate * 100), xytext=(6, 4),
                textcoords="offset points", fontsize=8, color=INK2)
ax.set_xscale("log")
ax.set_xlabel("Tickets handled (log scale)")
ax.set_ylabel("SLA breach rate (%)")
ax.set_title("Group volume vs breach rate (dot size = avg open backlog; groups with 50+ tickets)",
             loc="left", color=INK, fontsize=10)
fig.tight_layout()
fig.savefig(FIGURES / "workload_scatter.png")
plt.close(fig)

# ---------------------------------------------------------------------------
# Write the section for results.md
# ---------------------------------------------------------------------------
pr = tables["priority"].set_index("segment")
rb = tables["reassignment_bucket"].set_index("segment")
cat = tables["category_top10"]
cat_hi = cat.sort_values("breach_rate", ascending=False).iloc[0]
cat_lo = cat.sort_values("breach_rate").iloc[0]
hp = pr.loc[["1 - Critical", "2 - High"]]
hp_rate = (hp.breach_rate * hp.incidents).sum() / hp.incidents.sum()
bh = con.execute("""SELECT is_business_hours, count(*) n,
                    avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END) br
                    FROM fct_incidents GROUP BY 1""").df().set_index("is_business_hours")

# p-values below ~1e-308 underflow to exactly 0 in floating point
p_text = "< 1e-300 (too small to represent)" if mw["p"] == 0 else f"= {mw['p']:.2e}"
busiest_is_better = top_group.sla_breach_rate < rest
findings = [
    f"**Reassignment is the strongest driver of breaches.** Tickets resolved by the first group "
    f"breached SLA {pct(rb.loc['0', 'breach_rate'])} of the time (median {rb.loc['0', 'median_hours']:.1f} h to resolve). "
    f"With 1 reassignment that rose to {pct(rb.loc['1', 'breach_rate'])}, with 2 to {pct(rb.loc['2', 'breach_rate'])}, "
    f"and with 3 or more to {pct(rb.loc['3+', 'breach_rate'])} (median {rb.loc['3+', 'median_hours']:.1f} h). "
    f"{pct(overall.reassign_rate)} of all tickets were reassigned at least once.",

    f"**The slowdown from reassignment is statistically significant.** Reassigned tickets took a median "
    f"{mw['median_reassigned']:.1f} h vs {mw['median_not']:.1f} h for tickets that stayed with one group "
    f"(difference {mw['median_reassigned'] - mw['median_not']:.1f} h). Mann-Whitney U test, one-sided: "
    f"p {p_text}, rank-biserial effect size = {mw['r_rb']:.2f} "
    f"(n = {mw['n_reassigned']:,} vs {mw['n_not']:,}).",

    f"**Urgent tickets almost always miss their SLA.** {pct(hp_rate)} of Critical and High tickets breached "
    f"(Critical {pct(pr.loc['1 - Critical', 'breach_rate'])}, High {pct(pr.loc['2 - High', 'breach_rate'])}), "
    f"against {pct(pr.loc['3 - Moderate', 'breach_rate'])} for Moderate and {pct(pr.loc['4 - Low', 'breach_rate'])} for Low. "
    f"They are only {int(hp.incidents.sum()):,} tickets, so the targets themselves or the escalation path for them "
    f"should be reviewed.",

    f"**Category matters.** Among the 10 busiest categories, {cat_hi.segment} breached {pct(cat_hi.breach_rate)} "
    f"(median {cat_hi.median_hours:.1f} h) while {cat_lo.segment} breached only {pct(cat_lo.breach_rate)} "
    f"(median {cat_lo.median_hours:.1f} h).",

    ("**Workload is concentrated in one group, but it is not the breach problem.** " if busiest_is_better
     else "**Workload is concentrated in one group, and it breaches more.** ") +
    f"{top_group.assignment_group} closed "
    f"{pct(top_group.share_of_tickets)} of all tickets with a breach rate of {pct(top_group.sla_breach_rate)} "
    f"(all other tickets: {pct(rest)}), and carried {pct(top_group.avg_open_backlog / total_backlog)} of the average "
    f"daily open backlog. Among the 10 busiest named groups, {worst10.assignment_group} had the highest breach "
    f"rate ({pct(worst10.sla_breach_rate)}). {int(unknown.tickets):,} tickets ended with no group recorded; "
    f"they breached {pct(unknown.sla_breach_rate)} of the time.",
]

kpis = md_table(
    __import__("pandas").DataFrame([
        ["Incidents", f"{int(overall.incidents):,}"],
        ["SLA breach rate", pct(overall.breach_rate)],
        ["MTTR (mean)", f"{overall.mttr:.1f} h ({overall.mttr / 24:.1f} days)"],
        ["Median resolution time", f"{overall.median_h:.1f} h"],
        ["First-contact resolution (proxy, resolved tickets)", pct(overall.fcr)],
        ["Reassignment rate", pct(overall.reassign_rate)],
        ["Average reassignments per ticket", f"{overall.avg_reassign:.2f}"],
        ["Average open backlog (core period, end of day)", f"{backlog.avg_open:,.0f} tickets"],
        ["Average backlog age (core period)", f"{backlog.avg_age:.1f} days"],
    ], columns=["KPI", "Value"]))

def fmt(df):
    """Show rate columns as percentages in the markdown tables."""
    out = df.copy()
    for c in out.columns:
        if "rate" in c or c == "share_of_tickets":
            out[c] = out[c].map(lambda v: "" if v != v else f"{100 * v:.1f}%")
    return md_table(out)


text = [
    "## Headline KPIs",
    "",
    f"MTTR uses the {int(overall.n_resolved):,} incidents with a valid resolution time. "
    "Definitions: `reports/kpi_definitions.md`.",
    "",
    kpis,
    "",
    "## Top 5 findings: why SLAs are breached",
    "",
]
text += [f"{i}. {f}" for i, f in enumerate(findings, 1)]
text += [
    "",
    "Other patterns: tickets opened inside business hours (Mon-Fri 08-18) breached "
    f"{pct(bh.loc[True, 'br'])} vs {pct(bh.loc[False, 'br'])} outside them. "
    "Charts: `reports/figures/`.",
    "",
    "### Reassignment effect (ping-pong)",
    "",
    fmt(pingpong),
    "",
    "### Breach rate and resolution time by priority",
    "",
    fmt(tables["priority"]),
    "",
    "### Top 10 categories by volume",
    "",
    fmt(tables["category_top10"]),
    "",
    "### Top 10 assignment groups by volume",
    "",
    fmt(tables["group_top10"]),
    "",
    "### Contact type",
    "",
    fmt(tables["contact_type"]),
    "",
    "### Weekday opened",
    "",
    fmt(tables["weekday"]),
    "",
    "### Workload: top 10 groups by volume",
    "",
    fmt(workload.head(10)),
    "",
]
write_section("03_sla_drivers", "\n".join(text))
print("\n".join(text[:30]))
