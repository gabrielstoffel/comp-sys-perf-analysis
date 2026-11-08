"""Experimental design (DOE): generate and read the campaign plan.

``make_design`` turns explicit parameters (factors, levels, repetitions,
randomized order, seeds) into a versioned ``designs/<name>.csv`` plus a ``.json``
sidecar that records how it was generated. ``design`` loads and validates that
CSV back into typed rows for the harness. Keeping the plan as a committed file is
what makes a run auditable and regenerable.
"""
