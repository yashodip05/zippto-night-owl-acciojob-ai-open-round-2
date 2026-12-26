"""Zippto Night Owl - first-pass profiler (M1 starting point).

Usage:  python profile_dataset.py <folder-with-csvs> [output.md]

Reads every CSV in the folder and writes a Markdown profile: shape,
columns/types, missing values, exact duplicate rows, negative values in
numeric columns (refund candidates), low-cardinality text values (city /
status spelling variants), and min/max of date-like columns (timezone
checks start here). It changes nothing - cleaning decisions stay yours
to make and explain in the walkthrough.
"""
import sys
from pathlib import Path

import pandas as pd


def profile_csv(path: Path) -> str:
    df = pd.read_csv(path, low_memory=False)
    lines = [f"## {path.name}", "",
             f"- Rows: {len(df):,}  |  Columns: {len(df.columns)}",
             f"- Exact duplicate rows: {df.duplicated().sum():,}", "",
             "| Column | Type | Missing | Unique | Notes |",
             "|---|---|---:|---:|---|"]
    for col in df.columns:
        s = df[col]
        notes = []
        if pd.api.types.is_numeric_dtype(s):
            neg = int((s < 0).sum())
            if neg:
                notes.append(f"{neg:,} negative values (refund candidates?)")
            if s.notna().any():
                notes.append(f"range {s.min()} to {s.max()}")
        elif s.nunique(dropna=True) <= 25:
            vals = ", ".join(f"{v} ({c:,})" for v, c in
                             s.value_counts(dropna=False).head(25).items())
            notes.append(vals)
        # Date-like check: name hints or parseable sample
        if any(k in col.lower() for k in ("date", "time", "_at", "timestamp")):
            parsed = pd.to_datetime(s, errors="coerce", utc=False)
            ok = parsed.notna().mean()
            if ok > 0.9:
                notes.append(f"parses as datetime ({ok:.0%}); "
                             f"{parsed.min()} to {parsed.max()} - CHECK UTC vs IST")
        lines.append(f"| {col} | {s.dtype} | {s.isna().sum():,} | "
                     f"{s.nunique(dropna=True):,} | {'; '.join(notes)} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("dataset_profile.md")
    csvs = sorted(folder.rglob("*.csv"))
    if not csvs:
        print(f"No CSVs found under {folder}")
        return
    report = ["# Zippto dataset profile (auto-generated first pass)", ""]
    for csv in csvs:
        print(f"Profiling {csv.name} ...")
        report.append(profile_csv(csv))
    out.write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote {out} ({len(csvs)} files)")


if __name__ == "__main__":
    main()
