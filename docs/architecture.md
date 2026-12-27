# Financial design, lineage and operations

## Source evaluation
SEC filings provided reporting concepts and an aggregate comparison source. They lack a common internal product, budget and journal grain. AdventureWorks provides Microsoft sample operational schemas and reduces modelling effort, with sample rather than genuine transaction history. UCI Online Retail provides genuine invoice detail under CC BY 4.0, with roughly one year of historical coverage and no matching enterprise payroll, budget or ledger. A consistent 36-month fictional posting and planning history was selected so accounting, controls and forecast evaluation can tie out across domains. No external records are ingested into Alder. [SEC statements guide](https://www.sec.gov/about/reports-publications/beginners-guide-financial-statements), [AdventureWorks](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure), [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail).

## System and grains

```mermaid
flowchart LR
  A[Seed drivers and calendar] --> B[Balanced journals]
  A --> C[Original budget]
  B --> D[(SQLite)]
  C --> D
  D --> E[Python finance calculations]
  E --> F[Flask API and browser]
  E --> G[CSV and evidence snapshots]
  G --> H[Excel and Power BI source]
  F --> I[Budget, case and exception actions]
  I --> D
```

| Data | Grain | Source and output |
|---|---|---|
| ledger | One debit or credit journal line | Generated postings. Reference, calendar month, entity, product, channel, account, integer signed USD cents, activity and memo |
| drivers | Month × entity × product × channel | Units, selling price, cost, original budget units, price, cost, payroll and freight |
| plans | Assigned entity × month × version | Editable driver and capex values, owner, state, comment and revision token |
| cases | One saved entity and reference interval model | Driver overrides stored as structured JSON |
| audit | One committed workflow action | Actor, UTC time, object and structured before/action values |
| exceptions | One investigation | Entity, period, assigned author, observation, open/closed state |

An entity is a geography proxy. Corporate treasury postings have a distinct product/channel marker. No independent department or cost-center dimension exists. Ledger and budget must aggregate separately through shared dimensions, with no fact-to-fact join. Power BI uses Account, Entity and Date dimensions and separate Ledger, Budget, Forecast and Scenario facts. [Microsoft star schema guidance](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)

## Assumptions and KPI catalogue

| Measure | Method |
|---|---|
| Sales / COGS | Units × integer-cent price or product cost |
| Gross profit / margin | Sales less cost of goods sold, divided by sales for margin |
| EBITDA / operating profit | Gross profit less payroll and distribution. Operating profit subtracts depreciation |
| Net income | Pretax earnings less illustrative taxes calculated at 25% on positive segment pretax amounts |
| Retained earnings | Cumulative net income from inception. Opening cash, PP&E, financing and contributed capital post in December 2022 |
| Balance sheet | Assets debit-positive; liabilities and equity credit-positive. No dividend postings |
| Direct cash flow | Signed cash account lines grouped by activity. The group bridge removes the internal USD advance from investing and financing |
| Operating working capital | Closing receivables + inventory less trade payables |
| DSO / DIO / DPO | Mean of opening and closing balances divided by sales / COGS / COGS, times actual interval days. COGS is a DPO proxy |
| Cash conversion cycle | Rounded DSO plus rounded DIO less rounded DPO |
| Variance | Actual less baseline. Favorability reverses for costs. Zero baseline yields an undefined percentage |
| Price and volume | Actual units × price difference plus planned price × quantity difference. The interaction belongs to price |
| Forecast | Prior month, same month last year, or seasonal prior-year month scaled by trailing three-month YoY growth. Least absolute one-step error selects the model across rolling origins starting after month 24. Reported WAPE is model-selection evidence. Twelve-month recursive forecasts have no separate horizon test |
| Scenario cash impact | Scenario net income change less change in working capital and incremental capex. Fixed depreciation and interest. Revenue volume × price effects compound. COGS volume × supplier cost effects compound. Tax uses actual tax plus a 25% marginal effect, floored at zero |
| Break-even revenue | Fixed payroll and depreciation divided by contribution ratio after direct cost and distribution. Conditional on positive contribution |
| Profitability | Direct COGS and gross margin only. No indirect overhead allocated to segments |

Forecasting and EPM references guided transparent models and disconnected planning versions. [Forecasting: Principles and Practice](https://otexts.com/fpp3/toolbox.html), [Oracle EPM overview](https://www.oracle.com/performance-management/what-is-epm/).

## Build and operate

- SQLite enables a clean local install and atomic workflow+audit commits. A multi-user rollout would require versioned migrations, PostgreSQL concurrency testing and controlled ingest.
- Financial calculations are parameterized and live in one Python module. A materialized warehouse was deferred for demonstration volume. The Account and Entity dimensions plus the fact extracts are rebuildable with `python evidence.py`.
- Simulated actuals are immutable through the application. There is no posting, reversal or period-close UI. Opening balances, current flows and one fixed intercompany adjustment exercise reconciliation only. USD functional currency avoids unsupported FX/CTA policy assumptions. The system assumes full ownership.
- Stop the Docker demo with `docker compose stop`. Use a fresh FINORA_DB path for reset. To back up a demo, stop the app before taking a copy of the database. If first-run credentials are lost, create a fresh database to repeat the demonstration.
- Local auth uses Werkzeug password hashes, request tokens for writes and entity checks. Keep the Docker mapping loopback-only. Production needs identity federation, rate limiting, session inventory/revocation, secrets rotation, least-privilege database accounts, immutable audit retention, tested restores, and endpoint infrastructure controls.
