import pandas as pd

from everyday import EverydaySeries, everyday_rows, healthy_series, posted_series
from ledger import MemberHistory, MemberProfile
from recurring import RecurringItem


def history_from(transactions):
    rows = pd.DataFrame(
        transactions,
        columns=["PostedDate", "Description", "Category", "Account", "Amount", "RunningBalance"],
    )
    rows["PostedDate"] = pd.to_datetime(rows["PostedDate"])
    return MemberHistory(MemberProfile("A"), rows)


def sample_history():
    return history_from([
        ("2026-01-01", "KROGER", "Groceries", "CHK", -40.00, 460.00),
        ("2026-01-01", "PAYCHECK", "Income", "CHK", 1500.00, 1960.00),
        ("2026-01-02", "OVERDRAFT FEE", "Fee", "CHK", -35.00, 1925.00),
        ("2026-01-02", "TO SAVINGS", "Transfer", "CHK", -100.00, 1825.00),
        ("2026-01-02", "INTEREST", "Interest", "SAV", -1.00, 499.00),
        ("2026-01-03", "NETFLIX", "Subscriptions", "CHK", -15.49, 1809.51),
        ("2026-01-03", "SHELL OIL", "Gas", "CHK", -35.50, 1774.01),
        ("2026-01-03", "KROGER", "Groceries", "CHK", -12.25, 1761.76),
        ("2026-01-05", "CHIPOTLE", "Dining", "CHK", -13.00, 1748.76),
    ])


def netflix():
    return RecurringItem("NETFLIX", "bill", "monthly", 30, 3, -15.49, 4, pd.Timestamp("2026-01-03"))


def test_everyday_rows_keeps_checking_spending():
    rows = everyday_rows(sample_history(), [netflix()])
    assert list(rows["Description"]) == ["KROGER", "SHELL OIL", "KROGER", "CHIPOTLE"]


def test_everyday_rows_drops_income():
    rows = everyday_rows(sample_history(), [])
    assert "PAYCHECK" not in set(rows["Description"])


def test_everyday_rows_drops_fees_and_transfers():
    rows = everyday_rows(sample_history(), [])
    assert "OVERDRAFT FEE" not in set(rows["Description"])
    assert "TO SAVINGS" not in set(rows["Description"])


def test_everyday_rows_drops_savings():
    rows = everyday_rows(sample_history(), [])
    assert set(rows["Account"]) == {"CHK"}


def test_everyday_rows_drops_recurring_bills():
    with_netflix = everyday_rows(sample_history(), [])
    without_netflix = everyday_rows(sample_history(), [netflix()])
    assert "NETFLIX" in set(with_netflix["Description"])
    assert "NETFLIX" not in set(without_netflix["Description"])


def test_posted_series_sums_each_day_as_positive_spend():
    history = sample_history()
    posted = posted_series(history, everyday_rows(history, [netflix()]))
    assert posted[pd.Timestamp("2026-01-01")] == 40.00
    assert posted[pd.Timestamp("2026-01-03")] == 47.75
    assert posted[pd.Timestamp("2026-01-05")] == 13.00


def test_posted_series_has_every_day_with_zeros():
    history = sample_history()
    posted = posted_series(history, everyday_rows(history, [netflix()]))
    assert list(posted.index) == list(pd.date_range("2026-01-01", "2026-01-05"))
    assert posted[pd.Timestamp("2026-01-02")] == 0.0
    assert posted[pd.Timestamp("2026-01-04")] == 0.0


def test_everyday_series_holds_posted():
    posted = pd.Series([10.0, 20.0], index=pd.date_range("2026-01-01", periods=2))
    series = EverydaySeries(posted)
    assert series.posted is posted


def test_everyday_series_length_is_days():
    posted = pd.Series([10.0, 20.0, 0.0], index=pd.date_range("2026-01-01", periods=3))
    assert len(EverydaySeries(posted)) == 3


def test_trailing_mean_uses_last_days():
    posted = pd.Series([100.0, 10.0, 20.0, 30.0], index=pd.date_range("2026-01-01", periods=4))
    assert EverydaySeries(posted).trailing_mean(3) == 20.0


def test_trailing_mean_longer_than_series_uses_all():
    posted = pd.Series([10.0, 30.0], index=pd.date_range("2026-01-01", periods=2))
    assert EverydaySeries(posted).trailing_mean(90) == 20.0


def test_trailing_mean_of_empty_series_is_zero():
    posted = pd.Series([], dtype=float)
    assert EverydaySeries(posted).trailing_mean(30) == 0.0


def test_healthy_series_uses_start_of_day_balance():
    history = history_from([
        ("2026-01-01", "KROGER", "Groceries", "CHK", -20.00, 480.00),
        ("2026-01-01", "SHELL OIL", "Gas", "CHK", -30.00, 450.00),
        ("2026-01-02", "RENT", "Housing", "CHK", -370.00, 80.00),
        ("2026-01-04", "PAYCHECK", "Income", "CHK", 1000.00, 1080.00),
        ("2026-01-05", "CHIPOTLE", "Dining", "CHK", -10.00, 1070.00),
    ])
    healthy = healthy_series(history)
    assert list(healthy.index) == list(pd.date_range("2026-01-01", "2026-01-05"))
    assert list(healthy) == [True, True, False, False, True]


def test_healthy_series_ignores_savings_balance():
    history = history_from([
        ("2026-01-01", "KROGER", "Groceries", "CHK", -20.00, 100.00),
        ("2026-01-02", "INTEREST", "Interest", "SAV", 1.00, 5000.00),
        ("2026-01-03", "SHELL OIL", "Gas", "CHK", -30.00, 70.00),
    ])
    assert list(healthy_series(history)) == [False, False, False]


def test_healthy_series_counts_exactly_150_as_healthy():
    history = history_from([
        ("2026-01-01", "KROGER", "Groceries", "CHK", -10.00, 150.00),
        ("2026-01-02", "SHELL OIL", "Gas", "CHK", -10.00, 140.00),
        ("2026-01-03", "CHIPOTLE", "Dining", "CHK", -10.00, 130.00),
    ])
    assert list(healthy_series(history)) == [True, True, False]
