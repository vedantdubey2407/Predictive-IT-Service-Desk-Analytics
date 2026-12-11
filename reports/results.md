# Results: Predictive IT Service Desk Analytics

_Generated on 2026-12-11 by `analysis/build_results.py`. Every number below is computed by code from the UCI ServiceNow incident event log. Do not edit by hand; re-run the pipeline._

## Dataset

- 141,712 event rows, 24,918 unique incidents, 36 raw columns.
- Incidents opened 29 Feb 2016 to 16 Feb 2017; 98.1% were opened in the core period (Mar-May 2016).

## Headline KPIs

MTTR uses the 23,362 incidents with a valid resolution time. Definitions: `reports/kpi_definitions.md`.

| KPI | Value |
|---|---|
| Incidents | 24,918 |
| SLA breach rate | 36.6% |
| MTTR (mean) | 178.2 h (7.4 days) |
| Median resolution time | 22.1 h |
| First-contact resolution (proxy, resolved tickets) | 51.1% |
| Reassignment rate | 45.6% |
| Average reassignments per ticket | 0.94 |
| Average open backlog (core period, end of day) | 1,469 tickets |
| Average backlog age (core period) | 14.5 days |

## Top 5 findings: why SLAs are breached

1. **Reassignment is the strongest driver of breaches.** Tickets resolved by the first group breached SLA 21.6% of the time (median 0.7 h to resolve). With 1 reassignment that rose to 42.9%, with 2 to 60.1%, and with 3 or more to 75.0% (median 191.8 h). 45.6% of all tickets were reassigned at least once.
2. **The slowdown from reassignment is statistically significant.** Reassigned tickets took a median 79.9 h vs 0.7 h for tickets that stayed with one group (difference 79.2 h). Mann-Whitney U test, one-sided: p < 1e-300 (too small to represent), rank-biserial effect size = 0.56 (n = 11,359 vs 12,003).
3. **Urgent tickets almost always miss their SLA.** 99.0% of Critical and High tickets breached (Critical 98.2%, High 99.5%), against 35.5% for Moderate and 15.9% for Low. They are only 678 tickets, so the targets themselves or the escalation path for them should be reviewed.
4. **Category matters.** Among the 10 busiest categories, Category 46 breached 51.6% (median 65.7 h) while Category 42 breached only 19.4% (median 0.6 h).
5. **Workload is concentrated in one group, but it is not the breach problem.** Group 70 closed 37.9% of all tickets with a breach rate of 16.2% (all other tickets: 49.0%), and carried 17.9% of the average daily open backlog. Among the 10 busiest named groups, Group 20 had the highest breach rate (58.4%). 2,157 tickets ended with no group recorded; they breached 51.4% of the time.

Other patterns: tickets opened inside business hours (Mon-Fri 08-18) breached 38.4% vs 27.6% outside them. Charts: `reports/figures/`.

### Reassignment effect (ping-pong)

| reassignments | incidents | breach_rate | median_hours | breach_rate_change_vs_previous | median_hours_change_vs_previous |
|---|---|---|---|---|---|
| 0 | 13,549 | 21.6% | 0.70 |  |  |
| 1 | 6,238 | 42.9% | 42.00 | 21.3% | 41.40 |
| 2 | 2,283 | 60.1% | 103.00 | 17.2% | 60.90 |
| 3 | 1,234 | 67.1% | 146.10 | 7.0% | 43.10 |
| 4 | 695 | 74.8% | 186.10 | 7.7% | 40.00 |
| 5 | 381 | 77.7% | 208.50 | 2.9% | 22.40 |
| 6+ | 538 | 91.5% | 336.60 | 13.8% | 128.10 |

### Breach rate and resolution time by priority

