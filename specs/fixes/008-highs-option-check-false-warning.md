# Correção 008 — HiGHS: aviso falso de "opção rejeitada" em versões antigas

**Data:** 2026-11-06 · **Estado:** resolvido · **Arquivos:** `etapa2/src/pipeline/command.py`, `etapa2/src/pipeline/run_harness.py`

## Sintoma

No smoke test de 2026-11-06 (`data/runs/harness-20261106T162936-0300/events.jsonl`), as células de **HiGHS 1.2.2 e 1.9.0** emitiram três avisos cada:

```json
{"level": "warn", "event_kind": "option.rejected", "data": {"solver": "HiGHS", "option": "threads"}}
{"level": "warn", "event_kind": "option.rejected", "data": {"solver": "HiGHS", "option": "random_seed"}}
{"level": "warn", "event_kind": "option.rejected", "data": {"solver": "HiGHS", "option": "time_limit"}}
```

HiGHS 1.15.1 não avisou (`options.accepted`). As execuções estavam corretas:
objetivo 429 (ótimo publicado de `scp41`), `exit_code 0`, uma thread, registro
completo. O aviso era **falso**.

## Causa

A verificação (`rejected_options`, requisito R2 de
[`../../etapa2/features/003-harness.md`](../../etapa2/features/003-harness.md))
decidia que uma opção do HiGHS foi aceita **só se** encontrasse no stdout a linha
`Set option <nome> to <valor>`. Qualquer opção sem essa confirmação era contada
como rejeitada.

Mas esse eco é um recurso de versões **recentes** do HiGHS. Confirmado nos logs
brutos do smoke test:

| Versão | Imprime `Set option ...`? | Onde escreve |
|---|---|---|
| HiGHS 1.2.2 | não | `HiGHS.log` (stdout quase vazio) |
| HiGHS 1.9.0 | não | stdout e `HiGHS.log` |
| HiGHS 1.15.1 | sim (4 linhas) | stdout |

As versões antigas **aceitam as opções em silêncio**: nenhuma linha `Set option`,
nenhum erro. A verificação lia silêncio como rejeição. É o mesmo problema
estrutural da [`004`](004-harness-highs-parsing.md): o formato do log muda entre
releases, e o estudo compara justamente releases de anos diferentes.

## Decisão

Inverter a lógica: **procurar a rejeição explícita, não a confirmação da
aceitação.** Tanto CBC quanto HiGHS nomeiam a opção que não entenderam, e essa
mensagem existe em todas as versões estudadas:

- CBC: `No match for <opção>` ([`005`](005-cbc-threads-ignored.md));
- HiGHS: `Error parsing options: Option '<opção>' does not exist`
  (wording registrado em [`003`](003-highs-1.2.2-version-check.md)).

A ausência dessas mensagens significa que todas as opções foram aceitas. Em
`command.py`, o ramo do HiGHS passou a casar o erro de rejeição
(`_HIGHS_REJECTED`) em vez de exigir o eco `Set option`.

Além disso, o HiGHS escreve suas mensagens em lugares diferentes conforme a
versão (stdout, stderr ou um arquivo `HiGHS.log` no diretório de trabalho). Por
isso `run_harness._run_one` passou a juntar stdout + stderr + `HiGHS.log`
(`_solver_output`) antes de checar, em vez de ler só o stdout.

Isso mantém o critério R2 (opção ignorada em silêncio continua sendo detectada,
agora pela mensagem de erro real) e vale para as três versões de HiGHS do estudo.

## Verificação

- `etapa2/src/tests/test_command.py`: substituído o teste que exigia a
  confirmação por três casos — eco da versão nova aceito, silêncio da versão
  antiga aceito, e opção realmente inválida (`Option 'thread' does not exist`)
  rejeitada. `python3 -m unittest discover -s tests` → 157 testes, OK.
- Reproduzido sobre os dados reais: `rejected_options` aplicado ao
  stdout+stderr+`HiGHS.log` das cinco células de HiGHS/CBC do smoke test devolve
  `[]` em todas — os avisos falsos somem e as rejeições reais continuariam sendo
  pegas.

## Impacto no estudo

Nenhum dado do smoke test de 2026-11-06 foi afetado: os avisos eram só ruído de
log, nunca marcaram execução como erro nem descartaram medição. A correção evita
que esse ruído mascare uma rejeição verdadeira em campanhas futuras, e torna o
critério R2 confiável entre versões.

## Lição

Corrige a lição da [`005`](005-cbc-threads-ignored.md): "HiGHS imprime
`Set option … to …` para opções aceitas" vale só para versões recentes. O sinal
estável entre versões é a **mensagem de rejeição**, não a de aceitação. Confirmar
uma suposição de formato de log contra os binários reais, não contra uma única
versão.
