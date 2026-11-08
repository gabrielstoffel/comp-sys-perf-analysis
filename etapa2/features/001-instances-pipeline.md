# Feature 001 — Pipeline de instâncias: OR-Library → MPS como etapa fixada em código

| Campo | Valor |
|---|---|
| Data | 2026-11-05 |
| Estado | **implementada** (T1–T7, [`001-instances-pipeline-tasks.md`](001-instances-pipeline-tasks.md), código em [`../src/`](../src/)), exceto a integração com o harness (R7, R8), que passa para a funcionalidade do harness; decisões D1–D7 (§14) seguiram a proposta |
| Autor | Gabriel Stoffel, com assistente de IA (§17) |
| Critérios da Etapa 2 | REPRO (cadeia fonte → modelo → execução reconstruível), BOAS (entrada fixa e conferida em toda execução), LITERAL/DSBOX (dados de entrada auditáveis pela análise) |

## 1. Resumo

Proposta: os modelos MPS que os solvers resolvem deixam de ser arquivos commitados, gerados uma vez à mão, e passam a ser **saída de um build Nix** (`.#instances`). As entradas do build seriam só o conversor, o logger, os arquivos originais da OR-Library e o Python do `nixpkgs` travado. Os hashes esperados dos modelos ficam commitados; `nix flake check` e cada execução do harness exigem que os modelos construídos tenham exatamente esses hashes, e cada execução grava os hashes do que resolveu. Regra de análise: **execuções que resolveram modelos com bytes diferentes nunca são comparadas.**

Junto, a proposta inclui reescrever o conversor para ser legível e criar um logger de eventos estruturados em JSON.

Esta é a primeira funcionalidade do pipeline em código; a §4 propõe os requisitos que valeriam para ela e para as próximas.

## 2. Contexto e problema

Estado atual (commit `a5f46bb`):

- `scripts/orlib_scp_to_mps.py` foi executado uma vez, à mão; os três `.mps` e seus `.sha256` estão commitados em `data/processed/orlib-mps/`.
- O harness lê esses arquivos diretamente e grava o hash de cada um no `manifest.json` (`mps_sha256`).
- **Nada confere automaticamente** que os `.mps` commitados são a saída do conversor atual aplicada aos originais, nem que os originais batem com `data/raw/orlib/SHA256SUMS`. A conferência foi feita uma vez, à mão, em 2026-11-05: originais iguais aos da OR-Library e MPS regenerados iguais aos commitados.
- O *clean-tree guard* impede rodar com mudanças não commitadas em `data/raw`, `data/processed` e `scripts/`, mas não impede commitar um MPS que o conversor não gera.
- O harness verifica cada solução contra o arquivo **original** (`.txt`), não contra o MPS. Isso detecta muitos erros de conversão, mas não todos (um MPS sem algumas linhas ainda produz uma solução; só se nota se ela deixar uma linha original descoberta).

Riscos: um `.mps` editado, ou um conversor alterado sem regenerar os arquivos, produziria execuções sobre modelos que nenhum código do repositório gera, sem aviso. Outro pesquisador teria de confiar nos arquivos commitados em vez de reconstruí-los.

## 3. Objetivos e não objetivos

**Objetivos**

1. Um único comando reconstrói os modelos a partir dos originais, em qualquer máquina, com os mesmos bytes.
2. Nenhuma execução usa um modelo diferente do esperado sem falhar.
3. Cada execução registra exatamente quais modelos resolveu.
4. A análise não mistura resultados de modelos diferentes.
5. O conversor é legível e testado; o pipeline emite eventos estruturados.

**Não objetivos**

- Mudar a formulação do Set Covering ou o formato MPS: os bytes devem continuar idênticos aos atuais.
- Acrescentar instâncias (a §8.3 descreve como seria).
- Migrar todos os logs humanos do harness para eventos estruturados (§14, D5).

## 4. Requisitos propostos para o pipeline em código

Valeriam para toda funcionalidade em `etapa2/features/`. Cada uma diria, na sua tabela de requisitos, como atende cada item.

