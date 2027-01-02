import pandas as pd

from ledger import MemberHistory, MemberProfile
from recurring import FutureEvent, RecurringItem, business_month_end, detect, find_candidates, project


def history_from(transactions, account="CHK"):
    rows = pd.DataFrame(transactions, columns=["PostedDate", "Description", "Category", "Amount"])
    rows["PostedDate"] = pd.to_datetime(rows["PostedDate"])
    rows["Account"] = account
    return MemberHistory(MemberProfile("A"), rows)


def every(start, days, times, description, category, amount):
    first = pd.Timestamp(start)
    return [(first + pd.Timedelta(days=days * n), description, category, amount) for n in range(times)]


def test_recurring_item_holds_values():
    item = RecurringItem(
        description="RENT", kind="bill", cadence="monthly", period_days=30,
        day_of_month=1, amount=-1100.0, occurrences=4, last_seen=pd.Timestamp("2026-04-01"),
    )
    assert item.description == "RENT"
    assert item.kind == "bill"
    assert item.cadence == "monthly"
    assert item.period_days == 30
    assert item.day_of_month == 1
    assert item.amount == -1100.0
    assert item.occurrences == 4
    assert item.last_seen == pd.Timestamp("2026-04-01")


def test_recurring_item_repr_shows_description_and_cadence():
    item = RecurringItem("RENT", "bill", "monthly", 30, 1, -1100.0, 4, pd.Timestamp("2026-04-01"))
    assert "RENT" in repr(item)
    assert "monthly" in repr(item)


def test_find_candidates_labels_income_and_bill():
    history = history_from(
        every("2026-01-02", 14, 3, "PAYCHECK", "Income", 1500.00)
        + every("2026-01-05", 7, 3, "KROGER", "Groceries", -40.00)
    )
    found = {description: kind for description, kind, group in find_candidates(history)}
    assert found == {"PAYCHECK": "income", "KROGER": "bill"}


def test_find_candidates_returns_each_group_of_rows():
    history = history_from(every("2026-01-05", 7, 4, "KROGER", "Groceries", -40.00))
    description, kind, group = find_candidates(history)[0]
    assert len(group) == 4
    assert set(group["Description"]) == {"KROGER"}


def test_find_candidates_needs_three_rows():
    history = history_from(every("2026-01-05", 7, 2, "KROGER", "Groceries", -40.00))
    assert find_candidates(history) == []


def test_find_candidates_skips_mixed_signs():
    history = history_from([
        ("2026-01-05", "VENMO", "Transfer", 20.00),
        ("2026-01-12", "VENMO", "Transfer", -15.00),
        ("2026-01-19", "VENMO", "Transfer", 30.00),
    ])
    assert find_candidates(history) == []


def test_find_candidates_skips_fees():
    history = history_from(every("2026-01-05", 7, 3, "OVERDRAFT FEE", "Fee", -35.00))
    assert find_candidates(history) == []


def test_find_candidates_skips_loan_proceeds():
    history = history_from(every("2026-01-05", 30, 3, "LOAN DEPOSIT", "Loan proceeds", 500.00))
    assert find_candidates(history) == []


def test_find_candidates_only_uses_checking():
    history = history_from(every("2026-01-05", 7, 3, "TRANSFER IN", "Transfer", 25.00), account="SAV")
    assert find_candidates(history) == []


def test_detect_monthly_bill():
    history = history_from([
        ("2026-01-01", "RENT", "Housing", -1100.00),
        ("2026-02-01", "RENT", "Housing", -1100.00),
        ("2026-03-01", "RENT", "Housing", -1100.00),
        ("2026-04-01", "RENT", "Housing", -1100.00),
    ])
    [item] = detect(history)
    assert item.description == "RENT"
    assert item.kind == "bill"
    assert item.cadence == "monthly"
    assert item.period_days == 30
    assert item.day_of_month == 1
    assert item.amount == -1100.00
    assert item.occurrences == 4
    assert item.last_seen == pd.Timestamp("2026-04-01")


def test_detect_monthly_uses_typical_day():
    history = history_from([
        ("2026-01-14", "PHONE", "Utilities", -60.00),
        ("2026-02-15", "PHONE", "Utilities", -60.00),
        ("2026-03-15", "PHONE", "Utilities", -60.00),
        ("2026-04-16", "PHONE", "Utilities", -60.00),
        ("2026-05-15", "PHONE", "Utilities", -60.00),
    ])
    [item] = detect(history)
    assert item.cadence == "monthly"
    assert item.day_of_month == 15


