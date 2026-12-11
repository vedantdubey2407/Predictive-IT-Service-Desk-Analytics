# Resume bullets and interview prep

All numbers are taken from `reports/results.md`, `reports/data_quality.md` and `reports/data_profile.md`
(`tests/test_report_numbers.py` checks this).

## Resume bullets

**Predictive IT Service Desk Analytics** | SQL, dbt, DuckDB, Python, Scikit-learn, SciPy, Power BI

- Analysed a real ServiceNow incident log (141,712 events, 24,918 incidents) and found reassignment drives SLA breaches: 21.6% breach with no hand-off vs 75.0% after 3+ (Mann-Whitney p < 1e-300).
- Engineered a dbt-DuckDB star schema (15 models, 56 automated data tests, all passing) to track 5 KPIs incl. MTTR (178.2 h), SLA breach rate (36.6%) and first-contact resolution (51.1%).
- Designed a 4-page Power BI dashboard kit (DAX measures, data model, workload views) with a what-if routing slider estimating 3,159 avoidable reassignments and about 271 avoided breaches.
- Built a leakage-free early-warning model (time-based split, ROC-AUC 0.786) whose top-10% risk list breached at 61.2% vs a 23.0% base rate (2.7x lift); wrote a manager brief with 3 recommendations.

_Note: the Power BI bullet describes the build kit. Once you have built the .pbix yourself, you can say "Built"._

## 10 likely interview questions

1. **Walk me through the project.**
   A ServiceNow event log with 141,712 updates for 24,918 tickets. I modelled it in dbt-DuckDB into a star
   schema, tested it, analysed why 36.6% of tickets breach SLA, estimated the gain from better routing,
   built an early-warning model and prepared a Power BI dashboard and a one-page brief for a manager.

2. **Why a first-event and a last-event model?**
   Each ticket has many rows. The first row is what was known at creation (features for the model); the last
   row is the outcome. `made_sla` is only finalised on the closing event: it is true on almost every earlier row,
   so reading any other row would understate breaches.

3. **What data quality problems did you find?**
   `?` for missing values, day-first dates, 5 events with an invalid state `-100`, 1,556 tickets with no
   resolution time (excluded from MTTR), 2,157 tickets with no final group, and `resolved_at`/`closed_at`
   back-filled on every row. Each rule is logged in `data_quality_issues`; 56 dbt tests pass after cleaning.

4. **What is the main driver of breaches?**
   Reassignment. Breach rate goes from 21.6% with no hand-off to 42.9%, 60.1% and 75.0% with 1, 2 and 3+.
   Median resolution goes from 0.7 h to 79.9 h for reassigned tickets.

5. **Why Mann-Whitney and not a t-test?**
   Resolution times are heavily skewed (mean 178.2 h vs median 22.1 h), so a test on means would be dominated
   by a few long tickets. Mann-Whitney compares ranks. p < 1e-300 with rank-biserial effect size 0.56, a large
   effect. It shows association, not causation: hard tickets are both reassigned more and slower.

6. **How did you avoid data leakage?**
   Features come only from the first event: priority, impact, urgency, category, subcategory, symptom,
   contact type, location, initial group, hour, weekday, business hours, knowledge flag. Reassignment count,
   reopen count, update count and resolution/closing times are excluded because they are only known later.
   A pytest test fails if any of them is added.

7. **How good is the model, honestly?**
   Moderate: ROC-AUC 0.786 and PR-AUC 0.547 against a 0.230 base rate. Logistic regression was almost as good
   (0.789). Its practical value is ranking: of the 10% riskiest new tickets, 61.2% breached vs 23.0% overall
   (2.7x lift). It is a prioritisation tool, not a certain prediction.

8. **Why split by time instead of randomly?**
   In production you score future tickets with a model trained on the past. A random split lets the model see
   the same weeks it is tested on. The time split also exposed drift: 40.0% breach in training vs 23.0% in test.

9. **How did you estimate the what-if routing impact?**
   For each category I found the group that most often resolves it. Tickets that were reassigned, did not start
   there but ended there (1,646) were treated as misrouted. Their 3,159 reassignments (13.5%) are avoidable, and
   applying the breach rate of non-reassigned tickets of the same category and priority gives about 271 fewer
   breaches (36.6% to 35.5%). It is an upper-bound estimate because those tickets may be harder.

10. **Is workload balanced?**
    No. Group 70 closes 37.9% of tickets but breaches only 16.2% vs 49.0% for the rest, so volume alone is not
    the problem. Among the busiest named groups, Group 20 has the highest breach rate (58.4%), and tickets closed
    with no group breach 51.4% of the time.
