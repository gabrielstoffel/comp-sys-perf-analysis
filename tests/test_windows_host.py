"""Tests for scripts/windows_host.py (parsing and checks; no Windows needed).

Fixtures windows-powercfg-*.pt-BR.txt are real `powercfg.exe` output captured on
2026-11-05 on a Portuguese (pt-BR) Windows 11 machine, decoded from cp850.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import windows_host as wh  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def state(guid=wh.PLAN_GUID, maximum=99, minimum=100, boost=0, battery_status=2):
    return {
        "available": True,
        "active_scheme": {"guid": guid, "name": "x"},
        "processor_settings": {
            "PROCTHROTTLEMAX": {"ac": maximum, "dc": maximum},
            "PROCTHROTTLEMIN": {"ac": minimum, "dc": minimum},
            "PERFBOOSTMODE": {"ac": boost, "dc": boost},
        },
        "wmi": {"on_ac_power": None if battery_status is None else battery_status == 2},
    }


class ParseTests(unittest.TestCase):
    def test_active_scheme_pt_br(self):
        self.assertEqual(wh.parse_active_scheme(fixture("windows-powercfg-getactivescheme.pt-BR.txt")),
                         {"guid": "381b4222-f694-41f0-9685-ff5bb260df2e", "name": "Equilibrado"})

    def test_setting_pt_br(self):
        self.assertEqual(wh.parse_setting(fixture("windows-powercfg-qh-procthrottlemin.pt-BR.txt")),
                         {"ac": 15, "dc": 5})

    def test_enum_setting_pt_br(self):
        # PERFBOOSTMODE lists possible values as "000"…"006" (not 0x…); only the AC/DC indexes are hex.
        self.assertEqual(wh.parse_setting(fixture("windows-powercfg-qh-perfboostmode.pt-BR.txt")),
                         {"ac": 2, "dc": 2})

    def test_setting_english_layout(self):
        text = ("  Minimum Possible Setting: 0x00000000\n  Maximum Possible Setting: 0x00000064\n"
                "  Possible Settings increment: 0x00000001\n"
                "Current AC Power Setting Index: 0x00000063\nCurrent DC Power Setting Index: 0x00000064\n")
        self.assertEqual(wh.parse_setting(text), {"ac": 99, "dc": 100})

    def test_unparseable(self):
        self.assertEqual(wh.parse_setting(None), {"ac": None, "dc": None})
        self.assertEqual(wh.parse_active_scheme(""), {"guid": None, "name": None})


class CheckTests(unittest.TestCase):
    def test_benchmark_plan_passes(self):
        self.assertEqual(wh.problems(state()), [])

    def test_balanced_plan_fails_each_setting(self):
        text = "\n".join(wh.problems(state(guid="381b4222-f694-41f0-9685-ff5bb260df2e", maximum=100, minimum=15, boost=2)))
        for expected in ("power plan", "PROCTHROTTLEMAX = 100", "PROCTHROTTLEMIN = 15", "PERFBOOSTMODE = 2"):
            self.assertIn(expected, text)

    def test_battery_reported(self):
        self.assertTrue(any("battery" in p for p in wh.problems(state(battery_status=1))))

    def test_unavailable(self):
        self.assertTrue(wh.problems({"available": False, "reason": "not WSL"})[0].startswith("Windows host"))


class SampleTests(unittest.TestCase):
    def test_read_and_summarize(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.csv"
            path.write_text("epoch_ms,total_performance_pct,max_cpu_performance_pct,frequency_mhz\n"
                            "1000,96,99,1664\r\n2000,97,98,1664\nbroken\n3000,250,280,1676\n")
            samples = wh.read_samples(path)
        self.assertEqual(len(samples), 3)
        summary = wh.summarize(samples, 900, 2100)
        self.assertEqual(summary["host_samples"], 2)
        self.assertEqual(summary["host_max_cpu_perf_pct_max"], 99)
        self.assertAlmostEqual(summary["host_total_perf_pct_mean"], 96.5)
        self.assertEqual(wh.summarize(samples, 5000, 6000)["host_samples"], 0)


if __name__ == "__main__":
    unittest.main()
