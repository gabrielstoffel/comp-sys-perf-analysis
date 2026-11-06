# Próximos passos

> **Obsoleto desde 2026-11-05 (commit `818cc7f`).** O código descrito aqui (`scripts/`, `tests/`, `nix run .#smoke-test`, `nix run .#prepare-solvers`) foi removido; o pipeline está sendo reconstruído em [`../etapa2/src/`](../etapa2/src/) a partir das funcionalidades em [`../etapa2/features/`](../etapa2/features/README.md). Este documento fica como registro.

**Atualizado em:** 2026-11-05 · Plano detalhado da Etapa 2, com justificativas e critérios: [`../etapa2/09-plano-detalhado.md`](../etapa2/09-plano-detalhado.md) · Processo completo em [`process.md`](process.md) · Registros de execução em `data/runs/README.md` (removido; ver commit `64f0049`).

## Onde estamos

| Feito | Evidência |
|---|---|
| Seis solvers construídos de forma reprodutível (mesmos caminhos do store em duas máquinas), regra única de build | [`run-smoke-test.md`](run-smoke-test.md), [`fixes/007-patch-rule.md`](fixes/007-patch-rule.md) |
| Harness validado: status, objetivo, solução verificada, tempos, memória, limite, gap, nós | smoke 18/18 no i5 em `data/runs/smoke-20261105T135802-0300/summary.md` (removido; ver commit `64f0049`) |
| `nix flake check`, árvore limpa obrigatória, ambiente de análise fixado | [`features/004`](features/004-flake-checks.md), [`005`](features/005-clean-tree-guard.md), [`006`](features/006-analysis-env.md) |
| Controle de turbo e leitura do desempenho real pelo Windows, a partir do WSL | [`features/008-windows-host-controls.md`](features/008-windows-host-controls.md) (conferido só na máquina de desenvolvimento) |
| Diagnóstico do que o WSL não permite medir | [`decisions/003-metricas-indisponiveis-wsl.md`](decisions/003-metricas-indisponiveis-wsl.md) |

Ainda **não há resultado comparativo**: todas as execuções até agora são uma por célula e servem para validar o instrumento.

## O que fazer agora, em ordem

### 1. Smoke test no i5 com os controles do Windows

```sh
git pull
nix flake check
scripts/windows-power-plan.sh status      # deve listar problemas (plano Equilibrado)
scripts/windows-power-plan.sh activate
scripts/windows-power-plan.sh status      # deve terminar com "Windows host controls in place"
BENCH_REQUIRE_HOST_CONTROLS=1 nix run .#smoke-test
scripts/windows-power-plan.sh restore
```

Notebook na tomada, outros programas fechados, sem usar o computador durante a execução.

**Pronto quando:** `status` confirma os controles no i5; no `summary.md`, a coluna "Host perf max" fica perto de 100 % nas execuções com amostras; o registro é commitado com uma linha em `data/runs/README.md` (removido; ver commit `64f0049`). Se o CBC for morto pelo watchdog em `scpnre1` (`external_timeout`), é o problema conhecido do passo 3, não um erro novo; registre e siga.

### 2. Estender o harness para repetições

Hoje o harness roda cada célula uma vez. Para o piloto, ele precisa de:

- número de repetições por célula (`SMOKE_REPETITIONS` ou equivalente), com todas as execuções na mesma ordem aleatória;
- semente de solver por repetição: fixa (mede só ruído de tempo) ou diferente em cada uma (mede também a variabilidade do algoritmo; GLPK não tem semente);
- seleção de instâncias (o piloto usa só `scp41` e `scpa1`);
- folga do watchdog configurável.

**Pronto quando:** testes cobrem a geração da ordem e das sementes, e uma execução descartável curta grava várias repetições por célula.

### 3. Piloto de variabilidade no i5

- 12 células (`scp41`, `scpa1` × 6 solvers) × ≥ 5 repetições, com o plano `solver-benchmark` ativo.
- Duas rodadas: semente fixa e semente variando.
- Uma rodada curta com `BENCH_HOST_SAMPLER=0`, para medir a intrusão do amostrador do Windows.
- `scpnre1` com o limite candidato (por exemplo 300 s) em poucas repetições, para medir o estouro do CBC com o turbo desligado.

**Decisões que saem daqui, registradas em `specs/decisions/`:**

1. número de repetições, pelo coeficiente de variação de cada célula;
2. limite de tempo de `scpnre1` (aumentar ou manter 60 s e comparar por gap);
3. folga do watchdog, ou tratamento do estouro do CBC como censura;
4. se o amostrador fica ligado na campanha;
5. se `scp41` serve para comparar tempos (≈0,02 s, perto do custo de iniciar o processo).

### 4. Projeto experimental (DOE)

Script que gera o arquivo de projeto (CSV versionado): uma linha por execução planejada, com solver, versão, instância, repetição, semente, limite e posição na ordem aleatória (semente registrada). O harness passa a executar exatamente esse arquivo.

