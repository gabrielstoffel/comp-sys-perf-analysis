# Feature 001 — Pipeline de instâncias: OR-Library → MPS como etapa fixada em código

| Campo | Valor |
|---|---|
| Data | 2026-11-05 |
| Estado | **implementada**; a regra de comparabilidade (R10) existe como função e teste, e passa a ser aplicada quando o coletor de resultados (F3 do [plano](../09-plano-detalhado.md)) for escrito |
| Autor | Gabriel Stoffel, com assistente de IA (ver §16) |
| Critérios da Etapa 2 | REPRO (cadeia fonte → modelo → execução reconstruível), BOAS (entrada fixa e conferida em toda execução), LITERAL/DSBOX (dados de entrada auditáveis pelo notebook) |
| Arquivos | [`scripts/orlib_scp_to_mps.py`](../../scripts/orlib_scp_to_mps.py), [`scripts/event_log.py`](../../scripts/event_log.py), [`scripts/instances.py`](../../scripts/instances.py), [`flake.nix`](../../flake.nix) (`instances`, `checks.instance-data`), [`data/expected/orlib-mps.sha256`](../../data/expected/orlib-mps.sha256), [`tests/test_instances.py`](../../tests/test_instances.py) |

## 1. Resumo

Os modelos MPS que os solvers resolvem deixam de ser arquivos commitados, gerados uma vez à mão. Passam a ser **saída de um build Nix** (`.#instances`) cujas entradas são só o conversor, o logger, os arquivos originais da OR-Library e o Python do `nixpkgs` travado. Os hashes esperados dos modelos ficam commitados em `data/expected/orlib-mps.sha256`. `nix flake check` e cada execução do harness exigem que os modelos construídos tenham exatamente esses hashes, e cada execução grava os hashes dos modelos que resolveu. A regra de análise é: **execuções que resolveram modelos com bytes diferentes nunca são comparadas.**

Esta é a primeira funcionalidade do pipeline em código. A §4 define os requisitos que valem para ela e para as próximas.

## 2. Contexto e problema

Até 2026-11-05:

- `scripts/orlib_scp_to_mps.py` foi executado uma vez, à mão, e os três `.mps` e seus `.sha256` foram commitados em `data/processed/orlib-mps/`.
- O harness lia esses arquivos diretamente e gravava o hash de cada um no `manifest.json`.
- **Nada conferia** que os `.mps` commitados eram a saída do conversor atual aplicada aos originais, nem que os originais batiam com `data/raw/orlib/SHA256SUMS`. A conferência foi feita uma vez, à mão, em 2026-11-05 (originais iguais aos da OR-Library; MPS regenerados iguais aos commitados).

Consequências possíveis: um `.mps` editado ou um conversor alterado sem regenerar os arquivos produziria execuções sobre modelos que nenhum código do repositório gera, sem aviso. Outro pesquisador que clonasse o repositório teria de confiar nos arquivos commitados em vez de reconstruí-los.

O harness já verifica cada solução contra o arquivo **original** (`.txt`), não contra o MPS. Isso detecta muitos erros de conversão, mas não todos (um MPS sem algumas linhas ainda produz uma solução; só se nota se ela deixar uma linha original descoberta).

## 3. Objetivos e não objetivos

**Objetivos**

1. Um único comando reconstrói os modelos a partir dos originais, em qualquer máquina, com os mesmos bytes.
2. Nenhuma execução usa um modelo diferente do esperado sem falhar.
3. Cada execução registra exatamente quais modelos resolveu.
4. A análise não mistura resultados de modelos diferentes.
5. O conversor é legível e testado; o pipeline emite eventos estruturados.

**Não objetivos**

- Mudar a formulação do Set Covering ou o formato MPS (os bytes são idênticos aos de antes).
- Acrescentar instâncias (a §8.3 descreve como fazer).
- Migrar todos os logs humanos do harness para eventos estruturados (só os passos novos usam o logger; §13).

## 4. Requisitos do pipeline em código

Valem para toda funcionalidade em `etapa2/features/`. Cada uma diz, na sua tabela de requisitos, como atende cada item.

