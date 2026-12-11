"""Join the generated sections in reports/sections/ into reports/results.md.

Every number in results.md comes from a section written by a script:
  03_sla_drivers.md  <- analysis/sla_drivers.py
  04_whatif.md       <- analysis/whatif_routing.py
  05_model.md        <- model/train_model.py

Run:  python analysis/build_results.py
"""
from datetime import date

from common import REPORTS, SECTIONS, connect, pct

con = connect()
n_events, n_inc = con.execute(
    "SELECT count(*), count(DISTINCT incident_id) FROM int_incident_events_ordered").fetchone()
d0, d1 = con.execute("SELECT min(opened_at), max(opened_at) FROM fct_incidents").fetchone()
core = con.execute("SELECT avg(CASE WHEN is_core_period THEN 1.0 ELSE 0 END) FROM fct_incidents").fetchone()[0]

header = [
    "# Results: Predictive IT Service Desk Analytics",
    "",
    f"_Generated on {date.today()} by `analysis/build_results.py`. Every number below is computed by code "
    "from the UCI ServiceNow incident event log. Do not edit by hand; re-run the pipeline._",
    "",
    "## Dataset",
    "",
    f"- {n_events:,} event rows, {n_inc:,} unique incidents, 36 raw columns.",
    f"- Incidents opened {d0:%d %b %Y} to {d1:%d %b %Y}; {pct(core)} were opened in the core period (Mar-May 2016).",
    "",
]
parts = [p.read_text(encoding="utf-8") for p in sorted(SECTIONS.glob("*.md"))]
(REPORTS / "results.md").write_text("\n".join(header) + "\n" + "\n".join(parts), encoding="utf-8")
print(f"Wrote {REPORTS / 'results.md'} from {len(parts)} section(s)")
