"""Feature definitions for the SLA breach early-warning model.

Rule: a feature may only use information that exists when the ticket is CREATED.
Everything here comes from int_incident_first_event (the first logged event).
"""
import pandas as pd

TARGET = "sla_breached"

CATEGORICAL_FEATURES = [
    "priority", "impact", "urgency", "category", "subcategory", "symptom",
    "contact_type", "location", "initial_assignment_group", "opened_weekday",
]
NUMERIC_FEATURES = ["opened_hour", "is_business_hours", "knowledge_used", "priority_confirmed"]
FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES

# Columns that are only known AFTER creation. Using any of them would leak the outcome.
LEAKAGE_COLUMNS = {
    "reassignment_count", "reopen_count", "sys_mod_count", "event_count", "is_reassigned",
    "resolved_at", "closed_at", "resolution_hours", "is_resolved", "made_sla", "sla_breached",
    "final_state", "closed_code", "resolved_by", "assignment_group", "final_assignment_group",
    "final_assigned_to", "is_first_contact_resolution", "linked_to_problem", "last_event_at",
}

# High-cardinality columns are capped: keep the top-N most frequent values (learned on
# the TRAINING period only) and map the rest to "Other".
TOP_N = {"category": 30, "subcategory": 40, "symptom": 40, "location": 40,
         "initial_assignment_group": 30}

FEATURE_SQL = """
SELECT f.incident_id,
       f.opened_at,
       coalesce(f.priority, 'Unknown')                  AS priority,
       coalesce(f.impact, 'Unknown')                    AS impact,
       coalesce(f.urgency, 'Unknown')                   AS urgency,
       coalesce(f.category, 'Unknown')                  AS category,
       coalesce(f.subcategory, 'Unknown')               AS subcategory,
       coalesce(f.symptom, 'Unknown')                   AS symptom,
       coalesce(f.contact_type, 'Unknown')              AS contact_type,
       coalesce(f.location, 'Unknown')                  AS location,
       coalesce(f.initial_assignment_group, 'Unknown')  AS initial_assignment_group,
       dayname(f.opened_at)                             AS opened_weekday,
       hour(f.opened_at)                                AS opened_hour,
       CAST(isodow(f.opened_at) <= 5 AND hour(f.opened_at) BETWEEN 8 AND 17 AS INTEGER)
                                                        AS is_business_hours,
       CAST(coalesce(f.knowledge_used, false) AS INTEGER)     AS knowledge_used,
       CAST(coalesce(f.priority_confirmed, false) AS INTEGER) AS priority_confirmed,
       CAST(l.made_sla = false AS INTEGER)              AS sla_breached   -- target, final event
FROM int_incident_first_event f
JOIN int_incident_last_event  l USING (incident_id)
ORDER BY f.opened_at, f.incident_id
"""


def cap_categories(train: pd.DataFrame, other: list[pd.DataFrame]):
    """Keep top-N values per high-cardinality column (fit on train), rest -> 'Other'."""
    for col, n in TOP_N.items():
        keep = set(train[col].value_counts().head(n).index)
        for df in [train, *other]:
            df[col] = df[col].where(df[col].isin(keep), "Other")
    return train, other


def check_no_leakage(feature_list=FEATURES):
    """Raise if any post-creation column is in the feature list."""
    bad = set(feature_list) & LEAKAGE_COLUMNS
    if bad:
        raise ValueError(f"Leakage: post-creation columns used as features: {sorted(bad)}")
    return True