| Id | Requisito | Por quê |
|---|---|---|
| P1 | Toda transformação de dados é código versionado, executado por um comando. Nenhum passo manual entre fonte e resultado. | "Evite manipulação manual de dados" ([`aulas/02`](../../aulas/02-programacao-literaria.md)); conclusão auditável desde o projeto até a análise ([`ENUNCIADO.md`](../../ENUNCIADO.md) §5.2). |
| P2 | Toda entrada é fixada por hash: fontes externas, dados brutos, código e ambiente (`flake.lock`, `SHA256SUMS`). | Reconstruir exatamente o mesmo, não "algo parecido". |
| P3 | Toda saída derivada é determinística: mesmas entradas, mesmos bytes. | Permite identificar a saída por hash e conferir uma reconstrução. |
| P4 | Toda saída tem uma identidade registrada (hash do conteúdo) e cada consumidor grava a identidade do que consumiu. | Rastrear cada número até a entrada exata. |
| P5 | Os valores esperados ficam commitados e são conferidos automaticamente (`nix flake check`) e no uso (harness). | Uma divergência é detectada, não descoberta depois. |
| P6 | Falha fechada: diante de divergência, o passo para com erro explícito; nunca segue com um substituto. | Execução sobre dado errado custa mais do que execução nenhuma. |
| P7 | Dados brutos nunca são editados; correções acontecem em camada derivada, por código. | Preservar a evidência original. |
| P8 | Cada passo emite eventos estruturados (§7.8), legíveis por máquina. | Reconstruir o que aconteceu, quanto durou e com quais entradas. |
| P9 | Cada passo tem testes: casos normais, entradas malformadas e a propriedade de reprodução (saída = esperado). | O pipeline é parte do instrumento de medição. |
| P10 | Resultados só são comparados quando as entradas que os definem são idênticas; a regra é aplicada por código. | Evitar comparar coisas diferentes sem perceber. |

## 5. Requisitos desta funcionalidade

| Id | Requisito | Critério de aceitação | Estado |
|---|---|---|---|
| R1 | Originais da OR-Library guardados sem alteração, com hash | `data/raw/orlib/*.txt` e `SHA256SUMS`; iguais aos baixados da OR-Library em 2026-11-05 | feito |
| R2 | Conversão como build Nix com entradas mínimas | `.#instances` depende só de conversor, logger, `*.txt`, `SHA256SUMS` e Python; mudar o harness ou a documentação não muda o caminho do store | feito, conferido (§12) |
| R3 | O build confere os originais | o build falha se um `.txt` difere do `SHA256SUMS` | feito, testado |
| R4 | Saída determinística | `nix build --rebuild .#instances` confere bytes idênticos | feito, conferido |
| R5 | Hashes esperados commitados | `data/expected/orlib-mps.sha256`, formato `sha256sum` | feito |
| R6 | `nix flake check` confere a saída contra os esperados | check `instance-data` (`sha256sum -c` e `cmp`) falha com um hash errado | feito, conferido com hash adulterado |
| R7 | O harness usa só modelos conferidos | constrói `.#instances`, recalcula cada hash, recusa a execução se divergir | feito |
| R8 | Cada execução grava a identidade dos modelos | `manifest.json`: `mps_sha256`, `instances_store_path`, `instances_converter_sha256`, `expected_mps_sha256_file` | feito |
| R9 | Soluções conferidas contra os originais | `verify_cover` usa o `.txt`, independente do MPS | já existia, mantido |
| R10 | Regra de comparabilidade | `instances.require_same_models` recusa conjuntos de execuções com `mps_sha256` diferentes para a mesma instância | função e testes feitos; aplicação no coletor (F3) **pendente** |
| R11 | Conversor legível, com formato documentado | docstring com formulação, formato e mapeamento; funções pequenas e nomeadas | feito |
| R12 | Eventos estruturados | `{"event_kind": "<passo>.<fase>", "data": {...}}` em stderr (build) e em `events.jsonl` (cada execução) | feito |
| R13 | Execuções antigas continuam válidas | os modelos novos têm os mesmos bytes; teste confere que os registros em `data/runs/` usaram os modelos esperados | feito, testado |

## 6. Visão geral

```
OR-Library (people.brunel.ac.uk)
        │  download único, registrado
        ▼
data/raw/orlib/*.txt + SHA256SUMS ──────────────┐   (commitados, nunca editados)
scripts/orlib_scp_to_mps.py, event_log.py ──────┤
Python do nixpkgs travado (flake.lock) ─────────┤
                                                ▼
                         nix build .#instances  (confere SHA256SUMS, converte)
                                                │
               /nix/store/<hash>-orlib-scp-instances/
                 scp41.mps  scpa1.mps  scpnre1.mps  SHA256SUMS  instances.json
                                                │
         ┌──────────────────────────────────────┼─────────────────────────────┐
         ▼                                      ▼                             ▼
 nix flake check (instance-data)      harness (smoke, piloto, campanha)   outro pesquisador
 SHA256SUMS == data/expected/...      recalcula hashes == esperados;      mesmo comando,
                                      resolve; grava mps_sha256 e         mesmos bytes
                                      store path no manifest.json
                                                │
                                                ▼
                         coletor de resultados (F3): require_same_models
```

