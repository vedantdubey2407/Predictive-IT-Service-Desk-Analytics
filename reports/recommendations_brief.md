# Recommendations brief: Service Desk SLA performance

**For:** Service Desk Manager · **Based on:** 24,918 tickets, March–May 2016 (plus a small tail to Feb 2017) ·
All figures come from `reports/results.md`.

## What we found

1. **More than a third of tickets miss their SLA.** The breach rate is 36.6%. The typical ticket is fixed in
   22.1 hours (median), but the average is 178.2 hours because a minority of tickets drag on for weeks.
2. **Passing tickets between teams is the biggest cause.** Tickets that stay with the first team breach
   21.6% of the time. After one hand-off it is 42.9%, after two 60.1%, after three or more 75.0%.
   45.6% of tickets are handed off at least once. Handed-off tickets take a median of 79.9 hours to fix, against 0.7 hours for the rest.
3. **Urgent tickets almost never meet their target.** 99.0% of Critical and High tickets breach. There are
   only 678 of them, so the targets or the escalation route, not the team's effort, look like the problem.
4. **One team does a lot of the work, and does it well.** Group 70 closes 37.9% of all tickets and breaches only
   16.2% of the time, against 49.0% for everyone else. 2,157 tickets closed with no team recorded; they
   breached 51.4% of the time.
5. **Risky tickets can be spotted on day one.** A model using only what is known when a ticket is logged
   ranks tickets by risk. Of the 10% it flags as riskiest, 61.2% go on to breach, against 23.0% for a random
   ticket (2.7x better than guessing).

## What to do

| # | Recommendation | Expected impact (estimate) |
|---|---|---|
| 1 | **Route by category to the right team first time.** Publish a routing table (category → the team that usually resolves it) and use it at triage. Start with Category 61 and Category 53. | Routing every misrouted ticket correctly would avoid 3,159 hand-offs (13.5% of all) and about 271 breaches, taking the breach rate from 36.6% to 35.5%. Half that effort gives about 135 fewer breaches. |
| 2 | **Daily "at-risk" huddle.** Each morning, a team lead reviews the 10% riskiest new tickets from the early-warning list and gives them an owner and a check-in time. | That list holds 61.2% breachers and 26.6% of all breaches in the test period, so effort goes where breaches are most likely. Actual savings need a pilot to measure. |
| 3 | **Fix the urgent-ticket path and the data gaps.** Review Critical/High SLA targets with the clients and set up a direct escalation path; make "assignment group" mandatory before a ticket can close. | Critical/High breach at 99.0%; a realistic target plus a clear path should cut this sharply. Mandatory groups remove the 2,157 "no team" tickets from reporting blind spots. |

## Limitations

- **The data is from one organisation, mostly over three months in 2016**, and is anonymised
  (teams and categories are numbers), so findings describe this desk, not every desk.
- **Hand-offs and breaches move together, but that does not prove hand-offs cause breaches.** Hard tickets
  are both passed around more and slower to fix. The routing estimate is therefore an upper bound.
- **The SLA flag is only final when a ticket closes,** and the log does not hold the SLA targets themselves.
- **First-contact resolution is a proxy** (no hand-off and no reopen), not a measured "fixed on the first call".
- **The early-warning model is moderate** (ROC-AUC 0.786). Breaches also became rarer in the test period
  (23.0% vs 40.0% in training), so it should be retrained and checked on current data before going live.