| Id | Requisito | Por quê |
|---|---|---|
| P1 | Toda transformação de dados é código versionado, executado por um comando. Nenhum passo manual entre fonte e resultado. | "Evite manipulação manual de dados" ([`aulas/02`](../../aulas/02-programacao-literaria.md)); conclusão auditável desde o projeto até a análise ([`ENUNCIADO.md`](../../ENUNCIADO.md) §5.2). |
| P2 | Toda entrada é fixada por hash: fontes externas, dados brutos, código e ambiente. | Reconstruir exatamente o mesmo, não "algo parecido". |
| P3 | Toda saída derivada é determinística: mesmas entradas, mesmos bytes. | Permite identificar a saída por hash e conferir uma reconstrução. |
| P4 | Toda saída tem identidade registrada (hash do conteúdo), e cada consumidor grava a identidade do que consumiu. | Rastrear cada número até a entrada exata. |
| P5 | Os valores esperados ficam commitados e são conferidos automaticamente (`nix flake check`) e no uso. | Divergência detectada, não descoberta depois. |
| P6 | Falha fechada: diante de divergência, o passo para com erro explícito; nunca segue com um substituto. | Execução sobre dado errado custa mais do que execução nenhuma. |
| P7 | Dados brutos nunca são editados; correções acontecem em camada derivada, por código. | Preservar a evidência original. |
| P8 | Cada passo emite eventos estruturados (§7.8), legíveis por máquina. | Reconstruir o que aconteceu, quanto durou e com quais entradas. |
| P9 | Cada passo tem testes: casos normais, entradas malformadas e a propriedade de reprodução (saída = esperado). | O pipeline é parte do instrumento de medição. |
| P10 | Resultados só são comparados quando as entradas que os definem são idênticas; a regra é aplicada por código. | Evitar comparar coisas diferentes sem perceber. |

## 5. Requisitos desta funcionalidade

| Id | Requisito | Critério de aceitação |
|---|---|---|
| R1 | Originais da OR-Library guardados sem alteração, com hash | `data/raw/orlib/*.txt` e `SHA256SUMS` (já existem) |
| R2 | Conversão como build Nix com entradas mínimas | `.#instances` depende só de conversor, logger, `*.txt`, `SHA256SUMS` e Python; mudar o harness ou a documentação não muda o caminho do store |
| R3 | O build confere os originais | o build falha se um `.txt` difere do `SHA256SUMS` ou falta |
| R4 | Saída determinística | `nix build --rebuild .#instances` não acusa divergência |
| R5 | Hashes esperados commitados | arquivo no formato `sha256sum` (local: §14, D2) |
| R6 | `nix flake check` confere a saída contra os esperados | um check falha quando um hash esperado é alterado |
| R7 | O harness usa só modelos conferidos | constrói `.#instances`, recalcula cada hash, recusa a execução se divergir, antes de rodar qualquer solver |
| R8 | Cada execução grava a identidade dos modelos | `manifest.json`: `mps_sha256`, `instances_store_path`, `instances_converter_sha256`, `expected_mps_sha256_file` |
| R9 | Soluções conferidas contra os originais | `verify_cover` continua a usar o `.txt`, independente do MPS |
| R10 | Regra de comparabilidade | uma função recusa conjuntos de execuções com `mps_sha256` diferentes para a mesma instância; o coletor de resultados (F3) a chama |
| R11 | Conversor legível, com formato documentado | docstring com formulação, formato e mapeamento; funções pequenas e nomeadas; mesmos bytes de saída |
| R12 | Eventos estruturados | `{"event_kind": "<passo>.<fase>", "data": {...}}` (§7.8) |
| R13 | Execuções antigas continuam válidas | os modelos novos têm os mesmos bytes; um teste confere que os registros em `data/runs/` usaram os modelos esperados |

## 6. Visão geral

