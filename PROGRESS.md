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
- [x] **Block A:** detect repeated items. Group by description and category, work out the cadence (weekly, biweekly, monthly), typical day of month, and amount. A `RecurringItem` class holds one. Tests first, with synthetic histories.
- [x] **Block B:** project future events. From the items and a start date, list the dated bills and paydays for the next N days. Handle short months, twice-monthly pay, last business day, and items seen only once.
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
**Dec 31: Block B code done, 51/51 tests pass.** Next: commit; optional "compare with your old run" (Block B item 2); then Step 4, everyday.py (Day 6). Block B was: Tests are written: 11 new ones in `test_recurring.py` (`FutureEvent` and `project`). I'm writing:
1. ✅ `FutureEvent` (plain class: day, date, description, kind, amount + `__repr__`)
2. ✅ `project(items, origin, horizon)`: I wrote A and most of B; Claude fixed B and wrote C (monthly) and D (sort) on request.
After that: compare with the old run, and add the old program's extra rules so the item list matches.

Block A was: Tests are written: `test_recurring.py` (21 tests) plus 2 `rows` tests in `test_ledger.py`. My pieces:
1. ✅ `rows` property on `MemberHistory`
2. ✅ `RecurringItem` (plain class + `__repr__`), plus `pass` placeholders for 3 and 4
3. ✅ `find_candidates(history)` (7/7)
4. ✅ `detect(history)` (12/12)

## Session log
- **Dec 22:** created this file. Done so far: Step 1, 2b, 2c (last commit `00d496e`). 2e done: `load_ledger` written by me, 16/17 tests pass. The 17th fails only because `members_ledger.xlsx` was re-saved at 5:38 PM with dates as text; it passes on the original copy. `LEDGER_PATH` now lives in `settings.py`.

- **Dec 23:** pieces 1–2 of Block A done, 21 passed / 19 failing (the 19 are `find_candidates` and `detect`, not written yet). Lessons: save before running pytest; methods go inside the class with `self`, stand-alone functions go at the left margin without it; `__repr__` returns one string.
- **Dec 23:** piece 3 done, 28 passed / 12 failing (all `detect`). Lessons: compare a column with `group["Amount"]`, not the whole table; wrap a per-row comparison in `( ).all()` to get one True/False; `append` takes one item, so wrap several values in a tuple.
- **Dec 23:** Block A done, 40/40. On the real ledger `detect` finds 42 items (A 12, B 8, C 8, D 7, E 7); the old program finds 38. The difference is expected from the rules left out (see Decisions), e.g. GLOBEX payroll is last-business-day in the old program, and some weekly card spending (CHIPOTLE) is probably dropped there by the cv or 75%-of-gaps rules.
- **Dec 31:** Block B: `FutureEvent` done; `project` steps A–C done, 50 passed / 1 failing (the sort test). Lessons: `-k` is a pytest option, not its own command; building an object without `append` throws it away; the window check is `date >= first`.
- **Dec 31:** Block B done, 51/51. Member A from 2026-10-26, 35 days: 21 events; the old program has 12. ACME payroll lands on Fri 11-06 in both. The extra events are the weekly card spending (CHIPOTLE, ALDI) that the old program's extra detect rules would drop.

## Open questions / fuzzy list
- ~~Ledger sheet names~~ Answered: the sheet is `Ledger`, and the columns that matter for 2e are `MemberID` and `Account`.
- What does "normalize the account name" mean? Work it out after the drop test passes.

## Decisions
- **Dec 23, Block B scope:** day 0 = the day after origin, and the window includes origin + horizon. Monthly items clamp to short months, income moves back off weekends (bills don't), weekly/biweekly step from `last_seen`, sorted by day then income first. Later, for parity: the old program also looks one month past the window, so a payday on the 1st of the next month that falls on a weekend can move back into the window.
- **Dec 22, Block A scope:** weekly, biweekly and monthly only, with occurrence minimums 6/4/3 and the still-active rule (≤ 1.5 × period + 3 days). The amount is the plain median. Left for later, to match the old program: the twice-a-month and last-business-day rules, the "≥ 75% of gaps" check, the cv > 0.40 skip, and the cv-based amount rule.
- **Dec 22:** Don't open and save `members_ledger.xlsx` in Excel or Numbers: a re-save turned every PostedDate into text. The original is `../python-finance/data/members_ledger.xlsx` (123 KB).
- **Dec 22:** `members_ledger.xlsx` is fake data, so tests read it directly (no temp workbooks). It lives in the project root. Real numbers: 2390 Ledger rows, members A to E, accounts CHK and SAV, 0 blank MemberIDs.
