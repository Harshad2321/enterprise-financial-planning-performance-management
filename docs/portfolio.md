# Portfolio case study | Harshad Agrawal

Finora is a personal EPM and FP&A case study for Alder Trading Group, a fictional retailer and distributor. It connects two legal entities’ simulated accounting, plan approvals and financial decisions. The work includes a reproducible financial ledger, local application, management model and steering committee materials.

## Role-specific résumé bullets

- **Associate Consultant** — Structured an EPM consulting case for a two-entity retailer, linking business requirements, financial controls and UAT to an operating prototype.
- **Technology Consultant** — Built a ledger-backed planning and reporting application with Docker startup, authenticated API workflows and audit history.
- **Business Analyst** — Mapped owner/controller decisions and acceptance criteria for budget submission, review, rejection, approval and locking.
- **FP&A Analyst** — Reconciled monthly statements across 108 entity-month and group-month combinations, then evaluated revenue, expense and cash effects under four modeled cases.
- **Data Analyst** — Transformed 9,526 signed ledger lines into monthly statements, segment profitability and price/volume variance bridges.
- **Business Intelligence Analyst** — Published dimension and fact extracts with Power Query and DAX sources, and reconciled source totals with Python and Excel.
- **EPM Consultant** — Developed governed budget versions and a two-entity consolidation demonstration, including an $80k intercompany elimination.
- **Digital Transformation Consultant** — Designed a parallel-close pilot with role ownership, exception controls, a staged rollout and benefits measures for planning lead time and rework.

## Four-minute demonstration

Start in Executive overview. State the fictional case and show FY2025 revenue, margin and cash. Open Variance review, explain how actual quantity measures the price effect, and trace one product segment through Journal explorer. Open Consolidation at March 2024 and show the intercompany bridge. In Scenario studio, switch to Conservative and explain the modeled cash effect. Finish by submitting a budget as owner and approving it as controller. Show the event in Audit history and close with the pilot decision.

## Interview questions and answers

| Question | Answer |
|---|---|
| How does EPM connect to ERP? | ERP captures transactions. EPM uses mapped actuals, planning versions, approval policies and forecasting to support decisions. |
| Why use a synthetic ledger? | It supplies consistent statements, internal transactions, budgets and assumptions. Public retail transactions did not share those grains or a corresponding internal ledger. |
| How do you prove statement integrity? | Debit and credit sum to zero for each journal. Group and entity balance sheets tie. Opening cash plus cash activity equals closing cash, and successive months roll forward. |
| What makes expense variance favorable? | Spending below positive expense budget improves profit, so report profit impact with the expense sign reversed. Undefined percentages stay blank. |
| Why omit a separate mix effect? | The two-way bridge is exact at its priced product grain. Mix analysis needs a clearly defined aggregate and reference basket, which would add a third term only under declared assumptions. |
| How do you evaluate forecasting? | Forecast from chronological origins with only preceding months. Compare candidates with WAPE. The selection WAPE needs independent holdout evidence before portfolio claims about forecast quality. |
| How does working capital translate into cash? | Longer collections or inventory holding raise funding requirements. Longer supplier payment terms usually reduce them. Fixed assumptions and caps matter for a stress case. |
| What does group elimination do? | Remove reciprocal due-to and due-from balances, along with internal cash-flow classifications. Group equity and outside cash flows remain traceable. |
| Why integer cents? | Exact ledger additions plus explicit Decimal rounding at driver boundaries. Capacity and overflow still need load tests for production-sized books. |
| How do you avoid duplicate counting in BI? | Date, Account and Entity filter facts from one side. Aggregate separate facts independently. Use a cumulative approach for point-in-time balances. |
| What controls would you add in production? | Federated identity, audit retention, maker-checker at posting, server-managed session controls, database permissions, and disciplined environment promotion. |
| How would you lead UAT? | Assign acceptance owners, establish source totals, design role and reconciliation scripts, log defects and agree sign-off criteria before a parallel close. |
| What if sponsors ask for allocated segment operating margin? | Agree an activity and cost-driver hierarchy, tag direct costs first, document distinct allocations and reconcile to booked operating expenses. |
| How would you establish benefits? | Measure current approval lead time, rework and close effort first. Compare equivalent cycles and account for scope and process changes. |