```
OR-Library (people.brunel.ac.uk)
        │  download único, registrado
        ▼
data/raw/orlib/*.txt + SHA256SUMS ──────────────┐   (commitados, nunca editados)
etapa2/src/pipeline/*.py ───────────────────────┤
Python do nixpkgs travado (flake.lock) ─────────┤
                                                ▼
                         nix build .#instances  (confere SHA256SUMS, converte)
                                                │
               /nix/store/<hash>-orlib-scp-instances/
                 scp41.mps  scpa1.mps  scpnre1.mps  SHA256SUMS  instances.json
                                                │
         ┌──────────────────────────────────────┼─────────────────────────────┐
         ▼                                      ▼                             ▼
 nix flake check                      harness (smoke, piloto, campanha)   outro pesquisador
 SHA256SUMS == esperados              recalcula hashes == esperados;      mesmo comando,
                                      resolve; grava mps_sha256 e         mesmos bytes
                                      store path no manifest.json
                                                │
                                                ▼
                         coletor de resultados (F3): regra de comparabilidade
```

## 7. Desenho dos componentes

### 7.1 Dados brutos

`scpb1` e `scpc1` foram acrescentadas em 2026-11-05 pela tarefa T7 (motivo em [`../02-instancias.md`](../02-instancias.md)).

| Instância | Fonte | SHA-256 (início) | Linhas × colunas | Referência |
|---|---|---|---|---|
| `scp41` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scp41.txt> | `85788fe1…` | 200 × 1.000 | ótimo 429 (Beasley 1987) |
| `scpa1` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpa1.txt> | `e47f63dc…` | 300 × 3.000 | ótimo 253 (Beasley 1987) |
| `scpb1` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpb1.txt> | `301b3235…` | 300 × 3.000 | ótimo publicado (Beasley 1987), valor a conferir |
| `scpc1` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpc1.txt> | `2edb7c60…` | 400 × 4.000 | ótimo publicado (Beasley 1987), valor a conferir |
| `scpnre1` | <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpnre1.txt> | `d47ed626…` | 500 × 5.000 | só heurística (Beasley 1990) |

Descrição da coleção, formato e referências: <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html>. Escolha das instâncias: [`../02-instancias.md`](../02-instancias.md).

`SHA256SUMS` (formato `sha256sum`) passaria a ser a lista do que o build converte: arquivo listado e ausente, ou com hash diferente, faz o build falhar.

### 7.2 Conversor (`etapa2/src/pipeline/orlib_scp_to_mps.py`)

**Formato de entrada** (OR-Library, inteiros separados por espaço ou quebra de linha): `m n`; os custos `c_1 … c_n`; para cada linha `i`, o número `k_i` de colunas que a cobrem, seguido dessas colunas (base 1).

**Modelo:** minimizar `Σ c_j x_j` sujeito a `Σ_{j cobre i} x_j ≥ 1` para toda linha `i`, `x_j ∈ {0, 1}`.

**Mapeamento para MPS livre** (o atual, mantido byte a byte):

| Elemento | MPS |
|---|---|
| Nome do problema | `NAME` + nome do arquivo em maiúsculas |
| Objetivo | linha `N OBJ` |
| Linha `i` | `G R<i>` (seis dígitos), lado direito `RHS1 R<i> 1` |
| Coluna `j` | `X<j>` (seis dígitos): `OBJ c_j` e `R<i> 1` para cada linha coberta, duas entradas por linha de texto, em ordem crescente de linha |
| Integralidade | `BV BND1 X<j>` (binária) para toda coluna |

**Validações** (as atuais, com mensagens que indicam arquivo e posição): contagens positivas; arquivo não termina antes do declarado; nenhum dado sobrando; toda linha coberta por ao menos uma coluna; colunas em `1..n`; nenhuma coluna repetida numa linha; todo token inteiro.

**Estrutura proposta:**

```python
@dataclass(frozen=True)
class SetCoverInstance:
    name: str
    costs: tuple[int, ...]             # costs[j - 1] = custo da coluna j
    rows: tuple[tuple[int, ...], ...]  # rows[i - 1] = colunas que cobrem a linha i

def read_orlib(path) -> SetCoverInstance        # leitura e validação
def to_mps(instance) -> str                     # texto MPS
def convert(source, destination, events) -> dict   # um arquivo; retorna a entrada do manifesto
def build(raw_dir, out_dir, events) -> list[dict]  # confere SHA256SUMS, converte tudo, escreve saídas
```

