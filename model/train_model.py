"""Phase 5 - SLA breach early-warning model.

Predicts, at ticket creation, whether a ticket will breach its SLA.
- Features: creation-time fields only (model/features.py); leakage check enforced.
- Split by time: train = first 80% of tickets by opened_at, test = last 20%.
  Model choice and decision threshold are tuned on a validation slice = the last 20% of
  the training period, so the test set is touched exactly once.
- Models: majority-class baseline, logistic regression, gradient boosting (class-weighted).

Run from the project root (after `dbt build`):  python model/train_model.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import EXPORTS, FIGURES, connect, md_table, pct, write_section  # noqa: E402
from features import (CATEGORICAL_FEATURES, FEATURE_SQL, FEATURES, NUMERIC_FEATURES,  # noqa: E402
                      TARGET, cap_categories, check_no_leakage)

SEED = 42
TOP_SHARE = 0.10   # "the 10% riskiest new tickets"

check_no_leakage(FEATURES)
df = connect().execute(FEATURE_SQL).df()

# ---------- time-based split ----------
n = len(df)
train_full = df.iloc[: int(n * 0.8)].copy()
test = df.iloc[int(n * 0.8):].copy()
fit = train_full.iloc[: int(len(train_full) * 0.8)].copy()
val = train_full.iloc[int(len(train_full) * 0.8):].copy()
split_dates = {"train": (train_full.opened_at.min(), train_full.opened_at.max()),
               "test": (test.opened_at.min(), test.opened_at.max())}


def make_models():
    lr = Pipeline([
        ("prep", ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20), CATEGORICAL_FEATURES),
            ("num", StandardScaler(), NUMERIC_FEATURES)])),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", C=0.5))])
    gb = Pipeline([
        ("prep", ColumnTransformer([
            ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1,
                                   encoded_missing_value=-1), CATEGORICAL_FEATURES),
            ("num", "passthrough", NUMERIC_FEATURES)])),
        ("clf", HistGradientBoostingClassifier(
            categorical_features=list(range(len(CATEGORICAL_FEATURES))),
            class_weight="balanced", learning_rate=0.05, max_iter=300, max_leaf_nodes=31,
            l2_regularization=1.0, early_stopping=False, random_state=SEED))])
    return {"Majority class (baseline)": DummyClassifier(strategy="most_frequent"),
            "Logistic regression": lr,
            "Gradient boosting": gb}


def precision_at_top(y, score, share=TOP_SHARE):
    k = max(1, int(round(len(y) * share)))
    idx = np.argsort(-score, kind="stable")[:k]
    return y[idx].mean(), k


def best_f1_threshold(y, score):
    p, r, t = precision_recall_curve(y, score)
    f1 = 2 * p * r / np.clip(p + r, 1e-9, None)
    return float(t[np.nanargmax(f1[:-1])])


# ---------- 1) choose model + threshold on the validation slice ----------
fit_c, (val_c,) = cap_categories(fit.copy(), [val.copy()])
val_scores = {}
for name, m in make_models().items():
    m.fit(fit_c[FEATURES], fit_c[TARGET])
    s = m.predict_proba(val_c[FEATURES])[:, 1]
    val_scores[name] = {"pr_auc": average_precision_score(val_c[TARGET], s),
                        "threshold": best_f1_threshold(val_c[TARGET].values, s)}
candidates = {k: v for k, v in val_scores.items() if "baseline" not in k}
chosen = max(candidates, key=lambda k: candidates[k]["pr_auc"])

# ---------- 2) refit every model on the full training period, evaluate on test once ----------
train_c, (test_c,) = cap_categories(train_full.copy(), [test.copy()])
y_test = test_c[TARGET].values
rows, fitted, test_scores = [], {}, {}
for name, m in make_models().items():
    m.fit(train_c[FEATURES], train_c[TARGET])
    fitted[name] = m
    s = m.predict_proba(test_c[FEATURES])[:, 1]
    test_scores[name] = s
    thr = val_scores[name]["threshold"]
    is_baseline = isinstance(m, DummyClassifier)
    # the baseline always predicts the majority class ("no breach"); its constant score
    # cannot rank tickets, so its top-10% precision is what a random pick gives: the base rate
    pred = m.predict(test_c[FEATURES]) if is_baseline else (s >= thr).astype(int)
    p_top = y_test.mean() if is_baseline else precision_at_top(y_test, s)[0]
    rows.append({
        "model": name,
        "roc_auc": roc_auc_score(y_test, s) if len(set(s)) > 1 else 0.5,
        "pr_auc": average_precision_score(y_test, s),
        "precision": precision_score(y_test, pred, zero_division=0),
        "recall": recall_score(y_test, pred, zero_division=0),
        "f1": f1_score(y_test, pred, zero_division=0),
        "precision_top10pct": p_top,
        "val_pr_auc": val_scores[name]["pr_auc"],
    })
metrics = pd.DataFrame(rows)
base_rate = y_test.mean()
best = metrics.set_index("model").loc[chosen]
s_best = test_scores[chosen]
thr_best = val_scores[chosen]["threshold"]
cm = confusion_matrix(y_test, (s_best >= thr_best).astype(int))
p_top, k_top = precision_at_top(y_test, s_best)
lift = p_top / base_rate
breaches_caught_top = int(y_test[np.argsort(-s_best, kind="stable")[:k_top]].sum())

# ---------- 3) permutation importance on the test set (raw features) ----------
pi = permutation_importance(fitted[chosen], test_c[FEATURES], y_test, scoring="average_precision",
                            n_repeats=5, random_state=SEED, n_jobs=1)
imp = (pd.DataFrame({"feature": FEATURES, "pr_auc_drop_mean": pi.importances_mean,
                     "pr_auc_drop_std": pi.importances_std})
       .sort_values("pr_auc_drop_mean", ascending=False))
imp.to_csv(EXPORTS / "model_feature_importance.csv", index=False)

# ---------- 4) export scored test set for the dashboard ----------
out = test[["incident_id", "opened_at", "priority", "category", "subcategory", "contact_type",
            "location", "initial_assignment_group", "opened_hour", "opened_weekday"]].copy()
out["risk_score"] = s_best.round(4)
out["risk_rank"] = out.risk_score.rank(ascending=False, method="first").astype(int)
out["risk_band"] = pd.cut(out.risk_rank / len(out), [0, 0.10, 0.30, 1.0],
                          labels=["High (top 10%)", "Medium (next 20%)", "Low"])
out["flagged_at_risk"] = (s_best >= thr_best).astype(int)
out["actual_breached"] = y_test
out.sort_values("risk_score", ascending=False).to_csv(EXPORTS / "at_risk_tickets.csv", index=False)

# ---------- 5) charts ----------
BLUE, INK, INK2 = "#257de0", "#191919", "#666666"
fig, ax = plt.subplots(figsize=(7.5, 3.8))
top = imp.head(10).iloc[::-1]
ax.barh(top.feature, top.pr_auc_drop_mean, color=BLUE, height=0.6)
ax.set_title(f"Top features ({chosen}): drop in PR-AUC when shuffled", loc="left", color=INK, fontsize=11)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(FIGURES / "model_feature_importance.png"); plt.close(fig)

dec = pd.DataFrame({"y": y_test, "s": s_best})
dec["decile"] = pd.qcut(dec.s.rank(method="first", ascending=False), 10, labels=range(1, 11))
dec_tab = dec.groupby("decile", observed=True).y.agg(["count", "mean"]).reset_index()
fig, ax = plt.subplots(figsize=(7.5, 3.6))
ax.bar(dec_tab.decile.astype(str), dec_tab["mean"] * 100, color=BLUE, width=0.6)
ax.axhline(base_rate * 100, color="#9c9c9c", ls="--", lw=1)
ax.text(9.5, base_rate * 100, " test base rate", color=INK2, ha="right", va="bottom", fontsize=9)
ax.set_xlabel("Risk decile (1 = riskiest 10% of new tickets)")
ax.set_ylabel("Actual breach rate (%)")
ax.set_title("Breach rate by predicted risk decile (test set)", loc="left", color=INK, fontsize=11)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(FIGURES / "model_risk_deciles.png"); plt.close(fig)

# ---------- 6) results section ----------
def strength(auc):
    if auc >= 0.8:
        return "strong"
    if auc >= 0.7:
        return "moderate"
    if auc >= 0.6:
        return "modest"
    return "weak"


fmt = metrics.copy()
for c in fmt.columns[1:]:
    fmt[c] = fmt[c].map(lambda v: f"{v:.3f}")
lr_auc = metrics.set_index("model").loc["Logistic regression", "roc_auc"]
text = [
    "## SLA breach early-warning model",
    "",
    f"- Training period: {split_dates['train'][0]:%d %b %Y} to {split_dates['train'][1]:%d %b %Y} "
    f"({len(train_full):,} tickets); test period: {split_dates['test'][0]:%d %b %Y} to "
    f"{split_dates['test'][1]:%d %b %Y} ({len(test):,} tickets). Split by time, no shuffling.",
    f"- Breach rate: {pct(train_full[TARGET].mean())} in training, {pct(base_rate)} in test.",
    f"- Features ({len(FEATURES)}), all known at creation: {', '.join(FEATURES)}.",
    "- Excluded to prevent leakage: reassignment_count, reopen_count, sys_mod_count, resolved/closed",
    "  times, final state and final group. They are only known after the ticket is worked, and",
    "  reassignment count is itself a symptom of the delay, so using them would inflate scores",
    "  while being useless at creation time. `tests/test_leakage.py` enforces this.",
    f"- Model and threshold chosen on a validation slice of the training period (best PR-AUC): "
    f"**{chosen}**, decision threshold {thr_best:.3f}.",
    "",
    "### Test-set metrics (breach = positive class)",
    "",
    md_table(fmt),
    "",
    f"Confusion matrix for {chosen} at threshold {thr_best:.3f} (rows = actual, columns = predicted):",
    "",
    "| | predicted no breach | predicted breach |",
    "|---|---|---|",
    f"| actual no breach | {cm[0, 0]:,} | {cm[0, 1]:,} |",
    f"| actual breach | {cm[1, 0]:,} | {cm[1, 1]:,} |",
    "",
    "### What it means for the service desk manager",
    "",
    f"- If the manager reviews the **{pct(TOP_SHARE, 0)} riskiest new tickets** ({k_top:,} of {len(test):,} "
    f"in the test period), **{pct(p_top)} of them actually breached**, versus {pct(base_rate)} for a random "
    f"ticket (**{lift:.1f}x lift**). That list contains {breaches_caught_top:,} of the "
    f"{int(y_test.sum()):,} breaches ({pct(breaches_caught_top / y_test.sum())}).",
    f"- Honest assessment: ROC-AUC {best.roc_auc:.3f} is **{strength(best.roc_auc)}**"
    f" (logistic regression: {lr_auc:.3f}). Creation-time fields explain only part of a breach; most of the "
    "risk comes from what happens later (reassignments, waiting on users). The model is useful for "
    "prioritising attention, not for certain prediction.",
    "",
    f"### Top features ({chosen}, permutation importance on the test set, drop in PR-AUC)",
    "",
    md_table(imp.head(10).reset_index(drop=True), floatfmt="{:.4f}"),
    "",
    "Scored test tickets: `data/exports/at_risk_tickets.csv`. Charts: "
    "`reports/figures/model_risk_deciles.png`, `reports/figures/model_feature_importance.png`.",
    "",
]
write_section("05_model", "\n".join(text))
print("\n".join(text))
