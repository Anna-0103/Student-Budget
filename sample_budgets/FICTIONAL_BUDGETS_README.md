# Fictional student budgets

All records are invented for this prototype. Each scenario is a separate student with October–December 2026 transactions. Do not combine scenarios: imports replace the selected dataset across all months.

## Upload

1. Open My Budget → Import/export · All recorded periods. Download both files for your current budget first if you want to keep it.
2. Select Transactions, upload one scenario's *_transactions.csv, confirm replacement, then choose Validate and replace.
3. Select Monthly settings, upload the same scenario's *_monthly_settings.csv, confirm replacement, then choose Validate and replace.
4. Wait for Saved in this browser in the sidebar. Open Overview, choose Month range, then select October 2026 through December 2026. Monthly charts show one pair of bars and one balance point per calendar month; the cards, category rings and savings target combine the selected range.
5. To inspect one month, choose Single month on Overview or Budget Assistant. On My Budget, the Goal month selector affects only the monthly savings goal. Transactions can be entered or edited on any date; the table defaults to all records and has its own optional list filter.
6. Repeat both uploads to switch scenarios. Imports and exports always cover all recorded periods, regardless of the goal month or table filter. Browser saving restores the current scenario in the same browser/device/site, so repeat uploads are unnecessary once saving succeeds. CSV files remain useful for backup and for moving from localhost to the published site.

## Expected results (EUR)

| Scenario | Month | Income | Expenses | Remaining balance | Goal |
|---|---|---:|---:|---:|---:|
| surplus | 2026-10 | 1200.00 | 1050.00 | 150.00 | 200.00 |
| surplus | 2026-11 | 1250.00 | 1080.00 | 170.00 | 200.00 |
| surplus | 2026-12 | 1200.00 | 1100.00 | 100.00 | 200.00 |
| deficit | 2026-10 | 850.00 | 1050.00 | -200.00 | 100.00 |
| deficit | 2026-11 | 900.00 | 1110.00 | -210.00 | 100.00 |
| deficit | 2026-12 | 950.00 | 1180.00 | -230.00 | 100.00 |
| irregular_income | 2026-10 | 900.00 | 1000.00 | -100.00 | 150.00 |
| irregular_income | 2026-11 | 1450.00 | 1075.00 | 375.00 | 150.00 |
| irregular_income | 2026-12 | 750.00 | 1025.00 | -275.00 | 150.00 |

Surplus: consistently positive balance but the savings goal is not fully met.
Deficit: spending exceeds income in each month, with increasing flexible spending.
Irregular income: changing wages produce both positive and negative months despite fairly steady expenses.

The files contain 48 transactions per scenario, including individual grocery, eating-out and leisure entries. Housing, groceries and transport are marked essential. Income is never marked essential. Amounts use decimal points and the CSV delimiter is a comma, matching the app's import contract. Calculations were checked while generating these files; a live app import has not been tested.

## Expected October–December totals (EUR)

| Scenario | Income | Expenses | Remaining balance | Combined goal | Goal gap | Ring progress |
|---|---:|---:|---:|---:|---:|---:|
| Surplus | 3650.00 | 3230.00 | 420.00 | 600.00 | 180.00 | 70% |
| Deficit | 2700.00 | 3340.00 | -640.00 | 300.00 | 940.00 | 0% |
| Irregular income | 3100.00 | 3100.00 | 0.00 | 450.00 | 450.00 | 0% |

## Check the revised My Budget behavior

- Change Goal month without saving a new value: the transaction list and existing goal records should remain unchanged.
- Optionally filter the transaction list to October 2026. The editor must still offer transactions from November and December.
- Add a transaction dated January 2027, or move an existing entry to that date. It should save even while the list shows October only. Switch the list to All transactions to find it.
- CSV downloads must still include every transaction and every saved goal, even while the list is filtered.
- For a cross-year Overview check, select December 2026–January 2027 after adding that January entry. January has no goal until you explicitly set one in the goal section; the dashboard should disclose that missing goal.
- These edits change the expected totals above. To return to the original scenario, reimport both of its CSV files.

The CSV formats have not changed, so the existing six sample CSV files can be reused without modification.
