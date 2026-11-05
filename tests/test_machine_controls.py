"""Tests for scripts/machine_controls.py using fake /sys and /proc trees."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import machine_controls as mc  # noqa: E402


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n")


def fake_machine(root: Path, *, controlled: bool) -> tuple[Path, Path]:
    sys_root, proc = root / "sys", root / "proc"
    cpu = sys_root / "devices/system/cpu"
    write(cpu / "online", "0-3")
    write(cpu / "smt/control", "off" if controlled else "on")
    write(cpu / "smt/active", "0" if controlled else "1")
    write(cpu / "intel_pstate/no_turbo", "1" if controlled else "0")
    write(cpu / "isolated", "3" if controlled else "")
    write(cpu / "nohz_full", "3" if controlled else "(null)")
    for n in range(4):
        policy = cpu / f"cpu{n}/cpufreq"
        write(policy / "scaling_governor", "performance" if controlled else "powersave")
        write(policy / "scaling_min_freq", "2400000" if controlled else "400000")
        write(policy / "scaling_max_freq", "2400000" if controlled else "4200000")
        write(policy / "scaling_cur_freq", "2400000")
        write(policy / "base_frequency", "2400000")
    write(sys_root / "class/thermal/thermal_zone0/type", "x86_pkg_temp")
    write(sys_root / "class/thermal/thermal_zone0/temp", "47000")
    write(proc / "cpuinfo", "flags\t\t: fpu vme sse2" + ("" if controlled else " hypervisor"))
    write(proc / "loadavg", "0.12 0.20 0.30 1/200 999")
    write(proc / "cmdline", "nosmt isolcpus=3")
    return sys_root, proc


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_cpu_list(self):
        self.assertEqual(mc.parse_cpu_list("0-2,5"), [0, 1, 2, 5])
        self.assertEqual(mc.parse_cpu_list(""), [])
        self.assertEqual(mc.parse_cpu_list("(null)"), [])

    def test_controlled_machine_passes(self):
        state = mc.snapshot(*fake_machine(self.root, controlled=True))
        self.assertEqual(mc.problems(state, 3), [])
        sample = mc.point_sample(state, 3)
        self.assertEqual(sample, {"load_1m": 0.12, "cur_khz": 2400000, "max_temp_c": 47.0})

    def test_uncontrolled_machine_reports_each_control(self):
        state = mc.snapshot(*fake_machine(self.root, controlled=False))
        text = "\n".join(mc.problems(state, 3))
        for expected in ("hypervisor", "SMT", "Turbo", "governor powersave", "not fixed", "not isolated"):
            self.assertIn(expected, text)

    def test_missing_pinning_reported(self):
        state = mc.snapshot(*fake_machine(self.root, controlled=True))
        self.assertTrue(any("pinning" in p for p in mc.problems(state, None)))

    def test_no_cpufreq_reported(self):
        state = mc.snapshot(self.root / "empty-sys", self.root / "empty-proc")
        self.assertTrue(any("cpufreq" in p for p in mc.problems(state, None)))

    def test_load_wait(self):
        loads = iter([1.5, 1.0, 0.5])
        load, waited = mc.wait_for_low_load(0.8, timeout=10, poll=0, read=lambda: next(loads))
        self.assertEqual(load, 0.5)
        self.assertGreaterEqual(waited, 0.0)
        self.assertEqual(mc.wait_for_low_load(None, read=lambda: 2.0), (2.0, 0.0))


if __name__ == "__main__":
    unittest.main()
