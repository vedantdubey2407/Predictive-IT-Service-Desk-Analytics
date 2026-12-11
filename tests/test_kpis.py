"""KPI calculations on the 4-incident sample (expected values worked out by hand).

INC1: resolved after 2 h, no reassignment, no reopen, SLA met      -> FCR
INC2: resolved after 10 h, reassigned once, SLA breached
INC3: never resolved, reassigned twice, SLA breached
INC4: resolved after 4 h, reopened once, SLA met                    -> not FCR
"""
import pytest


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_one_row_per_incident(sample_db):
    assert one(sample_db, "SELECT count(*) FROM fct_incidents") == 4


def test_sla_breach_rate_uses_final_event(sample_db):
    # INC2 has made_sla = true on early events and false on the closing one -> breached
    assert one(sample_db, "SELECT sla_breached FROM fct_incidents WHERE incident_id = 'INC2'") is True
    rate = one(sample_db, "SELECT avg(CASE WHEN sla_breached THEN 1.0 ELSE 0 END) FROM fct_incidents")
    assert rate == pytest.approx(0.5)


def test_mttr_mean_and_median(sample_db):
    mean, median, n = sample_db.execute(
        "SELECT avg(resolution_hours), median(resolution_hours), count(resolution_hours) FROM fct_incidents"
    ).fetchone()
    assert n == 3                                  # INC3 has no resolved_at -> excluded
    assert mean == pytest.approx((2 + 10 + 4) / 3)
    assert median == pytest.approx(4)


def test_fcr_proxy(sample_db):
    fcr = one(sample_db, """SELECT avg(CASE WHEN is_first_contact_resolution THEN 1.0 ELSE 0 END)
                            FROM fct_incidents WHERE is_resolved""")
    assert fcr == pytest.approx(1 / 3)            # only INC1 out of 3 resolved


def test_reassignment_rate(sample_db):
    rate, avg = sample_db.execute(
        "SELECT avg(CASE WHEN is_reassigned THEN 1.0 ELSE 0 END), avg(reassignment_count) FROM fct_incidents"
    ).fetchone()
    assert rate == pytest.approx(0.5)
    assert avg == pytest.approx(0.75)


def test_first_and_last_event(sample_db):
    first_grp = one(sample_db, "SELECT initial_assignment_group FROM int_incident_first_event WHERE incident_id = 'INC2'")
    last_grp = one(sample_db, "SELECT final_assignment_group FROM int_incident_last_event WHERE incident_id = 'INC2'")
    assert (first_grp, last_grp) == ("Group 1", "Group 2")


def test_backlog_counts_open_tickets(sample_db):
    # End of 4 Apr 2016: INC1 resolved 3 Apr; INC2 opened 4 Apr 08:00, resolved 18:00 -> 0 open
    assert one(sample_db, "SELECT open_incidents FROM mart_backlog WHERE date_day = DATE '2016-04-04'") == 0
    # End of 5 Apr: INC3 (opened 5 Apr, never resolved, closed 20 Apr) is open
    assert one(sample_db, "SELECT open_incidents FROM mart_backlog WHERE date_day = DATE '2016-04-05'") == 1


def test_missing_resolution_logged(sample_db):
    rules = {r[0] for r in sample_db.execute("SELECT DISTINCT rule FROM data_quality_issues").fetchall()}
    assert "missing_resolved_at" in rules
