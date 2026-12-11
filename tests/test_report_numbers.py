"""Hand-written documents may only quote numbers that the pipeline generated.

Every decimal, percentage or thousands-separated number in the brief, the README and the
resume file must appear in a generated report (results.md, data_quality.md, data_profile.md).
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ["reports/results.md", "reports/data_quality.md", "reports/data_profile.md"]
HAND_WRITTEN = ["reports/recommendations_brief.md", "README.md", "reports/resume_and_interview.md"]
NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+\.\d+%?|\d+%)")


@pytest.mark.parametrize("doc", HAND_WRITTEN)
def test_numbers_come_from_generated_reports(doc):
    if not all((ROOT / g).exists() for g in GENERATED):
        pytest.skip("run the pipeline first (python run_pipeline.py)")
    source = "\n".join((ROOT / g).read_text(encoding="utf-8") for g in GENERATED)
    missing = sorted({n for n in NUMBER.findall((ROOT / doc).read_text(encoding="utf-8")) if n not in source})
    assert not missing, f"{doc} quotes numbers not found in generated reports: {missing}"
