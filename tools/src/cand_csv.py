#csv_report.py
import csv
from collections import defaultdict

def summarize(rows: list[dict[str, str]]) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for row in rows:
        totals[row["category"]] += float(row["amount"])
    return dict(sorted(totals.items()))

if __name__ == "__main__":
    rows = [
        {"category": "food", "amount": "12.50"},
        {"category": "transport", "amount": "3.00"},
        {"category": "food", "amount": "7.50"},
    ]
    for cat, total in summarize(rows).items():
        print(f"{cat}: {total:.2f}")