| segment | incidents | breach_rate | mttr_hours | median_hours |
|---|---|---|---|---|
| 1 - Critical | 270 | 98.2% | 266.10 | 80.20 |
| 2 - High | 408 | 99.5% | 152.50 | 38.20 |
| 3 - Moderate | 23,466 | 35.5% | 174.40 | 21.60 |
| 4 - Low | 774 | 15.9% | 283.20 | 5.00 |

### Top 10 categories by volume

| segment | incidents | breach_rate | mttr_hours | median_hours |
|---|---|---|---|---|
| Category 42 | 3,558 | 19.4% | 98.50 | 0.60 |
| Category 26 | 3,338 | 30.5% | 83.30 | 5.60 |
| Category 53 | 2,678 | 37.7% | 128.10 | 27.90 |
| Category 46 | 2,432 | 51.6% | 316.00 | 65.70 |
| Category 32 | 1,522 | 24.8% | 64.90 | 1.10 |
| Category 9 | 1,155 | 40.8% | 156.20 | 45.80 |
| Category 37 | 1,144 | 33.7% | 129.40 | 22.50 |
| Category 23 | 1,063 | 47.5% | 151.60 | 46.30 |
| Category 20 | 1,047 | 23.0% | 58.50 | 1.90 |
| Category 57 | 971 | 40.2% | 161.80 | 42.60 |

### Top 10 assignment groups by volume

| segment | incidents | breach_rate | mttr_hours | median_hours |
|---|---|---|---|---|
| Group 70 | 9,444 | 16.2% | 50.20 | 0.30 |
| Unknown | 2,157 | 51.4% | 106.40 | 50.50 |
| Group 25 | 1,243 | 57.2% | 251.90 | 111.70 |
| Group 39 | 1,199 | 31.2% | 72.00 | 18.80 |
| Group 24 | 1,060 | 35.2% | 136.60 | 24.90 |
| Group 23 | 811 | 41.3% | 245.20 | 27.80 |
| Group 64 | 716 | 10.9% | 18.80 | 0.10 |
| Group 73 | 576 | 46.0% | 124.70 | 58.20 |
| Group 28 | 545 | 46.4% | 135.40 | 49.20 |
| Group 27 | 518 | 41.7% | 123.80 | 29.30 |

### Contact type

| segment | incidents | breach_rate | mttr_hours | median_hours |
|---|---|---|---|---|
| Phone | 24,688 | 36.5% | 177.40 | 21.90 |
| Self service | 158 | 43.7% | 302.20 | 50.80 |
| Email | 59 | 66.1% | 141.20 | 146.00 |
| IVR | 9 | 0.0% |  |  |
| Direct opening | 4 | 0.0% | 20.90 | 17.50 |

### Weekday opened

| segment | incidents | breach_rate | mttr_hours | median_hours |
|---|---|---|---|---|
| 1 Monday | 5,947 | 35.5% | 161.30 | 20.90 |
| 2 Tuesday | 4,951 | 38.4% | 169.00 | 22.70 |
| 3 Wednesday | 4,884 | 40.4% | 207.70 | 23.50 |
| 4 Thursday | 4,105 | 37.8% | 192.30 | 20.90 |
| 5 Friday | 3,829 | 33.6% | 196.70 | 64.90 |
| 6 Saturday | 639 | 21.1% | 74.90 | 5.60 |
| 7 Sunday | 563 | 27.7% | 65.70 | 4.30 |

### Workload: top 10 groups by volume

