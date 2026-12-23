import pandas as pd

from ledger import MemberHistory, MemberProfile, load_ledger
from settings import LEDGER_PATH


def test_profile_uses_defaults():
    profile = MemberProfile("A")
    assert profile.member_id == "A"
    assert profile.courtesy_pay is False
    assert profile.overdraft_fee == 35
    assert profile.max_fees_per_day == 3
    assert profile.min_item_fee == 15


def test_profile_value_overrides_default():
    profile = MemberProfile("B", overdraft_fee=25)
    assert profile.overdraft_fee == 25


def test_repr_shows_member_id():
    profile = MemberProfile("C")
    assert "C" in repr(profile)


def sample_rows():
    return pd.DataFrame({
        "PostedDate": pd.to_datetime(["2026-01-05", "2026-01-12", "2026-01-19", "2026-01-26"]),
        "Description": ["KROGER", "PAYCHECK", "RENT", "SHELL OIL"],
        "Amount": [-40.00, 1500.00, -1100.00, -35.50],
    })


def make_history():
    return MemberHistory(MemberProfile("A"), sample_rows())


def test_history_keeps_profile():
    history = make_history()
    assert history.profile.member_id == "A"


def test_history_length_is_row_count():
    history = make_history()
    assert len(history) == 4


def test_last_date_is_latest_posted_date():
    history = make_history()
    assert history.last_date == pd.Timestamp("2026-01-26")


def test_rows_gives_the_transactions():
    history = make_history()
    assert list(history.rows["Description"]) == ["KROGER", "PAYCHECK", "RENT", "SHELL OIL"]


def test_rows_of_up_to_are_filtered():
    history = make_history()
    earlier = history.up_to(pd.Timestamp("2026-01-15"))
    assert list(earlier.rows["Description"]) == ["KROGER", "PAYCHECK"]


def test_up_to_drops_later_rows():
    history = make_history()
    earlier = history.up_to(pd.Timestamp("2026-01-15"))
    assert len(earlier) == 2
    assert earlier.last_date == pd.Timestamp("2026-01-12")


def test_up_to_keeps_row_on_origin_date():
    history = make_history()
    earlier = history.up_to(pd.Timestamp("2026-01-19"))
    assert len(earlier) == 3
    assert earlier.last_date == pd.Timestamp("2026-01-19")


def test_up_to_returns_new_history_with_same_profile():
    history = make_history()
    earlier = history.up_to(pd.Timestamp("2026-01-15"))
    assert isinstance(earlier, MemberHistory)
    assert earlier is not history
    assert earlier.profile is history.profile


def test_up_to_leaves_original_unchanged():
    history = make_history()
    history.up_to(pd.Timestamp("2026-01-15"))
    assert len(history) == 4
    assert history.last_date == pd.Timestamp("2026-01-26")


def real_ledger():
    return load_ledger(LEDGER_PATH)


def test_load_ledger_reads_every_transaction():
    assert len(real_ledger()) == 2390


def test_load_ledger_keeps_all_columns():
    assert list(real_ledger().columns) == [
        "TxnID", "MemberID", "Account", "PostedDate", "Description",
        "Category", "Channel", "Amount", "RunningBalance",
    ]


def test_load_ledger_has_five_members():
    assert sorted(real_ledger()["MemberID"].unique()) == ["A", "B", "C", "D", "E"]


def test_load_ledger_has_no_missing_member_id():
    assert not real_ledger()["MemberID"].isna().any()


def test_load_ledger_accounts_are_uppercase():
    assert set(real_ledger()["Account"]) == {"CHK", "SAV"}


def test_load_ledger_first_row_matches_workbook():
    first = real_ledger().iloc[0]
    assert first["TxnID"] == "A-000001"
    assert first["PostedDate"] == pd.Timestamp("2025-10-28")
    assert first["Amount"] == -38.22
    assert first["RunningBalance"] == 481.78
