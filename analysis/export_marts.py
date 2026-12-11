"""Phase 6 - Export the dbt marts to data/exports/ as CSV for Power BI.

Run from the project root (after `dbt build`):  python analysis/export_marts.py
"""
from common import EXPORTS, connect

TABLES = [
    "fct_incidents", "dim_priority", "dim_category", "dim_assignment_group",
    "dim_location", "dim_contact_type", "dim_date",
    "mart_kpi_daily", "mart_group_workload", "mart_backlog", "data_quality_issues",
]

con = connect()
for t in TABLES:
    path = EXPORTS / f"{t}.csv"
    # timestamps as ISO text so Power BI parses them the same way on any locale
    con.execute(f"COPY (SELECT * FROM {t} ORDER BY ALL) TO '{path.as_posix()}' (HEADER, DELIMITER ',', TIMESTAMPFORMAT '%Y-%m-%d %H:%M:%S')")
    n = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    print(f"{t:<24} {n:>7,} rows -> {path.name}")
print("Also in data/exports/: at_risk_tickets.csv, whatif_routing.csv, whatif_scenarios.csv, breakdown_*.csv")
