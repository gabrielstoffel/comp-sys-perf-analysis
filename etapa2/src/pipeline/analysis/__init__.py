"""Analysis: turn raw runs into a tidy table, and the statistics over it.

``results`` reads each run's raw solver output into one row per execution
(status, objective, gap, nodes), the table the notebooks consume. ``pilot_stats``
holds the small, honest statistics used across the notebooks: coefficient of
variation, bootstrap CI of the median, and the repetitions-for-precision helper.
"""
