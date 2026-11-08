"""Workload: turn OR-Library Set Covering files into the MPS models we measure.

Two steps live here. ``orlib_scp_to_mps`` reads the raw OR-Library text format
and writes a byte-stable MPS file; ``instances`` loads those MPS files and checks
them against committed SHA-256 hashes, so a run always measures the exact model
we expect and can prove it.
"""
