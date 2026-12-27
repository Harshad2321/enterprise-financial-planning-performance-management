# Alder Trading Group | Consulting report

## Engagement charter

**Sponsor:** CFO. **Process owner:** group controller. **Decision:** whether to pilot a shared planning and reconciliation process across the two operating entities. **Scope:** management reporting, planning, forecast governance and workflow validation using a fictional company. **Exit criteria:** balanced group statements, role-based acceptance tests, an owner for material exceptions, auditable approvals and a documented rollback. No stakeholder interviews, real sign-offs or benefits realization occurred.

### Current state and gaps

The case assumes teams distribute spreadsheets independently and reconcile versions after submission. Likely contributing causes are separate identifiers, locally held assumptions, weak version ownership and manual intercompany matching. Validate each hypothesis with a walkthrough and timestamped baseline before committing resources.

```mermaid
flowchart LR
  A((Start)) --> B[Finance distributes workbooks]
  B --> C[Owners submit files]
  C --> D[Controller reconciles versions]
  D --> E{Conflicts?}
  E -->|Yes| C
  E -->|No| F[Publish management pack]
  F --> G((End))
```

```mermaid
flowchart LR
  A((Start)) --> B[Owner creates monthly draft]
  B --> C[Submit version]
  C --> D{Controller review}
  D -->|Reject with explanation| E[Owner creates revision]
  E --> C
  D -->|Approve and lock| F[Review variances and scenarios]
  F --> G[Assign and track exceptions]
  G --> H((End))
```

### Requirements traceability and acceptance

| ID | Requirement | Implementation/evidence | UAT test |
|---|---|---|---|
| FR01 | Trace financial statements | Report and journal explorer | Tie revenue to credit lines and cash change to cash flow |
| FR02 | Own, submit, review and lock plans | Budget workbench and audit history | Owner submits; controller approves; owner cannot mutate it |
| FR03 | Explain revenue gaps | Variance review price/volume | Recalculate each segment bridge to the cent |
| FR04 | Forecast transparently | Rolling forecast accuracy panel | Rebuild one origin from historical data only |
| FR05 | Assess liquidity sensitivity | Scenario studio | Increase DSO and observe lower modeled cash without a profit change |
| FR06 | Remove internal balance | Consolidation bridge | Compare March 2024 entity balances with group |
| FR07 | Investigate profitable segments | Profitability and working capital | Compare category gross profit and trace a segment |
| FR08 | Connect approved plan to analytics | Latest approved entity-month revision feeds a comparison for revenue, COGS and payroll | Approve a historical submission and inspect actual versus approved revisions |
| NFR01 | Preserve monetary precision | Integer USD cents, Decimal rounding | Verify journals and 108 month/scope reconciliations |
| NFR02 | Segregate duties | Entity ownership and controller authorization | Verify cross-entity and self-approval restrictions |
| NFR03 | Reproduce demonstration | Docker and deterministic seed | Start with fresh volume and compare totals |

### RACI and controls

| Decision or control | Responsible | Accountable | Consulted | Informed | Evidence |
|---|---|---|---|---|---|
| Maintain driver definitions | FP&A | Controller | Department owners | CFO | Assumption register |
| Submit monthly plan | Budget owner | Entity lead | FP&A | Controller | Submitted version |
| Approve or reject | Controller | CFO | FP&A | Budget owner | Approval comment and event |
| Explain material variance | FP&A and owner | Controller | Commercial lead | CFO | Exception closure note |
| Resolve intercompany differences | Entity controllers | Group controller | Treasury | Audit | Group bridge and matched references |
| Review role assignments | Finance administrator | CFO | Internal audit | Control owners | Role matrix and sample access tests |

### Findings and proposed recommendations

| Finding and proposal | Ownership, cost and measurement |
|---|---|
| FY2025 group revenue was $6.50m against $6.31m baseline. Investigate the price and volume components independently before changing commercial forecasts. | Commercial lead and FP&A. Low complexity, 2 analyst-days at an illustrative $800/day. Requires invoice and volume drill-through. Monitor monthly price realization and repeat variance. |
| The conservative case reduces modeled cash by $343k versus the FY2025 reference. Run a monthly collection-terms review and stage discretionary capex against downside liquidity. | Treasury lead. Medium complexity, 5 analyst-days at $800/day. Requires aged receivables, payment history and covenant review. Track DSO, overdue debt and forecast cash headroom. |
| Each entity has its own side of the $80k internal advance. Add monthly bilateral confirmations before group close. | Controller. Low complexity, 3 analyst-days at $800/day. Requires a shared counterparty reference. Measure aged unmatched amounts and late adjustments. |
| Approval actions require reproducible ownership and comments. Pilot immutable approved versions for one planning cycle. | CFO and controller. Medium complexity, 10 analyst/engineering days at $800/day. Requires role mapping and parallel control testing. Track approval lead time, rework and post-approval changes. |

The estimates are planning assumptions for the fictional engagement. Risks include poor master-data mapping, low adoption, unavailable operational drivers and misleading extrapolation from synthetic forecasts.

### Implementation and change plan

Week 1 inventories current inputs and measures draft-to-approval lead time, rework and close time. Weeks 2–3 map the chart of accounts, assign owners, reconcile a parallel reporting cycle and pilot budget submissions. Weeks 4–6 run UAT, brief owners on scenarios and variance controls, coach controller reviewers, and compare adoption and error rates with baseline. Maintain weekly controller office hours and a named owner per defect. Exit the pilot only after all material reconciliation and access defects are closed. Capture benefit measures monthly for three closes before proposing expansion.
