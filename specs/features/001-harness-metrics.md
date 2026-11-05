# Funcionalidade 001 — métricas do harness

**Data:** 2026-11-05 · **Estado:** implementado · **Arquivos:** `scripts/smoke_test_solvers.py`, `scripts/solver_results.py`, `flake.nix` (`.#gnu-time`)

## Motivação

O harness anterior registrava só status, objetivo e tempo de parede. A proposta e [`../../etapa2/03-regras-comparacao.md`](../../etapa2/03-regras-comparacao.md) pedem também limite dual, gap, nós e memória, com definição documentada. Sem essas métricas, um caso que para no limite de tempo vira só "não resolvido", sem medida de quão perto chegou.

## Comportamento

Cada execução de solver:

1. roda no seu próprio diretório (`raw/<alvo>/<instância>/`), em sessão de processo própria;
2. é envolvida por GNU time 1.10 do mesmo `nixpkgs` (`.#gnu-time`, `-f "%M %e %U %S %x"`), que grava `time.txt`;
3. tem um watchdog externo em `limite + 10 s`: SIGTERM no grupo de processos e SIGKILL 5 s depois;
4. tem log combinado (`combined.log`), arquivo de solução e, no HiGHS, `highs.options` e `highs.log` preservados.

## Esquema de `results.csv`

| Coluna | Unidade / valores | Origem e semântica |
|---|---|---|
| `order` | inteiro | posição na ordem aleatorizada (semente `order_seed` no manifest) |
| `status` | `optimal`, `feasible_limit`, `timeout_no_solution`, `infeasible`, `external_timeout`, `unclassified`, `not_run` | arquivo de solução + razão de término no log ([`../fixes/004-harness-highs-parsing.md`](../fixes/004-harness-highs-parsing.md)) |
| `termination` | `process_exit`, `watchdog_kill` | quem terminou o processo |
| `exit_code` | inteiro | código do solver (repassado pelo GNU time); diagnóstico, não classifica |
| `wall_seconds` | s | relógio monotônico do harness, do `Popen` até o `waitpid`; inclui o início do GNU time (≈1 ms) |
| `time_elapsed_seconds` | s, 2 casas | tempo de parede segundo o GNU time |
| `user_cpu_seconds`, `sys_cpu_seconds` | s, 2 casas | CPU do solver (GNU time) |
| `max_rss_kib` | KiB | pico de memória residente do solver (GNU time `%M`) |
| `solver_time_seconds` | s | tempo informado pelo próprio solver (GLPK `Time used`, CBC `Time (Wallclock seconds)`, HiGHS `Timing`) |
| `objective` | custo | valor do incumbent no arquivo de solução; vazio sem solução |
| `dual_bound` | custo | GLPK: último `>= <limite>` da linha de progresso; CBC: `Lower bound`; HiGHS: `Dual bound`. Quando o solver prova ótimo sem imprimir limite (GLPK "tree is empty", CBC ótimo), usa-se o objetivo |
| `gap_percent` | % | **recalculado pelo harness:** `100·(primal − dual)/max(abs(primal), 1e-10)`, mesma fórmula para todos |
| `solver_gap_raw` | texto | gap impresso pelo solver, sem conversão. As definições diferem: no CBC, o `Gap: 0.36` de `scpnre1` equivale a `(29 − 21.379)/21.379`, relativo ao limite e como fração; GLPK e HiGHS usam o incumbent e imprimem porcentagem |
| `nodes` | inteiro | **específico de cada solver**: GLPK = subproblemas removidos da árvore (2.º número de `(ativos; removidos)`, conforme `glpios03.c`); CBC = `Enumerated nodes`; HiGHS = `Nodes`. Comparar só entre versões do mesmo solver |
| `solution_check`, `recomputed_cost` | ver [`002`](002-solution-verification.md) | verificação independente |
| `reference_check` | `match`, `mismatch`, `not_applicable` | objetivo comparado ao ótimo publicado (`scp41` 429, `scpa1` 253) |
| `banner_version` | texto | versão lida do banner desta execução |
| `solver_seed` | inteiro, `default`, `not_applicable` | semente passada ao solver; GLPK não tem semente no branch-and-cut |
| `time_limit_seconds` | s | limite nativo passado ao solver |
| `store_path`, `model_sha256`, `command` | | proveniência |
| `notes` | texto | anomalias detectadas (banner divergente, log ausente etc.) |

## Seeds

- `SMOKE_SEED` (padrão `20261105`) controla a ordem aleatória das execuções.
- `SMOKE_SOLVER_SEED` (padrão: não definido) passa a semente ao solver: CBC `-randomCbcSeed`, HiGHS `random_seed` (aceitos nas duas versões, conferido nos logs: `randomCbcSeed was changed from -1 to 7`, `Set option random_seed to 3`). Sem a variável, cada solver usa a própria semente padrão e o CSV registra `default`.
- No DOE, variar a semente entre repetições para medir também a variabilidade algorítmica, não só o ruído de tempo (ver [`../process.md`](../process.md#5-projeto-experimental-doe)).

## Problema encontrado durante a implementação: RSS herdado do harness

A primeira versão media RSS com `os.wait4` sobre o filho direto do Python. Teste: `python3` executando `/bin/true` reporta `ru_maxrss` = 12.032 KiB, e após o Python alocar 200 MB o mesmo `/bin/true` reporta 216.960 KiB. No Linux, o pico de RSS do filho inclui as páginas herdadas no `fork` antes do `exec`. Com isso, todas as execuções pequenas apareciam com ~44,9 MiB, o tamanho do processo Python. A medida passou a ser feita pelo GNU time, cujo processo é pequeno: após a troca, `glpsol` em `scp41` registra ≈4,5 MiB, coerente com os 4.936 KiB do piloto GLPK 5.0 medidos com `/usr/bin/time`.

## Limitações

- `max_rss_kib` é o pico do processo do solver, sem filhos (os solvers não criam processos). Não inclui page cache de leitura do MPS.
- `solver_time_seconds` tem definições diferentes entre solvers e serve só como diagnóstico. A métrica primária de tempo é `wall_seconds`.
- O limite de tempo nativo não é rígido. GLPK chegou a ≈61 s com `--tmlim 60` no piloto, e CBC ≈6,1 s com 5 s no teste rápido. O watchdog só age em `limite + 10 s`.

## Verificação

- `python3 -m unittest discover -s tests` → 13 testes OK, incluindo parsing de limite dual, gap e nós para cada solver.
- Smoke refeito: todas as colunas preenchidas nas 18 células ([`../process.md`](../process.md#3-smoke-test)).
