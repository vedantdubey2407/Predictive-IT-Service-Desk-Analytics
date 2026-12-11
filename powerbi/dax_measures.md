# DAX measures

Create a blank table called **_Measures** (Home → Enter data → OK) to hold these, then
add each one with **New measure**. Table names match the CSV file names in `data/exports/`.

Format tip: after creating a measure, set its format in the Measure tools ribbon
(`%` measures → Percentage, 1 decimal; hours/days → Decimal number, 1 decimal).

## Core KPIs

```dax
Total Tickets = COUNTROWS ( fct_incidents )

Resolved Tickets =
CALCULATE ( COUNTROWS ( fct_incidents ), NOT ISBLANK ( fct_incidents[resolution_hours] ) )

-- MTTR: mean hours from opened_at to resolved_at, resolved tickets only (AVERAGE skips blanks)
MTTR (hrs) = AVERAGE ( fct_incidents[resolution_hours] )

Median Resolution (hrs) = MEDIAN ( fct_incidents[resolution_hours] )

MTTR (days) = DIVIDE ( [MTTR (hrs)], 24 )

Breached Tickets =
CALCULATE ( COUNTROWS ( fct_incidents ), fct_incidents[sla_breached] = TRUE () )

SLA Breach Rate % = DIVIDE ( [Breached Tickets], [Total Tickets] )

SLA Met Rate % = 1 - [SLA Breach Rate %]

-- FCR (proxy): resolved, never reassigned, never reopened / resolved tickets
FCR % =
DIVIDE (
    CALCULATE ( COUNTROWS ( fct_incidents ), fct_incidents[is_first_contact_resolution] = TRUE () ),
    CALCULATE ( COUNTROWS ( fct_incidents ), fct_incidents[is_resolved] = TRUE () )
)

Reassigned Tickets =
CALCULATE ( COUNTROWS ( fct_incidents ), fct_incidents[is_reassigned] = TRUE () )

Reassignment Rate % = DIVIDE ( [Reassigned Tickets], [Total Tickets] )

Avg Reassignments = AVERAGE ( fct_incidents[reassignment_count] )
```

## Backlog (from `mart_backlog`, one row per day)

```dax
-- Average of the daily average age, over days that had open tickets
Avg Backlog Age (days) =
AVERAGEX ( FILTER ( mart_backlog, mart_backlog[open_incidents] > 0 ), mart_backlog[avg_age_days] )

Avg Open Backlog = AVERAGE ( mart_backlog[open_incidents] )

Open Backlog (latest day in filter) =
VAR d = MAX ( mart_backlog[date_day] )
RETURN CALCULATE ( SUM ( mart_backlog[open_incidents] ), mart_backlog[date_day] = d )
```

To match `reports/results.md` (core period only), add a page/visual filter
`dim_date[is_core_period] = True`.

## At-risk tickets (from `at_risk_tickets`, the scored test period)

```dax
Scored Tickets = COUNTROWS ( at_risk_tickets )

High-Risk Tickets =
CALCULATE ( COUNTROWS ( at_risk_tickets ), at_risk_tickets[risk_band] = "High (top 10%)" )

-- "If the manager checks the 10% riskiest new tickets, what share actually breach?"
Precision Top 10% =
DIVIDE (
    CALCULATE ( SUM ( at_risk_tickets[actual_breached] ), at_risk_tickets[risk_band] = "High (top 10%)" ),
    [High-Risk Tickets]
)

Test Breach Rate % = DIVIDE ( SUM ( at_risk_tickets[actual_breached] ), [Scored Tickets] )

Risk Lift = DIVIDE ( [Precision Top 10%], [Test Breach Rate %] )

Avg Risk Score = AVERAGE ( at_risk_tickets[risk_score] )
```

## What-if routing (numeric parameter)

1. Modeling → **New parameter → Numeric range**. Name: `Misrouted Fixed %`,
   Minimum 0, Maximum 100, Increment 5, Default 50, tick *Add slicer to this page*.
   Power BI creates the table `Misrouted Fixed %` and the measure `Misrouted Fixed % Value`.
2. Add these measures:

```dax
Avoidable Breaches (all fixed) = SUM ( whatif_routing[avoidable_breaches] )

Avoidable Reassignments (all fixed) = SUM ( whatif_routing[avoidable_reassignments] )

Breaches Avoided (scenario) =
[Avoidable Breaches (all fixed)] * [Misrouted Fixed % Value] / 100

Reassignments Avoided (scenario) =
[Avoidable Reassignments (all fixed)] * [Misrouted Fixed % Value] / 100

-- Use on visuals WITHOUT date/priority/group filters: the what-if table is whole-dataset
What-if Breach Rate % =
DIVIDE (
    CALCULATE ( [Breached Tickets], ALL ( fct_incidents ) ) - [Breaches Avoided (scenario)],
    CALCULATE ( [Total Tickets], ALL ( fct_incidents ) )
)

Breach Rate Change (pp) =
( [What-if Breach Rate %] - CALCULATE ( [SLA Breach Rate %], ALL ( fct_incidents ) ) ) * 100
```

At 100% the scenario reproduces the estimate in `reports/results.md`; the slider scales it
linearly. It is an **estimate with assumptions** (see results.md) — label it that way on the page.
