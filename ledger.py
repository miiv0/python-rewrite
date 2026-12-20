class MemberProfile:
    def __init__(self, member_id, courtesy_pay=False, overdraft_fee=35, max_fees_per_day=3, min_item_fee=15):
        self.member_id = member_id
        self.courtesy_pay = courtesy_pay
        self.overdraft_fee = overdraft_fee
        self.max_fees_per_day = max_fees_per_day
        self.min_item_fee = min_item_fee
        
    def __repr__(self):
        return f"MemberProfile(member_id={self.member_id})"