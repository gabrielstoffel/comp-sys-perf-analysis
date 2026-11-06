# Funcionalidades do pipeline

Cada arquivo descreve uma funcionalidade do pipeline do estudo (da fonte de dados à análise) **antes** da implementação: problema, requisitos com critério de aceitação, desenho, alternativas, modos de falha, plano de verificação, plano de implementação e decisões em aberto. A implementação só começa depois que o documento for revisado e aprovado. O nome segue `NNN-nome.md`.

As funcionalidades do harness feitas antes desta pasta estão em [`../../specs/features/`](../../specs/features/); correções e decisões, em [`../../specs/fixes/`](../../specs/fixes/) e [`../../specs/decisions/`](../../specs/decisions/).

## Requisitos comuns

Os requisitos P1–P10 de "pipeline em código" estão propostos em [`001-instances-pipeline.md` §4](001-instances-pipeline.md#4-requisitos-propostos-para-o-pipeline-em-código).

## Índice

| # | Funcionalidade | Estado |
|---|---|---|
| [001](001-instances-pipeline.md) | Pipeline de instâncias: OR-Library → MPS como build Nix, hashes esperados, conferência no harness, regra de comparabilidade, log de eventos | implementada; integração com o harness adiada |
| [002](002-solver-targets.md) | Alvos de solver: catálogo único no flake, preparação com proteção de cache e registro incremental, conferência de versão (banner) e compilador (ELF), interface para o harness | proposta em revisão |
| [003](003-harness.md) | Harness de medição: executa o projeto experimental, impõe watchdog externo, mede tempo/RSS, lê status e objetivo do arquivo de solução, verifica a solução de forma independente, grava registros brutos imutáveis | proposta em revisão |