def test_detect_biweekly_income():
    history = history_from(every("2026-01-02", 14, 5, "PAYCHECK", "Income", 1500.00))
    [item] = detect(history)
    assert item.kind == "income"
    assert item.cadence == "biweekly"
    assert item.period_days == 14
    assert item.day_of_month == 0
    assert item.amount == 1500.00
    assert item.occurrences == 5


def test_detect_weekly_bill():
    history = history_from(every("2026-01-05", 7, 6, "KROGER", "Groceries", -40.00))
    [item] = detect(history)
    assert item.cadence == "weekly"
    assert item.period_days == 7
    assert item.day_of_month == 0


def test_detect_amount_is_the_median():
    history = history_from([
        ("2026-01-05", "KROGER", "Groceries", -40.00),
        ("2026-01-12", "KROGER", "Groceries", -42.00),
        ("2026-01-19", "KROGER", "Groceries", -90.00),
        ("2026-01-26", "KROGER", "Groceries", -41.00),
        ("2026-02-02", "KROGER", "Groceries", -43.00),
        ("2026-02-09", "KROGER", "Groceries", -39.00),
    ])
    [item] = detect(history)
    assert item.amount == -41.50


def test_detect_weekly_needs_six():
    history = history_from(every("2026-01-05", 7, 5, "KROGER", "Groceries", -40.00))
    assert detect(history) == []


def test_detect_biweekly_needs_four():
    history = history_from(every("2026-01-02", 14, 3, "PAYCHECK", "Income", 1500.00))
    assert detect(history) == []


def test_detect_skips_irregular_gaps():
    history = history_from([
        ("2026-01-01", "AMAZON", "Shopping", -25.00),
        ("2026-01-03", "AMAZON", "Shopping", -25.00),
        ("2026-02-20", "AMAZON", "Shopping", -25.00),
        ("2026-02-23", "AMAZON", "Shopping", -25.00),
        ("2026-04-15", "AMAZON", "Shopping", -25.00),
    ])
    assert detect(history) == []


def test_detect_skips_monthly_with_scattered_days():
    history = history_from([
        ("2026-01-02", "DOCTOR", "Health", -30.00),
        ("2026-02-01", "DOCTOR", "Health", -30.00),
        ("2026-03-08", "DOCTOR", "Health", -30.00),
        ("2026-04-01", "DOCTOR", "Health", -30.00),
        ("2026-05-09", "DOCTOR", "Health", -30.00),
    ])
    assert detect(history) == []


def test_detect_drops_item_that_stopped():
    history = history_from([
        ("2026-01-10", "GYM", "Fitness", -25.00),
        ("2026-02-10", "GYM", "Fitness", -25.00),
        ("2026-03-10", "GYM", "Fitness", -25.00),
        ("2026-06-15", "KROGER", "Groceries", -40.00),
    ])
    assert detect(history) == []


def test_detect_keeps_item_that_is_still_active():
    history = history_from([
        ("2026-01-10", "GYM", "Fitness", -25.00),
        ("2026-02-10", "GYM", "Fitness", -25.00),
        ("2026-03-10", "GYM", "Fitness", -25.00),
        ("2026-04-20", "KROGER", "Groceries", -40.00),
    ])
    [item] = detect(history)
    assert item.description == "GYM"


def test_detect_finds_several_items():
    history = history_from(
        every("2026-01-02", 14, 6, "PAYCHECK", "Income", 1500.00)
        + every("2026-01-05", 7, 11, "KROGER", "Groceries", -40.00)
        + [("2026-01-01", "RENT", "Housing", -1100.00),
           ("2026-02-01", "RENT", "Housing", -1100.00),
           ("2026-03-01", "RENT", "Housing", -1100.00)]
    )
    found = {item.description: item.cadence for item in detect(history)}
    assert found == {"PAYCHECK": "biweekly", "KROGER": "weekly", "RENT": "monthly"}


