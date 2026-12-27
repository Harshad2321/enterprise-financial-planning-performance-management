# Finora delivery record

## Implemented

Deterministic USD journal seed, opening balances, three financial statements, entity and consolidated reports, group elimination, segment profit, working capital, variance attribution, exception register, forecast evaluation, scenario workspace, versioned budget drivers, approval and audit controls. Latest approved revisions appear in historical variance reporting alongside the original-budget analysis. Deliverables include screenshots, a recalculated workbook, a sixteen-slide deck, a Power BI source package, and consulting and portfolio materials.

## Verified

- Ten automated Python tests passed. The accounting suite covers 108 month-scope combinations and 9,526 journal lines. The workflow tests cover permissions, rejection, revision, approval, locking, scenario persistence and exception closure.
- Edge rendered eleven main workspaces and the 390 px executive layout. The browser walkthrough tested guest sign-in, conservative scenario output, budget submission, controller approval, approved-versus-actual reporting and corresponding audit history. Latest executive sign-in to chart was 200.3 ms on the local test harness, one run.
- Microsoft Excel opened and recalculated the workbook. Three reconciliation differences were zero. FY2025 revenue was $6,496,248.00. Editing the three conservative inputs gave the same cash effect as the Python case to the cent, then the assumptions were reset and saved.
- Independent CSV aggregation tied FY2025 Group revenue of $6,496,248.00, COGS of $4,175,442.40, closing cash of $2,686,253.60 and original revenue budget of $6,312,166.60 to the published report figures. This is export parity. Power BI DAX evaluation requires Desktop.
- Rendered and inspected all sixteen deck slides using the authoring runtime. The exported PPTX package contains three editable charts and their embedded workbooks. PowerPoint rendering was not used.
- Docker Compose built the image, started its service and reported healthy. The in-container health endpoint returned ready.

## Local benchmark

Windows 11 build 26300, Intel x64 Family 6 Model 186, Python 3.12.10, one process, in-memory SQLite and the 9,526-line seed. The initialization sample took 20.72 ms. Each operation ran 100 times with no network transfer.

| Workload | Median ms | p95 ms |
|---|---:|---:|
| Group financial statements | 2.751 | 4.344 |
| Conservative scenario arithmetic | 0.014 | 0.015 |
| Group and two entity statements | 6.546 | 7.871 |

Run `python evidence.py` to reproduce and record results for your machine. See `python verify_outputs.py` for export parity checks.

## Remaining scope

- Power BI Desktop was unavailable. The alternative provides Power Query, DAX, model relationships, report instructions and independently reconciled CSVs. A native report, visuals and DAX runtime verification are pending.
- The model uses one reporting and functional currency, full ownership and one predefined intercompany advance. FX translation, manual adjusting journals, reversals, approval gates for period close, dynamic elimination matching and statutory reporting need additional design.
- Planning versions use blended monthly entity inputs. Department and cost-center planning, annual top-down allocation, full headcount schedules, configurable plan methods and approved capex variance remain future work. Dataset is wholly fictional. New raw-source integration, data quality monitoring and general ingestion are outside the implemented seed pipeline.
- Forecasts are separate series with one-step backtests. A separate holdout evaluation, reconciliation across forecast series and multihorizon coverage remain pending. Cash scenario reports changes relative to the selected historical window.
- The Excel model covers FY2025 Group and editable scenario drivers. It uses verified extracts for fixed preset results and has no direct live connection to application budgets. Full monthly Excel planning schedules and a linked three-statement forecast remain pending.
- The architecture is scoped for local demonstration. Multi-user load testing, production identity, stronger operational controls and public deployment are pending. The process diagrams show workflow logic in Mermaid. A formal BPMN model was not authored.
- The public repository packages a reproducible local demonstration. The listed scope limitations apply to this release.
