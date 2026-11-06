# Processo do estudo

Referência do pipeline completo. Cada etapa consome a saída da anterior. O estado de cada uma fica na tabela abaixo e nos documentos ligados.

## Pergunta e fronteira do sistema

> Quanto o desempenho de HiGHS, CBC e GLPK mudou entre um release antigo e um recente de cada um, ao resolver instâncias de Set Covering com uma thread, na mesma máquina e com o mesmo compilador?

- **Sistema:** o processo do solver (binário de um release, compilado pelo `nixpkgs` travado) lendo um arquivo MPS e executando até ótimo ou limite de tempo.
- **Fora do sistema:** conversão OR-Library → MPS (feita uma vez, com hash), harness, sistema operacional e hardware. O hardware é registrado, mas não é fator.
- **Fatores:** solver (3) × versão (2 por solver, aninhada no solver) × instância (3). As versões são aninhadas, não cruzadas: "versão antiga" de GLPK e de HiGHS não são o mesmo nível.
- **Respostas:** ver [`features/001-harness-metrics.md`](features/001-harness-metrics.md). Primárias: taxa de prova de ótimo e tempo de parede até a prova. Secundárias: gap ao parar, nós, memória.

Detalhes: [`../etapa2/01-escopo.md`](../etapa2/01-escopo.md), [`../etapa2/03-regras-comparacao.md`](../etapa2/03-regras-comparacao.md).

## Visão geral

| # | Etapa | Pergunta que responde | Saída | Estado |
|---|---|---|---|---|
| 0 | Pergunta e escopo | O que comparamos e por quê? | [`../etapa2/01-escopo.md`](../etapa2/01-escopo.md) | rascunho |
| 1 | Instâncias | Quais cargas, por quê, e como chegam ao solver? | OR-Library → MPS com SHA-256: [`../etapa2/02-instancias.md`](../etapa2/02-instancias.md) | feito |
| 2 | Builds | Conseguimos exatamente estas seis versões, de forma reprodutível? | `flake.nix`/`flake.lock`, `scripts/prepare_solvers.py` | **feito (6/6)** |
| 3 | Smoke test | O pipeline funciona e mede corretamente em toda célula? | 1 execução por célula; comandos em [`run-smoke-test.md`](run-smoke-test.md) | **feito** no i5-1135G7 (18/18); refazer GLPK 5.0 após a correção 007 |
| 4 | Piloto de variabilidade | Quanto ruído há nesta máquina? Quanto custa cada execução? | ~5 repetições nas instâncias pequenas | próximo |
| 5 | Projeto experimental (DOE) | Fatores, níveis, repetições, seeds, timeout, ordem | arquivo de projeto gerado por script | pendente |
| 6 | Campanha | Executar o projeto exatamente como gerado | logs brutos imutáveis + manifest | pendente |
| 7 | Extração | Logs brutos → tabela arrumada, uma linha por execução | `results.csv` | pronto no harness |
| 8 | Análise | Houve melhora? Quanto? Com que incerteza? | notebook com tabelas, gráficos e ICs | pendente |
| 9 | Comunicação | Etapa 2: slides; Etapa 3: relatório ACM | slides / LaTeX | pendente |

Mapa para o barema da Etapa 2: REPRO (2, 6, 7), DOE e BOAS (4–6), RESULTS, LITERAL e DSBOX (7–8), DESC (2 + registro de ambiente), DIFF ([`README.md`](README.md), correções 001–006).

## 1. Instâncias

`scp41` (200×1.000), `scpa1` (300×3.000) e `scpnre1` (500×5.000) da OR-Library, convertidas por [`../scripts/orlib_scp_to_mps.py`](../scripts/orlib_scp_to_mps.py) dentro do build Nix `.#instances`. Originais e hashes em `data/raw/orlib/`; hashes esperados dos MPS em `data/expected/orlib-mps.sha256`, conferidos por `nix flake check` e por toda execução ([`../etapa2/features/001-instances-pipeline.md`](../etapa2/features/001-instances-pipeline.md)). Ótimos publicados: `scp41` = 429, `scpa1` = 253; `scpnre1` tem só referência heurística.

## 2. Builds

`nix run .#prepare-solvers` constrói os 6 alvos, cria `.nix-roots/` e grava um manifest. Comandos completos, inclusive para máquina sem Nix: [`run-smoke-test.md`](run-smoke-test.md).