`parse_instance` (que hoje retorna tuplas e é usada pelo harness e pelos testes) seria substituída por `read_orlib`.

**Comandos:**

```sh
cd etapa2/src
python3 -m pipeline.instances.orlib_scp_to_mps convert ../../data/raw/orlib/scp41.txt /tmp/scp41.mps
python3 -m pipeline.instances.orlib_scp_to_mps build --raw-dir ../../data/raw/orlib --out /tmp/instances
```

**Determinismo:** a saída depende só do conteúdo e do nome do arquivo; ordem fixa, sem data nem caminho, ASCII, `\n` no fim.

### 7.3 Pacote Nix `.#instances`

Em `flake.nix`, um `runCommand` que executa `orlib_scp_to_mps.py build`. Entradas selecionadas com `lib.fileset`: `etapa2/src/pipeline/` (conversor e logger), `data/raw/orlib/*.txt` e `data/raw/orlib/SHA256SUMS`. Testes, documentação e o futuro harness **não** seriam entradas.

Saída (`/nix/store/<hash>-orlib-scp-instances/`):

| Arquivo | Conteúdo |
|---|---|
| `<instância>.mps` | modelo |
| `SHA256SUMS` | hash de cada `.mps`, formato `sha256sum`, ordenado por nome |
| `instances.json` | `format_version`, `converter`, `converter_sha256` e, por instância: arquivo de origem e hash, linhas, colunas, não nulos, densidade, custo mínimo e máximo, arquivo MPS e hash |

Os eventos do build iriam para stderr e ficariam no log do Nix (`nix log .#instances`), **não** na saída, porque têm data e quebrariam o determinismo (R4).

### 7.4 Hashes esperados

Um arquivo commitado no formato `sha256sum`, com o mesmo conteúdo do `SHA256SUMS` da saída. Inicialmente gerado a partir dos `.sha256` atuais de `data/processed/orlib-mps/`. Mudá-lo seria uma decisão explícita (§8.2), visível no git. O diretório entraria nos arquivos do instrumento do *clean-tree guard*. Local: §14, D2.

### 7.5 Conferência em `nix flake check`

Novo check (`instance-data`): constrói `.#instances` e executa `sha256sum -c <esperados>` e `cmp <esperados> SHA256SUMS`. O segundo comando também detecta instância a mais ou a menos. Os testes de unidade conferem a mesma propriedade sem Nix.

### 7.6 Integração no harness

Módulo `etapa2/src/pipeline/instances.py` (tarefa T5). O harness foi removido (commit `818cc7f`); os passos abaixo descrevem o que a funcionalidade que o reconstruir deve fazer com essa interface. Ordem no início de cada execução, depois do *clean-tree guard* e dos controles do Windows:

1. `nix build .#instances`, log em `build/instances.log`;
2. para cada instância usada, recalcular o SHA-256 do `.mps` e comparar com os esperados; ausente ou diferente → evento `instance.mismatch` e saída com código 1, antes de qualquer solver;
3. os solvers recebem os caminhos do store;
4. a verificação das soluções continua a ler o `.txt` original (R9);
5. o `manifest.json` grava os campos de R8.

Eventos estruturados em `events.jsonl` no diretório da execução (destinos: §14, D5).

### 7.7 Regra de comparabilidade

Função `require_same_models({execução: manifest})`: para cada instância, todas as execuções que a resolveram devem ter o mesmo `mps_sha256`; senão, erro que nomeia as duas execuções e os dois hashes. Retorna `{instância: hash}` comum, que o coletor grava junto da tabela que produz.

A chave de comparação seria o **hash do modelo**, não o caminho do store nem o hash do conversor:

| Identidade | Muda quando | Uso |
|---|---|---|
| `mps_sha256` | os bytes do modelo mudam | **chave de comparação** |
| `instances_store_path` | qualquer entrada do build muda, inclusive um comentário no conversor ou a versão do Python | proveniência: qual build gerou os arquivos |
| `instances_converter_sha256` | o arquivo do conversor muda | proveniência: qual código converteu |

