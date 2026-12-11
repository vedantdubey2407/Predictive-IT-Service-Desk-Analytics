"""Run the whole pipeline end to end, in order. Usage:  python run_pipeline.py"""
import subprocess
import sys

STEPS = [
    (["dbt", "build", "--profiles-dir", "."], "dbt_project"),
    ([sys.executable, "analysis/profile_data.py"], "."),
    ([sys.executable, "analysis/data_quality_report.py"], "."),
    ([sys.executable, "analysis/sla_drivers.py"], "."),
    ([sys.executable, "analysis/whatif_routing.py"], "."),
    ([sys.executable, "model/train_model.py"], "."),
    ([sys.executable, "analysis/export_marts.py"], "."),
    ([sys.executable, "analysis/build_results.py"], "."),
]

for cmd, cwd in STEPS:
    print(f"\n=== {' '.join(cmd[-2:] if cmd[0] == 'dbt' else cmd[1:])} ===", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
print("\nDone. See reports/results.md")
