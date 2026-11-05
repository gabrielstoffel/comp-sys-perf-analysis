# Correção 003 — HiGHS 1.2.2: verificação de versão

**Data:** 2026-11-05 · **Estado:** resolvido · **Alvo:** `.#highs-1_2_2`

## Sintoma

A compilação terminou, mas o build falhou na fase de instalação ([`../../data/runs/smoke-20261105T012213-0300/build/highs-1_2_2.log`](../../data/runs/smoke-20261105T012213-0300/build/highs-1_2_2.log)):

```
Executing versionCheckPhase
Did not find version 1.2.2 in the output of the command .../bin/highs --version
ERROR:   Error parsing options: Option 'version' does not exist
```

## Causa

São dois problemas sobrepostos:

1. O pacote `highs` do nixpkgs ativa `versionCheckHook`, que executa `highs --version`. A opção `--version` não existe no executável de HiGHS 1.2.2 (lista de opções em `highs --help`).
2. Mesmo com uma opção de versão, o binário não diria 1.2.2. O banner de execução é `Running HiGHS 1.2.1 [date: 1980-01-01, git hash: n/a]` e a biblioteca instalada é `libhighs.so.1.2.1`. Na tag `v1.2.2`, `CMakeLists.txt` mantém `set(HIGHS_VERSION_PATCH 1)`. Pela API do GitHub, a tag `v1.2.2` (`3f0a745`) está 67 commits à frente de `v1.2.1` (`60ad175`); o release v1.2.2 foi publicado em 2022-04-18 com as notas "HiGHS can read compressed files by using zstr / MPS file reader now parses further sections / Bug fixes in presolve". Ou seja: o código é o de 1.2.2, só o número de versão não foi atualizado upstream.

O mesmo verificador do harness tinha um terceiro problema: esperava `GLPK LP/MIP Solver 4.60`, mas o banner de 4.60 é `GLPSOL: GLPK LP/MIP Solver, v4.60`.

## Decisão

- No `flake.nix`, `doInstallCheck = false` para `highs122`. A fonte continua identificada pelo hash travado do tarball da tag `v1.2.2` em `flake.lock`.
- Em [`../../scripts/solver_targets.py`](../../scripts/solver_targets.py), cada alvo passa a ter `version` (release estudado) e `reported_version` (o que o banner imprime). Só HiGHS 1.2.2 difere: `reported_version = "1.2.1"`, com o motivo documentado no próprio arquivo.
- A verificação de versão deixou de depender de flags `--version`, que variam entre releases. O harness resolve um modelo de sonda mínimo (`min x1 + x2`, `x1 + x2 ≥ 1`, binárias) com cada binário e lê o banner com um regex por solver. O banner também é conferido em toda execução do smoke test (coluna `banner_version`).

Alternativa rejeitada: corrigir `HIGHS_VERSION_PATCH` com patch. Alteraria a fonte do release e faria o binário diferir do que upstream distribuiu.

## Verificação

- Build: `/nix/store/cl0jjfmd13wc94askd5y22lk3imc3bav-highs-1.2.2`; log em [`../../data/runs/build-fixes-20261105/highs-1_2_2.log`](../../data/runs/build-fixes-20261105/highs-1_2_2.log).
- `prepare_solvers.py` marca os seis alvos como `READY`, e cada `*.version.txt` contém o banner esperado: [`../../data/runs/prepare-solvers-20261105T094409-0300/`](../../data/runs/prepare-solvers-20261105T094409-0300/).
- Testes de banner em [`../../tests/test_solver_results.py`](../../tests/test_solver_results.py) (`BannerTests`).

## Impacto no estudo

Nas tabelas e figuras, rotular a versão como **1.2.2** (o release) e registrar em nota que o binário se identifica como 1.2.1. Quem reproduzir o estudo e vir "1.2.1" nos logs não deve concluir que o build errado foi usado.

HiGHS 1.2.2 retorna código de saída 1 quando atinge o limite de tempo (status de aviso); 1.15.1 retorna 0. Por isso a classificação nunca usa o código de saída sozinho (ver [`004`](004-harness-highs-parsing.md)).
