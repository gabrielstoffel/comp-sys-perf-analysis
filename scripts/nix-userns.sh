#!/usr/bin/env bash
# Run a command with a rootless, single-user Nix store mounted at /nix.
#
# Use this only on machines where Nix cannot be installed system-wide (no root,
# no daemon). It needs bubblewrap (bwrap) and unprivileged user namespaces.
# The store lives in $NIX_USERNS_ROOT (default ~/.nixroot/nix) and is bound at
# /nix, so store paths are byte-identical to a normal installation.
#
# One-time setup (Nix 2.35.4 static tarball; check the published sha256):
#   curl -LO https://releases.nixos.org/nix/nix-2.35.4/nix-2.35.4-x86_64-linux.tar.xz
#   tar xf nix-2.35.4-x86_64-linux.tar.xz
#   mkdir -p ~/.nixroot/nix/store ~/.nixroot/nix/var/nix
#   cp -a nix-2.35.4-x86_64-linux/store/* ~/.nixroot/nix/store/
#   NIX_USERNS_BIN=... scripts/nix-userns.sh nix-store --load-db < nix-2.35.4-x86_64-linux/.reginfo
#
# Usage:
#   scripts/nix-userns.sh nix --version
#   NIX=nix scripts/nix-userns.sh python3 scripts/smoke_test_solvers.py
#
# NIX_SUBSTITUTER overrides the binary cache. The default stays cache.nixos.org;
# on networks where it is unreachable, a mirror that serves the same signed
# paths can be used, e.g. https://mirrors.tuna.tsinghua.edu.cn/nix-channels/store
# (signature still checked against the cache.nixos.org key below).
set -euo pipefail

root="${NIX_USERNS_ROOT:-$HOME/.nixroot/nix}"
if [ -z "${NIX_USERNS_BIN:-}" ]; then
  NIX_USERNS_BIN="$(ls -d "$root"/store/*-nix-2.35.4 2>/dev/null | head -1)/bin"
fi
[ -x "$NIX_USERNS_BIN/nix" ] || { echo "nix binary not found under $NIX_USERNS_BIN" >&2; exit 1; }

args=(--tmpfs / --dev /dev --proc /proc --bind "$root" /nix)
for entry in /*; do
  case "${entry#/}" in dev|proc|nix) continue ;; esac
  if [ -L "$entry" ]; then args+=(--symlink "$(readlink "$entry")" "$entry")
  else args+=(--dev-bind "$entry" "$entry"); fi
done

export NIX_CONFIG="experimental-features = nix-command flakes
substituters = ${NIX_SUBSTITUTER:-https://cache.nixos.org}
trusted-public-keys = cache.nixos.org-1:6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY=
max-jobs = auto"
export PATH="$NIX_USERNS_BIN:$PATH"
exec bwrap "${args[@]}" --chdir "$PWD" "$@"
