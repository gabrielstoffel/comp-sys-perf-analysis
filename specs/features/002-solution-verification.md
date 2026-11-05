# Funcionalidade 002 — verificação independente das soluções

**Data:** 2026-11-05 · **Estado:** implementado · **Arquivo:** `scripts/solver_results.py` (`verify_cover`)

## Motivação

O status e o objetivo vêm do próprio solver. Um erro de conversão MPS, de parsing ou do solver poderia produzir um "ótimo" que não é uma cobertura válida. O piloto GLPK 5.0 fez essa conferência manualmente, e agora ela é automática em toda execução com solução.

## Comportamento

Para cada execução com objetivo:

1. lê as colunas com valor 1 do arquivo de solução (nomes `X000001…` → índice; valores devem estar a até `1e-6` de um inteiro);
2. lê a instância **original** da OR-Library (`data/raw/orlib/<instância>.txt`, com o mesmo parser do conversor), não o MPS;
3. confere se toda linha é coberta por pelo menos uma coluna escolhida;
4. recalcula o custo com os custos inteiros originais e compara ao objetivo informado (tolerância relativa `1e-6`).

## Valores de `solution_check`

| Valor | Significado |
|---|---|
| `ok` | cobertura válida e custo recalculado igual ao objetivo |
| `no_solution` | sem incumbent (por exemplo, `timeout_no_solution`) |
| `uncovered_rows:<n>` | `n` linhas sem cobertura: a solução é inviável |
| `cost_mismatch` | cobertura válida, mas o custo difere do objetivo informado |
| `non_integral` | algum valor não é 0/1 dentro da tolerância |
| `bad_column_index` | coluna fora do intervalo da instância |

O smoke test termina com código 1 se alguma execução `optimal` ou `feasible_limit` não tiver `solution_check = ok`.

## Limitações

- Verifica viabilidade e custo, não otimalidade. A prova de ótimo continua sendo a do solver, conferida contra o ótimo publicado só em `scp41` e `scpa1`.
- HiGHS grava objetivos como `28.9999999999999`. A comparação usa o custo inteiro recalculado com tolerância; o valor bruto fica no CSV.

## Verificação

`tests/test_solver_results.py` (`VerificationTests`): uma solução ótima real passa; remover a cobertura de uma linha gera `uncovered_rows`; objetivo errado gera `cost_mismatch`; sem objetivo gera `no_solution`.
