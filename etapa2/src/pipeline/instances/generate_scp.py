"""Generate synthetic Set Covering instances in the OR-Library text format.

The OR-Library sets leave a gap in difficulty: scpd1 (400x4000, 5 % density) is
solved by CBC and HiGHS in about 10 s, while scpnre1 (500x5000, 10 %) is not
solved in 60 s. Instances with a density in between (or a size in between) can
fall in the window where CBC and HiGHS take minutes and still solve.

The recipe follows the one that produced the OR-Library sets A to D:

* m rows, n = 10 m columns;
* every cell of the matrix covers with probability ``density``, independently;
* column costs are integers drawn uniformly from 1..100;
* every row is covered by at least one column and every column covers at least
  one row (an empty row or column is given one random column or row).

The output depends only on (rows, density, seed), so the same arguments always
give the same bytes. The file is a plain OR-Library file, so it goes through
the same converter and the same SHA-256 checks as the real ones.

    python3 -m pipeline.instances.generate_scp --rows 400 --density 0.07 --seed 1 \\
        --out ../../data/raw/orlib/syn400d07s1.txt

Name convention: ``syn<rows>d<density in %, two digits>s<seed>``.
These instances have no published optimum; correctness is checked by every
solver agreeing on the optimal objective whenever more than one proves it.
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

COLUMNS_PER_ROW = 10
COST_MIN, COST_MAX = 1, 100


def instance_name(rows: int, density: float, seed: int) -> str:
    return f"syn{rows}d{round(density * 100):02d}s{seed}"


def generate(rows: int, density: float, seed: int) -> str:
    """The instance as OR-Library text. Deterministic in (rows, density, seed)."""
    if rows < 1:
        raise ValueError("rows must be >= 1")
    if not 0 < density < 1:
        raise ValueError("density must be in (0, 1)")
    columns = COLUMNS_PER_ROW * rows
    rng = random.Random(f"scp-{rows}-{density}-{seed}")

    costs = [rng.randint(COST_MIN, COST_MAX) for _ in range(columns)]
    covering = [sorted(j for j in range(columns) if rng.random() < density) for _ in range(rows)]

    for i, cols in enumerate(covering):          # every row covered
        if not cols:
            covering[i] = [rng.randrange(columns)]
    used = {j for cols in covering for j in cols}
    for j in range(columns):                     # every column covers something
        if j not in used:
            i = rng.randrange(rows)
            covering[i] = sorted(set(covering[i]) | {j})

    lines = [f" {rows} {columns} "]
    lines += [" " + " ".join(str(c) for c in costs[start:start + 12]) + " "
              for start in range(0, columns, 12)]
    for cols in covering:
        lines.append(f" {len(cols)} ")
        lines += [" " + " ".join(str(j + 1) for j in cols[start:start + 12]) + " "
                  for start in range(0, len(cols), 12)]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--density", type=float, required=True, help="e.g. 0.07 for 7 %%")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, default=None,
                        help="output file; default data/raw/orlib/<name>.txt next to the repo root")
    args = parser.parse_args(argv)
    name = instance_name(args.rows, args.density, args.seed)
    out = args.out or Path(__file__).resolve().parents[4] / "data" / "raw" / "orlib" / f"{name}.txt"
    out.write_text(generate(args.rows, args.density, args.seed), encoding="ascii")
    print(f"{name} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
