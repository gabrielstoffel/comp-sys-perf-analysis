#!/usr/bin/env bash
# Exploratory package-version lookup. Branch names are candidates; the eventual
# flake.lock must pin exact commits before any build or measurement.
set -u

if ! command -v nix >/dev/null 2>&1; then
    echo "error: nix is not in PATH" >&2
    exit 127
fi

check_version() {
    local solver="$1" attr="$2" branch="$3" url expr version error_file
    url="https://github.com/NixOS/nixpkgs/archive/refs/heads/${branch}.tar.gz"
    expr="let pkgs = import (builtins.fetchTarball \"${url}\") {}; in pkgs.${attr}.version"
    error_file=$(mktemp)
    if version=$(nix --extra-experimental-features nix-command eval --impure --raw --expr "$expr" 2>"$error_file"); then
        printf '%-7s %-16s %-22s %s\n' "$solver" "$branch" "$attr" "$version"
    else
        printf '%-7s %-16s %-22s %s\n' "$solver" "$branch" "$attr" "unavailable/error"
        sed 's/^/  /' "$error_file" >&2
    fi
    rm -f "$error_file"
}

printf '%-7s %-16s %-22s %s\n' "solver" "nixpkgs-branch" "attribute" "version"
printf '%s\n' "--------------------------------------------------------------------------"

# Probe release branches near the selected solver versions plus current unstable.
for branch in nixos-16.09 nixos-17.03 nixos-unstable; do
    check_version GLPK glpk "$branch"
done
for branch in nixos-16.09 nixos-17.03 nixos-18.09 nixos-19.03 nixos-unstable; do
    check_version CBC cbc "$branch"
done
for branch in nixos-22.05 nixos-unstable; do
    check_version HiGHS highs "$branch"
done

echo
echo "This scan is exploratory. Record matching branches, then pin their exact commits in flake.lock."