**Pronto quando:** o arquivo é gerado por script, revisado e commitado antes da campanha.

### 5. Regra do gap

CBC informa o limite da relaxação LP (21,379 em `scpnre1`); GLPK e HiGHS arredondam para cima. Fixar uma regra comum antes da análise, por exemplo `ceil(limite)` quando todos os custos são inteiros. A comparação entre versões do mesmo solver não é afetada.

### 6. Campanha

Executar o arquivo de projeto no i5, com controles exigidos, árvore limpa e sem uso da máquina. Commitar os registros brutos sem edição.

### 7. Notebook de análise

Notebook em `analysis/`, executado por `nix run .#analysis`, que lê só os `results.csv` da campanha:

- taxa de prova de ótimo por solver × versão × instância, com denominador;
- tempo até ótimo: pontos individuais, mediana e IC por bootstrap, sem misturar instâncias;
- gap no limite de tempo, para execuções sem prova;
- memória e nós, comparados só dentro do mesmo solver;
- desempenho do Windows durante as execuções, como verificação dos controles.

### 8. Entregáveis da Etapa 2

| Critério | De onde vem |
|---|---|
| DESC (ambiente) | `environment.txt` e `manifest.json` da campanha, tabela de builds em [`process.md`](process.md), controles em [`features/008`](features/008-windows-host-controls.md), limitações em [`decisions/003`](decisions/003-metricas-indisponiveis-wsl.md) |
| RESULTS | notebook do passo 7 (no mínimo com os dados do piloto) |
| DIFF | [`fixes/`](fixes/) 001–007 e os achados do piloto |
| REPRO | `nix flake check`, `nix run .#smoke-test`, registros em `data/runs/` |
| DOE, BOAS | passos 3–4: ordem aleatória, repetições, sementes, timeout, controles |
| LITERAL, DSBOX | notebook Jupyter com pandas/polars, ambiente fixado |
| PRES | slides a partir do notebook e desta lista |

Se o tempo até a apresentação for curto, a ordem mínima é: passos 1–3, notebook com os dados do piloto, slides. O DOE completo e a campanha podem ficar para a Etapa 3, desde que o projeto já esteja gerado e documentado.

## Em espera

- Imagem USB NixOS com Linux nativo e controles completos (SMT, pinning em núcleo físico, frequência fixa pelo Linux): branch `feature/benchmark-usb`, sem uso por enquanto.
- Imagem de container gerada pelo Nix, só para avaliadores executarem sem instalar Nix.

## Limitações conhecidas no WSL (para o relatório)

Sem controle de SMT, sem pinning em núcleo físico, sem temperatura, sem contadores de hardware, sem visibilidade do tempo tomado pelo Windows ([`decisions/003-metricas-indisponiveis-wsl.md`](decisions/003-metricas-indisponiveis-wsl.md)). Turbo e frequência mínima são controlados pelo Windows e conferidos a cada execução.

---

## Por que não Docker para reduzir ruído

- **Docker não reduz ruído.** Um container é um processo comum no mesmo kernel e na mesma CPU, com namespaces e cgroups. Frequência, turbo, outras aplicações, o escalonador e a camada de virtualização continuam iguais. Limites de cgroup (`--cpus`, `--cpuset-cpus`) reservam CPU para o container, mas não impedem o resto da máquina de disputá-la. O mesmo efeito se obtém com `taskset` sem container.
- **No Windows ele acrescenta camadas.** O Docker Desktop roda os containers numa VM própria do WSL2, além da do Ubuntu. Isso pode acrescentar variabilidade, não remover.
- **Para reprodutibilidade de software, Nix já cobre o que a imagem cobriria:** os mesmos binários por hash em qualquer máquina, como confirmado entre o i7 e o i5. A imagem Docker da proposta seria construída a partir do Nix, então seria uma cópia empacotada do mesmo conteúdo. A decisão está em [`../etapa2/05-decisao-ambiente.md`](../etapa2/05-decisao-ambiente.md).
- **Onde Docker ajuda:** permitir que um avaliador execute sem instalar Nix (item 8).

## Dois sentidos de "reprodutível"

| Sentido | Pergunta | Como o projeto atende |
|---|---|---|
| Reprodutibilidade computacional | Outra pessoa consegue reconstruir exatamente o mesmo software e repetir a análise? | `flake.lock` + caminhos do store iguais entre máquinas, `nix flake check`, árvore limpa obrigatória, dados brutos versionados, notebook executável com ambiente fixado |
| Repetibilidade da medição | Repetir a medição dá números parecidos, e sabemos quanto variam? | Máquina fixa e registrada, controles de ruído registrados, repetições com ordem aleatória, ICs. Tempos absolutos **não** se reproduzem em outro hardware; o que deve se reproduzir são status, objetivos e, aproximadamente, a direção e o tamanho das diferenças entre versões |

Nenhuma ferramenta torna tempos idênticos entre máquinas. O que o avaliador deve conseguir é reconstruir os binários, repetir a campanha e regenerar figuras e conclusões a partir dos dados brutos.
