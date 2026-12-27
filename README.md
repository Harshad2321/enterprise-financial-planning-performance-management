# Finora

**Enterprise financial planning and performance management** · [Harshad Agrawal](https://github.com/Harshad2321)

[![Financial controls](https://github.com/Harshad2321/enterprise-financial-planning-performance-management/actions/workflows/verify.yml/badge.svg)](https://github.com/Harshad2321/enterprise-financial-planning-performance-management/actions/workflows/verify.yml)

Alder Trading Group beat its annual revenue budget by **$184,081**. How much came from higher prices? Which channels delivered the strongest margins? What happens to cash if customers take another week to pay?

Finora lets a finance team investigate those questions from a shared ledger, submit a revised plan and review its approval history. This independent consulting case uses a fictional retailer, two operating entities and three years of reproducible monthly data.

[Run locally](#run-locally) · [Financial model](outputs/Finora%20Financial%20Model.xlsx) · [Steering committee deck](outputs/Finora%20Steering%20Committee.pptx) · [Consulting report](docs/consulting.md)

![Executive overview with monthly sales against budget, category contribution and a price-volume bridge](outputs/screenshots/executive-overview.png)

## Explore the case

| Question | Where to look | FY2025 group finding |
|---|---|---|
| Why did sales beat budget? | Select a month in **Trading performance**, then inspect the price and volume bridge. | Price contributed $115,326 and volume contributed $68,755, rounded to whole dollars. |
| Which category matters most? | Open **Profitability** and inspect the journal lines behind a channel. | Outdoor contributed 48.3% of group gross profit. |
| How exposed is cash? | Select **Conservative** in Scenario studio. | With volume down 8%, unit costs up 5% and collections seven days slower, modeled cash falls $343,204.01. |
| What disappears on consolidation? | Select March 2024 in **Consolidation** and compare the two entities. | The group removes an $80,000 internal advance and offsets its cash-flow classifications. |

### Plan, review and reconcile

The original operating budget remains available for comparison. The workbench records separate monthly versions with units, selling price, procurement cost, staffing, monthly pay and capital expenditure. A controller can approve a submission or reject it with a comment. Revisions create a new version. Variance review compares historical actuals with the latest approved version for each entity and month.

| Controller review | Scenario analysis |
|---|---|
| ![Approved budget and controller comment](outputs/screenshots/budget-workbench.png) | ![Model inputs and comparison with the baseline](outputs/screenshots/scenario-studio.png) |

[Statements](outputs/screenshots/financial-statements.png) · [Rolling forecast](outputs/screenshots/rolling-forecast.png) · [Consolidation](outputs/screenshots/consolidation.png) · [Audit trail](outputs/screenshots/audit-history.png) · [All screenshots](outputs/screenshots)

## Run locally

Clone the project and start Docker Compose from its root.

```sh
git clone https://github.com/Harshad2321/enterprise-financial-planning-performance-management.git
cd enterprise-financial-planning-performance-management
docker compose up --build
```

Open [localhost:8080](http://localhost:8080) and choose **Explore as executive viewer**. The first startup prints randomly generated demo passwords once. Keep those private. Docker stores the database in the planning volume. Stop the service with `docker compose stop`.

For the approval walkthrough, sign in as `owner` for Americas or `europe` for Europe. Create and submit a December 2025 budget, then sign in as `controller` to review it. Open **Variance review** for FY2025 to see the approved figures. An `auditor` can inspect the recorded actions.

### Python 3.12 alternative

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS or Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -u app.py
```

The default database is `instance/finora.sqlite`. Set `FINORA_DB` to a new file path for a fresh demo. The app and database run locally.

## How the figures are built

```mermaid
flowchart LR
    Drivers[Monthly product and channel drivers] --> Ledger[Balanced journals]
    Drivers --> Budget[Original budget]
    Ledger --> DB[(SQLite)]
    Budget --> DB
    DB --> Engine[Python financial model]
    Engine --> API[Flask API]
    API --> UI[Finance workspace]
    UI --> Review[Version review and audit]
    Review --> DB
    Engine --> Exports[Excel and BI extracts]
```

- **Accounting** uses signed integer USD cents. The reporting engine reconciles the income statement, balance sheet and direct cash flow across 36 months. Group reporting includes explicit elimination journals.
- **Forecasting** compares prior-month, seasonal-naive and seasonal-trend models over rolling one-month origins. The displayed error measures model selection. Longer-horizon accuracy requires additional validation.
- **Scenarios** apply volume, price, supplier, payroll, working-capital and capex changes to a selected reference period. Saved cases preserve their assumptions separately from booked results.

[Model assumptions, source selection and architecture](docs/architecture.md) · [Power BI extracts, DAX and Power Query](powerbi/README.md) · [Evidence snapshot](outputs/evidence.json)

## Verification

```sh
python -m unittest -v
python verify_outputs.py
```

The test suite checks balanced journals, cash roll-forwards, elimination entries, forecast behavior, scenario isolation, version locks and permissions. The export check independently aggregates published CSVs and checks the PowerPoint package. Run `python evidence.py` to regenerate the extracts and local timings.

For the browser walkthrough, install Playwright with `python -m pip install playwright`, run `python -m playwright install chromium`, then `python browser_check.py`. This uses a temporary database and refreshes the screenshots.

| Local verification | Result |
|---|---|
| Ledger | 9,526 lines and 108 monthly reporting scopes checked |
| Excel | Three reconciliation differences of zero and conservative cash impact matched to the cent |
| Browser | Eleven workspaces, monthly drill-through, ownership and approval path, mobile overview |
| Group statements | 2.751 ms median over 100 in-memory runs on the recorded development machine |

## Scope and limitations

This case models monthly entity-level planning, full ownership, one reporting currency and a predefined intercompany transaction. All financial history is synthetic. Power BI Desktop was unavailable during verification, so the package includes model sources and rebuild instructions. The local demo includes guest read access and requires additional identity, infrastructure and operational controls before use with real financial data.

[Verification details and open scope](PROGRESS.md) · [Portfolio case study and interview guide](docs/portfolio.md)
