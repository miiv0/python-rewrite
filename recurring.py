import pandas as pd

PERIOD = {"weekly": 7, "biweekly": 14, "monthly": 30}
NEEDED = {"weekly": 6, "biweekly": 4, "monthly": 3}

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

class FutureEvent():
    def __init__(self, day, date, description, kind, amount):
        self.day = day
        self.date = date
        self.description = description
        self.kind = kind
        self.amount = amount

    def __repr__(self):
        date = self.date.date()
        return f"FutureEvent(description={self.description}, date={date})"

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
    found = []
    for description, kind, group in find_candidates(history):
        gap = group["PostedDate"].diff().dt.days.dropna().median()
        days = group["PostedDate"].dt.day
        if 6 <= gap <= 8:
            cadence = "weekly"
            day = 0
        elif 13 <= gap <= 15:
            cadence = "biweekly"
            day = 0
        elif 27 <= gap <= 34 and days.std(ddof=0) <= 2.5:
            cadence = "monthly"
            day = round(days.median())
        else:
            continue
        if len(group) < NEEDED[cadence]:
            continue
        last_seen = group["PostedDate"].max()
        if (history.last_date - last_seen).days > 1.5 * PERIOD[cadence] + 3:
            continue
        found.append(RecurringItem(description, kind, cadence, PERIOD[cadence], day, group["Amount"].median(), len(group), last_seen))
    return found

def project(items, origin, horizon):
    first = origin + pd.Timedelta(days=1)
    last = origin + pd.Timedelta(days=horizon)
    events = []
    for item in items:
        if item.cadence != "monthly":
            date = item.last_seen + pd.Timedelta(days=item.period_days)
            while date <= last:
                if date >= first:
                    events.append(FutureEvent((date - origin).days - 1, date, item.description, item.kind, item.amount))
                date = date + pd.Timedelta(days=item.period_days)
        else:
            for month in pd.period_range(first, last, freq="M"):
                day = min(item.day_of_month, month.days_in_month)
                date = pd.Timestamp(month.year, month.month, day)
                if item.kind == "income":
                    while date.weekday() >= 5:
                        date = date - pd.Timedelta(days=1)
                if first <= date <= last:
                    events.append(FutureEvent((date - origin).days - 1, date, item.description, item.kind, item.amount))
    return sorted(events, key=lambda e: (e.day, -e.amount))