import pandas as pd

PERIOD = {"weekly": 7, "biweekly": 14, "monthly": 30}
NEEDED = {"weekly": 6, "biweekly": 4, "monthly": 3}

class RecurringItem():
    def __init__(self, description, kind, cadence, period_days, day_of_month, amount, occurrences, last_seen, last_business_day=False):
        self.description = description
        self.kind = kind
        self.cadence = cadence
        self.period_days = period_days
        self.day_of_month = day_of_month
        self.amount = amount
        self.occurrences = occurrences
        self.last_seen = last_seen
        self.last_business_day = last_business_day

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

def business_month_end(ts):
    last_day = ts.replace(day=ts.days_in_month)
    while last_day.weekday() >= 5:
        last_day = last_day - pd.Timedelta(days=1)
    return last_day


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

def twice_monthly_days(group):
    months = group["PostedDate"].dt.to_period("M")
    rows_per_month = months.value_counts()
    pair_months = rows_per_month[rows_per_month == 2].index
    if len(pair_months) < 3 or len(pair_months) < 0.8 * len(rows_per_month):
        return None
    pairs = group[months.isin(pair_months)].sort_values("PostedDate")
    rank = pairs.groupby(pairs["PostedDate"].dt.to_period("M")).cumcount()
    days = pairs["PostedDate"].dt.day
    first_days = days[rank == 0]
    second_days = days[rank == 1]
    if first_days.std(ddof=0) > 2.5 or second_days.std(ddof=0) > 2.5:
        return None
    return round(first_days.median()), round(second_days.median())


def is_active(history, last_seen, cadence):
    return (history.last_date - last_seen).days <= 1.5 * PERIOD[cadence] + 3


def detect(history):
    found = []
    for description, kind, group in find_candidates(history):
        last_seen = group["PostedDate"].max()
        amount = group["Amount"].median()
        twice = twice_monthly_days(group)
        if twice:
            if len(group) >= 6 and is_active(history, last_seen, "monthly"):
                for day in twice:
                    found.append(RecurringItem(description, kind, "monthly", PERIOD["monthly"], day, amount, len(group), last_seen))
            continue
        gap = group["PostedDate"].diff().dt.days.dropna().median()
        days = group["PostedDate"].dt.day
        lbd = False
        if 6 <= gap <= 8:
            cadence = "weekly"
            day = 0
        elif 13 <= gap <= 15:
            cadence = "biweekly"
            day = 0
        elif (kind == "income" and group["Category"].iloc[0] == "Income" and 27 <= gap <= 34
              and all(d == business_month_end(d) for d in group["PostedDate"])):
            cadence = "monthly"
            day = 31
            lbd = True
        elif 27 <= gap <= 34 and days.std(ddof=0) <= 2.5:
            cadence = "monthly"
            day = round(days.median())
        else:
            continue
        if len(group) < NEEDED[cadence]:
            continue
        if not is_active(history, last_seen, cadence):
            continue
        found.append(RecurringItem(description, kind, cadence, PERIOD[cadence], day, amount, len(group), last_seen, lbd))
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