## 7. Componentes

### 7.1 Dados brutos

| Instância | Fonte | SHA-256 (início) | Linhas × colunas | Referência |
|---|---|---|---|---|
| `scp41` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scp41.txt> | `85788fe1…` | 200 × 1.000 | ótimo 429 (Beasley 1987) |
| `scpa1` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpa1.txt> | `e47f63dc…` | 300 × 3.000 | ótimo 253 (Beasley 1987) |
| `scpnre1` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpnre1.txt> | `d47ed626…` | 500 × 5.000 | só heurística (Beasley 1990) |

Descrição da coleção, formato e referências: <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html>. Escolha das instâncias: [`../02-instancias.md`](../02-instancias.md).

`SHA256SUMS` usa o formato de `sha256sum` (`<hash>  data/raw/orlib/<arquivo>`). É a lista do que o build converte: um arquivo listado e ausente, ou com hash diferente, faz o build falhar.

### 7.2 Conversor (`scripts/orlib_scp_to_mps.py`)

**Formato de entrada** (OR-Library, inteiros separados por espaço ou quebra de linha): `m n`; os custos `c_1 … c_n`; para cada linha `i`, o número `k_i` de colunas que a cobrem seguido dessas colunas (base 1).

**Modelo:** minimizar `Σ c_j x_j` sujeito a `Σ_{j cobre i} x_j ≥ 1` para toda linha `i`, `x_j ∈ {0, 1}`.

**Mapeamento para MPS livre:**

| Elemento | MPS |
|---|---|
| Nome do problema | `NAME` + nome do arquivo em maiúsculas |
| Objetivo | linha `N OBJ` |
| Linha `i` | `G R<i>` (seis dígitos), lado direito `RHS1 R<i> 1` |
| Coluna `j` | `X<j>` (seis dígitos), `OBJ c_j` e `R<i> 1` para cada linha coberta, duas entradas por linha de texto, em ordem crescente de linha |
| Integralidade | `BV BND1 X<j>` (binária) para toda coluna |

**Validações** (erro `InstanceFormatError`, com arquivo e posição): contagens positivas; arquivo não termina antes do declarado; nenhum dado sobrando; toda linha coberta por ao menos uma coluna; colunas no intervalo `1..n`; nenhuma coluna repetida numa linha; todo token é inteiro.

**Determinismo:** a saída depende só do conteúdo do arquivo e do nome; ordem fixa, sem data, sem caminho, ASCII, `\n` no fim. `instances.json` também é determinístico (inclui o hash do próprio conversor).

**Estrutura do código:** `read_orlib` (leitura e validação) → `SetCoverInstance` (dados imutáveis) → `to_mps` (texto). `convert` e `build` são os dois comandos; `build` confere os originais, converte cada um e escreve `SHA256SUMS` e `instances.json`.

```sh
python3 scripts/orlib_scp_to_mps.py convert data/raw/orlib/scp41.txt /tmp/scp41.mps
python3 scripts/orlib_scp_to_mps.py build --raw-dir data/raw/orlib --out /tmp/instances
```

### 7.3 Pacote Nix `.#instances`

Definido em `flake.nix`. As entradas são selecionadas por `lib.fileset`: `scripts/orlib_scp_to_mps.py`, `scripts/event_log.py`, `data/raw/orlib/*.txt` e `data/raw/orlib/SHA256SUMS`. Arquivos de documentação em `data/raw/orlib/`, o harness e os testes **não** são entradas, então mudá-los não reconstrói os modelos.

Saída (`/nix/store/<hash>-orlib-scp-instances/`):

| Arquivo | Conteúdo |
|---|---|
| `<instância>.mps` | modelo |
| `SHA256SUMS` | hash de cada `.mps`, formato `sha256sum`, ordenado por nome |
| `instances.json` | `format_version`, `converter`, `converter_sha256` e, por instância: arquivo de origem e hash, linhas, colunas, não nulos, densidade, custo mínimo e máximo, arquivo MPS e hash |

