# Student Budget

A student budgeting prototype built with Streamlit. English interface, EUR, teal-and-navy design, top navigation, monthly dashboard, individual transaction entry/editing/deletion, savings goals, CSV persistence, fictional evaluation budgets, optional Gemini suggestions and messenger-style chat.

## Dashboard and navigation

The left sidebar follows the supplied layout sketch: Student Budget and its tagline, navigation links for Overview, My Budget and Budget Assistant, then currency/language, period selection and session information. Navigation uses page links rather than radio buttons. The main area retains the existing headings in a header band above the page content. The teal, navy and off-white palette is retained; the gray wireframe colors are not used. The former plant icon and top navigation have been removed.

Overview and Budget Assistant offer Single month or Month range, with readable month and year dropdowns; ranges can cross years. Their interactive range is limited to 120 months. My Budget has no sidebar period selector: its savings-goal section has an independent month/year selector, while transactions can be entered or edited on any date. The transaction CSV date format remains YYYY-MM-DD and the settings CSV remains YYYY-MM.

On My Budget, the transaction editor offers every recorded transaction across all periods. The transaction table defaults to all records and has an optional single-month or month-range list filter. Filtering the table does not restrict entry/editing dates or affect saved data, the goal selector, or import/export scope. Import/export · All recorded periods always exports all transactions and all saved monthly goals; a confirmed import replaces the selected complete dataset across all months and years. Built-in examples use the independently selected goal month and disclose that they replace the whole budget.

Overview shows grouped income/expense bars and a remaining-balance line with exactly one observation per calendar month in the selected period. Months without transactions remain blank rather than being presented as confirmed zero spending; the line does not bridge these gaps. Summary cards and category charts aggregate the selected period only. A negative remaining balance stays visible below zero. Remaining balance is not cumulative savings.

The savings-goal progress ring compares the period's remaining balance with the sum of its saved monthly goals. Deficits show zero progress, amounts above target fill the ring and show the excess separately, and months without saved goals are disclosed. This reflects available balance, not confirmed savings transfers. Expense categories and income sources both use responsive doughnut charts without a fixed outer radius; chart padding, legends, tooltips, amounts and percentage tables support readability.

Budget assistant displays a conversation header, differently styled user and assistant message bubbles, starter-question buttons and a message composer. Privacy and connection controls are in an expandable section. Its initial greeting is interface text; budget-specific AI responses still require credentials and opt-in.

The framework's top toolbar is white, with space below it before the heading. Page navigation resets the main scroll position to the top once on entry; it does not repeatedly reset the page while interacting. The assistant uses an inline message form rather than an automatically pinned chat input, so users scroll down to the conversation and composer themselves. Verify first entry and returning to the assistant from another page with a long conversation.

## Run locally on Windows

Open PowerShell in this project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the localhost URL printed by Streamlit. To try a fictional scenario, open My Budget → Import/export · All recorded periods, upload its transaction CSV and matching monthly settings CSV, then open Overview. The files are in sample_budgets. Fictional scenarios are now loaded only through CSV uploads; the built-in scenario loader has been removed.

## Enable Gemini

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and set your API key locally. Do not paste the key into chat or commit it. The model defaults to `gemini-3.5-flash-lite` and can be changed explicitly with `GEMINI_MODEL`. Environment variables with these names also work. The app does not silently choose another model. The google-genai SDK uses the generateContent endpoint.

The interface requires opt-in before transmitting selected-month aggregate data to Gemini. Chat additionally transmits the question and recent conversation. No API request occurs simply by opening the app. A failed request leaves the budget intact. AI output is explanatory and has not been validated as financial advice.

## Data and calculations

Money is stored in integer cents. Remaining balance is recorded income minus recorded expenses, not a bank balance or confirmed savings. The scenario calculator uses flexible expense totals and never modifies transactions. Transaction dates determine the selected month; no recurring income or expenses are inferred. Goals are entered independently for each month.

Transactions, monthly goals and the fictional-example label are saved automatically in localStorage in the visitor's browser, under this website's origin. They are restored before the budget can be edited. The component is part of this repository, uses Streamlit Components v2, and requires Streamlit 1.52 or newer; no additional service, login or third-party component package is used. If upgrading an existing installation, run the requirements installation command again and restart Streamlit.

