"""The early-warning model must only use information available at ticket creation."""
import re
from pathlib import Path

import pytest
from features import FEATURE_SQL, FEATURES, LEAKAGE_COLUMNS, check_no_leakage

ROOT = Path(__file__).resolve().parents[1]


def test_no_post_creation_columns_in_features():
    assert not set(FEATURES) & LEAKAGE_COLUMNS
    assert check_no_leakage(FEATURES)


def test_leakage_check_catches_bad_feature():
    with pytest.raises(ValueError):
        check_no_leakage(FEATURES + ["reassignment_count"])


def test_feature_sql_reads_features_from_first_event_only():
    # every column taken from the last event ("l.") must be the target only
    last_event_refs = set(re.findall(r"\bl\.(\w+)", FEATURE_SQL))
    assert last_event_refs == {"made_sla"}


def test_first_event_model_has_no_outcome_columns():
    sql = (ROOT / "dbt_project" / "models" / "intermediate" / "int_incident_first_event.sql").read_text()
    select_part = sql.split("from {{")[0]
    code = "\n".join(line.split("--")[0] for line in select_part.splitlines())  # ignore comments
    for col in ["resolved_at", "closed_at", "made_sla", "reassignment_count", "reopen_count"]:
        assert not re.search(rf"\b{col}\b", code), col
