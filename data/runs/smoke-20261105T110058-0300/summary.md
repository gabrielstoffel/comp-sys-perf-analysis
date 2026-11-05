# Solver smoke matrix (preliminary)

> Single-run checks of build, version, input parsing, status classification, objective extraction and solution verification. Not comparative performance results: one observation per cell, 60 s guard limit.

| Solver | Version | Instance | Build | Status | Objective | Dual bound | Gap (%) | Nodes | Wall (s) | Max RSS (MiB) | Solution check | Reference |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| CBC | 2.10.13 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.02037 | 17.3 | ok | match |
| CBC | 2.10.13 | scpa1 | ok | optimal | 253 | 253 | 0 | 28 | 0.7314 | 32.5 | ok | match |
| CBC | 2.10.13 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 4064 | 60.1 | 157.6 | ok | not_applicable |
| CBC | 2.9.10 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.0238 | 16.5 | ok | match |
| CBC | 2.9.10 | scpa1 | ok | optimal | 253 | 253 | 0 | 32 | 0.6025 | 30.0 | ok | match |
| CBC | 2.9.10 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 4197 | 60.45 | 223.7 | ok | not_applicable |
| GLPK | 4.60 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.01793 | 4.4 | ok | match |
| GLPK | 4.60 | scpa1 | ok | optimal | 253 | 253 | 0 | 825 | 5.889 | 9.3 | ok | match |
| GLPK | 4.60 | scpnre1 | ok | feasible_limit | 34 | 22 | 35.29 | 16 | 61.09 | 45.4 | ok | not_applicable |
| GLPK | 5.0 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.02013 | 4.8 | ok | match |
| GLPK | 5.0 | scpa1 | ok | optimal | 253 | 253 | 0 | 743 | 6.044 | 9.6 | ok | match |
| GLPK | 5.0 | scpnre1 | ok | feasible_limit | 34 | 22 | 35.29 | 16 | 61.32 | 45.4 | ok | not_applicable |
| HiGHS | 1.15.1 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.0258 | 11.6 | ok | match |
| HiGHS | 1.15.1 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 4.487 | 114.3 | ok | match |
| HiGHS | 1.15.1 | scpnre1 | ok | feasible_limit | 29 | 25 | 13.79 | 4651 | 60.14 | 326.8 | ok | not_applicable |
| HiGHS | 1.2.2 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.02119 | 9.7 | ok | match |
| HiGHS | 1.2.2 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 5.33 | 120.2 | ok | match |
| HiGHS | 1.2.2 | scpnre1 | ok | feasible_limit | 29 | 25 | 13.79 | 4788 | 60.08 | 340.7 | ok | not_applicable |

Gap is recomputed by the harness as 100·(primal − dual)/|primal|. Nodes are solver-specific and comparable only across versions of the same solver (see specs/features/001-harness-metrics.md).

See `results.csv`, `manifest.json`, `environment.txt` and `raw/` for the complete record.
