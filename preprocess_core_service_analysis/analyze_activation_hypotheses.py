from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(r"C:\Users\mg441\pda_project")
PROCESSED_DIR = ROOT / "processed"
OUTPUT_DIR = ROOT / "analysis_outputs"
OBS_START = pd.Timestamp("2025-01-06")
PRE_ACTIVATION_DAYS = 7
BEHAVIOR_WINDOW_DAYS = 14
RETENTION_WEEKS = 8


def ensure_output_dir() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    users = pd.read_csv(
        PROCESSED_DIR / "users_clean.csv",
        parse_dates=[
            "signup_date",
            "plan_start_date",
            "activation_date",
            "churn_date",
            "last_active_date",
        ],
    )
    events = pd.read_csv(
        PROCESSED_DIR / "event_logs_clean.csv",
        parse_dates=["event_timestamp", "event_date"],
    )
    push = pd.read_csv(
        PROCESSED_DIR / "push_events_clean.csv",
        parse_dates=["sent_at", "opened_at"],
    )
    referral = pd.read_csv(
        PROCESSED_DIR / "referral_events_clean.csv",
        parse_dates=["referral_date"],
    )
    chat = pd.read_csv(
        PROCESSED_DIR / "chat_events_clean.csv",
        parse_dates=["chat_date"],
    )
    users["is_activated"] = (
        users["is_activated"].astype(str).str.lower().map({"true": True, "false": False})
    )
    push["opened"] = push["opened"].astype(str).str.lower().map({"true": True, "false": False})
    return users, events, push, referral, chat


