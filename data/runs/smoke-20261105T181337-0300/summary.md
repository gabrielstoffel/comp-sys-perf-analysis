# Solver smoke matrix (preliminary)

> Single-run checks of build, version, input parsing, status classification, objective extraction and solution verification. Not comparative performance results: one observation per cell, 60 s guard limit.

| Solver | Version | Instance | Build | Status | Objective | Dual bound | Gap (%) | Nodes | Wall (s) | Max RSS (MiB) | Host perf max (%) | Solution check | Reference |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| CBC | 2.10.13 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.02984 | 17.1 | — | ok | match |
| CBC | 2.10.13 | scpa1 | ok | optimal | 253 | 253 | 0 | 28 | 1.113 | 32.5 | 99 | ok | match |
| CBC | 2.10.13 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 2058 | 59.91 | 156.4 | 100 | ok | not_applicable |
| CBC | 2.9.10 | scp41 | ok | optimal | 429 | 429 | 0 | 0 | 0.03989 | 16.7 | — | ok | match |
| CBC | 2.9.10 | scpa1 | ok | optimal | 253 | 253 | 0 | 32 | 0.9975 | 30.0 | 100 | ok | match |
| CBC | 2.9.10 | scpnre1 | ok | feasible_limit | 29 | 21.379 | 26.28 | 1933 | 60.17 | 223.0 | 100 | ok | not_applicable |
| GLPK | 4.60 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.03199 | 4.5 | — | ok | match |
| GLPK | 4.60 | scpa1 | ok | optimal | 253 | 253 | 0 | 825 | 9.21 | 9.4 | 100 | ok | match |
| GLPK | 4.60 | scpnre1 | ok | feasible_limit | 34 | 22 | 35.29 | 15 | 61.12 | 45.3 | 100 | ok | not_applicable |
| GLPK | 5.0 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.03413 | 4.6 | — | ok | match |
| GLPK | 5.0 | scpa1 | ok | optimal | 253 | 253 | 0 | 743 | 8.047 | 9.6 | 100 | ok | match |
| GLPK | 5.0 | scpnre1 | ok | feasible_limit | 34 | 22 | 35.29 | 14 | 61.22 | 45.6 | 101 | ok | not_applicable |
| HiGHS | 1.15.1 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.04794 | 11.6 | — | ok | match |
| HiGHS | 1.15.1 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 7.651 | 114.7 | 100 | ok | match |
| HiGHS | 1.15.1 | scpnre1 | ok | feasible_limit | 29 | 24 | 17.24 | 2689 | 59.94 | 247.8 | 100 | ok | not_applicable |
| HiGHS | 1.2.2 | scp41 | ok | optimal | 429 | 429 | 0 | 1 | 0.03972 | 9.7 | — | ok | match |
| HiGHS | 1.2.2 | scpa1 | ok | optimal | 253 | 253 | 0 | 1 | 8.44 | 120.8 | 100 | ok | match |
| HiGHS | 1.2.2 | scpnre1 | ok | feasible_limit | 29 | 24 | 17.24 | 3110 | 59.85 | 239.3 | 100 | ok | not_applicable |

Host perf max: highest per-CPU processor performance Windows reported during the run, in % of nominal (turbo raises it well above 100; runs above 110 are flagged when the benchmark plan is active); empty when no 1 s sample fell inside the run or not under WSL (see specs/features/008-windows-host-controls.md).

Gap is recomputed by the harness as 100·(primal − dual)/|primal|. Nodes are solver-specific and comparable only across versions of the same solver (see specs/features/001-harness-metrics.md).

See `results.csv`, `manifest.json`, `environment.txt` and `raw/` for the complete record.
