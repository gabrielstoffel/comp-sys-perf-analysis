#!/usr/bin/env bash
# Run a command with a rootless, single-user Nix store mounted at /nix.
#
# For machines where Nix cannot be installed system-wide (no root, no daemon).
# Set it up once with scripts/bootstrap-nix-userns.sh. The store lives in
# $NIX_USERNS_ROOT (default ~/.nixroot/nix) and is bound at /nix, so store paths
# are identical to a normal installation. See specs/run-smoke-test.md.
#
# Usage:
#   scripts/nix-userns.sh nix --version
#   scripts/nix-userns.sh nix run .#smoke-test
#
# Binary cache: Nix's defaults (cache.nixos.org) unless the machine-local
# ~/.config/nix/nix.conf says otherwise; NIX_SUBSTITUTER overrides both for one
# command. Nothing machine-specific is stored in the repository.
set -euo pipefail

root="${NIX_USERNS_ROOT:-$HOME/.nixroot/nix}"
bin="${NIX_USERNS_BIN:-$(ls -d "$root"/store/*-nix-2.35.4 2>/dev/null | head -1)/bin}"
[ -x "$bin/nix" ] || { echo "rootless Nix not found in $root; run scripts/bootstrap-nix-userns.sh" >&2; exit 1; }

args=(--tmpfs / --dev /dev --proc /proc --bind "$root" /nix)
for entry in /*; do
  case "${entry#/}" in dev|proc|nix) continue ;; esac
  if [ -L "$entry" ]; then args+=(--symlink "$(readlink "$entry")" "$entry")
  else args+=(--dev-bind "$entry" "$entry"); fi
done

config="experimental-features = nix-command flakes"
if [ -n "${NIX_SUBSTITUTER:-}" ]; then
  config+=$'\n'"substituters = $NIX_SUBSTITUTER"
fi
export NIX_CONFIG="${NIX_CONFIG:+$NIX_CONFIG$'\n'}$config"
export PATH="$bin:$PATH"
exec bwrap "${args[@]}" --chdir "$PWD" "$@"
