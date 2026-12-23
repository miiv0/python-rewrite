import pandas as pd

from ledger import MemberHistory, MemberProfile
from recurring import RecurringItem, detect, find_candidates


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
