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
