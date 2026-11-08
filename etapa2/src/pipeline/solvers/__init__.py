"""Solvers: the catalogue of builds, how to prepare them, and how to call them.

``solvers`` reads the Nix solver catalogue and resolves a build to its store
path. ``prepare_solvers`` builds and probe-solves each version so a campaign
starts from known-good binaries. ``command`` assembles the per-solver command
line and checks, after the run, which options the solver actually accepted.
"""
