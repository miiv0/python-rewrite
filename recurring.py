import pandas as pd

from ledger import MemberHistory

class RecurringItem():
    def __init__(self, description, kind, cadence, period_days, day_of_month, amount, occurrences, last_seen):
        self.description = description
        self.kind = kind
        self.cadence = cadence
        self.period_days = period_days
        self.day_of_month = day_of_month
        self.amount = amount
        self.occurrences = occurrences
        self.last_seen = last_seen

    def __repr__(self):
        return f"RecurringItem(description={self.description}, cadence={self.cadence})"

def find_candidates(history):
    rows = history.rows[history.rows["Account"] == "CHK"]
    rows = rows[~rows["Category"].isin(["Fee", "Loan proceeds"])]
    candidates = []
    for description, group in rows.groupby("Description"):
        if len(group) < 3:
            continue
        if (group["Amount"] > 0).all():
            kind = "income"
        elif (group["Amount"] < 0).all():
            kind = "bill"
        else:
            continue
        candidates.append(( description, kind, group ))
    return candidates

def detect(history):
    pass