def item(description, kind, cadence, day_of_month, amount, last_seen):
    period = {"weekly": 7, "biweekly": 14, "monthly": 30}[cadence]
    return RecurringItem(description, kind, cadence, period, day_of_month, amount, 4, pd.Timestamp(last_seen))


def dates(events):
    return [str(event.date.date()) for event in events]


def test_future_event_holds_values():
    event = FutureEvent(day=15, date=pd.Timestamp("2026-05-01"), description="RENT", kind="bill", amount=-1100.0)
    assert event.day == 15
    assert event.date == pd.Timestamp("2026-05-01")
    assert event.description == "RENT"
    assert event.kind == "bill"
    assert event.amount == -1100.0


def test_future_event_repr_shows_description_and_date():
    event = FutureEvent(15, pd.Timestamp("2026-05-01"), "RENT", "bill", -1100.0)
    assert "RENT" in repr(event)
    assert "2026-05-01" in repr(event)


def test_project_nothing_gives_nothing():
    assert project([], pd.Timestamp("2026-04-15"), 30) == []


def test_project_monthly_bill():
    rent = item("RENT", "bill", "monthly", 1, -1100.0, "2026-04-01")
    events = project([rent], pd.Timestamp("2026-04-15"), 60)
    assert dates(events) == ["2026-05-01", "2026-06-01"]
    assert [event.day for event in events] == [15, 46]
    assert events[0].description == "RENT"
    assert events[0].kind == "bill"
    assert events[0].amount == -1100.0


def test_project_monthly_uses_last_day_of_short_month():
    bill = item("CARD", "bill", "monthly", 31, -50.0, "2026-01-31")
    events = project([bill], pd.Timestamp("2026-01-31"), 30)
    assert dates(events) == ["2026-02-28"]


def test_project_monthly_payday_moves_back_off_weekend():
    pay = item("SALARY", "income", "monthly", 15, 3000.0, "2026-01-15")
    events = project([pay], pd.Timestamp("2026-02-01"), 30)
    assert dates(events) == ["2026-02-13"]


def test_project_monthly_bill_stays_on_weekend():
    bill = item("GYM", "bill", "monthly", 15, -25.0, "2026-01-15")
    events = project([bill], pd.Timestamp("2026-02-01"), 30)
    assert dates(events) == ["2026-02-15"]


def test_project_weekly_steps_from_last_seen():
    groceries = item("KROGER", "bill", "weekly", 0, -40.0, "2026-03-02")
    events = project([groceries], pd.Timestamp("2026-03-04"), 14)
    assert dates(events) == ["2026-03-09", "2026-03-16"]


def test_project_biweekly_steps_from_last_seen():
    pay = item("PAYCHECK", "income", "biweekly", 0, 1500.0, "2026-02-27")
    events = project([pay], pd.Timestamp("2026-03-01"), 30)
    assert dates(events) == ["2026-03-13", "2026-03-27"]


def test_project_includes_last_day_but_not_origin():
    groceries = item("KROGER", "bill", "weekly", 0, -40.0, "2026-03-04")
    events = project([groceries], pd.Timestamp("2026-03-04"), 7)
    assert dates(events) == ["2026-03-11"]
    assert events[0].day == 6


def test_project_sorts_by_day_then_income_first():
    rent = item("RENT", "bill", "monthly", 1, -1100.0, "2026-05-01")
    pay = item("SALARY", "income", "monthly", 1, 2000.0, "2026-05-01")
    groceries = item("KROGER", "bill", "weekly", 0, -40.0, "2026-05-26")
    events = project([groceries, rent, pay], pd.Timestamp("2026-05-31"), 7)
    assert [event.description for event in events] == ["SALARY", "RENT", "KROGER"]


def test_recurring_item_last_business_day_defaults_to_false():
    rent = RecurringItem("RENT", "bill", "monthly", 30, 1, -1100.0, 4, pd.Timestamp("2026-04-01"))
    assert rent.last_business_day is False


def test_recurring_item_can_be_last_business_day():
    pay = RecurringItem("GLOBEX", "income", "monthly", 30, 31, 5200.0, 4, pd.Timestamp("2026-04-30"), True)
    assert pay.last_business_day is True


def test_business_month_end_on_a_weekday():
    assert business_month_end(pd.Timestamp("2026-03-10")) == pd.Timestamp("2026-03-31")