Os eventos do build vão para stderr e ficam no log do Nix (`nix log .#instances`), **não** na saída: eles têm data e quebrariam o determinismo (R4).

Caminho atual: `/nix/store/xf2i200b4ijc8mjlazsz5ykmn6wqx83g-orlib-scp-instances`.

### 7.4 Hashes esperados (`data/expected/orlib-mps.sha256`)

O valor que o pipeline deve produzir, commitado. É o mesmo conteúdo do `SHA256SUMS` da saída. Mudá-lo é uma decisão (§8.2), visível no histórico do git. `data/expected/` entra nos arquivos do instrumento do *clean-tree guard* ([`specs/features/005`](../../specs/features/005-clean-tree-guard.md)): uma execução não roda com esse arquivo alterado e não commitado.

### 7.5 Conferência em `nix flake check`

O check `instance-data` constrói `.#instances` e executa `sha256sum -c data/expected/orlib-mps.sha256` e `cmp` entre o esperado e o `SHA256SUMS` construído. O segundo comando também detecta instância a mais ou a menos. Os testes de unidade (`unit-tests`) acrescentam a mesma propriedade sem Nix (`ToMpsTests.test_conversion_reproduces_the_expected_hashes`).

### 7.6 Integração no harness (`scripts/smoke_test_solvers.py`, `scripts/instances.py`)

Ordem no início de cada execução, depois do *clean-tree guard* e dos controles do Windows:

1. `nix build .#instances`, log em `build/instances.log`;
2. `load_instance_set`: para cada instância usada, recalcula o SHA-256 do `.mps` e compara com `data/expected/orlib-mps.sha256`; ausente ou diferente → evento `instance.mismatch` e a execução termina com código 1, antes de qualquer solver rodar;
3. os solvers recebem os caminhos do store;
4. a verificação das soluções continua a ler o `.txt` original (R9);
5. o `manifest.json` grava `mps_sha256` (recalculado), `instances_store_path`, `instances_converter_sha256` e `expected_mps_sha256_file`.

Os eventos estruturados vão para `events.jsonl` no diretório da execução e para stderr.

### 7.7 Regra de comparabilidade (`instances.require_same_models`)

Recebe `{nome da execução: manifest}`. Para cada instância, todas as execuções que a resolveram devem ter o mesmo `mps_sha256`; senão, erro com as duas execuções e os dois hashes. Retorna `{instância: hash}` comum, que o coletor grava junto da tabela que produz.

A chave de comparação é o **hash do modelo**, não o caminho do store nem o hash do conversor:

| Identidade | Muda quando | Uso |
|---|---|---|
| `mps_sha256` | os bytes do modelo mudam | **chave de comparação** |
| `instances_store_path` | qualquer entrada do build muda, inclusive um comentário no conversor ou a versão do Python | proveniência: qual build gerou os arquivos |
| `instances_converter_sha256` | o arquivo do conversor muda | proveniência: qual código converteu |

Dois conversores que geram os mesmos bytes produzem execuções comparáveis; o mesmo conversor aplicado a originais diferentes, não.

### 7.8 Log de eventos (`scripts/event_log.py`)

**Formato:** uma linha JSON por evento, com exatamente duas chaves:

```json
{"event_kind": "convert_instance.finished", "data": {"timestamp": "2026-11-05T22:05:30.401-03:00", "instance": "scp41", "rows": 200, "columns": 1000, "mps_sha256": "50bd…", "duration_seconds": 0.0045}}
```

**Regras:**

- `event_kind` = `<passo>.<fase>`, minúsculas, palavras ligadas por `_`, partes separadas por `.` (expressão regular `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$`); outros nomes são recusados.
- Passos usam `started`, `finished` e `failed`. `EventLog.step(...)` emite os três automaticamente; `finished` e `failed` trazem `duration_seconds`; `failed` traz `error_type` e `error` e a exceção é propagada.
- Fatos isolados usam uma fase descritiva (`raw_file.verified`, `instance.mismatch`).
- `data.timestamp`: hora local ISO 8601 com milissegundos e fuso, acrescentada pelo logger (desligável com `timestamps=False` ou `--no-timestamps`).
- Caminhos são gravados como texto; tipos não serializáveis são erro.
- Destinos: um ou mais fluxos de texto (stderr por padrão; `events.jsonl` no harness).

**Catálogo desta funcionalidade:**

