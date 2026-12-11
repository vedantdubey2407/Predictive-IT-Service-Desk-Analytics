"""Phase 4 - What-if: route each ticket straight to the right group.

ESTIMATE, not a measured result. Logic:
  1. For each category, the "home group" = the named group that most often resolves
     (closes) tickets of that category.
  2. A ticket counts as *misrouted* if it was reassigned, it did NOT start in the home
     group, and it ENDED in the home group. Its reassignments are counted as avoidable.
  3. Expected breaches if it had gone straight to the home group = the breach rate of
     NON-reassigned tickets with the same category and priority (fallbacks below).
  4. Avoided breaches = actual breaches - expected breaches, summed over misrouted tickets.

Run from the project root (after `dbt build`):  python analysis/whatif_routing.py
"""
import pandas as pd

from common import EXPORTS, connect, md_table, pct, write_section

MIN_STRATUM = 30   # min non-reassigned tickets to trust a category x priority breach rate

con = connect()

misrouted = con.execute(f"""
WITH resolver_counts AS (           -- who finally resolves each category
    SELECT category, assignment_group, count(*) AS n,
           row_number() OVER (PARTITION BY category ORDER BY count(*) DESC, assignment_group) AS rk
    FROM fct_incidents
    WHERE assignment_group <> 'Unknown' AND category <> 'Unknown'
    GROUP BY 1, 2
),
home AS (SELECT category, assignment_group AS home_group FROM resolver_counts WHERE rk = 1),

-- breach rate of tickets that were NOT reassigned, by category x priority, category, overall
clean_cp AS (SELECT category, priority, count(*) n,
                    avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END) br
             FROM fct_incidents WHERE NOT is_reassigned GROUP BY 1, 2),
clean_c  AS (SELECT category, count(*) n,
                    avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END) br
             FROM fct_incidents WHERE NOT is_reassigned GROUP BY 1),
clean_all AS (SELECT avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END) br
              FROM fct_incidents WHERE NOT is_reassigned)

SELECT f.incident_id, f.category, f.priority, h.home_group,
       f.initial_assignment_group, f.assignment_group AS final_group,
       f.reassignment_count, f.sla_breached,
       CASE WHEN cp.n >= {MIN_STRATUM} THEN cp.br
            WHEN c.n  >= {MIN_STRATUM} THEN c.br
            ELSE (SELECT br FROM clean_all) END AS expected_breach_prob,
       CASE WHEN cp.n >= {MIN_STRATUM} THEN 'category x priority'
            WHEN c.n  >= {MIN_STRATUM} THEN 'category'
            ELSE 'overall' END AS rate_source
FROM fct_incidents f
JOIN home h USING (category)
LEFT JOIN clean_cp cp ON cp.category = f.category AND cp.priority = f.priority
LEFT JOIN clean_c  c  ON c.category = f.category
WHERE f.is_reassigned
  AND f.initial_assignment_group <> h.home_group
  AND f.assignment_group = h.home_group
""").df()

tot = con.execute("""
    SELECT count(*) AS incidents, sum(reassignment_count) AS reassignments,
           count(*) FILTER (WHERE is_reassigned) AS reassigned_incidents,
           count(*) FILTER (WHERE sla_breached) AS breaches
    FROM fct_incidents""").df().iloc[0]

n_mis = len(misrouted)
avoid_reassign = int(misrouted.reassignment_count.sum())
actual_br = int(misrouted.sla_breached.sum())
expected_br = misrouted.expected_breach_prob.sum()
avoided = actual_br - expected_br
new_rate = (tot.breaches - avoided) / tot.incidents

# per-category table for Power BI (what-if slider scales these linearly)
by_cat = (misrouted.groupby(["category", "home_group"])
          .agg(misrouted_incidents=("incident_id", "count"),
               avoidable_reassignments=("reassignment_count", "sum"),
               actual_breaches=("sla_breached", "sum"),
               expected_breaches_if_routed=("expected_breach_prob", "sum"))
          .reset_index())
by_cat["avoidable_breaches"] = by_cat.actual_breaches - by_cat.expected_breaches_if_routed
by_cat = by_cat.sort_values("avoidable_breaches", ascending=False)
by_cat.round(2).to_csv(EXPORTS / "whatif_routing.csv", index=False)

# scenario curve: share of misrouted tickets fixed (what the slider does)
scen = pd.DataFrame({"pct_misrouted_fixed": [0, 25, 50, 75, 100]})
scen["breaches_avoided"] = (avoided * scen.pct_misrouted_fixed / 100).round(0).astype(int)
scen["reassignments_avoided"] = (avoid_reassign * scen.pct_misrouted_fixed / 100).round(0).astype(int)
scen["new_breach_rate"] = ((tot.breaches - avoided * scen.pct_misrouted_fixed / 100) / tot.incidents)
scen.to_csv(EXPORTS / "whatif_scenarios.csv", index=False)

src = misrouted.rate_source.value_counts()
text = [
    "## What-if: route tickets to the right group first time (ESTIMATE)",
    "",
    "**This is an estimate with stated assumptions, not a measured result.**",
    "",
    f"- Reassigned tickets: {int(tot.reassigned_incidents):,} of {int(tot.incidents):,}, with "
    f"{int(tot.reassignments):,} reassignments in total.",
    f"- Misrouted tickets (reassigned, did not start in their category's home group, ended there): "
    f"**{n_mis:,}** ({pct(n_mis / tot.reassigned_incidents)} of reassigned tickets).",
    f"- Reassignments that direct routing would avoid: **{avoid_reassign:,}** "
    f"(**{pct(avoid_reassign / tot.reassignments)}** of all reassignments).",
    f"- Breaches among misrouted tickets today: {actual_br:,}. Expected if routed directly: {expected_br:,.0f}.",
    f"- Estimated breaches avoided: **{avoided:,.0f}**, which would move the overall SLA breach rate "
    f"from {pct(tot.breaches / tot.incidents)} to **{pct(new_rate)}** "
    f"({(tot.breaches / tot.incidents - new_rate) * 100:.1f} percentage points).",
    "",
    "Assumptions and limits:",
    "",
    "1. The \"home group\" (the group that most often closes a category) is assumed to be the right first stop.",
    "   The final category is used, which may differ from what was known at creation.",
    "2. A misrouted ticket routed correctly is assumed to behave like a non-reassigned ticket of the same",
    f"   category and priority (fallback to category, then overall, when fewer than {MIN_STRATUM} such tickets exist; "
    f"rate source used: " + ", ".join(f"{k} {v:,}" for k, v in src.items()) + ").",
    "3. Reassigned tickets are often harder tickets, so this is an upper-bound style estimate: the real gain",
    "   from better routing would likely be smaller.",
    "4. Only reassignments into the home group are counted; hops between other groups are not.",
    "",
    "Scenario table (exported for the Power BI slider as `data/exports/whatif_scenarios.csv`):",
    "",
    md_table(scen.assign(new_breach_rate=scen.new_breach_rate.map(lambda v: f"{100 * v:.1f}%"))),
    "",
    "Top 10 categories by avoidable breaches (`data/exports/whatif_routing.csv`):",
    "",
    md_table(by_cat.head(10)),
    "",
]
write_section("04_whatif", "\n".join(text))
print("\n".join(text[:14]))
