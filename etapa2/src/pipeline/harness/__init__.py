"""Harness: run a design and keep the raw, immutable record of each measurement.

``harness`` runs a single cell (one solver x version x instance x repetition)
under an external watchdog and GNU time, isolating the timed solve so logging
never perturbs it. ``run_harness`` drives a whole design: it refuses to measure
with a dirty instrument tree, writes each run's raw output plus a provenance
manifest, and supports resuming.
"""