Browser persistence is not an online account: it works only in the same browser profile/device and site address. A budget saved on localhost does not automatically transfer to the published address; use both CSV exports for that move. Clearing site/browser data removes the saved budget, private browsing may restrict storage, and people sharing a browser profile can see the same saved budget. Do not rely on it as the sole backup.

The saved copy stays in the browser; the active budget is transmitted to the Streamlit server for calculations and is held in its session. There is no persistent server-side budget database. Gemini opt-in still applies separately. Chat, AI responses, consent, API keys and credentials are not included in the saved payload.

The sidebar shows storage status and a confirmation-protected Clear saved budget action. Clearing removes only this app's storage key and its active budget, not downloaded CSV files or other browser data. Corrupt/incompatible saved data is kept intact for recovery; storage failures pause automatic saving and show a warning while allowing session-only use and CSV export. If another tab changes the saved copy, a later save is rejected rather than silently overwriting it; export current changes before restoring the saved browser version.

CSV import/export remains available for backups and transfer. Imports validate the complete file before replacing the corresponding dataset across all months; replacements are then saved to the browser. Files must use the exact column order illustrated in the interface. Financial CSV files and secrets are ignored by Git.

## Verification

```powershell
py -m unittest -v
```

Core tests cover exact cents, malformed uploads, CSV round trips, goal gaps, nonmutating scenarios, surplus/deficit and January year boundaries. Range tests cover cross-year periods, combining goals, excluding outside transactions, daily-to-monthly aggregation and distinguishing missing months from recorded zeros. Dashboard tests cover grouping, missing months and all five chart schemas. Manually check single-month/range selection, top navigation, entry/edit/delete, phone-width chart clipping, chat bubble alignment, import failure preserving data, and AI opt-in/error behavior. Test live Gemini only after adding your own key. Record advice quality against the three fictional examples and distinguish observed results from expectations.

Transaction-filter tests cover default all-period browsing, month boundaries, cross-year filters, stable source indices, unrestricted date edits and full-scope CSV exports. Manually verify that changing the savings-goal month leaves the transaction table unchanged, and that editing a date outside the table's selected period saves successfully and remains available through the all-period editor. Check Overview and Budget Assistant retain their previous period when visiting My Budget.

Browser payload tests cover exact round trips, goals, empty budgets, invalid data and versions, and the persisted-field allowlist. To check browser behavior: import a fictional scenario and its goals, wait for Saved in this browser, refresh, then close/reopen the same URL and verify all values. Check edits, deletions and import replacements survive a refresh. Confirm Clear saved budget leaves it empty after another refresh. Try a second tab changing the same data and browser storage being blocked; verify a warning appears instead of a false saved status. Clearing data is permanent unless a CSV backup exists. There are no live browser-persistence results until these checks have been performed.

The generated JavaScript bridge passed 10 isolated protocol checks in the available JavaScript runtime: existing/missing restore, write acknowledgement, duplicate request suppression, idempotent retry, conflicting-tab preservation, scoped clearing, conflicting clear, blocked storage, quota failure and idle/no-loop behavior (the write/duplicate assertions share one check). These used simulated localStorage, not a live Streamlit browser. The full Python suite could not start because the execution environment rejected process startup; end-to-end reload/restore remains unverified.

Current verification limitation: source files were created through the editing tool, but the execution infrastructure failed before Python could start. Dependency installation, automated tests, browser rendering and live Gemini requests have not been run. Version ranges are provisional until installation succeeds; pin resolved versions after verification.

## GitHub and Streamlit deployment

Source is ready for a GitHub repository. No repository has been created or published by the assistant. After local verification, push source (excluding secrets/data) to your chosen repository and deploy `app.py` on Streamlit Community Cloud. Configure Gemini through the deployment's secrets settings. Avoid using real personal finances on a public classroom prototype.

See PROJECT_SPEC.md for scope and acceptance checks; PROPOSAL.md contains the submission draft.