Dois conversores que geram os mesmos bytes produzem execuções comparáveis; o mesmo conversor aplicado a originais diferentes, não.

### 7.8 Log de eventos (`etapa2/src/pipeline/logger.py`)

**Formato pedido:** uma linha JSON por evento, com duas chaves:

```json
{"event_kind": "convert_instance.finished", "data": {"instance": "scp41", "rows": 200, "columns": 1000, "mps_sha256": "50bd…", "duration_seconds": 0.0045}}
```

**Regras propostas:**

- `event_kind` = `<passo>.<fase>`: minúsculas, palavras ligadas por `_`, partes separadas por `.` (`^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$`); outros nomes recusados.
- Passos usam `started`, `finished` e `failed`. Um *context manager* `events.step("nome", **campos)` emite os três; `finished` e `failed` trazem `duration_seconds`; `failed` traz `error_type` e `error`, e a exceção é propagada.
- Fatos isolados usam fase descritiva (`raw_file.verified`, `instance.mismatch`).
- Hora do evento: §14, D1.
- Caminhos gravados como texto; outros tipos não serializáveis são erro.
- Destinos configuráveis: um ou mais fluxos de texto.

**API proposta:**

```python
events = Logger(sys.stderr)                 # ou Logger(arquivo, sys.stderr)
events.emit("raw_file.verified", file="scp41.txt", sha256="…")
with events.step("convert_instance", instance="scp41") as result:
    ...
    result["rows"] = 200                      # vai para .finished
```

**Catálogo desta funcionalidade:**

| `event_kind` | Emitido por | Campos de `data` |
|---|---|---|
| `build_instances.started` / `.finished` / `.failed` | `build` | `raw_dir`, `out_dir`; `instances` (finished) |
| `raw_file.verified` | `build` | `file`, `sha256` |
| `raw_file.mismatch` | `build` | `file`, `expected_sha256`, `actual_sha256` |
| `convert_instance.started` / `.finished` / `.failed` | `convert` | `instance`, `source`; `rows`, `columns`, `mps_sha256` (finished) |
| `verify_instances.started` / `.finished` / `.failed` | `load_instance_set` (chamada pelo harness) | `store_path`, `instances`; `converter_sha256` (finished) |
| `instance.verified` | `load_instance_set` | `instance`, `mps_sha256` |
| `instance.mismatch` | `load_instance_set` | `instance`, `expected_sha256`, `actual_sha256` |
| `expected_hashes.loaded` | `load_instance_set` | `path`, `instances` |
| `check_comparability.started` / `.finished` / `.failed` | `require_same_models` | `runs`; `mps_sha256` comum (finished) |
| `comparability.conflict` | `require_same_models` | `instance`, `first_run`, `first_sha256`, `run`, `sha256` |
| `comparability.unrecorded_models` | `require_same_models` | `run` |

Leitura: `jq -c 'select(.event_kind | endswith(".failed"))' events.jsonl` lista falhas.

## 8. Fluxos de trabalho

### 8.1 Reproduzir (outro pesquisador)

```sh
git clone <repositório> && cd <repositório> && git checkout <commit>
nix build .#instances -o result-instances
(cd result-instances && sha256sum -c ../<esperados>)
nix flake check
```

O pesquisador confiaria só nos originais (conferíveis contra a OR-Library) e no código, não em arquivos derivados.

### 8.2 Mudar o conversor de propósito

1. Alterar conversor e testes.
2. `nix build .#instances`; se os bytes mudaram, `nix flake check` falha (esperado).
3. Conferir a mudança, copiar o novo `SHA256SUMS` para os esperados e registrar o motivo no commit e neste documento.
4. Execuções anteriores mantêm seus `mps_sha256`; a regra de comparabilidade impede misturá-las com as novas.

Se só comentários mudarem, os hashes continuam iguais (o caminho do store muda; esperado).

### 8.3 Acrescentar uma instância

