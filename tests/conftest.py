"""Shared fixtures: build the dbt project on a tiny hand-made sample (4 incidents)."""
import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
DBT_DIR = ROOT / "dbt_project"
SAMPLE = ROOT / "tests" / "fixtures" / "sample_events.csv"

sys.path.insert(0, str(ROOT / "model"))
sys.path.insert(0, str(ROOT / "analysis"))


@pytest.fixture(scope="session")
def sample_db(tmp_path_factory):
    """Run `dbt build` against the sample CSV into a temporary DuckDB file."""
    db_path = tmp_path_factory.mktemp("dbt") / "sample.duckdb"
    env = {**os.environ, "SD_DUCKDB_PATH": str(db_path), "DBT_SEND_ANONYMOUS_USAGE_STATS": "false"}
    cmd = ["dbt", "build", "--profiles-dir", ".", "--target-path", str(db_path.parent / "target"),
           "--vars", f"{{raw_csv_path: '{SAMPLE.as_posix()}'}}"]
    run = subprocess.run(cmd, cwd=DBT_DIR, env=env, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-3000:]
    con = duckdb.connect(str(db_path), read_only=True)
    yield con
    con.close()