def build_push_reengagement(push: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    opened = push.loc[push["opened"] == True, ["user_id", "opened_at"]].dropna().copy()
    sessions = sessions[["user_id", "event_timestamp"]].dropna().copy()

    merged_parts: list[pd.DataFrame] = []
    for user_id, opened_group in opened.groupby("user_id", sort=False):
        session_group = sessions.loc[sessions["user_id"] == user_id, ["event_timestamp"]].sort_values(
            "event_timestamp"
        )
        opened_group = opened_group.sort_values("opened_at").copy()
        if session_group.empty:
            opened_group["event_timestamp"] = pd.NaT
            merged_parts.append(opened_group)
            continue

        merged_parts.append(
            pd.merge_asof(
                opened_group,
                session_group,
                left_on="opened_at",
                right_on="event_timestamp",
                direction="forward",
                allow_exact_matches=False,
            )
        )

    merged = pd.concat(merged_parts, ignore_index=True)
    merged["hours_to_session"] = (
        (merged["event_timestamp"] - merged["opened_at"]).dt.total_seconds() / 3600
    )
    merged["reengaged_within_24h"] = merged["hours_to_session"].between(0, 24, inclusive="both")
    return merged.rename(columns={"event_timestamp": "next_session_at"})


def summarize_pre_activation(
    users: pd.DataFrame,
    events: pd.DataFrame,
    referral: pd.DataFrame,
    chat: pd.DataFrame,
    push_reengagement: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    activated = users.loc[
        (users["user_activation_observable"].astype(str).str.lower() == "true")
        & (users["is_activated"] == True)
        & users["activation_date"].notna(),
        ["user_id", "activation_date", "signup_date", "acquisition_source", "device_type"],
    ].copy()
    activated["window_start"] = activated["activation_date"] - pd.Timedelta(days=PRE_ACTIVATION_DAYS)

    quiz = events.loc[events["event_name"] == "quiz_submitted", ["user_id", "event_timestamp"]].copy()
    quiz = activated.merge(quiz, on="user_id", how="left")
    quiz["in_window"] = quiz["event_timestamp"].between(quiz["window_start"], quiz["activation_date"])
    quiz_summary = (
        quiz.groupby("user_id", as_index=False)["in_window"]
        .sum()
        .rename(columns={"in_window": "quiz_events_pre_activation_7d"})
    )

    referral_win = activated.merge(
        referral[["referrer_user_id", "referral_date"]],
        left_on="user_id",
        right_on="referrer_user_id",
        how="left",
    )
    referral_win["in_window"] = referral_win["referral_date"].between(
        referral_win["window_start"], referral_win["activation_date"]
    )
    referral_summary = (
        referral_win.groupby("user_id", as_index=False)["in_window"]
        .sum()
        .rename(columns={"in_window": "referral_events_pre_activation_7d"})
    )

    chat_win = activated.merge(chat[["user_id", "chat_date"]], on="user_id", how="left")
    chat_win["in_window"] = chat_win["chat_date"].between(
        chat_win["window_start"], chat_win["activation_date"]
    )
    chat_summary = (
        chat_win.groupby("user_id", as_index=False)["in_window"]
        .sum()
        .rename(columns={"in_window": "chat_events_pre_activation_7d"})
    )

    push_win = activated.merge(
        push_reengagement[["user_id", "opened_at", "reengaged_within_24h"]],
        on="user_id",
        how="left",
    )
    push_win["opened_in_window"] = push_win["opened_at"].between(
        push_win["window_start"], push_win["activation_date"]
    )
    push_win["reengaged_in_window"] = (
        push_win["opened_in_window"] & push_win["reengaged_within_24h"].fillna(False)
    )
    push_summary = push_win.groupby("user_id", as_index=False).agg(
        push_opened_pre_activation_7d=("opened_in_window", "sum"),
        push_reengaged_pre_activation_7d=("reengaged_in_window", "sum"),
    )

    user_level = (
        activated.merge(quiz_summary, on="user_id", how="left")
        .merge(referral_summary, on="user_id", how="left")
        .merge(chat_summary, on="user_id", how="left")
        .merge(push_summary, on="user_id", how="left")
        .fillna(0)
    )
    user_level["advocacy_support_events_pre_activation_7d"] = (
        user_level["referral_events_pre_activation_7d"] + user_level["chat_events_pre_activation_7d"]
    )

    result = pd.DataFrame(
        {
            "hypothesis": [
                "H1_Quiz",
                "H2_Advocacy_Support",
                "H3_Push_Reengagement",
            ],
            "activated_users_observed": [len(user_level)] * 3,
            "users_with_behavior": [
                int((user_level["quiz_events_pre_activation_7d"] > 0).sum()),
                int((user_level["advocacy_support_events_pre_activation_7d"] > 0).sum()),
                int((user_level["push_reengaged_pre_activation_7d"] > 0).sum()),
            ],
            "share_of_activated_users": [
                round((user_level["quiz_events_pre_activation_7d"] > 0).mean(), 4),
                round((user_level["advocacy_support_events_pre_activation_7d"] > 0).mean(), 4),
                round((user_level["push_reengaged_pre_activation_7d"] > 0).mean(), 4),
            ],
            "avg_events_per_activated_user": [
                round(user_level["quiz_events_pre_activation_7d"].mean(), 4),
                round(user_level["advocacy_support_events_pre_activation_7d"].mean(), 4),
                round(user_level["push_reengaged_pre_activation_7d"].mean(), 4),
            ],
            "median_events_per_activated_user": [
                float(user_level["quiz_events_pre_activation_7d"].median()),
                float(user_level["advocacy_support_events_pre_activation_7d"].median()),
                float(user_level["push_reengaged_pre_activation_7d"].median()),
            ],
        }
    )
    return result, user_level


def build_behavior_flags(
    users: pd.DataFrame,
    events: pd.DataFrame,
    referral: pd.DataFrame,
    chat: pd.DataFrame,
    push_reengagement: pd.DataFrame,
) -> pd.DataFrame:
    cohort = users.loc[users["activation_analysis_cohort"].astype(str).str.lower() == "true"].copy()
    cohort = cohort[
        ["user_id", "signup_date", "activation_date", "is_activated", "last_active_date", "state"]
    ].copy()
    cohort["behavior_window_end"] = cohort["signup_date"] + pd.Timedelta(days=BEHAVIOR_WINDOW_DAYS)

    sessions = events.loc[events["event_name"] == "session_started", ["user_id", "event_timestamp"]].copy()
    sessions = cohort[["user_id", "signup_date"]].merge(sessions, on="user_id", how="left")
    sessions["week_number"] = (
        (sessions["event_timestamp"] - sessions["signup_date"]).dt.days // 7
    )
    sessions = sessions.loc[sessions["week_number"].between(0, RETENTION_WEEKS - 1, inclusive="both")]

    quiz = events.loc[events["event_name"] == "quiz_submitted", ["user_id", "event_timestamp"]].copy()
    quiz = cohort[["user_id", "signup_date", "behavior_window_end"]].merge(quiz, on="user_id", how="left")
    quiz_flag = (
        quiz["event_timestamp"].between(quiz["signup_date"], quiz["behavior_window_end"])
        .groupby(quiz["user_id"])
        .max()
        .rename("h1_quiz_behavior")
    )

    referral_flag_df = cohort[["user_id", "signup_date", "behavior_window_end"]].merge(
        referral[["referrer_user_id", "referral_date"]],
        left_on="user_id",
        right_on="referrer_user_id",
        how="left",
    )
    referral_flag = (
        referral_flag_df["referral_date"]
        .between(referral_flag_df["signup_date"], referral_flag_df["behavior_window_end"])
        .groupby(referral_flag_df["user_id"])
        .max()
    )

    chat_flag_df = cohort[["user_id", "signup_date", "behavior_window_end"]].merge(
        chat[["user_id", "chat_date"]],
        on="user_id",
        how="left",
    )
    chat_flag = (
        chat_flag_df["chat_date"]
        .between(chat_flag_df["signup_date"], chat_flag_df["behavior_window_end"])
        .groupby(chat_flag_df["user_id"])
        .max()
    )

    push_flag_df = cohort[["user_id", "signup_date", "behavior_window_end"]].merge(
        push_reengagement[["user_id", "opened_at", "reengaged_within_24h"]],
        on="user_id",
        how="left",
    )
    push_flag = (
        (
            push_flag_df["opened_at"].between(
                push_flag_df["signup_date"], push_flag_df["behavior_window_end"]
            )
            & push_flag_df["reengaged_within_24h"].fillna(False)
        )
        .groupby(push_flag_df["user_id"])
        .max()
        .rename("h3_push_reengagement_behavior")
    )

    flags = cohort.merge(quiz_flag, on="user_id", how="left")
    flags["h1_quiz_behavior"] = flags["h1_quiz_behavior"].fillna(False)
    flags["h2_advocacy_support_behavior"] = (
        referral_flag.fillna(False).reindex(flags["user_id"]).values
        | chat_flag.fillna(False).reindex(flags["user_id"]).values
    )
    flags["h3_push_reengagement_behavior"] = (
        push_flag.reindex(flags["user_id"]).fillna(False).values
    )

    activation_rate = {}
    for col in [
        "h1_quiz_behavior",
        "h2_advocacy_support_behavior",
        "h3_push_reengagement_behavior",
    ]:
        grouped = (
            flags.groupby(col)["is_activated"]
            .agg(["count", "mean"])
            .reset_index()
            .rename(columns={col: "has_behavior", "count": "users", "mean": "activation_rate"})
        )
        grouped["hypothesis"] = col
        activation_rate[col] = grouped

    activation_summary = pd.concat(activation_rate.values(), ignore_index=True)

    return flags, sessions, activation_summary


def compute_retention(flags: pd.DataFrame, sessions: pd.DataFrame, max_event_ts: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    hypotheses = {
        "H1_Quiz": "h1_quiz_behavior",
        "H2_Advocacy_Support": "h2_advocacy_support_behavior",
        "H3_Push_Reengagement": "h3_push_reengagement_behavior",
    }

    active_user_weeks = (
        sessions[["user_id", "week_number"]]
        .dropna()
        .drop_duplicates()
        .assign(active=True)
    )

    for label, col in hypotheses.items():
        behavior_users = flags.loc[flags[col] == True, ["user_id", "signup_date"]].copy()
        for week in range(RETENTION_WEEKS):
            eligible_cutoff = max_event_ts.normalize() - pd.Timedelta(days=7 * week)
            eligible = behavior_users.loc[behavior_users["signup_date"] <= eligible_cutoff].copy()
            denom = len(eligible)
            if denom == 0:
                retention_rate = None
                active_users = 0
            else:
                active = eligible.merge(
                    active_user_weeks.loc[active_user_weeks["week_number"] == week, ["user_id", "active"]],
                    on="user_id",
                    how="left",
                )
                active_users = int(active["active"].fillna(False).sum())
                retention_rate = round(active_users / denom, 4)

            rows.append(
                {
                    "hypothesis": label,
                    "week_number": week,
                    "eligible_users": denom,
                    "active_users": active_users,
                    "retention_rate": retention_rate,
                }
            )

    retention = pd.DataFrame(rows)
    pivot = retention.pivot(index="week_number", columns="hypothesis", values="retention_rate").reset_index()

    summary = (
        retention.groupby("hypothesis", as_index=False)
        .agg(
            week0_retention=("retention_rate", lambda s: s.iloc[0]),
            week1_retention=("retention_rate", lambda s: s.iloc[1]),
            week4_retention=("retention_rate", lambda s: s.iloc[4]),
            week7_retention=("retention_rate", lambda s: s.iloc[7]),
            mean_retention=("retention_rate", "mean"),
        )
        .sort_values(["week7_retention", "mean_retention"], ascending=False)
    )
    return retention, summary


def add_behavior_sizes(flags: pd.DataFrame, summary: pd.DataFrame) -> pd.DataFrame:
    sizes = pd.DataFrame(
        {
            "hypothesis": ["H1_Quiz", "H2_Advocacy_Support", "H3_Push_Reengagement"],
            "behavior_users": [
                int(flags["h1_quiz_behavior"].sum()),
                int(flags["h2_advocacy_support_behavior"].sum()),
                int(flags["h3_push_reengagement_behavior"].sum()),
            ],
            "behavior_share_in_cohort": [
                round(flags["h1_quiz_behavior"].mean(), 4),
                round(flags["h2_advocacy_support_behavior"].mean(), 4),
                round(flags["h3_push_reengagement_behavior"].mean(), 4),
            ],
            "activation_rate_among_behavior_users": [
                round(flags.loc[flags["h1_quiz_behavior"], "is_activated"].mean(), 4),
                round(flags.loc[flags["h2_advocacy_support_behavior"], "is_activated"].mean(), 4),
                round(flags.loc[flags["h3_push_reengagement_behavior"], "is_activated"].mean(), 4),
            ],
        }
    )
    return summary.merge(sizes, on="hypothesis", how="left")


def save_plot(retention: pd.DataFrame) -> None:
    plt.figure(figsize=(9, 5))
    for hypothesis, group in retention.groupby("hypothesis"):
        plt.plot(group["week_number"], group["retention_rate"], marker="o", label=hypothesis)
    plt.title("Weekly Retention by Hypothesis Behavior Group")
    plt.xlabel("Weeks Since Signup")
    plt.ylabel("Retention Rate")
    plt.ylim(0, 1)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "hypothesis_retention.png", dpi=150)
    plt.close()


def main() -> None:
    ensure_output_dir()
    users, events, push, referral, chat = load_data()

    sessions = events.loc[events["event_name"] == "session_started", ["user_id", "event_timestamp"]].copy()
    push_reengagement = build_push_reengagement(push, sessions)

    pre_activation_summary, pre_activation_user_level = summarize_pre_activation(
        users, events, referral, chat, push_reengagement
    )
    flags, retention_sessions, activation_summary = build_behavior_flags(
        users, events, referral, chat, push_reengagement
    )
    retention, retention_summary = compute_retention(
        flags, retention_sessions, events["event_timestamp"].max()
    )
    retention_summary = add_behavior_sizes(flags, retention_summary)

    pre_activation_summary.to_csv(OUTPUT_DIR / "hypothesis_pre_activation_summary.csv", index=False)
    pre_activation_user_level.to_csv(OUTPUT_DIR / "hypothesis_pre_activation_user_level.csv", index=False)
    activation_summary.to_csv(OUTPUT_DIR / "hypothesis_activation_rate_by_behavior.csv", index=False)
    retention.to_csv(OUTPUT_DIR / "hypothesis_retention_by_week.csv", index=False)
    retention_summary.to_csv(OUTPUT_DIR / "hypothesis_retention_summary.csv", index=False)
    save_plot(retention)

    print("\n[Pre-Activation Summary]")
    print(pre_activation_summary.to_string(index=False))
    print("\n[Activation Rate By Behavior]")
    print(activation_summary.to_string(index=False))
    print("\n[Retention Summary]")
    print(retention_summary.to_string(index=False))


if __name__ == "__main__":
    main()