Baixar o original para `data/raw/orlib/`, acrescentar a linha em `SHA256SUMS`, construir, acrescentar o hash nos esperados e incluir o nome na lista de instâncias do harness (ou no projeto experimental). Registrar fonte e motivo em [`../02-instancias.md`](../02-instancias.md).

## 9. Alternativas consideradas

| Alternativa | Avaliação |
|---|---|
| **A.** Converter no início de cada execução | Simples, mas uma mudança no conversor muda o modelo entre execuções da mesma campanha sem decisão explícita; o modelo só fica no diretório de cada execução. |
| **B.** Manter os MPS commitados e conferir com `nix flake check` | Corrige a falta de conferência, mas mantém uma segunda cópia regenerada à mão; a deriva é detectada, não impedida. |
| **C.** MPS como saída de build Nix, hashes esperados commitados (**proposta**) | A deriva não é possível; a identidade do conversor fica registrada; outro pesquisador reconstrói sem confiar em arquivos derivados. Custo: o harness obtém os modelos por `nix build`, como já faz com os solvers. |

## 10. Migração e compatibilidade

- `data/processed/orlib-mps/` seria removido (§14, D3); os arquivos ficam no histórico do git.
- Os hashes esperados viriam dos `.sha256` atuais; a reescrita do conversor teria de produzir exatamente os mesmos bytes (critério de aceitação de R11).
- Os registros `smoke-20261105T135802-0300` e `smoke-20261105T181337-0300` gravaram esses mesmos `mps_sha256`, então continuariam comparáveis com as próximas execuções (R13).
- Reverter: `git revert` dos commits da implementação.

## 11. Modos de falha

| Situação | Onde seria detectada | Efeito |
|---|---|---|
| Original alterado ou corrompido | build (`raw_file.mismatch`) | build falha; check e harness falham |
| Original listado e ausente | build | build falha |
| Arquivo malformado | conversor (`convert_instance.failed`) | build falha com arquivo e posição |
| Conversor mudou os bytes sem atualizar os esperados | check; harness (`instance.mismatch`) | check falha; execução recusada antes dos solvers |
| Esperados alterados sem mudar o conversor | os mesmos | idem |
| Instância usada sem hash esperado | harness | execução recusada |
| Execuções de modelos diferentes juntadas na análise | regra de comparabilidade (F3) | coletor recusa, nomeando as execuções |

## 12. Plano de verificação

| Verificação | Critério |
|---|---|
| Testes de unidade do logger | formato com duas chaves; recusa de nomes inválidos; `step` com sucesso e com falha; uma linha por evento; vários destinos |
| Testes do conversor | instância mínima com texto MPS exato; dimensões das três reais; sete arquivos malformados recusados |
| Reprodução | `build` sobre os originais gera exatamente os hashes esperados |
| Integridade no harness | modelo alterado recusado; instância sem hash esperado recusada |
| Regra de comparabilidade | aceita mesmos hashes; recusa hashes diferentes nomeando as execuções |
| Execuções registradas | os dois smoke tests commitados usaram os modelos esperados |
| `nix flake check` | aprovado; falha com um hash esperado adulterado (teste negativo manual) |
| Determinismo | `nix build --rebuild .#instances` sem divergência |
| Entradas mínimas | alterar um arquivo fora das entradas (por exemplo, um teste) não muda o caminho de `.#instances` |
| Ponta a ponta | smoke curto descartável (saída em `/tmp`) e, depois, smoke completo no i5 |

## 13. Plano de implementação

Substituído pelas tarefas em [`001-instances-pipeline-tasks.md`](001-instances-pipeline-tasks.md), depois que o código anterior foi removido (commit `818cc7f`) e o pipeline passou a viver em `etapa2/src/`. A tabela abaixo é o plano original, mantido como registro.

Em ordem; cada passo termina com seus testes passando e é um commit separado.

