"""Tests for pipeline.solvers (feature 002): catalogue, probe model, banners,
objectives, and the ELF .comment compiler reader.

These run without Nix or any solver binary. The end-to-end build/probe/compiler
verification runs on the campaign machine via prepare_solvers.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import struct
import unittest
from datetime import date
from pathlib import Path

from pipeline.solvers.solvers import (
    CatalogError,
    SolverBuild,
    SolverBuildError,
    banner_version,
    check_compiler,
    comment_gcc_versions,
    objective_value,
    parse_catalog,
    probe_model_text,
    resolve,
    select_targets,
)


def _entry(**over):
    base = {
        "attr": "glpk-4_60", "solver": "GLPK", "version": "4.60",
        "release_date": "2016-04-01", "toolchain": "current", "nixpkgs": "13e53762c5af",
        "compiler": "16.2.0", "executable": "glpsol", "reported_version": "4.60",
        "out_path": "/nix/store/aaa-glpk-4.60",
    }
    base.update(over)
    return base


class CatalogTests(unittest.TestCase):
    def test_valid_entry_parses(self):
        catalog = parse_catalog(json.dumps({"glpk-4_60": _entry()}))
        target = catalog["glpk-4_60"]
        self.assertEqual(target.solver, "GLPK")
        self.assertEqual(target.compiler, "16.2.0")
        self.assertEqual(target.release_date, date(2016, 4, 1))
        self.assertEqual(target.out_path, Path("/nix/store/aaa-glpk-4.60"))
        self.assertFalse(target.is_era)

    def test_era_entry_is_marked_era(self):
        catalog = parse_catalog(json.dumps({
            "glpk-4_60-era": _entry(attr="glpk-4_60-era", toolchain="nixos-16.03",
                                    compiler="5.3.0", out_path="/nix/store/bbb-glpk-4.60"),
        }))
        self.assertTrue(catalog["glpk-4_60-era"].is_era)
        self.assertEqual(catalog["glpk-4_60-era"].compiler, "5.3.0")

    def test_missing_field_is_error(self):
        entry = _entry()
        del entry["compiler"]
        with self.assertRaises(CatalogError) as ctx:
            parse_catalog(json.dumps({"glpk-4_60": entry}))
        self.assertIn("compiler", str(ctx.exception))

    def test_wrong_type_is_error(self):
        with self.assertRaises(CatalogError):
            parse_catalog(json.dumps({"glpk-4_60": _entry(version=460)}))

    def test_unknown_solver_is_error(self):
        with self.assertRaises(CatalogError):
            parse_catalog(json.dumps({"glpk-4_60": _entry(solver="SCIP")}))

    def test_era_suffix_must_match_toolchain(self):
        # toolchain says era but attr lacks -era
        with self.assertRaises(CatalogError):
            parse_catalog(json.dumps({"glpk-4_60": _entry(toolchain="nixos-16.03")}))

    def test_out_path_must_be_store_path(self):
        with self.assertRaises(CatalogError):
            parse_catalog(json.dumps({"glpk-4_60": _entry(out_path="/tmp/glpk")}))

    def test_bad_release_date_is_error(self):
        with self.assertRaises(CatalogError):
            parse_catalog(json.dumps({"glpk-4_60": _entry(release_date="2016-13-01")}))

    def test_duplicate_version_in_same_solver_toolchain_is_error(self):
        with self.assertRaises(CatalogError):
            parse_catalog(json.dumps({
                "glpk-4_60": _entry(),
                "glpk-4_60-copy": _entry(attr="glpk-4_60-copy", out_path="/nix/store/ccc-glpk-4.60"),
            }))

    def test_non_object_is_error(self):
        with self.assertRaises(CatalogError):
            parse_catalog("[]")


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.catalog = parse_catalog(json.dumps({
            "glpk-4_60": _entry(),
            "cbc-2_9_10": _entry(attr="cbc-2_9_10", solver="CBC", version="2.9.10",
                                 executable="cbc", reported_version="2.9.10",
                                 release_date="2019-02-23", out_path="/nix/store/ddd-cbc-2.9.10"),
            "glpk-4_60-era": _entry(attr="glpk-4_60-era", toolchain="nixos-16.03",
                                    compiler="5.3.0", out_path="/nix/store/eee-glpk-4.60"),
        }))

    def test_all(self):
        self.assertEqual(len(select_targets(self.catalog, "all")), 3)

    def test_current_excludes_era(self):
        attrs = {t.attr for t in select_targets(self.catalog, "current")}
        self.assertEqual(attrs, {"glpk-4_60", "cbc-2_9_10"})

    def test_era_only(self):
        attrs = {t.attr for t in select_targets(self.catalog, "era")}
        self.assertEqual(attrs, {"glpk-4_60-era"})

    def test_by_solver(self):
        attrs = {t.attr for t in select_targets(self.catalog, "solver:GLPK")}
        self.assertEqual(attrs, {"glpk-4_60", "glpk-4_60-era"})

    def test_explicit_list_preserves_order_and_dedupes(self):
        picked = select_targets(self.catalog, "cbc-2_9_10,glpk-4_60,cbc-2_9_10")
        self.assertEqual([t.attr for t in picked], ["cbc-2_9_10", "glpk-4_60"])

    def test_unknown_solver_raises(self):
        with self.assertRaises(ValueError):
            select_targets(self.catalog, "solver:SCIP")

    def test_unknown_attr_raises(self):
        with self.assertRaises(ValueError):
            select_targets(self.catalog, "glpk-9_9")


class BannerTests(unittest.TestCase):
    def test_glpk_4x(self):
        self.assertEqual(banner_version("GLPK", "GLPSOL: GLPK LP/MIP Solver, v4.60"), "4.60")

    def test_glpk_5x(self):
        self.assertEqual(banner_version("GLPK", "GLPSOL--GLPK LP/MIP Solver 5.0"), "5.0")

    def test_cbc(self):
        self.assertEqual(banner_version("CBC", "Version: 2.10.13"), "2.10.13")

    def test_highs_122_reports_121(self):
        self.assertEqual(banner_version("HiGHS", "Running HiGHS 1.2.1 [date: x]"), "1.2.1")

    def test_highs_recent(self):
        self.assertEqual(banner_version("HiGHS", "Running HiGHS 1.15.1 (git hash: n/a)"), "1.15.1")

    def test_no_banner(self):
        self.assertIsNone(banner_version("CBC", "nothing here"))


class ObjectiveTests(unittest.TestCase):
    # Real final-objective lines from each version's probe output
    # (data/runs/prepare-20261106T121332-0300). The probe found objective 1.
    def test_glpk(self):
        text = "+     2: >>>>>   1.000000000e+00 >=   1.000000000e+00   0.0% (1; 0)\n" \
               "+     2: mip =   1.000000000e+00 >=     tree is empty   0.0% (0; 1)\n" \
               "INTEGER OPTIMAL SOLUTION FOUND"
        self.assertEqual(objective_value("GLPK", text), 1.0)

    def test_glpk_ignores_intermediate_mip_lines(self):
        text = "+     2: mip =     not found yet >=              -inf        (1; 0)\n" \
               "+     2: mip =   1.000000000e+00 >=     tree is empty   0.0% (0; 1)"
        self.assertEqual(objective_value("GLPK", text), 1.0)

    def test_cbc(self):
        # CBC prints decoy lines before the real objective; must pick the right one.
        text = "Continuous objective value is 1 - 0.00 seconds\n" \
               "Cuts at root node changed objective from 1 to -1.79769e+308\n" \
               "Result - Optimal solution found\n" \
               "Objective value:                1.00000000"
        self.assertEqual(objective_value("CBC", text), 1.0)

    def test_highs(self):
        text = "Solving report\n  Status            Optimal\n  Primal bound      1\n  Dual bound        1"
        self.assertEqual(objective_value("HiGHS", text), 1.0)

    def test_missing(self):
        self.assertIsNone(objective_value("GLPK", "no objective printed"))


class ProbeModelTests(unittest.TestCase):
    def test_probe_model_is_marker_free_set_cover(self):
        text = probe_model_text()
        # The old probe's bug was MARKER INTORG lines; the fix uses BV bounds.
        self.assertNotIn("MARKER", text)
        self.assertIn("BV BND1", text)
        self.assertIn("ROWS", text)
        self.assertIn("COLUMNS", text)
        self.assertIn("ENDATA", text)
        # Two columns, one covering row: optimum is objective 1.
        self.assertEqual(text.count("BV BND1"), 2)


# --- synthetic ELF64 with a .comment section for the compiler reader ---------

def _make_elf64(comment: bytes, *, little: bool = True) -> bytes:
    """Smallest ELF64 the reader needs: header + 2 sections (.comment, .shstrtab)."""
    end = "<" if little else ">"
    ehsize = 64
    shentsize = 64
    # Layout: [ehdr][.comment data][.shstrtab data][section headers]
    shstrtab = b"\x00.comment\x00.shstrtab\x00"
    comment_off = ehsize
    shstr_off = comment_off + len(comment)
    sh_off = shstr_off + len(shstrtab)
    shnum = 3  # null, .comment, .shstrtab
    shstrndx = 2

    ehdr = bytearray(ehsize)
    ehdr[0:4] = b"\x7fELF"
    ehdr[4] = 2                      # ELFCLASS64
    ehdr[5] = 1 if little else 2     # endianness
    ehdr[6] = 1                      # version
    struct.pack_into(end + "H", ehdr, 0x10, 2)     # e_type ET_EXEC
    struct.pack_into(end + "H", ehdr, 0x12, 0x3E)  # e_machine x86-64
    struct.pack_into(end + "I", ehdr, 0x14, 1)     # e_version
    struct.pack_into(end + "Q", ehdr, 0x28, sh_off)       # e_shoff
    struct.pack_into(end + "H", ehdr, 0x34, ehsize)       # e_ehsize
    struct.pack_into(end + "H", ehdr, 0x3A, shentsize)    # e_shentsize
    struct.pack_into(end + "H", ehdr, 0x3C, shnum)        # e_shnum
    struct.pack_into(end + "H", ehdr, 0x3E, shstrndx)     # e_shstrndx

    def sh(name_off, sh_type, offset, size):
        b = bytearray(shentsize)
        struct.pack_into(end + "I", b, 0x00, name_off)
        struct.pack_into(end + "I", b, 0x04, sh_type)
        struct.pack_into(end + "Q", b, 0x18, offset)
        struct.pack_into(end + "Q", b, 0x20, size)
        return bytes(b)

    null_sh = bytes(shentsize)
    comment_name = shstrtab.index(b".comment")
    shstr_name = shstrtab.index(b".shstrtab")
    comment_sh = sh(comment_name, 1, comment_off, len(comment))     # SHT_PROGBITS
    shstr_sh = sh(shstr_name, 3, shstr_off, len(shstrtab))          # SHT_STRTAB

    return bytes(ehdr) + comment + shstrtab + null_sh + comment_sh + shstr_sh


class ElfCommentTests(unittest.TestCase):
    def _write(self, data: bytes) -> Path:
        import tempfile
        tmp = Path(tempfile.mkdtemp()) / "obj"
        tmp.write_bytes(data)
        return tmp

    def test_single_gcc_version(self):
        path = self._write(_make_elf64(b"\x00GCC: (GNU) 16.2.0\x00"))
        self.assertEqual(comment_gcc_versions(path), ["16.2.0"])

    def test_multiple_versions_deduplicated_in_order(self):
        path = self._write(_make_elf64(
            b"\x00GCC: (GNU) 5.3.0\x00GCC: (Ubuntu 5.3.0) 5.3.0\x00GCC: (GNU) 7.3.0\x00"))
        self.assertEqual(comment_gcc_versions(path), ["5.3.0", "7.3.0"])

    def test_era_version(self):
        path = self._write(_make_elf64(b"\x00GCC: (GNU) 10.3.0\x00"))
        self.assertEqual(comment_gcc_versions(path), ["10.3.0"])

    def test_big_endian_is_parsed(self):
        path = self._write(_make_elf64(b"\x00GCC: (GNU) 9.3.0\x00", little=False))
        self.assertEqual(comment_gcc_versions(path), ["9.3.0"])

    def test_no_comment_section(self):
        # Valid-looking ELF magic but truncated: parser must return [] not crash.
        self.assertEqual(comment_gcc_versions(self._write(b"\x7fELF" + b"\x00" * 60)), [])

    def test_non_elf_file(self):
        self.assertEqual(comment_gcc_versions(self._write(b"not an elf")), [])


class CheckCompilerTests(unittest.TestCase):
    """check_compiler over a fake store path with a synthetic binary."""

    def _store(self, gcc: bytes, executable: str = "glpsol") -> Path:
        import tempfile
        store = Path(tempfile.mkdtemp()) / "store-glpk-4.60"
        (store / "bin").mkdir(parents=True)
        (store / "bin" / executable).write_bytes(_make_elf64(b"\x00" + gcc + b"\x00"))
        return store

    def _target(self, **over):
        attr = over.get("attr", "glpk-4_60")
        return parse_catalog(json.dumps({attr: _entry(**over)}))[attr]

    def test_match_passes(self):
        store = self._store(b"GCC: (GNU) 16.2.0")
        result = check_compiler(self._target(), store)
        self.assertTrue(result.ok)
        self.assertEqual(result.expected, "16.2.0")
        self.assertIn("16.2.0", result.found["bin/glpsol"])

    def test_mismatch_fails(self):
        store = self._store(b"GCC: (GNU) 7.3.0")  # expected 16.2.0
        self.assertFalse(check_compiler(self._target(), store).ok)

    def test_era_compiler_match(self):
        store = self._store(b"GCC: (GNU) 5.3.0")
        target = self._target(attr="glpk-4_60-era", toolchain="nixos-16.03",
                              compiler="5.3.0", out_path="/nix/store/x-glpk-4.60")
        self.assertTrue(check_compiler(target, store).ok)

    def test_stripped_binary_fails(self):
        import tempfile
        store = Path(tempfile.mkdtemp()) / "store-glpk-4.60"
        (store / "bin").mkdir(parents=True)
        (store / "bin" / "glpsol").write_bytes(b"\x7fELF" + b"\x00" * 60)  # no .comment
        self.assertFalse(check_compiler(self._target(), store).ok)


class LoggingTests(unittest.TestCase):
    """Preparation/instrument steps emit structured log lines."""

    def _log(self):
        stream = io.StringIO()
        from pipeline.logger import Logger
        return Logger(stream, timestamps=False), stream

    def _kinds(self, stream):
        return [json.loads(line)["event_kind"] for line in stream.getvalue().splitlines()]

    def _levels(self, stream):
        return {json.loads(line)["event_kind"]: json.loads(line)["level"]
                for line in stream.getvalue().splitlines()}

    def test_parse_catalog_logs_invalid(self):
        log, stream = self._log()
        with self.assertRaises(CatalogError):
            parse_catalog("not json", log=log)
        self.assertIn("load_catalog.invalid", self._kinds(stream))
        self.assertEqual(self._levels(stream)["load_catalog.invalid"], "error")

    def test_select_targets_logs_selection(self):
        catalog = parse_catalog(json.dumps({"glpk-4_60": _entry()}))
        log, stream = self._log()
        select_targets(catalog, "all", log=log)
        lines = [json.loads(line) for line in stream.getvalue().splitlines()]
        kinds = [e["event_kind"] for e in lines]
        self.assertIn("select_targets.started", kinds)
        finished = [e for e in lines if e["event_kind"] == "select_targets.finished"]
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0]["data"]["selected"], ["glpk-4_60"])
        self.assertEqual(finished[0]["level"], "info")

    def test_select_targets_logs_invalid(self):
        catalog = parse_catalog(json.dumps({"glpk-4_60": _entry()}))
        log, stream = self._log()
        with self.assertRaises(ValueError):
            select_targets(catalog, "glpk-9_9", log=log)
        self.assertEqual(self._levels(stream)["select_targets.invalid"], "error")

    def test_check_compiler_logs_each_file(self):
        import tempfile
        store = Path(tempfile.mkdtemp()) / "store-glpk-4.60"
        (store / "bin").mkdir(parents=True)
        (store / "bin" / "glpsol").write_bytes(_make_elf64(b"\x00GCC: (GNU) 16.2.0\x00"))
        target = parse_catalog(json.dumps({"glpk-4_60": _entry()}))["glpk-4_60"]
        log, stream = self._log()
        check_compiler(target, store, log=log)
        kinds = self._kinds(stream)
        self.assertIn("compiler.file_inspected", kinds)
        self.assertIn("check_compiler.started", kinds)
        self.assertIn("check_compiler.finished", kinds)


class ResolveTests(unittest.TestCase):
    """resolve() verifies a built binary and returns its identity (T1).

    nix build, probe and check_compiler are stubbed (each has its own tests);
    these exercise resolve's orchestration: path match, failure propagation,
    identity, and events. A realistic /nix/store path is used (the validator
    requires it); the path's existence is stubbed since no real store exists here.
    """

    STORE = "/nix/store/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-glpk-4.60"

    def setUp(self):
        from unittest import mock
        self.mock = mock
        self.catalog = parse_catalog(json.dumps({"glpk-4_60": _entry(out_path=self.STORE)}))

    def _patch(self, *, build_path=None, build_rc=0, probe_ok=True,
               probe_banner="4.60", compiler_ok=True):
        """Context managers patching nix build, probe, check_compiler, and path checks."""
        from contextlib import ExitStack
        from pipeline.solvers import solvers
        build_path = self.STORE if build_path is None else build_path
        run = self.mock.Mock(returncode=build_rc, stdout=build_path + "\n", stderr="err")
        probe_result = solvers.ProbeResult(ok=probe_ok, banner_version=probe_banner,
                                           objective=1.0 if probe_ok else None,
                                           exit_code=0, output="")
        compiler_result = solvers.CompilerResult(expected="16.2.0",
                                                 found={"bin/glpsol": ["16.2.0"]}, ok=compiler_ok)
        stack = ExitStack()
        stack.enter_context(self.mock.patch.object(solvers.subprocess, "run", return_value=run))
        stack.enter_context(self.mock.patch.object(solvers, "probe", return_value=probe_result))
        stack.enter_context(self.mock.patch.object(solvers, "check_compiler",
                                                   return_value=compiler_result))
        # The resolved store path and the executable "exist".
        stack.enter_context(self.mock.patch.object(solvers.Path, "exists", lambda self: True))
        stack.enter_context(self.mock.patch.object(solvers.Path, "is_file", lambda self: True))
        return stack

    def test_unknown_attr_raises(self):
        with self.assertRaises(SolverBuildError):
            resolve("nope", self.catalog)

    def test_resolve_success(self):
        with self._patch():
            build = resolve("glpk-4_60", self.catalog)
        self.assertIsInstance(build, SolverBuild)
        self.assertEqual(str(build.store_path), self.STORE)
        self.assertEqual(str(build.executable), self.STORE + "/bin/glpsol")
        self.assertEqual(build.banner_version, "4.60")

    def test_identity_pins_store_and_compiler(self):
        with self._patch():
            ident = resolve("glpk-4_60", self.catalog).identity()
        self.assertEqual(ident["store_path"], self.STORE)
        self.assertEqual(ident["compiler"], "16.2.0")
        self.assertEqual(ident["attr"], "glpk-4_60")

    def test_build_failure_raises(self):
        with self._patch(build_rc=1), self.assertRaises(SolverBuildError):
            resolve("glpk-4_60", self.catalog)

    def test_store_path_mismatch_raises(self):
        with self._patch(build_path="/nix/store/other-glpk-4.60"), self.assertRaises(SolverBuildError):
            resolve("glpk-4_60", self.catalog)

    def test_probe_failure_raises(self):
        with self._patch(probe_ok=False), self.assertRaises(SolverBuildError):
            resolve("glpk-4_60", self.catalog)

    def test_compiler_mismatch_raises(self):
        with self._patch(compiler_ok=False), self.assertRaises(SolverBuildError):
            resolve("glpk-4_60", self.catalog)

    def test_emits_resolve_events(self):
        from pipeline.logger import Logger
        stream = io.StringIO()
        with self._patch():
            resolve("glpk-4_60", self.catalog, log=Logger(stream, timestamps=False))
        kinds = [json.loads(line)["event_kind"] for line in stream.getvalue().splitlines()]
        self.assertIn("resolve_build.started", kinds)
        self.assertIn("resolve_build.finished", kinds)

    def test_failure_emits_failed_event(self):
        from pipeline.logger import Logger
        stream = io.StringIO()
        with self._patch(build_rc=1), self.assertRaises(SolverBuildError):
            resolve("glpk-4_60", self.catalog, log=Logger(stream, timestamps=False))
        lines = [json.loads(line) for line in stream.getvalue().splitlines()]
        failed = [e for e in lines if e["event_kind"] == "resolve_build.failed"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["level"], "error")


if __name__ == "__main__":
    unittest.main()
