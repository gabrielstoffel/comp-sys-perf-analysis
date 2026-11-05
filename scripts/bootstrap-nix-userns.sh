#!/usr/bin/env bash
# One-time setup of a rootless, single-user Nix for machines where Nix is not
# installed and root is unavailable. Afterwards, prefix Nix commands with
# scripts/nix-userns.sh. See specs/run-smoke-test.md.
#
# Requirements: Linux x86_64, curl, tar, xz, sha256sum, bubblewrap (bwrap) and
# unprivileged user namespaces (check: unshare --user --map-root-user true).
set -euo pipefail

version="2.35.4"
# SHA-256 published at releases.nixos.org/nix/nix-2.35.4/nix-2.35.4-x86_64-linux.tar.xz.sha256
expected="ff66236d2f7e2a21f3350e73668e021ac6a8881ef277a38e16e952bfb22718c3"
root="${NIX_USERNS_ROOT:-$HOME/.nixroot/nix}"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/nix-userns"
name="nix-${version}-x86_64-linux"
here="$(cd "$(dirname "$0")" && pwd)"

[ "$(uname -s)-$(uname -m)" = "Linux-x86_64" ] || { echo "only Linux x86_64 is supported" >&2; exit 1; }
command -v bwrap >/dev/null || { echo "bwrap (bubblewrap) is required" >&2; exit 1; }
unshare --user --map-root-user true 2>/dev/null || { echo "unprivileged user namespaces are disabled" >&2; exit 1; }

if [ -x "$(ls -d "$root"/store/*-nix-"$version" 2>/dev/null | head -1)/bin/nix" ]; then
  echo "rootless Nix $version already present in $root"
  exit 0
fi

mkdir -p "$cache" "$root/store" "$root/var/nix"
if [ ! -f "$cache/$name.tar.xz" ]; then
  curl -fL --retry 3 -o "$cache/$name.tar.xz.part" "https://releases.nixos.org/nix/nix-$version/$name.tar.xz"
  mv "$cache/$name.tar.xz.part" "$cache/$name.tar.xz"
fi
echo "$expected  $cache/$name.tar.xz" | sha256sum -c -
rm -rf "$cache/$name"
tar -xJf "$cache/$name.tar.xz" -C "$cache"
cp -a "$cache/$name/store/." "$root/store/"
NIX_USERNS_ROOT="$root" "$here/nix-userns.sh" nix-store --load-db < "$cache/$name/.reginfo"
NIX_USERNS_ROOT="$root" "$here/nix-userns.sh" nix --version
echo "done; use: scripts/nix-userns.sh nix ..."
