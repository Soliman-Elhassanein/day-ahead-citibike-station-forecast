"""New York calendar features from versioned holiday and school closure dates."""

import csv
from datetime import date, timedelta
from pathlib import Path

CALENDARS = Path(__file__).with_name("calendars")


def read_dates(name):
    with (CALENDARS / f"{name}.csv").open(newline="") as source:
        return list(csv.DictReader(source))


def distances(day, periods):
    until = min((max(0, (start - day).days) for start, end in periods if end >= day), default=None)
    since = min((max(0, (day - end).days) for start, end in periods if start <= day), default=None)
    return until, since


def features(start, end):
    holidays = [(date.fromisoformat(row["date"]),) * 2 for row in read_dates("federal_holidays")]
    groups = {name: [] for name in ("small", "medium", "large")}
    for row in read_dates("school_breaks"):
        first, last = (date.fromisoformat(row[key]) for key in ("start", "end"))
        length = (last - first).days + 1
        group = "small" if length == 1 else "medium" if length <= 3 else "large"
        groups[group].append((first, last))
    summer = [
        (date.fromisoformat(row["start"]), date.fromisoformat(row["end"]))
        for row in read_dates("summer_breaks")
    ]
    for offset in range((end - start).days):
        day = start + timedelta(days=offset)
        until, since = distances(day, holidays)
        row = {
            "forecast_date_ny": day,
            "day_of_week": day.isoweekday(),
            "is_weekend": day.isoweekday() >= 6,
            "month": day.month,
            "is_holiday": until == 0,
            "days_until_next_holiday": until,
            "days_since_previous_holiday": since,
            "is_summer_break": any(first <= day <= last for first, last in summer),
        }
        for name, intervals in groups.items():
            until, since = distances(day, intervals)
            row[f"days_until_next_{name}_break"] = until
            row[f"days_since_previous_{name}_break"] = since
        yield row
