# GLPK 5.0 pilot run

## Purpose and limits

First feasibility run of the OR-Library conversion and solve path. These are single exploratory runs, not the comparative experiment: no other solver/version was run, there are no repetitions, and the 60-second solver time limit was a safety cap rather than a final protocol choice.

## Environment and command

- Run date: 2026-11-04 (America/Sao_Paulo).
- Solver: GLPK 5.0 (`glpsol`). Full version output is in [`version.txt`](version.txt).
- Host visible to the run: WSL2, Ubuntu 24.04.2, x86_64, Intel Core i5-1135G7; see the environment observations in [`../../../etapa2/04-piloto-viabilidade.md`](../../../etapa2/04-piloto-viabilidade.md).
- Conversion: [`../../../scripts/orlib_scp_to_mps.py`](../../../scripts/orlib_scp_to_mps.py), from the preserved OR-Library text file to free-format MPS.
- Solve command per instance: `glpsol --freemps data/processed/orlib-mps/<instance>.mps --tmlim 60 -o data/runs/pilot-glpk-5.0/<instance>.solution.txt`; stdout and stderr were redirected to the matching `.log` file. `/usr/bin/time` recorded elapsed seconds and maximum resident set size.
- Inputs and converted MPS files are identified by SHA-256 manifests beside those files.

## Results

| Instance | GLPK status | Objective | Reference/check | Wall time | Max RSS |
|---|---|---:|---|---:|---:|
| `scp41` | Integer optimal | 429 | Matches published optimum | 0.02 s | 4,936 KiB |
| `scpa1` | Integer optimal | 253 | Matches published optimum | 6.27 s | 9,972 KiB |
| `scpnre1` | Integer non-optimal at time limit | 34 | Feasible incumbent; best dual bound 22; solver gap 35.3%. OR-Library reference is heuristic, not an optimality certificate. | 61.57 s | 47,152 KiB |

An independent check parsed the selected binary variables from each GLPK solution and the original set-covering input: every row was covered and the recomputed objective matched the reported objective (429, 253, and 34 respectively).

The `--tmlim 60` run took 61.57 seconds wall-clock for `scpnre1`; GLPK reported 61.4 seconds. The solver-side limit therefore is not a strict wall-clock cutoff. A final harness should enforce and record its own external wall-time limit, while retaining the solver's termination reason and any incumbent/bound written before termination.

## Artifacts

- `.log`: unmodified solver stdout/stderr.
- `.solution.txt`: GLPK solution report, including status, objective and variable/row values.
- `.resources`: wall-clock seconds and maximum RSS from `/usr/bin/time`.
- `.exit-code`: process exit status. GLPK returned zero even for the time-limited non-optimal run; classify from solver status/log as well as exit code.
- `version.txt`: solver version output.

Do not treat these observations as a solver-version comparison or as stable performance estimates. Repeat count, order randomization, CPU controls, and a common strict wall-time limit have not yet been settled.
