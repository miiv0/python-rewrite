# Step 1b: the old program in plain English

**main.py**: main.py is the entry point of the program. It parses the arguments, loads the ledger, and imports and calls functions from the other modules to run each member, back-test the forecast, print the results, and write the report.

**settings.py**: settings.py holds the standard values the other files import. It sets time frames, money amounts, and goals, like `SLACK_GOAL_DAYS`, the days of cushion a member should have, and `HIGH_CONFIDENCE`, how often a change must help before it is recommended.

**ledger.py**: ledger.py turns the Excel file into member objects by reading the member and ledger sheets, getting account settings and every transaction. It builds a profile for that member as well as a history for them, including their daily balances.

**recurring.py**: recurring.py looks at all of a member's transactions to find which ones repeat, and predicts when they will happen next. It groups the transactions by description and compares them against a set of patterns, which gives it the recurring items and the future events.

**everyday.py**: everyday.py measures daily spending on unscheduled purchases and takes the average a member spends on a normal day. It checks each day's starting balance, and for the unhealthy days it fills in what the person would normally have spent. It also produces the average daily spend, which is all money going out of checking per day over the last 90 days (bills included, transfers left out), and later files use it.

**forecast.py**: forecast.py simulates many possible futures of everyday spending for the next 90 days. To achieve this it creates 2000 possible versions where each day's spending is randomly borrowed from a real past healthy day, sorted into weekdays and weekends, while also adding moods to simulate irregular spending. A fixed seed keeps the results repeatable.

**replay.py**: replay.py replays the account for every one of the 2000 simulated futures. It uses the product rules, the member's behaviour, and their events and everyday spending to replay the account day by day, and outputs a ReplayResult of balances, fees, declined payments, and unpaid bills.

**slack.py**: slack.py condenses 2000 simulated balance histories into cushion days, the balance (minus any loan principal still owed) divided by average daily spend. The typical cushion days are calculated at 30, 60, and 90 days. It also calculates a bad case, which is the unlucky 10%, and the chance of an overdraft. It also gives the average fees, declined payments, and unpaid bills. Its main number is the cushion on the tightest day (the median across futures), which the recommender uses as its score.

**baseline.py**: baseline.py creates the do-nothing forecast for one member. It gathers the member's history, recurring items, and future events, then creates and saves all the random draws so that every scenario can reuse them, and any difference comes from the change, not from luck. It then runs replay.py and summarize, and explain_dip writes the lowest-balance day in plain English.

**scenarios.py**: scenarios.py runs what-if versions of a member's baseline. It takes one or more levers, which are changes like moving a bill date, applies them to a copy so the baseline stays untouched, checks each lever's pass/fail gate, and replays with the same saved random draws, so any difference in the summary comes from the change, not from luck.

**levers.py**: levers.py is the catalog of changes a member could make, like moving bills to the day after payday, turning on a low-balance alert, trimming spending, switching overdraft rules, taking a loan, or earning more. It offers only the ones that fit this member, and the loan levers must pass an affordability check.

**recommender.py**: recommender.py picks a plan. It tries levers tier by tier, from the easiest behaviour changes up to income, keeps the best one that passes its rules each round, and stops when the member's tightest day reaches the 2-day cushion goal. It then writes the result as a plain-English sentence for the member.

**pipeline.py**: pipeline.py runs one member from start to finish. It builds the baseline, tests every lever on its own, has the recommender choose a plan, and bundles the results, flagging a structural gap when their spending is above their income.

**backtest.py**: backtest.py checks the forecast against what actually happened. It rebuilds the forecast as of past dates and tests whether the real balances landed inside the predicted range as often as they should, and main.py blocks the recommendation if the forecast fails those tests.

**report.py**: report.py turns the results into output files: the baseline saved as JSON, charts of the balance range and of the cushion each step of the chosen plan adds, tables, and a written Markdown report.
