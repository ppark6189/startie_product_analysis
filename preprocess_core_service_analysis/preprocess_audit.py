from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


DATA_DIR = Path(r"C:\Users\mg441\pda_project\data")
FILES = [
    "users.csv",
    "event_logs.csv",
    "payment_transactions.csv",
    "plan_history.csv",
    "courses.csv",
    "lessons.csv",
    "experiments.csv",
    "ab_assignment.csv",
    "campaigns.csv",
    "referral_events.csv",
    "chat_events.csv",
    "push_events.csv",
]

DATE_COLUMNS = {
    "users.csv": [
        "signup_date",
        "plan_start_date",
        "activation_date",
        "churn_date",
        "last_active_date",
    ],
    "event_logs.csv": ["event_timestamp"],
    "payment_transactions.csv": ["transaction_date"],
    "plan_history.csv": ["action_date"],
    "courses.csv": ["launched_at"],
    "experiments.csv": ["start_date", "end_date"],
    "ab_assignment.csv": ["assigned_date"],
    "campaigns.csv": ["start_date", "end_date"],
    "referral_events.csv": ["referral_date"],
    "chat_events.csv": ["chat_date"],
    "push_events.csv": ["sent_at", "opened_at"],
}

PRIMARY_KEYS = {
    "users.csv": ["user_id"],
    "payment_transactions.csv": ["transaction_id"],
    "courses.csv": ["course_id"],
    "lessons.csv": ["lesson_id"],
    "experiments.csv": ["experiment_id"],
    "campaigns.csv": ["campaign_id"],
    "referral_events.csv": ["referral_id"],
    "chat_events.csv": ["chat_id"],
    "push_events.csv": ["push_id"],
}

FOREIGN_KEY_CHECKS = {
    "event_logs.csv": [("user_id", "users.csv", "user_id"), ("course_id", "courses.csv", "course_id"), ("lesson_id", "lessons.csv", "lesson_id")],
    "payment_transactions.csv": [("user_id", "users.csv", "user_id")],
    "plan_history.csv": [("user_id", "users.csv", "user_id")],
    "ab_assignment.csv": [("user_id", "users.csv", "user_id"), ("experiment_id", "experiments.csv", "experiment_id")],
    "referral_events.csv": [("referrer_user_id", "users.csv", "user_id"), ("referred_user_id", "users.csv", "user_id")],
    "chat_events.csv": [("user_id", "users.csv", "user_id")],
    "push_events.csv": [("user_id", "users.csv", "user_id"), ("campaign_id", "campaigns.csv", "campaign_id")],
    "lessons.csv": [("course_id", "courses.csv", "course_id")],
}


def load_tables() -> dict[str, pd.DataFrame]:
    tables: dict[str, pd.DataFrame] = {}
    for file_name in FILES:
        path = DATA_DIR / file_name
        parse_dates = DATE_COLUMNS.get(file_name, [])
        tables[file_name] = pd.read_csv(path, parse_dates=parse_dates)
    return tables


def null_summary(df: pd.DataFrame) -> dict[str, float]:
    ratio = (df.isna().mean() * 100).round(2)
    return {col: val for col, val in ratio.items() if val > 0}


def date_summary(df: pd.DataFrame, file_name: str) -> dict[str, dict[str, str | None]]:
    out: dict[str, dict[str, str | None]] = {}
    for col in DATE_COLUMNS.get(file_name, []):
        if col not in df.columns:
            continue
        series = df[col].dropna()
        out[col] = {
            "min": None if series.empty else str(series.min()),
            "max": None if series.empty else str(series.max()),
        }
    return out


def primary_key_summary(df: pd.DataFrame, file_name: str) -> dict[str, int]:
    cols = PRIMARY_KEYS.get(file_name)
    if not cols:
        return {}
    dupes = int(df.duplicated(subset=cols).sum())
    null_keys = int(df[cols].isna().any(axis=1).sum())
    return {"duplicate_rows": dupes, "null_key_rows": null_keys}


def foreign_key_summary(tables: dict[str, pd.DataFrame], file_name: str) -> list[dict[str, int | str]]:
    checks = FOREIGN_KEY_CHECKS.get(file_name, [])
    out = []
    df = tables[file_name]
    for local_col, ref_file, ref_col in checks:
        if local_col not in df.columns:
            continue
        non_null = df[df[local_col].notna()][local_col]
        ref_values = set(tables[ref_file][ref_col].dropna().unique())
        invalid = int((~non_null.isin(ref_values)).sum())
        out.append(
            {
                "column": local_col,
                "reference": f"{ref_file}.{ref_col}",
                "invalid_rows": invalid,
            }
        )
    return out


def event_property_parse_error_rate(df: pd.DataFrame) -> float:
    if "event_properties" not in df.columns:
        return 0.0
    bad = 0
    total = 0
    for value in df["event_properties"].dropna():
        total += 1
        try:
            json.loads(value)
        except Exception:
            bad += 1
    return round((bad / total) * 100, 4) if total else 0.0


def main() -> None:
    tables = load_tables()
    report: dict[str, object] = {}
    for file_name, df in tables.items():
        report[file_name] = {
            "rows": int(len(df)),
            "columns": list(df.columns),
            "null_pct": null_summary(df),
            "all_row_duplicates": int(df.duplicated().sum()),
            "date_ranges": date_summary(df, file_name),
            "pk_check": primary_key_summary(df, file_name),
            "fk_check": foreign_key_summary(tables, file_name),
        }
        if file_name == "event_logs.csv":
            report[file_name]["event_properties_parse_error_pct"] = event_property_parse_error_rate(df)

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
