# Plano detalhado da Etapa 2 (parcial)

**Atualizado em:** 2026-11-05 · Estado atual e checklist curto: [`../specs/next-steps.md`](../specs/next-steps.md) · Processo completo: [`../specs/process.md`](../specs/process.md)

## 1. O que a Etapa 2 pede e onde estamos

O enunciado ([`../ENUNCIADO.md`](../ENUNCIADO.md) §3) pede **progresso efetivo** e **validação dos métodos**, discutindo se as escolhas iniciais foram adequadas. Requisitos mínimos: descrição do ambiente, resultados preliminares em gráficos ou tabelas, e dificuldades com soluções. O §5.2 acrescenta que toda conclusão deve ser auditável "desde projetos experimentais até análise de dados", e o §5.3 exige declarar o uso de IA em seis itens.

| Critério | Peso | Situação em 2026-11-05 | O que falta |
|---|---:|---|---|
| DESC | 1 | material pronto, espalhado (`environment.txt`, builds, controles, limites do WSL) | documento consolidado; smoke do i5 com controles |
| RESULTS | 2 | nenhum resultado comparativo | piloto com repetições; gráficos e tabelas |
| DIFF | 1 | documentado em [`../specs/fixes/`](../specs/fixes/) 001–007 e [`../specs/decisions/`](../specs/decisions/) | resumo para entrega e slides |
| REPRO | 2 | forte: builds travados e idênticos em duas máquinas, `nix flake check`, árvore limpa obrigatória, dados brutos versionados | análise executável por `nix run .#analysis` |
| DOE | 2 | só ordem aleatória no harness | **código que gera o projeto** e execução a partir dele |
| LITERAL | 2 | nada | notebook com código, resultados e interpretação; caderno de laboratório |
| BOAS | 2 | ordem aleatória, seeds registradas, timeout, controle de turbo pelo Windows | ≥ 3 repetições, sementes variando, ruído medido |
| DSBOX | 2 | ambiente com pandas, polars, matplotlib, Jupyter | uso no notebook |
| PRES | 2 | nada | slides |
| OPIN | 4 | evidências existem | avaliação explícita das escolhas iniciais e do que o piloto mudou |

**Diagnóstico.** DOE, RESULTS, LITERAL e BOAS (8 dos 20 pontos) dependem da mesma peça que falta: **experimentos com repetições executados a partir de um projeto gerado por código**. O plano abaixo constrói essa peça primeiro e faz o resto (análise, documentos, slides) consumir sua saída.

## 2. Sequência e dependências

```
F0 smoke i5 com controles ──┐
F1 projeto experimental ────┼─> F2 piloto no i5 ─> F3 tabela de dados ─> F4 notebook ─┬─> F6 slides ─> F7 entrega
F5a caderno de laboratório ─┘                                                         │
F5b documentos DESC / DIFF / OPIN (podem começar já; fecham com os números do F4) ────┘
```

Quem faz o quê: as execuções de medição rodam no **i5** (máquina da campanha), por você. Código, testes e documentos são feitos na máquina de desenvolvimento e conferidos por você. Nenhum resultado entra no estudo sem revisão humana (§5.3).

---

## F0. Fechar a validação do instrumento no i5