| assignment_group | tickets | share_of_tickets | sla_breach_rate | median_resolution_hours | avg_reassignments | avg_open_backlog | peak_open_backlog |
|---|---|---|---|---|---|---|---|
| Group 70 | 9,444 | 37.9% | 16.2% | 0.33 | 0.50 | 263.39 | 506 |
| Unknown | 2,157 | 8.7% | 51.4% | 50.52 | 1.59 | 103.68 | 371 |
| Group 25 | 1,243 | 5.0% | 57.2% | 111.70 | 1.09 | 106.67 | 156 |
| Group 39 | 1,199 | 4.8% | 31.2% | 18.82 | 1.37 | 36.85 | 95 |
| Group 24 | 1,060 | 4.2% | 35.2% | 24.95 | 1.02 | 50.75 | 70 |
| Group 23 | 811 | 3.2% | 41.3% | 27.80 | 1.58 | 64.14 | 89 |
| Group 64 | 716 | 2.9% | 10.9% | 0.05 | 0.15 | 5.07 | 33 |
| Group 73 | 576 | 2.3% | 46.0% | 58.17 | 1.02 | 31.13 | 101 |
| Group 28 | 545 | 2.2% | 46.4% | 49.20 | 1.27 | 29.91 | 60 |
| Group 27 | 518 | 2.1% | 41.7% | 29.30 | 0.99 | 23.76 | 32 |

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

## SLA breach early-warning model

- Training period: 29 Feb 2016 to 11 May 2016 (19,934 tickets); test period: 11 May 2016 to 16 Feb 2017 (4,984 tickets). Split by time, no shuffling.
- Breach rate: 40.0% in training, 23.0% in test.
- Features (14), all known at creation: priority, impact, urgency, category, subcategory, symptom, contact_type, location, initial_assignment_group, opened_weekday, opened_hour, is_business_hours, knowledge_used, priority_confirmed.
- Excluded to prevent leakage: reassignment_count, reopen_count, sys_mod_count, resolved/closed
  times, final state and final group. They are only known after the ticket is worked, and
  reassignment count is itself a symptom of the delay, so using them would inflate scores
  while being useless at creation time. `tests/test_leakage.py` enforces this.
- Model and threshold chosen on a validation slice of the training period (best PR-AUC): **Gradient boosting**, decision threshold 0.469.

### Test-set metrics (breach = positive class)

| model | roc_auc | pr_auc | precision | recall | f1 | precision_top10pct | val_pr_auc |
|---|---|---|---|---|---|---|---|
| Majority class (baseline) | 0.500 | 0.230 | 0.000 | 0.000 | 0.000 | 0.230 | 0.218 |
| Logistic regression | 0.789 | 0.536 | 0.425 | 0.736 | 0.539 | 0.602 | 0.525 |
| Gradient boosting | 0.786 | 0.547 | 0.439 | 0.677 | 0.533 | 0.612 | 0.534 |

Confusion matrix for Gradient boosting at threshold 0.469 (rows = actual, columns = predicted):

| | predicted no breach | predicted breach |
|---|---|---|
| actual no breach | 2,846 | 991 |
| actual breach | 370 | 777 |

### What it means for the service desk manager

- If the manager reviews the **10% riskiest new tickets** (498 of 4,984 in the test period), **61.2% of them actually breached**, versus 23.0% for a random ticket (**2.7x lift**). That list contains 305 of the 1,147 breaches (26.6%).
- Honest assessment: ROC-AUC 0.786 is **moderate** (logistic regression: 0.789). Creation-time fields explain only part of a breach; most of the risk comes from what happens later (reassignments, waiting on users). The model is useful for prioritising attention, not for certain prediction.

### Top features (Gradient boosting, permutation importance on the test set, drop in PR-AUC)

| feature | pr_auc_drop_mean | pr_auc_drop_std |
|---|---|---|
| initial_assignment_group | 0.1577 | 0.0075 |
| priority | 0.1051 | 0.0025 |
| symptom | 0.0371 | 0.0034 |
| subcategory | 0.0182 | 0.0018 |
| location | 0.0171 | 0.0023 |
| category | 0.0146 | 0.0017 |
| opened_weekday | 0.0121 | 0.0010 |
| opened_hour | 0.0023 | 0.0048 |
| urgency | 0.0011 | 0.0006 |
| impact | 0.0002 | 0.0003 |

Scored test tickets: `data/exports/at_risk_tickets.csv`. Charts: `reports/figures/model_risk_deciles.png`, `reports/figures/model_feature_importance.png`.
