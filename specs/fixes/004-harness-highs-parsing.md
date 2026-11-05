# Correção 004 — harness não classificava HiGHS 1.15.1

**Data:** 2026-11-05 · **Estado:** resolvido · **Arquivos:** `scripts/solver_results.py`, `scripts/smoke_test_solvers.py`

## Sintoma

No smoke test de 2026-11-05 ([`../../data/runs/smoke-20261105T012213-0300/summary.md`](../../data/runs/smoke-20261105T012213-0300/summary.md)), as três execuções de HiGHS 1.15.1 ficaram sem objetivo: `scp41` e `scpa1` como `unclassified` e `scpnre1` como `timeout_no_solution`. Os logs brutos mostram outra coisa:

| Instância | Log bruto (`Solving report`) | Registrado |
|---|---|---|
| `scp41` | `Status Optimal`, `Primal bound 429` | `unclassified`, sem objetivo |
| `scpa1` | `Status Optimal`, `Primal bound 253` | `unclassified`, sem objetivo |
| `scpnre1` | `Status Time limit reached`, `Primal bound 29`, `Gap 13.79%` | `timeout_no_solution` |

## Causa

Os regexes procuravam `Model status : Optimal` e `Objective value : …`, formato de versões antigas do HiGHS. HiGHS 1.15 imprime um bloco `Solving report` com campos alinhados por espaços. Sem objetivo, o caso com limite de tempo virou "sem solução". O erro era do harness: os solvers terminaram normalmente.

O problema é estrutural, porque o formato do log muda entre releases de um mesmo solver, e o estudo compara justamente releases de anos diferentes.

## Decisão

- **Status e objetivo vêm do arquivo de solução**, cujo formato é estável entre as versões estudadas:
  - GLPK: `-w` (formato `s mip <linhas> <colunas> <o|f|n|u> <objetivo>` e `j <coluna> <valor>`), igual em 4.60 e 5.0;
  - CBC: `-solution` (primeira linha `Optimal - objective value …` / `Stopped on time - objective value …`), igual em 2.9.10 e 2.10.13;
  - HiGHS: `--solution_file` (`Model status` / `# Primal solution values` / `Objective` / `# Columns`), igual em 1.2.2 e 1.15.1.
- O log é usado só para o que não está no arquivo de solução: razão de término (por exemplo `TIME LIMIT EXCEEDED` no GLPK), limite dual, nós e tempo interno.
- O código de saída nunca classifica sozinho: GLPK retorna 0 também no caso não ótimo e HiGHS 1.2.2 retorna 1 no limite de tempo.
- A lógica de parsing saiu do runner para um módulo próprio, [`../../scripts/solver_results.py`](../../scripts/solver_results.py), com testes de regressão.

## Verificação

- [`../../tests/test_solver_results.py`](../../tests/test_solver_results.py) usa como fixtures os logs e arquivos de solução reais, incluindo os três casos de HiGHS 1.15.1 que falharam e um caso de limite de tempo de cada solver. `python3 -m unittest discover -s tests` → 13 testes, OK.
- No smoke test refeito, as 18 células têm status classificado e solução verificada (ver [`../process.md`](../process.md#3-smoke-test)).

## Impacto no estudo

Os números de HiGHS 1.15.1 do smoke test de 01:22 não devem ser usados. A correção também cobre o critério já previsto em [`../../etapa2/03-regras-comparacao.md`](../../etapa2/03-regras-comparacao.md): "testar parser/status contra logs conhecidos".