| `event_kind` | Emitido por | Campos de `data` |
|---|---|---|
| `build_instances.started` / `.finished` / `.failed` | `build` | `raw_dir`, `out_dir`; `instances` (finished) |
| `raw_file.verified` | `build` | `file`, `sha256` |
| `raw_file.mismatch` | `build` | `file`, `expected_sha256`, `actual_sha256` |
| `convert_instance.started` / `.finished` / `.failed` | `convert` | `instance`, `source`; `rows`, `columns`, `mps_sha256` (finished) |
| `verify_instances.started` / `.finished` / `.failed` | harness | `store_path`, `instances`; `converter_sha256` (finished) |
| `instance.verified` | harness | `instance`, `mps_sha256` |
| `instance.mismatch` | harness | `instance`, `expected_sha256`, `actual_sha256` |

Leitura: `jq -c 'select(.event_kind | endswith(".failed"))' events.jsonl` lista falhas; `jq -r '.event_kind' events.jsonl` dá a sequência.

## 8. Fluxos de trabalho

### 8.1 Reproduzir (outro pesquisador)

```sh
git clone <repositório> && cd <repositório> && git checkout <commit>
nix build .#instances -o result-instances     # reconstrói os modelos
(cd result-instances && sha256sum -c ../data/expected/orlib-mps.sha256)   # confere os bytes
nix flake check                                # o mesmo, e o resto do instrumento
```

O pesquisador não precisa confiar em nenhum arquivo derivado do repositório: só nos originais (conferidos contra a OR-Library) e no código.

### 8.2 Mudar o conversor de propósito

1. Alterar o conversor e os testes.
2. `nix build .#instances`. Se os bytes mudaram, `nix flake check` falha (esperado).
3. Conferir a mudança no modelo, copiar o novo `SHA256SUMS` para `data/expected/orlib-mps.sha256` e registrar o motivo no commit e nesta página.
4. Execuções anteriores mantêm seus `mps_sha256`; `require_same_models` impede misturá-las com as novas.

Se só comentários ou nomes internos mudarem, os hashes continuam iguais e nada mais precisa mudar (o caminho do store muda; é esperado).

### 8.3 Acrescentar uma instância

Baixar o original para `data/raw/orlib/`, acrescentar a linha em `SHA256SUMS`, construir, acrescentar o hash em `data/expected/orlib-mps.sha256` e incluir o nome em `INSTANCES` do harness (ou no projeto experimental, quando existir). Registrar fonte e motivo em [`../02-instancias.md`](../02-instancias.md).

## 9. Alternativas consideradas

| Alternativa | Avaliação |
|---|---|
| **A.** Converter no início de cada execução | Simples, mas uma mudança no conversor muda o modelo entre duas execuções da mesma campanha sem decisão explícita; o modelo só fica no diretório de cada execução. |
| **B.** Manter os MPS commitados e conferir com `nix flake check` | Corrige a falta de conferência, mas mantém uma segunda cópia que precisa ser regenerada à mão; a deriva é detectada, não impedida. |
| **C.** MPS como saída de build Nix, hashes esperados commitados (**escolhida**) | A deriva não é possível; a identidade do conversor fica no caminho do store; outro pesquisador reconstrói sem confiar em arquivos derivados. Custo: o harness obtém os modelos por `nix build`, como já faz com os solvers. |

Da alternativa B ficou a parte útil: os valores esperados commitados.

## 10. Migração e compatibilidade

- `data/processed/orlib-mps/` (três `.mps` e três `.sha256`) foi removido. Os arquivos existem no commit `a5f46bb`.
- Os hashes esperados vieram desses `.sha256`; o build produz exatamente os mesmos bytes (`diff` vazio; check `instance-data` aprovado).
- Os registros `smoke-20261105T135802-0300` e `smoke-20261105T181337-0300` gravaram esses mesmos `mps_sha256`; o teste `test_recorded_runs_used_the_expected_models` confere isso. Eles continuam comparáveis com as próximas execuções.
- `parse_instance` (tuplas) foi substituída por `read_orlib` (`SetCoverInstance`); harness e testes foram atualizados.
- Reverter: `git revert` dos commits desta funcionalidade restaura os arquivos e o harness antigo.

## 11. Modos de falha

