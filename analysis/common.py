"""Shared helpers for the analysis scripts."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "service_desk.duckdb"
REPORTS = ROOT / "reports"
SECTIONS = REPORTS / "sections"      # each script writes one section; build_results.py joins them
FIGURES = REPORTS / "figures"
EXPORTS = ROOT / "data" / "exports"

for p in (SECTIONS, FIGURES, EXPORTS):
    p.mkdir(parents=True, exist_ok=True)


def connect(read_only=True):
    """Open the DuckDB file built by `dbt build`."""
    return duckdb.connect(str(DB), read_only=read_only)


def md_table(df, floatfmt="{:,.2f}"):
    """Render a DataFrame as a markdown table without extra dependencies."""
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        cells = []
        for v in row:
            if isinstance(v, float):
                cells.append("" if v != v else floatfmt.format(v))   # v != v -> NaN
            elif isinstance(v, int) and not isinstance(v, bool):
                cells.append(f"{v:,}")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def pct(x, digits=1):
    return f"{100 * x:.{digits}f}%"


def write_section(name, text):
    path = SECTIONS / f"{name}.md"
    path.write_text(text, encoding="utf-8")
    print(f"Wrote {path}")
