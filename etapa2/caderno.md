# Caderno de laboratório — Etapa 2

Registro datado das decisões e execuções, para rastreabilidade (AGENTS.md;
aula 08, pesquisa reprodutível). Cada entrada aponta, quando cabe, para o
registro em `specs/` e para o commit. Datas no fuso -0300.

Convenção: **DEV** = máquina de desenvolvimento (i7-1355U, WSL2), onde se escreve
código e documentos e **não** se mede; **i5** = máquina de medição (i5-1135G7,
WSL2). Tempos só são comparáveis dentro do i5.

---

## 2026-11-05

### Ambiente de software e primeiros builds

- Fixado o `nixpkgs` do perfil Nix de origem; `flake.nix` + `flake.lock` passam a
  declarar os seis endpoints (2 por solver). Depois trocado o pin de tarball de
  canal para `github:NixOS/nixpkgs/<rev>` (mesma revisão), preservando os
  caminhos de store — decisão [001](../specs/decisions/001-nixpkgs-pin.md).
- Plataforma declarada só `x86_64-linux`; hardware/host registrados, não fixados
  — decisão [002](../specs/decisions/002-plataforma-e-hardware.md).
- Smoke test de 01:22 revelou as dificuldades de build e de parsing. Correções
  do dia: GLPK 4.60 em C23 ([001](../specs/fixes/001-glpk-4.60-c23.md)); pilha
  COIN-OR de 2019 para CBC 2.9.10 ([002](../specs/fixes/002-cbc-2.9.10-coin-stack.md));
  verificação de versão do HiGHS 1.2.2 ([003](../specs/fixes/003-highs-1.2.2-version-check.md));
  parsing do HiGHS 1.15.1 → ler o arquivo de solução
  ([004](../specs/fixes/004-harness-highs-parsing.md)); `-threads` do CBC
  ([005](../specs/fixes/005-cbc-threads-ignored.md)).

### Ambiente de execução

- Nix sem root e sem `cache.nixos.org` na DEV: Nix estático + `bwrap`
  ([006](../specs/fixes/006-nix-sem-root.md)). Três builds já existentes deram os
  **mesmos caminhos de store** que o smoke de 01:22 na outra máquina — primeira
  evidência de reprodutibilidade do software.

### Regra de build e métricas do WSL

- Regra única de build (fonte upstream, sem patches; só opções de compilador);
  removidos os 2 patches do GLPK 5.0 — [007](../specs/fixes/007-patch-rule.md).
- Diagnóstico: WSL2/Hyper-V não expõe frequency/turbo/temperatura/pinning ao
  Linux — decisão [003](../specs/decisions/003-metricas-indisponiveis-wsl.md).
  Turbo passa a ser controlado manualmente pelo Windows antes de medir.
- Compilador da época registrado como fator secundário restrito aos endpoints —
  decisão [004](../specs/decisions/004-toolchain.md).

### Instâncias

- Pipeline OR-Library → MPS (byte-idêntico às cópias committadas), com checagem
  de integridade por SHA-256 e regra de comparabilidade (mesmos modelos). Raw e
  hashes de scp41, scpa1, scpb1, scpc1, scpnre1 versionados.

---

## 2026-11-06

### Reconstrução do pipeline em `etapa2/src/`

- Pipeline reconstruído por funcionalidade, cada uma com desenho revisado:
  logger estruturado, builder de comando, harness (executor com watchdog externo
  + GNU time), runner de campanha com retomada e registro bruto imutável.
- Refatoração de legibilidade do `run_harness.py` ao estilo "Python de
  iniciante"; destilada em `.kiro/steering/code-style.md` como estilo da casa.

### Seleção de versões

- Regra de amostragem anual (um por ano, último do ano, + baseline) → até 15
  versões; parcial mede 3 por solver (9 builds) — decisão
  [008](../specs/decisions/008-version-selection.md). Acrescentados GLPK 4.65,
  CBC 2.10.8, HiGHS 1.9.0.

### Gerador de projeto (DOE) e smoke test

- `.#make-design`: fatorial completo versão × instância, repetição, ordem
  aleatorizada, modos de semente, sidecar JSON. `scripts/run-smoke-test.sh` roda o
  pipeline real com 1 instância × 9 versões.
- Smoke test no i5 acusou avisos falsos de "opção rejeitada" em HiGHS 1.2.2/1.9.0
  → correção [008](../specs/fixes/008-highs-option-check-false-warning.md)
  (procurar a mensagem de rejeição, não o eco de aceitação). As 9 execuções
  deram objetivo 429 (ótimo de scp41).

### Piloto de variabilidade (i5)

- **Controles aplicados no i5 (manual):** Turbo Boost OFF no Windows (processor
  max state 99 %, min 100 %), notebook na tomada, outras aplicações fechadas,
  máquina sem uso durante a medição. Árvore git limpa.
- `scripts/run-pilot.sh`: `prepare-solvers` + 3 projetos (pilot-fixed, pilot-varying,
  pilot-scpnre1) + harness. Iniciado ~18:00.
- **Resultado:** 3 campanhas, **207 execuções, 0 erros, 0 watchdogs disparados**.
  Diretórios `data/runs/harness-20261106T175217 / 175635 / 180102`. Host
  conferido no `manifest.json`: i5-1135G7, kernel 5.15 WSL2, ~3,9 GiB.
  - scp41/scpa1 × 9 versões deram os ótimos publicados (429 / 253).
  - scpnre1: 27/27 `feasible_limit` em 60 s.
  - Maior estouro sobre o limite nativo: 1,49 s.

