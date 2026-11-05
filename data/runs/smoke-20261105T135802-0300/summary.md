# Solver smoke matrix (preliminary)

> Single-run checks of build, version, input parsing, status classification, objective extraction and solution verification. Not comparative performance results: one observation per cell, 60 s guard limit.

| Solver | Version | Instance | Build | Status | Objective | Dual bound | Gap (%) | Nodes | Wall (s) | Max RSS (MiB) | Solution check | Reference |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| CBC | 2.10.13 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.02641 | 17.6 | ok | match |
| CBC | 2.10.13 | scpa1 | ok | optimal | 253 | 253 | 0 | 28 | 0.9342 | 32.6 | ok | match |
| CBC | 2.10.13 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 2458 | 60.09 | 156.4 | ok | not_applicable |
| CBC | 2.9.10 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.03132 | 16.8 | ok | match |
| CBC | 2.9.10 | scpa1 | ok | optimal | 253 | 253 | 0 | 32 | 0.975 | 30.1 | ok | match |
| CBC | 2.9.10 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 2370 | 60.02 | 222.9 | ok | not_applicable |
| GLPK | 4.60 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.02872 | 4.5 | ok | match |
| GLPK | 4.60 | scpa1 | ok | optimal | 253 | 253 | 0 | 825 | 8.345 | 9.3 | ok | match |
| GLPK | 4.60 | scpnre1 | ok | feasible_limit | 34 | 22 | 35.29 | 15 | 61.31 | 45.5 | ok | not_applicable |
| GLPK | 5.0 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.02664 | 4.6 | ok | match |
| GLPK | 5.0 | scpa1 | ok | optimal | 253 | 253 | 0 | 743 | 6.883 | 9.6 | ok | match |
| GLPK | 5.0 | scpnre1 | ok | feasible_limit | 34 | 22 | 35.29 | 14 | 61.45 | 45.5 | ok | not_applicable |
| HiGHS | 1.15.1 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.05409 | 11.6 | ok | match |
| HiGHS | 1.15.1 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 7.146 | 115.0 | ok | match |
| HiGHS | 1.15.1 | scpnre1 | ok | feasible_limit | 29 | 25 | 13.79 | 3091 | 59.97 | 258.4 | ok | not_applicable |
| HiGHS | 1.2.2 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.03606 | 9.8 | ok | match |
| HiGHS | 1.2.2 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 7.608 | 120.0 | ok | match |
| HiGHS | 1.2.2 | scpnre1 | ok | feasible_limit | 29 | 24 | 17.24 | 3727 | 59.95 | 335.4 | ok | not_applicable |

Gap is recomputed by the harness as 100·(primal − dual)/|primal|. Nodes are solver-specific and comparable only across versions of the same solver (see specs/features/001-harness-metrics.md).

See `results.csv`, `manifest.json`, `environment.txt` and `raw/` for the complete record.
