"""Check that every solver and version runs the SAME instances.

The between-solver comparison needs one instance list for all solvers. This
check reads one or more design CSVs (for example the four blocks of a campaign)
and requires that, across all of them together:

* every (solver, version) target runs exactly the same set of instances;
* every instance has the same repetitions for every target (within one design);
* every instance has the same time limit for every target and every design.

It exits 0 and prints the common instance list when all hold, and exits 1 with
the first differences otherwise.

    python3 -m pipeline.design.check_common designs/campaign3-b1.csv designs/campaign3-b2.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path


def check(paths: list[Path]) -> tuple[list[str], list[str]]:
    """Return (problems, common_instances). ``problems`` is empty when all hold."""
    problems: list[str] = []
    instances_of: dict[str, set[str]] = defaultdict(set)          # target -> instances
    limits: dict[str, set[int]] = defaultdict(set)                # instance -> limits
    for path in paths:
        reps: dict[tuple[str, str], int] = defaultdict(int)       # (target, instance) -> n
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                target = f"{row['solver']} {row['version']}"
                instances_of[target].add(row["instance"])
                limits[row["instance"]].add(int(row["time_limit_seconds"]))
                reps[(target, row["instance"])] += 1
        per_instance: dict[str, dict[str, int]] = defaultdict(dict)
        for (target, instance), count in reps.items():
            per_instance[instance][target] = count
        for instance, counts in sorted(per_instance.items()):
            if len(set(counts.values())) > 1:
                problems.append(f"{path.name}: {instance} has different repetitions per target: {counts}")

    reference_target = sorted(instances_of)[0]
    reference = instances_of[reference_target]
    for target, instances in sorted(instances_of.items()):
        if instances != reference:
            missing = sorted(reference - instances)
            extra = sorted(instances - reference)
            problems.append(f"{target} differs from {reference_target}: "
                            f"missing {missing}, extra {extra}")
    for instance, values in sorted(limits.items()):
        if len(values) > 1:
            problems.append(f"{instance} has several time limits: {sorted(values)}")
    return problems, sorted(reference)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("designs", nargs="+", type=Path, help="design CSV files")
    args = parser.parse_args(argv)
    problems, common = check(args.designs)
    if problems:
        print("NOT COMMON:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"OK: every target runs the same {len(common)} instances: {', '.join(common)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