### Parser e análise

- `.#collect-results` (`results.py`): leitores por solver, gap recomputado com
  fórmula única preservando o dual cru de cada solver. Tabela tidy
  `data/processed/pilot/results.csv` (207 linhas: 180 optimal, 27
  feasible_limit, 0 error).
- `pilot_stats.py` (CV, meia-largura do IC 95 %, `predicted_halfwidth`,
  `repetitions_for_precision`) + notebook `analysis/01-pilot-exploratory/analysis.ipynb`.
  Notebook executado no i5; resultados conferidos. HTML exportado (commit
  `04ec465`).

### Decisões da campanha fixadas pelo piloto

Registradas em [009](../specs/decisions/009-parametros-da-campanha.md):

- **D1** r = 20 (±7 % na pior célula, ~3,3 h); sem meta fixa de precisão, reportar
  o IC.
- **D2** sementes variando (CV 3,6 % fixa → 12,1 % variando).
- **D3** limite 60 s mantido; scpnre1 comparada por gap (HiGHS 17,2 % < CBC
  26,3 % < GLPK 35,3 %).
- **D4** folga de watchdog 10 s.
- **D5** conjunto de instâncias = {scp41, scpa1, scpc1, scpnre1}; scpc1
  acrescentada como 2º ponto de tempo (densidades conferidas dos arquivos brutos:
  2/2/5/2/10 %). Preferida a scpb1 (mais densa, risco de fronteira dos 60 s).
- **D6** scp41 só para verificação de correção.

### Scripts de campanha

- `scripts/run-campaign.sh`: prepara os 9 builds, gera `designs/campaign.csv` com os
  parâmetros fixados e dispara o harness (`--watchdog-grace 10`). Commit
  `c4218fa`.

---

## 2026-11-07

### 1ª campanha, análise, e decisão de iterar

- 1ª campanha (9 versões × {scp41, scpa1, scpc1, scpnre1}, 720 execuções, 0 erros)
  rodou no i5 e foi analisada (`analysis/02-campaign-exploratory/analysis.ipynb`,
  [`09-resultados.md`](09-resultados.md)). Achado: evolução de tempo **só no GLPK**
  (~14 % na série 4.x); CBC plano, HiGHS ruidoso sem tendência; scpnre1 por gap.
- Diagnóstico da fraqueza: janela de versões curta (CBC só 2.9→2.10; HiGHS com
  buraco) e instâncias fáceis (1–9 s escondem diferenças). Decisão de **iterar**,
  não de aceitar o resultado fraco.

### Instrumentação da 2ª campanha

- **CBC 2.8.13** (2015) acrescentado — porte da pilha COIN-OR de 2015 para GCC 16,
  4 iterações de build no i5 (float.h/stdint.h, HAVE_CMATH, COIN_HAS_CLP);
  correção [009](../specs/fixes/009-cbc-2.8.13-coin-stack.md). READY: objetivo 1,
  banner 2.8.13, GCC 16.2.0.
- **4 versões por solver** (simétrico): +GLPK 4.64, +HiGHS 1.6.0 (build baixo
  risco, READY de primeira). 12 versões no total — decisão 008 "Revisão após a 1ª
  campanha".
- **scpd1** (400×4000, 5 %) acrescentada ao pipeline de instâncias (+scpe1, scpnrf1
  para o piloto 3). Overrides por instância no `make-design`
  (`--repetitions-for`, `--time-limit-for`).

### Piloto 2 e parâmetros da 2ª campanha (D7)

- `scripts/run-pilot-2.sh`: scpb1/scpd1 × 12 versões, r=3, 300 s (72 execuções, 0 erros).
  Ambas resolvem e batem os ótimos (69, 60). **scpd1 revela evolução**: GLPK
  ~204 s (4.60/4.64) → ~108 s (4.65), CV 1–8 % — o redesenho funciona.
- Parâmetros da 2ª campanha fixados pelo piloto (D7): scpb1 r=20; scpd1 r=10 a
  300 s; scpnre1 60 s r=5; fáceis r=20. ~4,2 h estimadas. `scripts/run-campaign-2.sh`.

### 2ª campanha e contingência

- **2ª campanha em curso no i5.** Árvore de decisão pré-registrada em
  [`12-iteracao-campanha-2.md`](12-iteracao-campanha-2.md): se o resultado for bom,
  encerrar e escrever; se ruim (CBC/HiGHS inconclusivos por instância fácil),
  rodar piloto 3 (scpe1/scpnrf1, já pronto) e eventual campanha 3.
- Limitação já conhecida: scpd1 é difícil para GLPK mas CBC/HiGHS o resolvem em
  < 10 s — nenhuma instância atual estressa o tempo desses dois.

## Pendências (próximas entradas)

- Analisar a 2ª campanha (anotar diretório `data/runs/harness-*`, contagens,
  evolução por solver, comparação 1ª × 2ª).
- Seguir a árvore de decisão (12): bom → entregáveis; ruim → piloto 3 / campanha 3.
- Redigir RESULTS (atualizar `09-resultados.md`) e os slides.