| Situação | Onde é detectada | Efeito |
|---|---|---|
| Original alterado ou corrompido | build (`raw_file.mismatch`) | build falha; check e harness falham |
| Original listado e ausente | build | build falha |
| Arquivo malformado | conversor (`InstanceFormatError`, `convert_instance.failed`) | build falha com arquivo e posição |
| Conversor mudou os bytes sem atualizar o esperado | check `instance-data`; harness (`instance.mismatch`) | check falha; execução recusada antes de rodar solvers |
| Esperado alterado sem mudar o conversor | os mesmos | idem |
| Instância usada sem hash esperado | harness | execução recusada |
| Execuções de modelos diferentes juntadas na análise | `require_same_models` (F3) | coletor recusa, nomeando as execuções |
| Conversão errada que preserva o hash esperado | impossível sem mudar o esperado; e a verificação contra o original pega soluções inválidas | — |

## 12. Verificação

| Verificação | Resultado (2026-11-05) |
|---|---|
| `python3 -m unittest discover -s tests` | 54 testes, OK (inclui 20 de `test_instances.py`) |
| Conversor reescrito reproduz os hashes anteriores | `SHA256SUMS` construído idêntico a `data/expected/orlib-mps.sha256` |
| `nix flake check` | aprovado, com `instance-data` |
| `instance-data` com um hash adulterado | falha (`scp41.mps: FAILED`) |
| Determinismo: `nix build --rebuild .#instances` | sem divergência de saída |
| Entradas mínimas: alterar `scripts/smoke_test_solvers.py` | caminho de `.#instances` inalterado (`xf2i200b…`) |
| Smoke curto com o harness novo (HiGHS 1.15.1, limite 5 s, saída em `/tmp`) | 3/3 aprovadas; `events.jsonl` com `verify_instances.*` e três `instance.verified`; `manifest.json` com os quatro campos de R8 |
| Execuções registradas usaram os modelos esperados | `test_recorded_runs_used_the_expected_models` |

Testes em [`tests/test_instances.py`](../../tests/test_instances.py): formato do evento e recusa de nomes inválidos; `step` com sucesso e com falha; uma linha por evento; leitura da instância mínima e das três reais; sete arquivos malformados; texto MPS exato de uma instância mínima; reprodução dos hashes esperados; recusa de original adulterado; aceitação e recusa por hash no harness; regra de comparabilidade nos dois sentidos.

## 13. Limitações e questões abertas

- **R10 pendente na análise:** `require_same_models` existe e está testada, mas só passa a valer quando o coletor (F3) for escrito e a chamar.
- **`data.timestamp`:** o formato pedido tem só `event_kind` e `data`; a hora foi posta dentro de `data`. Se preferir sem hora, `timestamps=False`.
- **Logs humanos do harness:** continuam em texto; só os passos novos emitem eventos. Migrar o resto é trabalho separado.
- **Caminho do store depende do Python do `nixpkgs`:** atualizar o `nixpkgs` muda o caminho, não os bytes (o conversor só usa a biblioteca padrão). A chave de comparação continua válida.
- **Instâncias:** três, com salto de dificuldade entre `scpa1` e `scpnre1` ([`../02-instancias.md`](../02-instancias.md)); acrescentar famílias B–E segue §8.3.

## 14. Arquivos

| Arquivo | Papel |
|---|---|
| `data/raw/orlib/*.txt`, `SHA256SUMS` | originais e seus hashes |
| `data/expected/orlib-mps.sha256` | hashes esperados dos modelos |
| `scripts/orlib_scp_to_mps.py` | leitura, validação, conversão, comando `build` |
| `scripts/event_log.py` | log de eventos estruturados |
| `scripts/instances.py` | conferência no harness, regra de comparabilidade |
| `scripts/smoke_test_solvers.py` | constrói `.#instances`, usa e registra os modelos |
| `scripts/provenance.py` | `data/expected` incluído nos arquivos do instrumento |
| `flake.nix` | pacote `instances`, check `instance-data` |
| `tests/test_instances.py` | testes desta funcionalidade |

## 15. Trabalho seguinte

1. Coletor de resultados (F3) chamando `require_same_models` e gravando os hashes comuns junto da tabela.
2. Usar o mesmo logger nos próximos passos do pipeline (projeto experimental, coletor) e, depois, no restante do harness.

## 16. Uso de IA

Desenho, código, testes e este documento foram produzidos com um assistente de IA (Kiro), em interação passo a passo; a decisão de fixar o conversor e de nunca comparar execuções de modelos diferentes, o formato dos eventos e a organização em `etapa2/features/` foram definidos pelo autor. Verificação: testes automatizados, `nix flake check`, conferência byte a byte dos hashes e uma execução real do harness, descritas na §12.
