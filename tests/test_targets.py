"""Target selection and the era-build cache guard (specs/decisions/004-toolchain.md).

Run: python3 -m unittest discover -s tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from prepare_solvers import pending_toolchain  # noqa: E402
from solver_targets import ERA_TARGETS, TARGETS, select_targets  # noqa: E402

GLPK_ERA = next(t for t in ERA_TARGETS if t.attr == "glpk-4_60-era")

# Shape of `nix build --dry-run` output (Nix 2.35).
ONLY_SOLVER = """these 2 derivations will be built:
  /nix/store/aaaa-glpk-4.60.tar.gz.drv
  /nix/store/bbbb-glpk-4.60.drv
these 33 paths will be fetched (47.2 MiB download, 195.6 MiB unpacked):
  /nix/store/cccc-gcc-5.3.0
"""
TOOLCHAIN_MISSING = """these 3 derivations will be built:
  /nix/store/dddd-gcc-5.3.0.drv
  /nix/store/eeee-stdenv-linux.drv
  /nix/store/bbbb-glpk-4.60.drv
"""


class SelectTargets(unittest.TestCase):
    def test_default_is_current(self):
        self.assertEqual(select_targets(""), TARGETS)
        self.assertEqual(select_targets("current"), TARGETS)

    def test_era_and_all(self):
        self.assertEqual(select_targets("era"), ERA_TARGETS)
        self.assertEqual(select_targets("all"), TARGETS + ERA_TARGETS)

    def test_explicit_attributes_keep_order(self):
        chosen = select_targets("highs-1_2_2-era, glpk-4_60")
        self.assertEqual([t.attr for t in chosen], ["highs-1_2_2-era", "glpk-4_60"])

    def test_unknown_attribute(self):
        with self.assertRaises(ValueError):
            select_targets("glpk-9_9")

    def test_era_targets_mirror_current_releases(self):
        current = {(t.solver, t.version, t.reported_version) for t in TARGETS}
        for target in ERA_TARGETS:
            self.assertIn((target.solver, target.version, target.reported_version), current)
            self.assertNotEqual(target.toolchain, "current")
        self.assertEqual(len({t.attr for t in TARGETS + ERA_TARGETS}), len(TARGETS) + len(ERA_TARGETS))


class CacheGuard(unittest.TestCase):
    def test_solver_and_source_only(self):
        self.assertEqual(pending_toolchain(ONLY_SOLVER, GLPK_ERA), [])

    def test_toolchain_to_build_is_reported(self):
        self.assertEqual(pending_toolchain(TOOLCHAIN_MISSING, GLPK_ERA),
                         ["/nix/store/dddd-gcc-5.3.0.drv", "/nix/store/eeee-stdenv-linux.drv"])

    def test_nothing_to_build(self):
        self.assertEqual(pending_toolchain("these 2 paths will be fetched:\n  /nix/store/x-glpk-4.60\n", GLPK_ERA), [])


if __name__ == "__main__":
    unittest.main()
