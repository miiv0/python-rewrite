from ledger import MemberProfile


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
