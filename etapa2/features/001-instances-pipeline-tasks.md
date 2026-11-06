# Feature 001 — tarefas de implementação

Desenho: [`001-instances-pipeline.md`](001-instances-pipeline.md). Código em [`../src/`](../src/). Uma tarefa por vez; cada uma termina com seus testes passando e só segue depois da revisão do autor.

Mudança de contexto desde o desenho: o código anterior (`scripts/`, `tests/`) foi removido no commit `818cc7f` para recomeçar em `etapa2/src/`. O harness deixou de existir, então a integração com ele (R7, R8, passos 4 e 6 do §13 do desenho) passa para a funcionalidade que reconstruir o harness, usando a interface da T5.

| # | Tarefa | Requisitos | Arquivos | Pronto quando | Estado |
|---|---|---|---|---|---|
| T1 | Log de eventos estruturados | R12, P8 | `src/pipeline/event_log.py`, `src/tests/test_event_log.py` | formato `{"event_kind", "data"}`; nomes inválidos recusados; `step` emite `started`/`finished`/`failed` com duração e erro; vários destinos; testes passam | feito (revisado) |
| T2 | Leitura e validação do formato OR-Library | R1, R11 | `src/pipeline/orlib_scp_to_mps.py` (leitura), `src/tests/test_orlib_scp_to_mps.py` | `read_orlib` devolve `SetCoverInstance`; dimensões das três instâncias conferem; sete casos malformados recusados com arquivo e posição | feito (revisado) |
| T3 | Escrita MPS e comandos `convert`/`build` | R3, R4, R11 | `src/pipeline/orlib_scp_to_mps.py` (escrita e comandos), testes | texto MPS exato de uma instância mínima; `build` confere `SHA256SUMS`, recusa original adulterado e gera `.mps`, `SHA256SUMS` e `instances.json`; saída byte a byte igual aos `.mps` em `data/processed/orlib-mps/` | feito (revisado) |
| T4 | Hashes esperados, pacote `.#instances` e checks no `flake.nix` | R2, R5, R6, P5, P9 | `data/expected/orlib-mps.sha256`, `flake.nix` | `nix flake check` passa com `instance-data` e os testes de `src/`; falha com um hash adulterado; `--rebuild` sem divergência; mudar arquivo fora das entradas não muda o caminho do store | feito (revisado) |
| T5 | Conferência do conjunto e regra de comparabilidade | R7 (interface), R10 | `src/pipeline/instances.py`, testes | `load_instance_set` recusa modelo alterado ou sem hash esperado; `require_same_models` aceita hashes iguais e recusa diferentes nomeando as execuções | feito (revisado) |
| T6 | Remover `data/processed/orlib-mps/` e atualizar documentos | D3, R13 | documentos que citam `scripts/`, `tests/` ou `data/processed/orlib-mps/` | nenhum link quebrado; README explica como rodar os testes e construir `.#instances` | feito (revisado) |
| T7 | Acrescentar `scpb1` e `scpc1` (fluxo do §8.3 do desenho) | R1, R5 | `data/raw/orlib/`, `data/expected/orlib-mps.sha256`, testes, [`../02-instancias.md`](../02-instancias.md) | originais com hash conferido em duas descargas; `instance-data` falha antes de atualizar os esperados e passa depois; hashes das três instâncias anteriores inalterados; procedência e motivo registrados | feito (revisado) |
| — | Integração com o harness (R7, R8) | R7, R8 | — | passa para a funcionalidade do harness | adiada |

R13 (execuções antigas continuam válidas) perdeu o objeto: os registros de execução foram apagados no commit `2b45414`. Fica a garantia de T3: os modelos novos têm os mesmos bytes dos usados nas execuções anteriores, consultáveis no histórico do git.

Decisões do desenho ainda abertas (§14) e como cada tarefa as trata:

- D1 (hora do evento): T1 segue a proposta (`data.timestamp`, desligável) até a decisão.
- D2, D3, D4, D6: entram em T3–T6; seguem a proposta se não houver decisão antes.
- D5 (alcance do logger): sem harness, vale só para o pipeline novo.
- D7 (`prepare-solvers`): sem efeito até o harness voltar.

## Como rodar os testes

```sh
cd etapa2/src
python3 -m unittest discover -s tests -v
```
