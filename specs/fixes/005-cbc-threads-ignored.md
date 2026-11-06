# Correção 005 — `-threads 1` ignorado pelo CBC

**Data:** 2026-11-05 · **Estado:** resolvido · **Arquivo:** `scripts/smoke_test_solvers.py`

## Sintoma

O harness chamava `cbc <modelo> -threads 1 -seconds 60 -solve -solution …`. Os dois builds de CBC respondem (ver logs CBC em `data/runs/smoke-20261105T012213-0300/raw/`, removido; ver commit `017717e`):

```
No match for threads - ? for list of commands
No match for 1 - ? for list of commands
```

e seguem a execução. O processo não falha nem retorna erro.

## Causa

O comando `threads` só existe em builds de CBC configurados com `--enable-cbc-parallel`. Nem o pacote `cbc` do nixpkgs (2.10.13) nem o build próprio de 2.9.10 usam essa opção, então os dois são sequenciais.

## Decisão

- Remover `-threads 1` do comando CBC. O controle "1 thread" é garantido pelo build, não por flag; isso fica registrado em comentário no harness e em `manifest.json` (`threads: 1`).
- GLPK é sequencial por construção. HiGHS recebe `threads = 1` no arquivo de opções (aceito nas duas versões; o log de 1.15.1 confirma `Thread count 1`).
- Não habilitar `--enable-cbc-parallel`: o estudo compara execuções de uma thread, e habilitar paralelismo mudaria o build.

## Verificação

Após a mudança, os logs CBC não contêm mais `No match for` (conferido em execução descartável).

## Lição

Opções desconhecidas podem ser ignoradas em silêncio. Sempre conferir no log se cada opção foi aceita. CBC imprime `… was changed from … to …` (aceita) e `No match for …` (rejeitada); HiGHS **recente** imprime `Set option … to …`, mas versões antigas (1.2.2, 1.9.0) aceitam em silêncio — o sinal confiável entre versões é a mensagem de rejeição, não a de aceitação (ver [`008`](008-highs-option-check-false-warning.md)).
