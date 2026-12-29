import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

IGNORED_TEXTS: frozenset[str] = frozenset({"found", "still looking"})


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
    plt.title("Group Chat Activity by Day and Hour (JSON, Filtered)")
    plt.xlabel("Hour of Day (24h)")
    plt.ylabel("Day of Week")
    plt.tight_layout()
    plt.show()


def main() -> None:
    df = load_telegram_messages(Path("result.json"))

    print(f"Total messages counted: {len(df)}")
    print(f"Ignored status replies: {df.attrs.get('skipped_ignored', 0)}")
    print(f"Date range: {df['date'].min()} -> {df['date'].max()}")
    print("\nTop 5 senders:")
    print(df["sender"].value_counts().head(5).to_string())

    plot_activity_heatmap(df)


if __name__ == "__main__":
    main()