| Alvo | Release | Fonte | Dependências / ajustes | Output |
|---|---|---|---|---|
| `glpk-4_60` | GLPK 4.60 (2016) | `ftp.gnu.org` | `-std=gnu17` ([`001`](fixes/001-glpk-4.60-c23.md)) | `1gvmjaz0…-glpk-4.60` |
| `glpk-5_0` | GLPK 5.0 (2020) | `ftp.gnu.org` (tarball do nixpkgs) | `-std=gnu17`; patches do nixpkgs removidos ([`007`](fixes/007-patch-rule.md)) | `zvy2kvax…-glpk-5.0` |
| `cbc-2_9_10` | Cbc 2.9.10 (2019) | GitHub tag | CoinUtils 2.10.15, Osi 0.107.10, Clp 1.16.12, Cgl 0.59.11 embutidos; `-std=gnu++11` ([`002`](fixes/002-cbc-2.9.10-coin-stack.md)) | `wg64qd90…-cbc-2.9.10` |
| `cbc-2_10_13` | Cbc 2.10.13 (2026) | GitHub tag | pilha nixpkgs: CoinUtils 2.11.10, Osi 0.108.11, Clp 1.17.11, Cgl 0.60.10 | `c7qwvkr3…-cbc-2.10.13` |
| `highs-1_2_2` | HiGHS 1.2.2 (2022) | GitHub tag | sem `versionCheckPhase`; banner diz 1.2.1 ([`003`](fixes/003-highs-1.2.2-version-check.md)) | `cl0jjfmd…-highs-1.2.2` |
| `highs-1_15_1` | HiGHS 1.15.1 (2026) | GitHub tag | — | `dxxqgvn4…-highs-1.15.1` |

Regra de build: fonte upstream sem patches de fonte; só opções de compilador necessárias, iguais nas duas versões de um solver ([`fixes/007-patch-rule.md`](fixes/007-patch-rule.md)). `nixpkgs` fixado em `github:NixOS/nixpkgs/13e53762c5af…` ([`decisions/001-nixpkgs-pin.md`](decisions/001-nixpkgs-pin.md)). `nix flake check` confere builds, versões e harness ([`features/004-flake-checks.md`](features/004-flake-checks.md)). As versões antigas também têm builds com o compilador da época (`glpk-4_60-era`, `glpk-5_0-era`, `cbc-2_9_10-era`, `highs-1_2_2-era`), preparados com `nix run .#prepare-solvers -- --targets era` ([`decisions/004-toolchain.md`](decisions/004-toolchain.md)).

Todos compilam com o GCC 16.2.0 do `nixpkgs` travado (no HiGHS, o CMake identifica `GNU 16.2.0`; o pacote só usa ferramentas do Clang 21 para `ar`, `ranlib` e `strip`). Flags de otimização: GLPK `-O2`, CBC `-O3 -DNDEBUG`, HiGHS `CMAKE_BUILD_TYPE=Release`. Essa escolha mantém a toolchain fixa entre versões, mas os binários antigos não são os distribuídos na época.

## 3. Smoke test

**Objetivo:** validar o instrumento, não medir desempenho. Para cada célula solver × versão × instância, uma execução confirma: build, versão do banner, leitura do MPS, classificação de status, objetivo, verificação da solução, gravação de logs e métricas. Os tempos são observações únicas sob um limite de guarda de 60 s.

Como executar e conferir, em qualquer máquina: [`run-smoke-test.md`](run-smoke-test.md).

Critério de aprovação (código de saída 0): toda célula com build ok, status diferente de `unclassified`/`infeasible`/`external_timeout`, solução verificada (`solution_check = ok`) quando houver incumbent, objetivo igual ao publicado em `scp41`/`scpa1`, e nenhuma anotação em `notes`.

### Histórico

| Execução | Máquina | Resultado | Observação |
|---|---|---|---|
| `data/runs/smoke-20261105T012213-0300/summary.md` (removido; ver commit `017717e`) | i5-1135G7 | 9/18 executadas | 3 builds falharam; HiGHS 1.15.1 mal classificado. Motivou as correções 001–005. Os números de HiGHS 1.15.1 dessa execução não valem. |
| `data/runs/smoke-20261105T110058-0300/summary.md` (removido; ver commit `017717e`) | i5-1135G7 | **18/18 aprovadas** | Commit `88a691b`, árvore do instrumento limpa (só o registro `prepare-solvers-*` não rastreado). Cinco dos seis caminhos do store iguais aos da tabela de [`run-smoke-test.md`](run-smoke-test.md), construídos em outra máquina. **GLPK 5.0 é o build antigo com patches** (`58bsn553…`), anterior à correção [`007`](fixes/007-patch-rule.md); as células de GLPK 5.0 precisam ser refeitas com `zvy2kvax…`. `loadavg` 2,60 no início (carga concorrente). |
| [`smoke-20261105T135802-0300`](../data/runs/smoke-20261105T135802-0300/summary.md) | i5-1135G7 | **18/18 aprovadas** | Commit `1686b13`, árvore limpa. Os seis builds finais, incluindo o GLPK 5.0 sem patches (`zvy2kvax…`), nenhuma anotação. Anterior aos controles pelo Windows: sem plano de energia nem leituras de desempenho, então turbo provavelmente ligado. Vale como conferência do pipeline, não para tempos. |

