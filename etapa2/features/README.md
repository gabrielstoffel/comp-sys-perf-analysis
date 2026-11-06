# Funcionalidades do pipeline

Cada arquivo descreve uma funcionalidade do pipeline do estudo (da fonte de dados à análise), antes ou junto da implementação: problema, requisitos com critério de aceitação, desenho, alternativas, modos de falha, verificação e limitações. O nome segue `NNN-nome.md`.

As funcionalidades do harness feitas antes desta pasta estão em [`../../specs/features/`](../../specs/features/); correções e decisões, em [`../../specs/fixes/`](../../specs/fixes/) e [`../../specs/decisions/`](../../specs/decisions/).

## Requisitos comuns

Toda funcionalidade atende aos requisitos P1–P10 de "pipeline em código", definidos em [`001-instances-pipeline.md` §4](001-instances-pipeline.md#4-requisitos-do-pipeline-em-código): transformação só por código, entradas fixadas por hash, saídas determinísticas com identidade registrada, valores esperados conferidos automaticamente, falha fechada, dados brutos intocados, eventos estruturados, testes e regra de comparabilidade aplicada por código.

Eventos seguem o formato de [`../../scripts/event_log.py`](../../scripts/event_log.py): uma linha JSON `{"event_kind": "<passo>.<fase>", "data": {...}}`.

## Índice

| # | Funcionalidade | Estado |
|---|---|---|
| [001](001-instances-pipeline.md) | Pipeline de instâncias: OR-Library → MPS como build Nix, hashes esperados, conferência no harness, regra de comparabilidade, log de eventos | implementada; regra de comparabilidade a aplicar no coletor (F3) |