def test_business_month_end_moves_back_off_weekend():
    assert business_month_end(pd.Timestamp("2026-01-10")) == pd.Timestamp("2026-01-30")
    assert business_month_end(pd.Timestamp("2026-05-02")) == pd.Timestamp("2026-05-29")


def test_detect_payroll_on_last_business_day():
    history = history_from([
        ("2026-01-30", "GLOBEX PAYROLL", "Income", 5200.00),
        ("2026-02-27", "GLOBEX PAYROLL", "Income", 5200.00),
        ("2026-03-31", "GLOBEX PAYROLL", "Income", 5200.00),
        ("2026-04-30", "GLOBEX PAYROLL", "Income", 5200.00),
    ])
    [item] = detect(history)
    assert item.cadence == "monthly"
    assert item.day_of_month == 31
    assert item.last_business_day is True


def test_detect_month_end_bill_is_not_last_business_day():
    history = history_from([
        ("2026-01-30", "CARD PAYMENT", "Bills", -200.00),
        ("2026-02-27", "CARD PAYMENT", "Bills", -200.00),
        ("2026-03-31", "CARD PAYMENT", "Bills", -200.00),
        ("2026-04-30", "CARD PAYMENT", "Bills", -200.00),
    ])
    [item] = detect(history)
    assert item.cadence == "monthly"
    assert item.day_of_month == 30
    assert item.last_business_day is False


def test_project_last_business_day_payroll():
    pay = RecurringItem("GLOBEX", "income", "monthly", 30, 31, 5200.0, 4, pd.Timestamp("2026-04-30"), True)
    events = project([pay], pd.Timestamp("2026-04-15"), 60)
    assert dates(events) == ["2026-04-30", "2026-05-29"]
    assert [event.day for event in events] == [14, 43]


def test_detect_twice_monthly_pay():
    history = history_from([
        ("2026-01-01", "SALARY", "Income", 2000.00), ("2026-01-15", "SALARY", "Income", 2000.00),
        ("2026-02-01", "SALARY", "Income", 2000.00), ("2026-02-15", "SALARY", "Income", 2000.00),
        ("2026-03-01", "SALARY", "Income", 2000.00), ("2026-03-15", "SALARY", "Income", 2000.00),
        ("2026-04-01", "SALARY", "Income", 2000.00), ("2026-04-15", "SALARY", "Income", 2000.00),
    ])
    items = detect(history)
    assert [item.description for item in items] == ["SALARY", "SALARY"]
    assert [item.cadence for item in items] == ["monthly", "monthly"]
    assert [item.day_of_month for item in items] == [1, 15]
    assert [item.occurrences for item in items] == [8, 8]


def test_detect_twice_monthly_uses_typical_days():
    history = history_from([
        ("2026-01-14", "PAY", "Income", 1800.00), ("2026-01-30", "PAY", "Income", 1800.00),
        ("2026-02-15", "PAY", "Income", 1800.00), ("2026-02-27", "PAY", "Income", 1800.00),
        ("2026-03-16", "PAY", "Income", 1800.00), ("2026-03-31", "PAY", "Income", 1800.00),
        ("2026-04-15", "PAY", "Income", 1800.00), ("2026-04-30", "PAY", "Income", 1800.00),
    ])
    assert [item.day_of_month for item in detect(history)] == [15, 30]


def test_detect_twice_monthly_needs_steady_days():
    history = history_from([
        ("2026-01-01", "SIDE GIG", "Income", 300.00), ("2026-01-15", "SIDE GIG", "Income", 300.00),
        ("2026-02-08", "SIDE GIG", "Income", 300.00), ("2026-02-20", "SIDE GIG", "Income", 300.00),
        ("2026-03-01", "SIDE GIG", "Income", 300.00), ("2026-03-15", "SIDE GIG", "Income", 300.00),
        ("2026-04-10", "SIDE GIG", "Income", 300.00), ("2026-04-25", "SIDE GIG", "Income", 300.00),
    ])
    [item] = detect(history)
    assert item.cadence == "biweekly"


def test_project_weekly_item_last_seen_long_ago():
    groceries = item("KROGER", "bill", "weekly", 0, -40.0, "2026-01-05")
    events = project([groceries], pd.Timestamp("2026-03-04"), 14)
    assert dates(events) == ["2026-03-09", "2026-03-16"]
