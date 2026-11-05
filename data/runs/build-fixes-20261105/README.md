# Builds das correções de 2026-11-05

Logs completos (`nix build --print-build-logs`) dos três alvos corrigidos, gerados na máquina i7-1355U/WSL2 com Nix 2.35.4 sem root (ver `specs/fixes/006-nix-sem-root.md`) a partir do `flake.nix`/`flake.lock` do commit `e34e2e4`. Os comandos foram:

    scripts/nix-userns.sh nix build --no-update-lock-file --no-link --print-out-paths --print-build-logs .#<alvo>

| Alvo | Output | Documento |
|---|---|---|
| `glpk-4_60` | `/nix/store/1gvmjaz03cnd9y39bhf1fhmp4zdvfy90-glpk-4.60` | `specs/fixes/001-glpk-4.60-c23.md` |
| `cbc-2_9_10` | `/nix/store/wg64qd90zycf4wws7qj80xi6sz4vbka2-cbc-2.9.10` | `specs/fixes/002-cbc-2.9.10-coin-stack.md` |
| `highs-1_2_2` | `/nix/store/cl0jjfmd13wc94askd5y22lk3imc3bav-highs-1.2.2` | `specs/fixes/003-highs-1.2.2-version-check.md` |

Os três comandos terminaram com código 0. Nos logs de GLPK e HiGHS a última linha registra `exit=0`; no de CBC o código foi capturado pelo shell e a última linha é o caminho do output.
