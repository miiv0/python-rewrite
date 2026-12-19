main.py is used as an organizational file with imports from other files containing the main programs.

settings.py is used to set variables to specfic values to be used in the other documents.

ledger.py turns the excel file into member objects by reading the member and ledger sheet, getting account settings and every transaction. it builds a profile for that member as well as a history for them.

recurring.py takes all transactions, calculates which will repeat, and predict when they will happen next. It groups all of the transactions by description and compares them against a set of patterns. It builds a recurring item, and future events.

everyday.py measures a members daily spending. any purchase that doesnt follow a schedule counts as an unpredictable bill, unlike the recurring bills. it marks each day as healthy or unhealthy based on spending, and builds the items that are the everyday items

everyday.py measures daily spending, the unexpected purchases, and takes on average what the member spends on a normal day. It checks the starting balance for the day, determines if the day is unhealthy, and fills in what the person normally spends on an average day.

forecast.py simulates many possible futures of everyday spending for the next 90 days. To achieve this it creates 2000 possible versions with factoring healthy days into weekends and weekdays, while also adding moods to simulate irregular spending.