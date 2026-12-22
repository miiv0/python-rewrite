# Rewrite progress tracker

Read this at the start of every session so we start from where we left off.
Update it at the end of every session: tick what's done, move "Now" forward, add notes.

## Where the plan lives
- **Plan:** the "Pre-Dallas Study Checklist" artifact (Dec 18, 2026 to Jan 14, 2027): https://claude.ai/artifact/75aAtMywWvM9PAqyZouNe3
- **Module descriptions:** `notes.md` (step 1b, one sentence per module of the old program)
- **Reference output:** the old Python program in `../python-finance`. Run it to compare numbers. Never copy its code.

## How we work
- Test first: write the pytest test, watch it fail, make it pass, commit. Push every day.
- **Claude writes the tests and explains the code to build. I write the implementation and run the tests.** Claude doesn't write the implementation, and doesn't quiz me on test design one question at a time.
- Try for 20 minutes before asking. Never keep a line I can't explain.
- Off days (Tue to Thu): **Block A** = rewrite hours 1 to 2 (the minimum day), **Block B** = rewrite hours 3 to 4.
- If I fall behind, drop these first: stretch items, then catch-up, then Block B. Never drop Block A.

## Rewrite steps

### Step 1: setup (Day 1)
- [x] 1a repo, venv, git, GitHub push
- [x] 1b notes.md plain-English map
- [x] 1c settings.py + test (`HORIZON`, `SIMULATED_PATHS`, `RANDOM_SEED`)

### Step 2: ledger.py (Days 2 to 4, 8)
- [x] 2a design on paper
- [x] 2b `MemberProfile`: plain class, defaults, `__repr__`, tests
- [x] 2c `MemberHistory`: `_rows`, `__len__`, `last_date`, `up_to(origin)`, tests
- [ ] 2d pillars check (notebook: file and line for each OOP pillar)
- [x] **2e `load_ledger`**: read the Ledger sheet with pandas, drop rows with no MemberID, normalize the account name. Tests read `members_ledger.xlsx` directly (fake data, decided Dec 22).
- [ ] 2f `load_histories`: one MemberHistory per member, tested against `members_ledger.xlsx` (members A to E) (Day 8)

### Step 3: recurring.py (Day 5, Tue Dec 22)
- [ ] **Block A:** detect repeated items. Group by description and category, work out the cadence (weekly, biweekly, monthly), typical day of month, and amount. A `RecurringItem` class holds one. Tests first, with synthetic histories.
- [ ] **Block B:** project future events. From the items and a start date, list the dated bills and paydays for the next N days. Handle short months, twice-monthly pay, last business day, and items seen only once.
- [ ] Block B: compare with the old run (same member, same item list?). Log mismatches as tests.

### Step 4: everyday.py (Day 6) and forecast.py (Day 7)
### Step 5: replay.py (Days 9 to 12)
### Step 6: slack.py and baseline.py (Day 13)
### Step 7: scenarios.py (Day 14)
### Step 8: levers.py (Days 15 to 17)
### Step 9: recommender.py (Days 18 to 19)
### Step 10: pipeline.py, main.py, parity (Days 19 to 21)
### Database layer (Days 22 to 26)

## Now
**Tue Dec 22:** 2e done, 17/17 tests pass. Next: commit the restored workbook, then Block A (recurring detection).

## Session log
- **Dec 22:** created this file. Done so far: Step 1, 2b, 2c (last commit `00d496e`). 2e done: `load_ledger` written by me, 16/17 tests pass. The 17th fails only because `members_ledger.xlsx` was re-saved at 5:38 PM with dates as text; it passes on the original copy. `LEDGER_PATH` now lives in `settings.py`.

## Open questions / fuzzy list
- ~~Ledger sheet names~~ Answered: the sheet is `Ledger`, and the columns that matter for 2e are `MemberID` and `Account`.
- What does "normalize the account name" mean? Work it out after the drop test passes.

## Decisions
- **Dec 22:** Don't open and save `members_ledger.xlsx` in Excel or Numbers: a re-save turned every PostedDate into text. The original is `../python-finance/data/members_ledger.xlsx` (123 KB).
- **Dec 22:** `members_ledger.xlsx` is fake data, so tests read it directly (no temp workbooks). It lives in the project root. Real numbers: 2390 Ledger rows, members A to E, accounts CHK and SAV, 0 blank MemberIDs.
