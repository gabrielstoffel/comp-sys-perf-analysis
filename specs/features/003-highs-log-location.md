# Funcionalidade 003 — local do log do HiGHS

**Data:** 2026-11-05 · **Estado:** implementado

## Motivação

O HiGHS grava por padrão `Highs.log` no diretório de trabalho. O harness antigo rodava os solvers com `cwd` na raiz do projeto, então as três execuções de HiGHS 1.15.1 do smoke de 01:22 foram concatenadas em `Highs.log` na raiz e esse arquivo entrou no commit `9a73bd7`. É dado bruto fora do seu diretório de execução, misturando três execuções.

## Comportamento

- Cada execução roda com `cwd` no próprio diretório (`raw/<alvo>/<instância>/`).
- HiGHS recebe um arquivo de opções (`highs.options`) com `log_file = <diretório>/highs.log`, `threads = 1`, `time_limit` e, se definida, `random_seed`. O arquivo de opções foi usado porque HiGHS 1.2.2 não aceita `--log_file` nem `--threads` na linha de comando; as duas versões aceitam essas opções no arquivo.
- O arquivo é preservado junto do log, como registro exato das opções usadas.
- `Highs.log` foi adicionado ao `.gitignore`.

## Dado antigo

O `Highs.log` da raiz foi **movido sem alteração** (`git mv`) para [`../../data/runs/smoke-20261105T012213-0300/raw/highs-1_15_1/Highs.log`](../../data/runs/smoke-20261105T012213-0300/raw/highs-1_15_1/Highs.log), o diretório da execução que o produziu. O conteúdo contém três banners `Running HiGHS 1.15.1`.

## Verificação

No teste rápido e no smoke refeito, cada diretório HiGHS contém `highs.log`, e não surge `Highs.log` na raiz. O harness anota `highs.log not written` em `notes` caso o arquivo falte.
