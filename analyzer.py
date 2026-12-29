import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

IGNORED_TEXTS: frozenset[str] = frozenset({"found", "still looking"})
DAY_ORDER: list[str] = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def extract_plain_text(raw_text: Any) -> str:
    """Flatten Telegram JSON text (string or rich-text segment list) into one string."""
    if isinstance(raw_text, str):
        return raw_text
    if isinstance(raw_text, list):
        parts: list[str] = []
        for item in raw_text:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                parts.append(str(item.get("text", "")))
        return "".join(parts)
    return ""


def is_ignored_message(raw_text: Any) -> bool:
    normalized = " ".join(extract_plain_text(raw_text).lower().split())
    return normalized in IGNORED_TEXTS


def load_telegram_messages(json_path: Path) -> pd.DataFrame:
    with json_path.open("r", encoding="utf-8") as f:
        payload: dict[str, Any] = json.load(f)

    rows: list[dict[str, Any]] = []
    skipped_ignored = 0

    for msg in payload.get("messages", []):
        if msg.get("type") != "message":
            continue
        if is_ignored_message(msg.get("text")):
            skipped_ignored += 1
            continue
        date_str = msg.get("date")
        if not date_str:
            continue
        rows.append(
            {
                "dt": pd.to_datetime(date_str),
                "sender": msg.get("from") or "Unknown",
            }
        )

    df = pd.DataFrame(rows)
    if df.empty:
        raise ValueError("No 'message' entries left after filtering.")

    df["day"] = df["dt"].dt.day_name()
    df["hour"] = df["dt"].dt.hour
    df["date"] = df["dt"].dt.date
    df.attrs["skipped_ignored"] = skipped_ignored
    return df


def compute_avg_per_hour(df: pd.DataFrame) -> pd.DataFrame:
    """Return average messages per hour for each day-of-week x hour-of-day cell."""
    counts = df.pivot_table(index="day", columns="hour", aggfunc="size", fill_value=0)
    counts = counts.reindex(index=DAY_ORDER, columns=range(24), fill_value=0)

    # Full calendar span ensures quiet/empty weekdays are not excluded from averages.
    full_dates = pd.date_range(df["dt"].min().normalize(), df["dt"].max().normalize(), freq="D")
    weekday_occurrence_counts = (
        pd.Series(full_dates).dt.day_name().value_counts().reindex(DAY_ORDER, fill_value=1)
    )

    return counts.div(weekday_occurrence_counts, axis=0)


def plot_avg_activity_heatmap(avg_pivot: pd.DataFrame) -> None:
    plt.figure(figsize=(15, 5))
    sns.heatmap(
        avg_pivot,
        cmap="YlGnBu",
        linewidths=0.5,
        annot=True,
        fmt=".1f",
        cbar_kws={"label": "Avg messages / hour"},
    )
    plt.title("Average Messages per Hour by Day (JSON, Filtered)")
    plt.xlabel("Hour of Day (24h)")
    plt.ylabel("Day of Week")
    plt.tight_layout()
    plt.show()


def main() -> None:
    df = load_telegram_messages(Path("result.json"))
    avg_pivot = compute_avg_per_hour(df)

    span_days = (df["dt"].max().normalize() - df["dt"].min().normalize()).days + 1
    print(f"Total messages counted: {len(df)} across {span_days} calendar days")
    print(f"Ignored status replies: {df.attrs.get('skipped_ignored', 0)}")
    print(f"Date range: {df['date'].min()} -> {df['date'].max()}")

    avg_pivot = compute_avg_per_hour(df)
    plot_avg_activity_heatmap(avg_pivot)


if __name__ == "__main__":
    main()
