# Solver smoke matrix (preliminary)

> These single-run checks validate build, input parsing, solver status and objective extraction. They are not comparative performance results; the time limit is a guard, not the final protocol.

Rows: 18 solver-version-instance combinations. Wall times are single exploratory observations.

| Solver | Version | Instance | Build | Status | Objective | Wall (s) | Reference |
|---|---:|---|---|---|---:|---:|---|
| CBC | 2.10.13 | scp41 | ok | optimal | 429 | 0.029652 | match |
| CBC | 2.10.13 | scpa1 | ok | optimal | 253 | 0.899087 | match |
| CBC | 2.10.13 | scpnre1 | ok | feasible_limit | 29 | 60.278765 | not_applicable |
| CBC | 2.9.10 | scp41 | failed | not_run | — | — | not_run |
| CBC | 2.9.10 | scpa1 | failed | not_run | — | — | not_run |
| CBC | 2.9.10 | scpnre1 | failed | not_run | — | — | not_run |
| GLPK | 4.60 | scp41 | failed | not_run | — | — | not_run |
| GLPK | 4.60 | scpa1 | failed | not_run | — | — | not_run |
| GLPK | 4.60 | scpnre1 | failed | not_run | — | — | not_run |
| GLPK | 5.0 | scp41 | ok | optimal | 429 | 0.026999 | match |
| GLPK | 5.0 | scpa1 | ok | optimal | 253 | 7.643503 | match |
| GLPK | 5.0 | scpnre1 | ok | feasible_limit | 34 | 61.327559 | not_applicable |
| HiGHS | 1.15.1 | scp41 | ok | unclassified | — | 0.039114 | not_applicable |
| HiGHS | 1.15.1 | scpa1 | ok | unclassified | — | 6.777341 | not_applicable |
| HiGHS | 1.15.1 | scpnre1 | ok | timeout_no_solution | — | 60.151450 | not_applicable |
| HiGHS | 1.2.2 | scp41 | failed | not_run | — | — | not_run |
| HiGHS | 1.2.2 | scpa1 | failed | not_run | — | — | not_run |
| HiGHS | 1.2.2 | scpnre1 | failed | not_run | — | — | not_run |

Status counts by solver-version:

| Solver | Version | Status counts |
|---|---:|---|
| CBC | 2.10.13 | feasible_limit: 1, optimal: 2 |
| CBC | 2.9.10 | not_run: 3 |
| GLPK | 4.60 | not_run: 3 |
| GLPK | 5.0 | feasible_limit: 1, optimal: 2 |
| HiGHS | 1.15.1 | timeout_no_solution: 1, unclassified: 2 |
| HiGHS | 1.2.2 | not_run: 3 |

See `results.csv`, `manifest.json`, and `raw/` for the complete record.
