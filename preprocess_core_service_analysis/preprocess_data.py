from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(r"C:\Users\mg441\pda_project")
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "processed"
OBS_START = pd.Timestamp("2025-01-06")
OBS_END = pd.Timestamp("2025-05-31")


def parse_bool(series: pd.Series) -> pd.Series:
    mapping = {
        "True": True,
        "False": False,
        "true": True,
        "false": False,
        True: True,
        False: False,
        1: True,
        0: False,
    }
    return series.map(mapping).astype("boolean")


def load_csv(name: str, date_cols: list[str] | None = None) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name, parse_dates=date_cols or [])


def ensure_output_dir() -> None:
    OUT_DIR.mkdir(exist_ok=True)


def preprocess_users() -> tuple[pd.DataFrame, dict[str, int]]:
    users = load_csv(
        "users.csv",
        ["signup_date", "plan_start_date", "activation_date", "churn_date", "last_active_date"],
    ).copy()
    users["is_activated"] = parse_bool(users["is_activated"])
    users["user_signup_in_event_window"] = users["signup_date"].ge(OBS_START)
    users["user_activation_observable"] = users["activation_date"].ge(OBS_START)
    users["user_activation_in_event_window"] = users["activation_date"].between(OBS_START, OBS_END)
    users["has_event_logs_window_overlap"] = users["last_active_date"].ge(OBS_START)
    users["activation_analysis_cohort"] = (
        users["user_signup_in_event_window"] & users["has_event_logs_window_overlap"]
    )
    summary = {
        "rows": int(len(users)),
        "activation_true": int(users["is_activated"].fillna(False).sum()),
        "activation_observable": int(users["user_activation_observable"].fillna(False).sum()),
        "analysis_cohort_users": int(users["activation_analysis_cohort"].sum()),
    }
    return users, summary


def preprocess_event_logs() -> tuple[pd.DataFrame, dict[str, int]]:
    events = load_csv("event_logs.csv", ["event_timestamp"]).copy()
    before = len(events)
    events = events.drop_duplicates().copy()
    after = len(events)
    events["event_date"] = events["event_timestamp"].dt.normalize()
    events["is_2025_event_window"] = events["event_timestamp"].between(OBS_START, OBS_END)
    summary = {
        "rows_before": int(before),
        "rows_after": int(after),
        "duplicates_removed": int(before - after),
        "null_session_id_rows": int(events["session_id"].isna().sum()),
    }
    return events, summary


def preprocess_push_events() -> tuple[pd.DataFrame, dict[str, int]]:
    push = load_csv("push_events.csv", ["sent_at", "opened_at"]).copy()
    push["opened"] = parse_bool(push["opened"])
    push["opened_same_day"] = (
        push["opened_at"].notna()
        & (push["opened_at"].dt.normalize() == push["sent_at"].dt.normalize())
    )
    summary = {
        "rows": int(len(push)),
        "opened_true": int(push["opened"].fillna(False).sum()),
    }
    return push, summary


def preprocess_referral_events() -> tuple[pd.DataFrame, dict[str, int]]:
    referral = load_csv("referral_events.csv", ["referral_date"]).copy()
    summary = {
        "rows": int(len(referral)),
        "converted_rows": int((referral["status"] == "converted").sum()),
        "null_referred_user_id": int(referral["referred_user_id"].isna().sum()),
    }
    return referral, summary


def preprocess_chat_events() -> tuple[pd.DataFrame, dict[str, int]]:
    chat = load_csv("chat_events.csv", ["chat_date"]).copy()
    summary = {
        "rows": int(len(chat)),
        "resolved_rows": int((chat["status"] == "resolved").sum()),
    }
    return chat, summary


def save_df(df: pd.DataFrame, name: str) -> None:
    df.to_csv(OUT_DIR / name, index=False)


def main() -> None:
    ensure_output_dir()

    users, users_summary = preprocess_users()
    events, events_summary = preprocess_event_logs()
    push, push_summary = preprocess_push_events()
    referral, referral_summary = preprocess_referral_events()
    chat, chat_summary = preprocess_chat_events()

    save_df(users, "users_clean.csv")
    save_df(events, "event_logs_clean.csv")
    save_df(push, "push_events_clean.csv")
    save_df(referral, "referral_events_clean.csv")
    save_df(chat, "chat_events_clean.csv")

    report = {
        "observation_window": {
            "start": str(OBS_START.date()),
            "end": str(OBS_END.date()),
        },
        "users": users_summary,
        "event_logs": events_summary,
        "push_events": push_summary,
        "referral_events": referral_summary,
        "chat_events": chat_summary,
    }
    (OUT_DIR / "preprocessing_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
