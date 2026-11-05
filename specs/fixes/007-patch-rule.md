# Correção 007 — regra única de build: fonte upstream sem patches

**Data:** 2026-11-05 · **Estado:** resolvido · **Alvos:** `.#glpk-5_0` (e `.#glpk-4_60`, por unificação)

## Problema

Ao listar o que cada pacote herda da receita do nixpkgs (`nix eval` dos atributos `patches`, `configureFlags` etc.), apareceu uma assimetria: **GLPK 5.0 era compilado com dois patches de fonte e GLPK 4.60 com nenhum.**

| Patch no GLPK 5.0 do nixpkgs | Origem | Efeito |
|---|---|---|
| `error_recovery.patch` | Sage (SageMath) | Antes de `abort()` em erro fatal, zera o ponteiro do arquivo de erro, para o Sage tratar o erro. Muda comportamento só no caminho de erro. |
| `gcc-15.patch` | Debian | Troca o `typedef int bool` do MiniSat por `stdbool.h`, para compilar com GCC 15+ (C23). |

Assim, uma diferença medida entre GLPK 4.60 e 5.0 poderia incluir uma mudança que não é de nenhum dos releases. O impacto esperado é nulo nas resoluções normais, mas o desenho deve excluí-lo.

## Regra adotada

> Cada solver é compilado a partir da **fonte upstream do release, sem patches de fonte**, pela receita do nixpkgs travado. Só se acrescentam **opções de compilador** necessárias para essa toolchain, iguais para as duas versões de um mesmo solver. Toda exceção é listada aqui.

## Mudança

Em [`../../flake.nix`](../../flake.nix), os dois GLPK passam a usar a mesma função `glpkUpstream`: fonte do release, `patches = [ ]`, `-std=gnu17`. Para o GLPK 5.0, a fonte continua sendo o tarball GNU `glpk-5.0.tar.gz` referenciado pelo nixpkgs, com hash fixo.

Por que não manter o `gcc-15.patch`: ele corrige no código o mesmo problema que o `-std=gnu17` contorna sem tocar no código (a correção [`001`](001-glpk-4.60-c23.md) já usava isso no 4.60; a própria descrição do patch diz que o upstream recomenda compilar com um padrão C mais antigo). Manter o patch faria as duas versões serem compiladas de jeitos diferentes. Além disso, ao reconstruir o pacote, a URL Debian do patch (`5.0-2`) respondeu 404 e o espelho `tarballs.nixos.org` estava inacessível. Ou seja, um build dependente do patch nem era reproduzível sem cache.

## Situação de cada alvo após a regra

| Alvo | Patches de fonte | Opções acrescentadas |
|---|---|---|
| GLPK 4.60 | nenhum | `-std=gnu17` |
| GLPK 5.0 | nenhum (removidos 2 do nixpkgs) | `-std=gnu17` |
| CBC 2.9.10 | nenhum | `-std=gnu++11`, `-std=gnu17` ([`002`](002-cbc-2.9.10-coin-stack.md)) |
| CBC 2.10.13 | nenhum | nenhuma |
| HiGHS 1.2.2 | nenhum | nenhuma (só `doInstallCheck = false`, que não muda o binário; [`003`](003-highs-1.2.2-version-check.md)) |
| HiGHS 1.15.1 | nenhum | nenhuma |

Exceção registrada: CBC 2.9.10 e 2.10.13 são compilados com dialetos C++ diferentes. O 2.9.10 usa `gnu++11` explícito, porque não compila no padrão do GCC 16, que é C++20 (`__cplusplus = 202002L`, conferido no compilador do store). O 2.10.13 usa o padrão do compilador, como na receita do nixpkgs. As otimizações (`-O3 -DNDEBUG`) são iguais.

Todos recebem as flags de hardening padrão do nixpkgs (por exemplo, stack protector), igualmente.

## Verificação

- Caminhos de saída antes e depois (`nix eval .#<alvo>.outPath`): só GLPK 5.0 mudou, de `58bsn553…` para `zvy2kvax…-glpk-5.0`. GLPK 4.60 manteve `1gvmjaz0…`, o que confirma que a refatoração para `glpkUpstream` não alterou o 4.60.
- `nix flake check`: o GLPK 5.0 novo compila, passa no `make check` da receita e no `solver-probes` (banner `5.0`).
- O novo binário resolve `scp41` → 429 e `scpa1` → 253 (linha `s mip … o <objetivo>` do arquivo `-w`).

## Impacto no estudo

O smoke de 2026-11-05 01:22 usou o GLPK 5.0 antigo, com patches. Os resultados de GLPK 5.0 válidos para o estudo são os obtidos com `zvy2kvax…`. A tabela de caminhos esperados em [`../run-smoke-test.md`](../run-smoke-test.md) foi atualizada.
