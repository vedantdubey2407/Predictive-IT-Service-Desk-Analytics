# Power BI dashboard specification

Four pages, built from the CSVs in `data/exports/`. Budget: about 2 hours.
Measures: `powerbi/dax_measures.md`. Save the file as `powerbi/service_desk_analytics.pbix`
and put page screenshots in `powerbi/screenshots/`.

## 1. Data model

Load these CSVs (Get data → Text/CSV):

| Table | Grain | Role |
|---|---|---|
| fct_incidents | 1 row per incident | fact |
| dim_date | 1 row per day | dimension |
| dim_priority, dim_category, dim_assignment_group, dim_location, dim_contact_type | 1 row per value | dimensions |
| mart_kpi_daily, mart_backlog | 1 row per day | daily marts |
| mart_group_workload | 1 row per group | group mart |
| at_risk_tickets | 1 row per scored test ticket | model output |
| whatif_routing, whatif_scenarios | per category / per scenario | what-if (standalone, no relationships) |

Relationships (Model view; all many-to-one, single direction, dimension → fact):

| From (many) | To (one) | Active |
|---|---|---|
| fct_incidents[opened_date] | dim_date[date_day] | yes |
| fct_incidents[priority] | dim_priority[priority] | yes |
| fct_incidents[category] | dim_category[category] | yes |
| fct_incidents[assignment_group] | dim_assignment_group[assignment_group] | yes |
| fct_incidents[initial_assignment_group] | dim_assignment_group[assignment_group] | **no** (use with USERELATIONSHIP if needed) |
| fct_incidents[location] | dim_location[location] | yes |
| fct_incidents[contact_type] | dim_contact_type[contact_type] | yes |
| mart_kpi_daily[date_day] | dim_date[date_day] | yes |
| mart_backlog[date_day] | dim_date[date_day] | yes |
| mart_group_workload[assignment_group] | dim_assignment_group[assignment_group] | yes |
| at_risk_tickets[incident_id] | fct_incidents[incident_id] | yes |

Then: mark `dim_date` as date table (Table tools → Mark as date table → `date_day`);
sort `dim_date[weekday_name]` by `weekday_num` and `month_name` by `month`.

## 2. Global slicers (top row of every page, synced across pages: View → Sync slicers)

Date (`dim_date[date_day]`, between) · Priority (`dim_priority[priority]`) ·
Category (`dim_category[category]`) · Group (`dim_assignment_group[assignment_group]`).
Default the date slicer to the core period, 1 Mar – 31 May 2016.

## 3. Pages

### Page 1 — Overview
- **Row 1, KPI cards (left → right):** Total Tickets · SLA Breach Rate % · MTTR (hrs) ·
  Median Resolution (hrs) · FCR % · Reassignment Rate % · Avg Backlog Age (days).
- **Row 2 left (2/3 width):** line chart — X `dim_date[date_day]`, Y `mart_kpi_daily[tickets_opened]` (sum).
- **Row 2 right (1/3):** clustered bar — Y `dim_priority[priority]`, X `SLA Breach Rate %`.
- **Row 3 (full width):** line chart — X `dim_date[date_day]`, Y `SLA Breach Rate %`
  (separate chart from volume: never put two measures on two y-axes).

### Page 2 — SLA Health
- **Top left:** bar — `dim_category[category]` × `SLA Breach Rate %`, Top N filter = 10 by `Total Tickets`.
- **Top right:** bar — `dim_assignment_group[assignment_group]` × `SLA Breach Rate %`, Top 10 by `Total Tickets`.
- **Bottom left:** column — `fct_incidents[opened_hour]` × `SLA Breach Rate %`.
- **Bottom middle:** column — `dim_date[weekday_name]` × `SLA Breach Rate %`.
- **Bottom right (the key chart):** column — `fct_incidents[reassignment_count]` (filter ≤ 6) ×
  `SLA Breach Rate %`, with a second small column chart of `Median Resolution (hrs)` beside it.
  Title: "Every extra hand-off makes a breach more likely".

### Page 3 — Technician/Group Workload
- **Left (1/2):** scatter — Values `assignment_group`, X `mart_group_workload[tickets]` (log scale),
  Y `mart_group_workload[sla_breach_rate]`, Size `avg_open_backlog`. Filter tickets ≥ 50.
- **Right top:** bar — `assignment_group` × `mart_group_workload[avg_open_backlog]`, top 15.
- **Right bottom:** bar — `assignment_group` × `MTTR (hrs)` and a table with tickets,
  share_of_tickets, sla_breach_rate, avg_reassignments, peak_open_backlog.
- Line chart: `mart_backlog[open_incidents]` over `dim_date[date_day]`.

### Page 4 — At-Risk Tickets
- **Cards:** Scored Tickets · High-Risk Tickets · Precision Top 10% · Risk Lift.
- **Table (main visual):** at_risk_tickets — incident_id, opened_at, priority, category,
  initial_assignment_group, risk_score (conditional formatting: data bars), risk_band,
  actual_breached. Sort by risk_score descending. Slicer on `risk_band`.
- **Histogram:** column — `risk_score` binned (right-click → New group → Bin size 0.05) × `Scored Tickets`.
- **What-if panel (right side, boxed, titled "Routing what-if — ESTIMATE"):** the
  `Misrouted Fixed %` slider; cards `Breaches Avoided (scenario)`, `Reassignments Avoided (scenario)`,
  `What-if Breach Rate %`, `Breach Rate Change (pp)`; bar chart of `whatif_routing[category]` ×
  `avoidable_breaches` (top 10). Edit interactions so the global slicers do NOT filter these visuals.

## 4. Design guide

- Canvas 16:9, light background `#F9F9F9`, visuals on white `#FFFFFF` cards, 8 px gaps.
- One accent colour for data: blue `#257DE0`. Comparison/second series: orange `#F47230`.
  Reference lines and "overall" markers: grey `#9C9C9C`. Text `#191919`, secondary text `#666666`.
- Use red `#DC3C3D` only for the breach-rate card when above target (conditional formatting), never as a series colour.
- Card order everywhere: volume → outcome (breach) → speed (MTTR, median) → quality (FCR, reassignment) → backlog.
- Titles say the takeaway ("Reassigned tickets breach 3x more"), not just the field name.
- Percentages 1 decimal; hours 1 decimal; thousands separators on counts.

## 5. Step-by-step build (≈2 hours)

1. **Load (10 min).** Power BI Desktop → Get data → Text/CSV → load every file listed in section 1.
   In Power Query check types: `*_at` columns = Date/Time, `opened_date`/`date_day` = Date,
   `sla_breached`, `is_*` = True/False, rates = Decimal. Close & Apply.
2. **Model (15 min).** Model view → delete any auto-detected relationships → create those in section 1.
   Mark `dim_date` as the date table; set the sort-by columns.
3. **Measures (15 min).** Create `_Measures` and paste the DAX from `dax_measures.md`; set formats.
   Check: `Total Tickets` and `SLA Breach Rate %` on a blank card should match `reports/results.md`.
4. **Theme (5 min).** View → Themes → Customize current theme: set the colours in section 4.
5. **Page 1 (20 min), Page 2 (20 min), Page 3 (15 min), Page 4 (20 min)** as specified above.
6. **Slicers (10 min).** Build the four slicers on page 1, copy to other pages, sync them.
7. **Check & screenshot (10 min).** Click through filters, confirm the cards react, export each page
   (File → Export → PDF or Snipping Tool) into `powerbi/screenshots/` and commit.
