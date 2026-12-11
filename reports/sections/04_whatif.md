## What-if: route tickets to the right group first time (ESTIMATE)

**This is an estimate with stated assumptions, not a measured result.**

- Reassigned tickets: 11,369 of 24,918, with 23,414 reassignments in total.
- Misrouted tickets (reassigned, did not start in their category's home group, ended there): **1,646** (14.5% of reassigned tickets).
- Reassignments that direct routing would avoid: **3,159** (**13.5%** of all reassignments).
- Breaches among misrouted tickets today: 842. Expected if routed directly: 571.
- Estimated breaches avoided: **271**, which would move the overall SLA breach rate from 36.6% to **35.5%** (1.1 percentage points).

Assumptions and limits:

1. The "home group" (the group that most often closes a category) is assumed to be the right first stop.
   The final category is used, which may differ from what was known at creation.
2. A misrouted ticket routed correctly is assumed to behave like a non-reassigned ticket of the same
   category and priority (fallback to category, then overall, when fewer than 30 such tickets exist; rate source used: category x priority 1,536, category 72, overall 38).
3. Reassigned tickets are often harder tickets, so this is an upper-bound style estimate: the real gain
   from better routing would likely be smaller.
4. Only reassignments into the home group are counted; hops between other groups are not.

Scenario table (exported for the Power BI slider as `data/exports/whatif_scenarios.csv`):

| pct_misrouted_fixed | breaches_avoided | reassignments_avoided | new_breach_rate |
|---|---|---|---|
| 0 | 0 | 0 | 36.6% |
| 25 | 68 | 790 | 36.3% |
| 50 | 135 | 1,580 | 36.0% |
| 75 | 203 | 2,369 | 35.8% |
| 100 | 271 | 3,159 | 35.5% |

Top 10 categories by avoidable breaches (`data/exports/whatif_routing.csv`):

| category | home_group | misrouted_incidents | avoidable_reassignments | actual_breaches | expected_breaches_if_routed | avoidable_breaches |
|---|---|---|---|---|---|---|
| Category 61 | Group 73 | 260 | 386 | 173 | 75.84 | 97.16 |
| Category 53 | Group 70 | 293 | 610 | 120 | 65.50 | 54.50 |
| Category 34 | Group 25 | 63 | 122 | 50 | 17.70 | 32.30 |
| Category 28 | Group 70 | 40 | 57 | 37 | 5.54 | 31.46 |
| Category 9 | Group 25 | 53 | 92 | 41 | 16.41 | 24.59 |
| Category 24 | Group 25 | 48 | 70 | 38 | 14.73 | 23.27 |
| Category 42 | Group 70 | 32 | 79 | 19 | 2.48 | 16.52 |
| Category 19 | Group 72 | 39 | 102 | 30 | 13.62 | 16.38 |
| Category 26 | Group 70 | 13 | 46 | 12 | 0.91 | 11.09 |
| Category 32 | Group 70 | 28 | 72 | 14 | 3.27 | 10.73 |
