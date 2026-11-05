# Funcionalidade 004 — `nix flake check`

**Data:** 2026-11-05 · **Estado:** implementado · **Arquivos:** `flake.nix` (`checks`), `scripts/probe_solvers.py`

## Motivação

Antes, confirmar que o ambiente estava certo numa máquina nova exigia vários passos e ler a saída. `nix flake check` é o comando padrão de projetos Nix para "este flake está correto aqui?". Agora ele verifica tudo o que pode ser conferido **sem medir**.

## O que é verificado

| Check | O que faz |
|---|---|
| `unit-tests` | Roda `python3 -m unittest discover -s tests` no sandbox do Nix, sem rede, com o Python do `nixpkgs` travado: parsing dos logs reais em `tests/fixtures/`, verificação de soluções contra `data/raw/orlib/`, banners de versão e guarda de árvore limpa. |
| `solver-probes` | Para cada um dos seis solvers: executa o binário no modelo de sonda (2 variáveis) e confere o banner de versão. Falha também se os alvos do flake e de `scripts/solver_targets.py` divergirem. |
| `glpk-4_60` … `highs-1_15_1` | Construção dos seis solvers, incluindo o `make check` das receitas que o têm (GLPK). |

Além disso, o próprio comando avalia `packages`, `apps` e `devShells`.

Os checks usam só `scripts/`, `tests/` e `data/raw/orlib/` (via `lib.fileset`). Mudanças em documentação ou em `data/runs/` não os invalidam, e eles não são refeitos sem necessidade.

## O que não é verificado

O smoke test em si. Ele leva cerca de 7 min, mede tempo e serve para registrar a máquina, enquanto o sandbox isola rede, `/proc` e o hardware. A receita de reprodução é:

```sh
nix flake check          # ambiente correto (solvers, versões, harness)
nix run .#smoke-test     # instrumento funcionando nesta máquina
```

## Verificação

`nix flake check` termina com código 0 na máquina de desenvolvimento. Saída do `solver-probes`:

```
ok   glpk-4_60: expected banner 4.60
ok   glpk-5_0: expected banner 5.0
ok   cbc-2_9_10: expected banner 2.9.10
ok   cbc-2_10_13: expected banner 2.10.13
ok   highs-1_2_2: expected banner 1.2.1
ok   highs-1_15_1: expected banner 1.15.1
```

Custo: na primeira vez, além dos solvers, baixa ou compila as dependências dos checks e do ambiente de análise. Na máquina de desenvolvimento, parte delas não veio do binary cache e foi compilada localmente (coreutils, xz e nghttp2 aparecem no log), o que levou cerca de 25 min. Com tudo no store, o comando leva menos de 1 min.
