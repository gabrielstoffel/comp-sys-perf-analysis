# Solver smoke matrix (preliminary)

> Single-run checks of build, version, input parsing, status classification, objective extraction and solution verification. Not comparative performance results: one observation per cell, 60 s guard limit.

| Solver | Version | Instance | Build | Status | Objective | Dual bound | Gap (%) | Nodes | Wall (s) | Max RSS (MiB) | Solution check | Reference |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| CBC | 2.10.13 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.01562 | 17.6 | ok | match |
| CBC | 2.10.13 | scpa1 | ok | optimal | 253 | 253 | 0 | 28 | 0.4739 | 31.3 | ok | match |
| CBC | 2.10.13 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 7606 | 60.14 | 156.3 | ok | not_applicable |
| CBC | 2.9.10 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.01393 | 16.6 | ok | match |
| CBC | 2.9.10 | scpa1 | ok | optimal | 253 | 253 | 0 | 32 | 0.5025 | 30.1 | ok | match |
| CBC | 2.9.10 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 7365 | 60.17 | 224.1 | ok | not_applicable |
| GLPK | 4.60 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.01268 | 4.5 | ok | match |
| GLPK | 4.60 | scpa1 | ok | optimal | 253 | 253 | 0 | 825 | 4.18 | 9.4 | ok | match |
| GLPK | 4.60 | scpnre1 | ok | feasible_limit | 34 | 23 | 32.35 | 22 | 60.65 | 45.9 | ok | not_applicable |
| GLPK | 5.0 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.01373 | 4.5 | ok | match |
| GLPK | 5.0 | scpa1 | ok | optimal | 253 | 253 | 0 | 743 | 3.853 | 9.5 | ok | match |
| GLPK | 5.0 | scpnre1 | ok | feasible_limit | 34 | 23 | 32.35 | 21 | 60.69 | 45.8 | ok | not_applicable |
| HiGHS | 1.15.1 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.01672 | 11.6 | ok | match |
| HiGHS | 1.15.1 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 3.394 | 119.3 | ok | match |
| HiGHS | 1.15.1 | scpnre1 | ok | feasible_limit | 29 | 25 | 13.79 | 9469 | 60.12 | 391.9 | ok | not_applicable |
| HiGHS | 1.2.2 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.01284 | 9.8 | ok | match |
| HiGHS | 1.2.2 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 3.638 | 121.9 | ok | match |
| HiGHS | 1.2.2 | scpnre1 | ok | feasible_limit | 29 | 26 | 10.34 | 10953 | 60.11 | 386.7 | ok | not_applicable |

Gap is recomputed by the harness as 100·(primal − dual)/|primal|. Nodes are solver-specific and comparable only across versions of the same solver (see specs/features/001-harness-metrics.md).

See `results.csv`, `manifest.json`, `environment.txt` and `raw/` for the complete record.
