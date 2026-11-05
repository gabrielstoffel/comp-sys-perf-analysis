"""Pinned solver targets shared by preparation and smoke-test commands."""

TARGETS = [
    ("GLPK", "4.60", "glpk-4_60", "glpsol", "--version"),
    ("GLPK", "5.0", "glpk-5_0", "glpsol", "--version"),
    ("CBC", "2.9.10", "cbc-2_9_10", "cbc", "-version"),
    ("CBC", "2.10.13", "cbc-2_10_13", "cbc", "-version"),
    ("HiGHS", "1.2.2", "highs-1_2_2", "highs", "--version"),
    ("HiGHS", "1.15.1", "highs-1_15_1", "highs", "--version"),
]

FEATURES = ["nix-command", "flakes"]
