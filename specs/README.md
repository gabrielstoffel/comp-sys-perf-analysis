# Especificações, correções e funcionalidades

> **Registro da fase anterior.** Os documentos desta pasta descrevem o harness em `scripts/` e `tests/`, removido no commit `818cc7f` (consultável no histórico). Builds dos solvers, correções 001–007 e decisões continuam valendo; o pipeline novo e seus requisitos estão em [`../etapa2/features/`](../etapa2/features/README.md).

Este diretório registra **como** o estudo é executado e **por que** cada mudança técnica foi feita. Os documentos de etapa em [`../etapa2/`](../etapa2/) continuam sendo os entregáveis da disciplina (escopo, instâncias, regras de comparação, decisões); aqui ficam o processo de referência e o histórico de problemas e soluções. Esse histórico também alimenta o critério DIFF da Etapa 2.

## Índice

| Documento | Conteúdo | Estado |
|---|---|---|
| [`run-smoke-test.md`](run-smoke-test.md) | Comandos para preparar e executar o smoke test em qualquer máquina Linux x86_64 | referência |
| [`next-steps.md`](next-steps.md) | Próximos passos, controle de ruído e por que Docker não entra no caminho de medição | referência |
| [`process.md`](process.md) | Pipeline completo do estudo: pergunta → instâncias → builds → smoke test → piloto de variabilidade → DOE → campanha → extração → análise → comunicação | referência |
| **Correções** | | |
| [`fixes/001-glpk-4.60-c23.md`](fixes/001-glpk-4.60-c23.md) | GLPK 4.60 não compilava com GCC em C23 (`typedef int bool`) | resolvido |
| [`fixes/002-cbc-2.9.10-coin-stack.md`](fixes/002-cbc-2.9.10-coin-stack.md) | CBC 2.9.10 compilado contra bibliotecas COIN-OR da série 2.10 | resolvido |
| [`fixes/003-highs-1.2.2-version-check.md`](fixes/003-highs-1.2.2-version-check.md) | HiGHS 1.2.2: `versionCheckPhase` do nixpkgs e banner que informa 1.2.1 | resolvido |
| [`fixes/004-harness-highs-parsing.md`](fixes/004-harness-highs-parsing.md) | Harness classificava HiGHS 1.15.1 como `unclassified` apesar de resolver | resolvido |
| [`fixes/005-cbc-threads-ignored.md`](fixes/005-cbc-threads-ignored.md) | `-threads 1` não é reconhecido pelos builds de CBC e era ignorado | resolvido |
| [`fixes/006-nix-sem-root.md`](fixes/006-nix-sem-root.md) | Máquina sem Nix instalado e sem acesso a `cache.nixos.org` | contornado |
| [`fixes/007-patch-rule.md`](fixes/007-patch-rule.md) | GLPK 5.0 tinha patches de fonte e 4.60 não; regra única de build | resolvido |
| **Funcionalidades** | | |
| [`features/001-harness-metrics.md`](features/001-harness-metrics.md) | Métricas do harness: status, objetivo, limite dual, gap, nós, tempos, RSS, seeds; esquema do CSV | implementado |
| [`features/002-solution-verification.md`](features/002-solution-verification.md) | Verificação independente das soluções contra a instância OR-Library original | implementado |
| [`features/003-highs-log-location.md`](features/003-highs-log-location.md) | `Highs.log` gravado no diretório de cada execução | implementado |
| [`features/004-flake-checks.md`](features/004-flake-checks.md) | `nix flake check`: testes, builds e versões dos solvers | implementado |
| [`features/005-clean-tree-guard.md`](features/005-clean-tree-guard.md) | Smoke test recusa código não commitado; proveniência no manifest | implementado |
| [`features/006-analysis-env.md`](features/006-analysis-env.md) | `nix develop` / `nix run .#analysis` com Python de análise fixado; solvers fora do `PATH` | implementado |
| [`features/008-windows-host-controls.md`](features/008-windows-host-controls.md) | No WSL: plano de energia sem turbo e amostragem do desempenho real do processador pelo Windows | implementado; falta conferir no i5 |
| **Decisões** | | |
| [`decisions/001-nixpkgs-pin.md`](decisions/001-nixpkgs-pin.md) | `nixpkgs` fixado por `github:NixOS/nixpkgs/<rev>` (mesma revisão, mesmos builds) | adotada |
| [`decisions/002-plataforma-e-hardware.md`](decisions/002-plataforma-e-hardware.md) | Só `x86_64-linux`; hardware registrado, não controlado | adotada |
| [`decisions/003-metricas-indisponiveis-wsl.md`](decisions/003-metricas-indisponiveis-wsl.md) | Por que frequência, turbo, temperatura e contadores não existem no Linux do WSL2 | adotada |
| [`decisions/004-toolchain.md`](decisions/004-toolchain.md) | Compilador como fator: versões antigas também compiladas com o GCC da sua época (`*-era`) | adotada; builds a conferir no i5 |

## Convenções

- Decisões (`decisions/`) registram escolhas de desenho que não corrigem um erro: **Contexto**, **Decisão**, **Verificação**, **Consequência**.
- Um arquivo por problema ou funcionalidade, numerado na ordem em que foi registrado. Nunca renumerar; se um documento ficar obsoleto, marcar o estado como `substituído por …`.
- Estrutura de uma correção: **Sintoma** (com link para o log bruto), **Causa**, **Alternativas consideradas**, **Decisão**, **Mudança** (arquivos), **Verificação** (comando e evidência), **Impacto no estudo**.
- Estrutura de uma funcionalidade: **Motivação**, **Comportamento**, **Definições** (unidades e semântica), **Limitações**, **Verificação**.
- Evidência sempre aponta para dados brutos versionados em [`../data/runs/`](../data/runs/) ou para testes em [`../tests/`](../tests/). Não copiar números sem a origem.
- Datas no formato ISO (AAAA-MM-DD), fuso de Brasília.

## Estado em 2026-11-05

- Os seis builds (GLPK 4.60/5.0, CBC 2.9.10/2.10.13, HiGHS 1.2.2/1.15.1) compilam e passam na verificação de versão; os caminhos esperados no store estão em [`run-smoke-test.md`](run-smoke-test.md#2-preparar-os-solvers-uma-vez-por-máquina).
- Smoke test aprovado (18/18) no i5-1135G7 com os seis builds finais: `data/runs/smoke-20261105T135802-0300/summary.md` (removido; ver commit `64f0049`). Ainda sem os controles de energia do Windows; os tempos não valem.
- Próximo passo: piloto de variabilidade ([`process.md`](process.md#4-piloto-de-variabilidade)).