| Passo | Mudança | Pronto quando |
|---|---|---|
| 1 | `pipeline/logger.py` e testes | testes do logger passam |
| 2 | Reescrever `orlib_scp_to_mps.py` (`read_orlib`, `to_mps`, `convert`, `build`) e testes; atualizar quem usa `parse_instance` | saída byte a byte igual aos `.mps` atuais; testes passam |
| 3 | Hashes esperados commitados; `.#instances` e check em `flake.nix` | `nix flake check` passa; teste negativo falha; `--rebuild` sem divergência |
| 4 | `scripts/instances.py` e integração no harness; `data/expected` no *clean-tree guard* | smoke curto descartável passa com os campos de R8 e `events.jsonl` |
| 5 | Remover `data/processed/orlib-mps/` e atualizar documentos que o citam | nenhum link quebrado; testes passam |
| 6 | Smoke completo no i5 com controles | 18/18 e registro indexado |
| — | Regra de comparabilidade aplicada | junto com o coletor (F3), em funcionalidade própria |

Documentos a atualizar no passo 5: [`../../specs/process.md`](../../specs/process.md), [`../04-piloto-viabilidade.md`](../04-piloto-viabilidade.md), [`../../specs/features/005-clean-tree-guard.md`](../../specs/features/005-clean-tree-guard.md), [`../../specs/run-smoke-test.md`](../../specs/run-smoke-test.md), [`../../README.md`](../../README.md).

## 14. Decisões para revisão

| # | Questão | Proposta | Alternativas |
|---|---|---|---|
| D1 | Hora do evento | `data.timestamp` (ISO 8601 local, ms), acrescentada pelo logger, desligável | sem hora; ou terceira chave `timestamp` no topo (muda o formato pedido) |
| D2 | Onde ficam os hashes esperados | `data/expected/orlib-mps.sha256` | `data/raw/orlib/MPS.SHA256SUMS` (mistura derivado com bruto); dentro do `flake.nix` |
| D3 | Remover os `.mps` commitados | sim, com a saída do Nix como única fonte | manter como cópia legível (volta o risco de deriva da alternativa B) |
| D4 | Nome do pacote | `.#instances` | `.#orlib-mps` |
| D5 | Alcance do logger agora | só os passos novos (conversor, conferência no harness); eventos em `events.jsonl` e stderr | migrar todo o log do harness já; ou só em arquivo, sem stderr |
| D6 | `instances.json` na saída | sim, com dimensões e hashes por instância | só `SHA256SUMS` |
| D7 | `prepare-solvers` também construir `.#instances` (raiz em `.nix-roots/`) | não; o harness constrói (alguns segundos) | sim, para preparar a máquina inteira offline |

## 15. Limitações

- A regra de comparabilidade só passa a valer quando o coletor (F3) existir e a chamar.
- O caminho do store dependeria do Python do `nixpkgs`: atualizar o `nixpkgs` muda o caminho, não os bytes (o conversor só usa a biblioteca padrão). A chave de comparação continua válida.
- Três instâncias, com salto de dificuldade entre `scpa1` e `scpnre1` ([`../02-instancias.md`](../02-instancias.md)).

## 16. Arquivos afetados

Plano original, anterior à mudança para `etapa2/src/`; os arquivos atuais estão em [`001-instances-pipeline-tasks.md`](001-instances-pipeline-tasks.md).

| Arquivo | Mudança |
|---|---|
| `pipeline/logger.py` | novo |
| `scripts/orlib_scp_to_mps.py` | reescrito |
| `scripts/instances.py` | novo |
| `scripts/smoke_test_solvers.py` | constrói `.#instances`, confere, usa e registra os modelos |
| `scripts/provenance.py` | diretório dos esperados entre os arquivos do instrumento |
| `flake.nix` | pacote `instances`, check de integridade |
| `data/expected/orlib-mps.sha256` | novo (D2) |
| `data/processed/orlib-mps/` | removido (D3) |
| `tests/test_instances.py`, `tests/test_solver_results.py` | novo; ajuste para `read_orlib` |

## 17. Uso de IA

Este documento foi redigido com um assistente de IA (Kiro), em interação passo a passo. A decisão de fixar o conversor e de nunca comparar execuções de modelos diferentes, o formato dos eventos e a organização em `etapa2/features/` foram definidos pelo autor. A proposta será revisada e iterada pelo autor antes de qualquer implementação.