Execuções descartáveis na máquina de desenvolvimento (i7-1355U) não foram versionadas e não são registros do estudo.

Índice de todos os registros, com o que cada um serve e não serve: [`../data/runs/README.md`](../data/runs/README.md).

Observações (uma execução por célula, não são resultados): em `scpnre1`, HiGHS 1.2.2 terminou com limite 25 às 11:00 e 24 às 13:58, na mesma máquina e com o mesmo binário; HiGHS 1.15.1 terminou com 25 nas duas. Na máquina de desenvolvimento, 26 e 25. Diferenças pequenas no limite de tempo provavelmente são ruído, que o piloto de variabilidade deve quantificar.

## 4. Piloto de variabilidade

**Pergunta:** quanto varia o tempo de uma mesma célula nesta máquina, e de onde vem essa variação?

Proposta (a confirmar antes de executar):

- células: as 12 de `scp41` e `scpa1` (as de `scpnre1` só atingem o limite, e o tempo nelas é censurado);
- ≥ 5 repetições por célula, em ordem aleatória, com semente de solver fixa (isola ruído de medição) e depois variando a semente (inclui variabilidade algorítmica de CBC/HiGHS);
- no WSL, com o plano de energia `solver-benchmark` (turbo desligado) e as leituras do Windows ([`features/008-windows-host-controls.md`](features/008-windows-host-controls.md));
- registrar carga do sistema (`loadavg`). No WSL2 da máquina de desenvolvimento não há `cpufreq` nem `intel_pstate` visíveis, então governor e turbo não podem ser controlados nem lidos por dentro. Registrar isso e, se possível, comparar sem pinning e com `taskset` em uma CPU. O i7-1355U é híbrido (P-cores e E-cores), então o núcleo escolhido pode dominar a variância. Sob WSL2 o pinning é em vCPU, sem garantia de núcleo físico ([`fixes/006-nix-sem-root.md`](fixes/006-nix-sem-root.md));
- saída: coeficiente de variação por célula, que define o número de repetições do DOE para um IC desejado, e decisão sobre pinning;
- decidir também o limite de tempo de `scpnre1`: aumentar (por exemplo 300 s) ou mantê-lo como caso censurado e comparar por gap.

## 5. Projeto experimental (DOE)

Um script gera o arquivo de projeto (CSV, versionado) com uma linha por execução planejada: solver, versão, instância, repetição, semente do solver, limite de tempo e posição na ordem aleatória (semente registrada). A campanha só lê esse arquivo. Isso separa *o que* executar (projeto) de *como* executar (harness), e qualquer mudança no projeto fica no histórico do git.

- Projeto fatorial completo dentro de cada solver: versão × instância × repetição.
- Repetições com sementes diferentes do solver (exceto GLPK, que é determinístico; nele as repetições medem só ruído de tempo).
- Aleatorizar a ordem de toda a campanha para não confundir versão com deriva térmica ou carga.

## 6–7. Campanha e extração

O mesmo harness do smoke test, lendo o arquivo de projeto, sempre com a árvore limpa ([`features/005-clean-tree-guard.md`](features/005-clean-tree-guard.md)). Os dados brutos em `data/runs/<campanha>/raw/` nunca são editados. `results.csv` é derivado e pode ser regenerado a partir dos brutos.

## 8. Análise

Notebook Jupyter em `analysis/`, executado por `nix run .#analysis` no ambiente fixado ([`features/006-analysis-env.md`](features/006-analysis-env.md)), que lê `results.csv` e produz:

- taxa de prova de ótimo por solver × versão × instância, com denominador;
- tempo até ótimo: pontos individuais + mediana e IC por bootstrap, sem agregar instâncias diferentes;
- para execuções com limite: gap final por versão;
- memória e nós como secundários, comparados só dentro do mesmo solver.

Decisão pendente: o gap entre solvers diferentes não é comparável diretamente. O CBC informa como limite o valor da relaxação LP (por exemplo, `Lower bound: 21.379` em `scpnre1`), enquanto GLPK e HiGHS arredondam o limite para cima usando a integralidade do objetivo. Uma regra comum, como `ceil(limite)` quando todos os custos são inteiros, deve ser fixada antes da análise. Dentro de um mesmo solver a comparação não é afetada.

## 9. Comunicação

Slides da Etapa 2: ambiente, resultados preliminares, dificuldades e soluções (este diretório), mudanças motivadas pelo piloto. Relatório final no modelo ACM.