**O que fazer.** Executar o smoke test no i5 com o plano de energia `solver-benchmark` e `BENCH_REQUIRE_HOST_CONTROLS=1` (comandos em [`../specs/next-steps.md`](../specs/next-steps.md#1-smoke-test-no-i5-com-os-controles-do-windows)). Commitar o registro e acrescentar uma linha em `data/runs/README.md` (removido; ver commit `64f0049`).

**Por quê.** Os controles pelo Windows só foram conferidos na máquina de desenvolvimento. Antes de gastar uma hora de piloto, é preciso saber que no i5 o plano é aceito, o turbo de fato desliga (coluna "Host perf max" perto de 100 %) e nada novo quebra. É a regra do smoke test: sem 18/18 com controles, não se mede.

**Pronto quando.** `windows-power-plan.sh status` termina com "Windows host controls in place" no i5; o smoke tem as 18 células classificadas e verificadas (um `external_timeout` do CBC em `scpnre1` é aceitável e vira dado para o F2); registro commitado.

**Atende.** REPRO (mesma cadeia em outra máquina), BOAS (controles aplicados e registrados), DESC (ambiente real da campanha).

---

## F1. Projeto experimental em código (DOE)

### O que construir

1. **`scripts/make_design.py`**: gera `designs/<nome>.csv` a partir de parâmetros explícitos:
   - fatores e níveis: `solver` (GLPK, CBC, HiGHS), `version` (2 por solver, **aninhada** no solver), `instance` (lista escolhida);
   - `repetitions` (r) e modo de semente: `fixed` (mesma semente em todas as repetições) ou `varying` (semente derivada de uma semente-mestra e do número da repetição);
   - `time_limit_seconds` por instância;
   - `order_seed`: semente da permutação de **todas** as linhas (fatorial completo × repetições);
   - uma linha por execução planejada: `run_id`, `order`, `solver`, `version`, `build_attr`, `instance`, `repetition`, `solver_seed`, `time_limit_seconds`;
   - cabeçalho de comentário (ou arquivo `designs/<nome>.json` ao lado) com todos os parâmetros, o commit e a versão do script, para que o arquivo seja regenerável e auditável.
2. **Execução a partir do projeto**: o harness ganha `--design designs/<nome>.csv`. Lê o arquivo, executa as linhas **na ordem do arquivo**, grava cada execução em `raw/<run_id>/` e escreve no `results.csv` as colunas do projeto mais as respostas. O smoke test passa a ser um projeto com r = 1, em vez de um caso especial.
3. **Retomada**: se a campanha for interrompida, uma nova execução com `--resume <diretório>` pula os `run_id` já concluídos e registra a interrupção no manifest. Nada é sobrescrito.
4. **Folga do watchdog configurável** (`--watchdog-grace`), porque o F2 vai decidir seu valor.
5. **Testes**: o projeto tem exatamente `Σ níveis × r` linhas; cada combinação aparece r vezes; a mesma `order_seed` gera o mesmo arquivo byte a byte; seeds `varying` são distintas por repetição e iguais entre solvers na mesma repetição; o runner respeita a ordem e a retomada.

### Por que assim

- O critério DOE pede **código de design**, não só uma ordem embaralhada. Separar *o que* executar (arquivo de projeto, versionado e revisável antes de medir) de *como* executar (harness) é o fluxo recomendado em aula: "gerar arquivo CSV com combinações de fatores, executar a caixa-preta, registrar resultados e metadados" ([`../aulas/09-projeto-de-experimentos.md`](../aulas/09-projeto-de-experimentos.md)).
- **Fatorial completo** e não *one-factor-at-a-time*: o espaço é pequeno (6 versões × poucas instâncias), e queremos ver **interação** versão × instância (uma versão nova pode melhorar numa instância e não em outra). OFAT não detectaria isso.
- **Aleatorizar a campanha inteira**, e não repetir células em sequência: execuções consecutivas da mesma célula compartilham estado térmico e de cache e seriam pseudo-réplicas ([`../aulas/09-projeto-de-experimentos.md`](../aulas/09-projeto-de-experimentos.md), "Réplicas e dados"). O projeto do semestre anterior usou ordem fixa, e isso foi apontado como cuidado ([`insights-projeto-anterior.md`](insights-projeto-anterior.md)).
- **Sementes de solver como parte do projeto**: CBC e HiGHS são determinísticos para uma semente fixa, mas o desempenho varia entre sementes. Medir com várias sementes estima a variabilidade do próprio algoritmo, o que é parte honesta do "desempenho da versão". O GLPK não tem semente no branch-and-cut, então suas repetições medem só ruído de tempo; isso fica registrado.
- **Retomada e IDs únicos**: o projeto anterior sobrescrevia logs. Aqui cada execução tem diretório próprio e nada é regravado.

**Pronto quando.** Testes passam; `make_design.py` gera o projeto do piloto (F2) e um projeto de smoke (r = 1); uma execução curta descartável a partir do projeto grava várias repetições por célula na ordem do arquivo.

**Atende.** DOE (projeto gerado por código, fatores, níveis, repetições, ordem), BOAS (aleatorização, sementes, repetições independentes), REPRO (projeto versionado e regenerável).

---

## F2. Piloto de variabilidade no i5

### Projetos

| Projeto | Células | r | Sementes | Limite | Objetivo |
|---|---|---:|---|---:|---|
| `pilot-fixed` | `scp41`, `scpa1` × 6 versões | 5 | fixa | 60 s | ruído de medição (mesma computação repetida) |
| `pilot-varying` | `scp41`, `scpa1` × 4 versões (CBC e HiGHS; GLPK não tem semente) | 5 | variando | 60 s | variabilidade algorítmica + ruído |
| `pilot-scpnre1` | `scpnre1` × 6 versões | 3 | variando (GLPK sem semente) | 60 s | gap no limite; estouro de tempo do CBC com turbo desligado |
| `pilot-sampler-off` | `scpa1` × 6 versões | 3 | fixa | 60 s | intrusão do amostrador do Windows (`BENCH_HOST_SAMPLER=0`) |

Estimativa de duração no i5 com turbo desligado (a partir do smoke de 13:58, com fator ≈ 1,75 pelo clock nominal de 2,4 GHz contra turbo de até 4,2 GHz): `scpa1` ≈ 13 s em GLPK e HiGHS, ≈ 2 s em CBC; `scp41` desprezível; `scpnre1` ≈ 65 s por execução, mais o estouro do CBC. Total ≈ 45–60 min. Todos com controles exigidos, árvore limpa e sem uso da máquina. Cada projeto é uma execução com registro próprio em `data/runs/` e uma linha no índice.

### Decisões que o piloto fecha, com regra definida antes de ver os dados

| # | Decisão | Regra |
|---|---|---|
| D1 | Repetições por célula na campanha | coeficiente de variação (CV) do tempo de parede por célula; r tal que a meia-largura do IC 95 % da média fique ≤ 5 %: `r ≥ (t · CV / 0,05)²` (t de Student com r − 1 graus de liberdade, resolvido iterativamente; CV estimado no piloto), com mínimo 3 e máximo 10 |
| D2 | Modo de semente na campanha | se o CV com sementes variando for claramente maior que com semente fixa em CBC/HiGHS, a campanha usa sementes variando (o resultado passa a valer para a versão, não para uma semente) |
| D3 | Limite de `scpnre1` | se nenhuma versão chega perto de provar ótimo em 60 s, manter 60 s e comparar por gap (resultado censurado), ou testar 300 s em poucas repetições, conforme o orçamento de tempo |
| D4 | Folga do watchdog | medir o estouro (parede − limite) de todas as execuções que pararam por limite; folga = max(10 s, 2 × maior estouro observado). O estouro é reportado como dado, não escondido |
| D5 | Amostrador do Windows | se a mediana de `scpa1` com e sem amostrador diferir menos que o ruído medido (ICs sobrepostos), mantê-lo ligado |
| D6 | Papel de `scp41` | se a mediana for < 0,1 s (próxima do custo de iniciar o processo), usar `scp41` só como verificação de correção, não para comparar tempos, e registrar a falta de uma instância intermediária como limitação (candidatas para a Etapa 3: outras famílias da OR-Library, como `scpb`–`scpe`) |

Cada decisão vira um arquivo em `specs/decisions/` com os números que a sustentam.

**Por quê.** Sem medir o ruído, não há como saber quantas repetições bastam nem se uma diferença entre versões é real. O curso pede "separar efeitos de fatores do ruído" e não planejar experimentos grandes demais antes de depurar ([`../aulas/09-projeto-de-experimentos.md`](../aulas/09-projeto-de-experimentos.md)). Definir as regras antes de ver os dados evita escolher o número de repetições que favorece uma conclusão.

**Pronto quando.** Quatro registros commitados e indexados; D1–D6 documentadas.

**Atende.** BOAS (repetições, sementes, timeout, controle de ruído medido), RESULTS (dados para os gráficos), OPIN (validação do método com evidência), DOE (projetos executados).

---

## F3. Tabela de dados da análise

**O que construir.** `scripts/collect_results.py` lê os `results.csv` dos registros indicados (por projeto ou lista) e grava uma tabela arrumada em `data/processed/<conjunto>/runs.csv`, uma linha por execução, com:

- as colunas do projeto e as respostas originais, sem alteração;
- campos derivados, com regra documentada no próprio script: gap com a regra comum de limite (decisão sobre `ceil(limite)` para custos inteiros, porque o CBC informa o limite da relaxação LP e GLPK/HiGHS arredondam), indicador de censura (sem prova de ótimo no limite), estouro de tempo, e flags de controle (turbo acima de 110 %, carga alta);
- identificação do registro de origem de cada linha.

**Por quê.** Os dados brutos nunca são editados. Toda transformação fica num script que pode ser reexecutado, e não em células de notebook espalhadas ([`../aulas/02-programacao-literaria.md`](../aulas/02-programacao-literaria.md): "evite manipulação manual de dados"). Separar dados brutos, dados processados e análise em camadas é o que permite auditar uma conclusão até o log.

**Pronto quando.** Testes conferem a regra do gap e a censura com linhas conhecidas; a tabela do piloto é gerada por um comando.

**Atende.** REPRO, LITERAL (cadeia rastreável), DSBOX.

---

## F4. Notebook de análise (programação literária)

**Arquivo.** `analysis/etapa2.ipynb`, executado por `nix run .#analysis` no ambiente fixado, com HTML exportado ao lado. Lê só `data/processed/pilot/runs.csv`.

**Estrutura (IMRAD, como recomendado em aula).**

1. **Pergunta e escopo**: o que se compara, o que não se conclui no piloto.
2. **Método**: ambiente (link para o DESC), projetos executados, regras D1–D6, como cada métrica é calculada.
3. **Verificação dos dados antes de analisar**: contagem de execuções por célula contra o projeto (nada faltando, nada duplicado), status de todas as execuções incluindo falhas, soluções verificadas, controles respeitados (desempenho do Windows por execução, carga). Execuções com problema aparecem, nunca são filtradas em silêncio (cuidado registrado em [`insights-projeto-anterior.md`](insights-projeto-anterior.md)).
4. **Resultados** (cada figura com texto que diz o que mostra e o que não permite concluir):

| Item | Tipo | Por que este tipo |
|---|---|---|
| T1. Taxa de prova de ótimo por solver × versão × instância | tabela com numerador/denominador | métrica primária; mostra censura junto do tempo |
| F1. Tempo até ótimo em `scpa1` (e `scp41`, se D6 permitir), por versão | pontos individuais + mediana e IC 95 % por bootstrap, um painel por solver | poucas repetições: mostrar todos os pontos, não só barras de média |
| F2. Razão de tempos versão nova / antiga, por solver × instância | ponto com IC por bootstrap da razão das medianas | responde diretamente à pergunta "houve melhora?", com incerteza |
| F3. CV por célula, semente fixa × variando | pontos pareados | justifica D1 e D2 |
| F4. Gap no limite de 60 s em `scpnre1`, por versão | pontos individuais, um painel por solver | comparação possível quando ninguém prova ótimo; só dentro do mesmo solver |
| F5. Pico de RSS por versão | tabela ou pontos | métrica secundária; mudanças grandes de memória entre versões |
| F6. Desempenho do processador informado pelo Windows durante as execuções | distribuição por execução | evidência de que o turbo ficou desligado (controle de BOAS) |
| F7. Estouro do limite de tempo por solver | pontos | justifica D4 e é um achado sobre o próprio limite nativo |

   Regras de figura da disciplina ([`../aulas/01-apresentacao-de-resultados.md`](../aulas/01-apresentacao-de-resultados.md)): gráfico compreensível por si só, com unidades e escalas explícitas; escalas lineares e uniformes (se alguma figura precisar de escala log, justificar e indicar no eixo); mesma escala quando a comparação fizer sentido; intervalos de confiança para médias e resultados aleatórios; rótulos diretos em vez de legendas quando legíveis; distinguível em preto e branco; eixo truncado só quando visível e justificado. Versões rotuladas pelo número do release.
5. **Discussão**: o que o piloto sugere sobre a evolução de cada solver, com a ressalva de que é preliminar (uma máquina, três instâncias, poucas repetições); ameaças à validade (WSL, compilador moderno para versões antigas, pilha COIN-OR diferente entre as versões do CBC, `scp41` rápido demais); o que muda para a campanha.

**Por quê.** LITERAL pede análise **e interpretação** no mesmo documento executável. DSBOX pede ferramentas modernas: pandas/polars e matplotlib no ambiente travado pelo flake. A razão de tempos com IC é a forma mais direta e honesta de responder à pergunta do estudo com poucos dados.

**Pronto quando.** `nix run .#analysis` regenera o HTML do zero sem erro; todo número citado nos slides e documentos vem do notebook.

**Atende.** RESULTS, LITERAL, DSBOX, REPRO (análise reexecutável), OPIN.

---

## F5. Documentos da Etapa 2

### F5a. Caderno de laboratório

**Arquivo.** `etapa2/caderno.md`, com entradas datadas: o que foi feito, comandos, resultados e links para registros, problemas e decisões. A entrada de 2026-11-04/05 é reconstruída a partir do histórico do git, de `specs/` e de `data/runs/README.md`, identificada como reconstrução. Daí em diante, uma entrada por sessão de trabalho.

**Por quê.** O §5.2 pede cadernos que registrem "desde projetos experimentais até análise de dados", e a aula de programação literária recomenda caderno de laboratório com tentativas falhas, interpretação e tarefas. `specs/` documenta problemas e funcionalidades, mas não a sequência do trabalho.

**Atende.** LITERAL, REPRO, OPIN.

### F5b. DESC — `etapa2/06-ambiente.md`

Hardware do i5 (`lscpu`, Windows/WMI), Windows e WSL (versões, kernel), Nix e revisão do `nixpkgs`, tabela dos seis builds (fonte, ajustes, caminho do store, compilador e flags), harness e medição (GNU time, relógio, watchdog), controles aplicados (plano de energia) e verificados (desempenho por execução), controles indisponíveis no WSL e por quê ([`../specs/decisions/003-metricas-indisponiveis-wsl.md`](../specs/decisions/003-metricas-indisponiveis-wsl.md)). Gerado em parte por script a partir dos `manifest.json`, para não copiar números à mão.

**Atende.** DESC, REPRO.

### F5c. DIFF — `etapa2/07-dificuldades.md`

Tabela curta, uma linha por dificuldade, com sintoma, causa, solução e link para a correção:

1. GLPK 4.60 não compilava em C23 ([`001`](../specs/fixes/001-glpk-4.60-c23.md));
2. CBC 2.9.10 contra bibliotecas COIN-OR novas ([`002`](../specs/fixes/002-cbc-2.9.10-coin-stack.md));
3. HiGHS 1.2.2 sem `--version` e com banner 1.2.1 ([`003`](../specs/fixes/003-highs-1.2.2-version-check.md));
4. harness classificando HiGHS 1.15.1 errado ([`004`](../specs/fixes/004-harness-highs-parsing.md));
5. `-threads 1` ignorado em silêncio pelo CBC ([`005`](../specs/fixes/005-cbc-threads-ignored.md));
6. máquina sem Nix e sem acesso ao cache ([`006`](../specs/fixes/006-nix-sem-root.md));
7. patches de fonte só no GLPK 5.0 ([`007`](../specs/fixes/007-patch-rule.md));
8. RSS herdado do processo Python ([`../specs/features/001-harness-metrics.md`](../specs/features/001-harness-metrics.md));
9. métricas de hardware inexistentes no WSL, contornadas pelo Windows ([`../specs/decisions/003-metricas-indisponiveis-wsl.md`](../specs/decisions/003-metricas-indisponiveis-wsl.md), [`../specs/features/008-windows-host-controls.md`](../specs/features/008-windows-host-controls.md));
10. estouro do limite de tempo do CBC com turbo desligado (achado do piloto, D4).

**Atende.** DIFF, OPIN.

### F5d. OPIN — `etapa2/08-validacao-das-escolhas.md`

Para cada escolha da proposta: o que foi decidido, o que a evidência mostrou, e se foi mantido, ajustado ou trocado.

| Escolha da Etapa 1 | Evidência | Situação |
|---|---|---|
| Docker + Nix | Docker não reduz ruído e no Windows acrescenta camadas; Nix produziu binários idênticos em duas máquinas | trocado por Nix sem Docker ([`05-decisao-ambiente.md`](05-decisao-ambiente.md)) |
| HiGHS/CBC/GLPK, versão antiga × recente | os seis builds funcionam, mas versões antigas exigiram ajustes documentados e compilador moderno | mantido, com ameaças à validade registradas |
| Instâncias `scp41`, `scpa1`, `scpnre1` | `scp41` ≈ 0,02 s; `scpnre1` sempre no limite | ajustar papel das instâncias (D6, D3) |
| Status pelo log | o formato do log muda entre versões (bug do HiGHS) | trocado por arquivo de solução + verificação independente |
| Métricas tempo, prova, gap, nós, memória | todas extraídas; gap entre solvers precisa de regra comum; nós só dentro do solver | mantido, com regras explícitas |
| Controle de ruído (frequência, HT, pinning) | WSL não expõe; Windows permite turbo e leitura de desempenho; com turbo ligado, desempenho variou de 164 % a 213 % entre execuções | parcialmente atendido; limitação declarada; Linux nativo em espera (`feature/benchmark-usb`) |
| Repetições e timeout | definidos pelo piloto (D1–D4) | definido com evidência |

**Atende.** OPIN (peso 4, o maior), DIFF.

### F5e. Declaração de uso de IA

Atualizar a seção do [`../README.md`](../README.md) para cobrir os seis itens do §5.3 nesta etapa: agente usado, condições (passo a passo, com aprovação do usuário a cada etapa), dados fornecidos (repositório, enunciado, notas de aula, logs), metodologia (proposta → revisão → execução → verificação por testes e por leitura humana dos resultados), verificação humana feita, e lista dos arquivos e resultados produzidos com IA (scripts do harness, `flake.nix`, testes, documentos em `specs/`, este plano). A versão final vai também nos slides.

**Atende.** requisito transversal §5.3 (afeta todos os critérios se faltar).

---

## F6. Slides da Etapa 2

**Ferramenta.** Mesmo formato da Etapa 1 (`slides/*.html` exportado para PDF). Como Docker não está disponível no WSL, exportar com Chromium headless do `nixpkgs` travado (acrescentar ao flake um app `slides`), em vez do Gotenberg.

**Roteiro (≈ 12 slides, um critério principal por slide):**

1. Título, pergunta e escopo.
2. O que mudou desde a proposta (OPIN).
3. Ambiente: hardware, WSL, Nix, seis builds com caminhos idênticos em duas máquinas (DESC, REPRO).
4. Pipeline: projeto → harness → registros brutos → tabela → notebook (REPRO, LITERAL).
5. Projeto experimental: fatores, níveis, repetições, sementes, ordem aleatória (DOE).
6. Controle de ruído: o que o WSL não permite, plano de energia, evidência de turbo desligado (BOAS).
7. Resultados: taxa de prova de ótimo (T1) (RESULTS).
8. Resultados: tempo até ótimo e razão nova/antiga com IC (F1, F2) (RESULTS).
9. Resultados: variabilidade e gap no limite (F3, F4) (RESULTS, BOAS).
10. Dificuldades e soluções (DIFF).
11. Decisões tomadas pelo piloto e limitações (OPIN).
12. Próximos passos para a Etapa 3 e declaração de uso de IA.

**Por quê.** A apresentação é avaliada (PRES) e é onde o professor forma a opinião geral (OPIN, peso 4). O projeto anterior mostrou gráficos com pouca interpretação ([`insights-projeto-anterior.md`](insights-projeto-anterior.md)); aqui cada slide de resultado diz o que se conclui e o que não se conclui.

**Atende.** PRES, OPIN e a apresentação de todos os demais.

---

## F7. Entrega

1. `nix flake check` passa; `nix run .#analysis` regenera o notebook; árvore limpa.
2. README atualizado: estado da Etapa 2, onde está cada critério, declaração de IA.
3. Tabela de critérios do README marcada com links para os artefatos.
4. Gerar `.tgz` do diretório completo (§6), conferindo que inclui `data/runs/`, `designs/`, `analysis/`, `slides/` e `flake.lock`.

**Atende.** requisito de entrega §6; REPRO.

---

## 3. Mapa final: critério → artefato

| Critério | Artefatos que o sustentam |
|---|---|
| DESC | `etapa2/06-ambiente.md`; `environment.txt`/`manifest.json` dos registros; [`../specs/run-smoke-test.md`](../specs/run-smoke-test.md); slide 3 |
| RESULTS | `analysis/etapa2.ipynb` (T1, F1–F7); slides 7–9 |
| DIFF | `etapa2/07-dificuldades.md`; [`../specs/fixes/`](../specs/fixes/); slide 10 |
| REPRO | `flake.nix`/`flake.lock`, `nix flake check`, `nix run .#smoke-test`, `nix run .#analysis`; guarda de árvore limpa; `data/runs/README.md` (removido; ver commit `64f0049`); caminhos do store iguais em duas máquinas |
| DOE | `scripts/make_design.py`, `designs/*.csv` versionados, execução por `--design`; slide 5 |
| LITERAL | `analysis/etapa2.ipynb` com interpretação; `etapa2/caderno.md` |
| BOAS | projetos com ordem aleatória, r ≥ 3, sementes registradas e variando, limite e watchdog, plano de energia exigido e verificado por execução; decisões D1–D6; slide 6 |
| DSBOX | notebook com pandas/polars + matplotlib, ambiente fixado no flake |
| PRES | slides F6 |
| OPIN | `etapa2/08-validacao-das-escolhas.md`; decisões D1–D6; slides 2 e 11 |

## 4. Riscos e o que fazer

| Risco | Efeito | Mitigação |
|---|---|---|
| Controles do Windows se comportam diferente no i5 | F0 falha | `status` mostra o motivo; se o plano não puder ser aplicado, medir com o plano registrado e declarar a limitação; em último caso, avaliar o branch `feature/benchmark-usb` |
| Ruído alto mesmo com turbo desligado (CV grande) | r grande, campanha longa | reduzir instâncias ou versões para a Etapa 2; registrar a decisão D1; considerar Linux nativo para a Etapa 3 |
| Estouro do CBC mata execuções | perda de dados em `scpnre1` | D4 aumenta a folga do watchdog; execuções mortas permanecem no registro como `external_timeout` |
| Pouco tempo até a apresentação | F4–F6 incompletos | ordem mínima: F0 → F1 → F2 (só `pilot-fixed` e `pilot-scpnre1`) → F4 com T1, F1, F2, F4 → F5c, F5d → F6 |
| Interrupção da campanha (sono, reinício do Windows) | dados parciais | plano de energia sem suspensão; retomada por `--resume` |
| Conclusões além do que o piloto permite | perda em OPIN | toda conclusão no notebook e nos slides vem com escopo (uma máquina, três instâncias, r pequeno) e IC |

## 5. Fora da Etapa 2 (preparação da Etapa 3)

Campanha completa com o r de D1; mais instâncias de dificuldade intermediária; eventualmente Linux nativo para controlar SMT, pinning e frequência; relatório no modelo ACM (`sample-acmsmall.tex`), escrito a partir do notebook e destes documentos.
