import pandas as pd

sheet_name = "Ledger"

class MemberProfile:
    def __init__(self, member_id, courtesy_pay=False, overdraft_fee=35, max_fees_per_day=3, min_item_fee=15):
        self.member_id = member_id
        self.courtesy_pay = courtesy_pay
        self.overdraft_fee = overdraft_fee
        self.max_fees_per_day = max_fees_per_day
        self.min_item_fee = min_item_fee
        
    def __repr__(self):
        return f"MemberProfile(member_id={self.member_id})"

class MemberHistory():
    def __init__(self, profile, rows):
        self.profile = profile
        self._rows = rows

    def __len__(self):
        return len(self._rows)

    @property
    def last_date(self):
        return self._rows["PostedDate"].max()

    def up_to(self, origin):
        a = self._rows[self._rows["PostedDate"] <= origin]
        return MemberHistory(self.profile, rows=a)

    @property
    def rows(self):
        return self._rows

def load_ledger(path):
    ledger = pd.read_excel(path, sheet_name="Ledger").dropna(subset=["MemberID"])
    ledger["Account"] = ledger["Account"].str.upper()
    return ledger
        