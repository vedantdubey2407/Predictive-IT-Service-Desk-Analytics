"""Raw dates are day-first ('3/4/2016' = 3 April). '?' means missing."""
import re
from datetime import datetime
from pathlib import Path

import duckdb

MACRO = Path(__file__).resolve().parents[1] / "dbt_project" / "macros" / "parse_ts.sql"
FMT = re.search(r"'(%d/%m/%Y %H:%M)'", MACRO.read_text()).group(1)


def parse(value):
    return duckdb.execute(f"SELECT try_strptime(nullif(trim(?), '?'), '{FMT}')", [value]).fetchone()[0]


def test_day_first():
    assert parse("3/4/2016 10:00") == datetime(2016, 4, 3, 10, 0)


def test_leap_day_from_dataset():
    assert parse("29/2/2016 01:16") == datetime(2016, 2, 29, 1, 16)


def test_question_mark_is_null():
    assert parse("?") is None


def test_impossible_date_is_null_not_error():
    assert parse("31/2/2016 10:00") is None


def test_staging_parses_sample(sample_db):
    opened = sample_db.execute(
        "SELECT min(opened_at) FROM stg_incident_events WHERE incident_id = 'INC1'").fetchone()[0]
    assert opened == datetime(2016, 4, 3, 10, 0)
