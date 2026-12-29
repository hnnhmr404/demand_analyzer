import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def load_telegram_messages(json_path: Path) -> pd.DataFrame:
    with json_path.open("r", encoding="utf-8") as f:
        payload: dict[str, Any] = json.load(f)

    rows: list[dict[str, Any]] = []
    for msg in payload.get("messages", []):
        # Exclude service events (joins, pins, call logs, etc.)
        if msg.get("type") != "message":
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
        raise ValueError("No 'message' entries found in JSON.")

    df["day"] = df["dt"].dt.day_name()
    df["hour"] = df["dt"].dt.hour
    df["date"] = df["dt"].dt.date
    return df


def plot_activity_heatmap(df: pd.DataFrame) -> None:
    day_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    pivot = df.pivot_table(index="day", columns="hour", aggfunc="size", fill_value=0)
    pivot = pivot.reindex(index=day_order, columns=range(24), fill_value=0)

    plt.figure(figsize=(15, 5))
    sns.heatmap(
        pivot,
        cmap="YlGnBu",
        linewidths=0.5,
        annot=True,
        fmt="d",
        cbar_kws={"label": "Messages"},
    )
    plt.title("Group Chat Activity by Day and Hour (JSON)")
    plt.xlabel("Hour of Day (24h)")
    plt.ylabel("Day of Week")
    plt.tight_layout()
    plt.show()


def main() -> None:
    df = load_telegram_messages(Path("result.json"))

    print(f"Total messages: {len(df)}")
    print(f"Date range: {df['date'].min()} -> {df['date'].max()}")
    plot_activity_heatmap(df)


if __name__ == "__main__":
    main()
