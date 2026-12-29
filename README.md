# Group Chat Demand Analyzer

A local Python tool that parses exported group chat JSON histories into a **day-of-week × hour-of-day heatmap** of average message frequency, built to identify peak demand windows for student ride-hailing (Grab) without exposing chat data to third-party services.

## Motivation

Driving during dead hours wastes fuel and time. This project was created to measure when student ride requests actually spike in group chats so ride-hailing shifts can be planned around empirical demand rather than guesswork.

## Iterative Design & Evolution

1. **Baseline frequency matrix:** Started with a pivot table counting raw messages per weekday and hour.
2. **Status-reply filtering:** Self-replies and follow-ups such as `"found"` or `"still looking"` inflate request counts without representing new demand. Added case-insensitive, whitespace-normalized text filtering (supporting both plain strings and Telegram rich-text segment lists) to exclude those entries.
3. **Time-normalized averages:** Cumulative hourly totals favor older archives and obscure typical daily pacing. Updated the aggregation to divide each weekday's hourly counts by the full calendar count of that weekday across the export span, displaying average messages per hour (`avg_pivot`).

## Setup & Prerequisites

- Python 3.10+
- Dependencies: `pandas`, `matplotlib`, `seaborn`

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas matplotlib seaborn
```

## Usage

1. Export the chat history: Export the group chat as JSON (for example, Telegram Desktop's `result.json`). Longer export spans produce more stable weekday averages.
2. Place the export in the project directory: Save the file as result.json (or update the `Path(...)` argument in `main()`).
3. Run the script
```bash
python analyze_chat.py
```
4. Interpret the heatmap: Inspect the rendered `YlGnBu` matrix for recurring high-average day/hour cells, and cross-check the printed summary (`Total messages counted`, `Ignored status replies`, and `date span`) to confirm filtering behavior.

## Configuration & Edge Cases

- Ignored phrases: Edit `IGNORED_TEXTS` at the top of the script to add or remove exact normalized status strings.
- Dormant vs. active days: `compute_avg_per_hour()` divides by every occurrence of each weekday across `min(dt)` to `max(dt)`. If your group had long inactive stretches and you prefer averages over only days with at least one message, switch the denominator to unique `(date, day)` counts.