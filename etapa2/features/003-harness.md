# Feature 003 — Harness de medição: executar o projeto experimental e registrar cada execução

| Campo | Valor |
|---|---|
| Data | 2026-11-06 |
| Estado | **proposta em revisão**; nada implementado; decisões abertas na §13 |
| Autor | Gabriel Stoffel, com assistente de IA |
| Depende de | [`001-instances-pipeline.md`](001-instances-pipeline.md) (instâncias MPS, log de eventos, regra de comparabilidade), [`002-solver-targets.md`](002-solver-targets.md) (catálogo, binário conferido, interface `resolve`) |
| Usada por | análise (notebook da Etapa 2), coleta de resultados |
| Critérios da Etapa 2 | RESULTS (dados das métricas), DOE (executa o projeto gerado), BOAS (ordem aleatória, repetições, seeds, timeout, controle), REPRO (registros brutos imutáveis com proveniência), LITERAL (dados rastreáveis até o log) |

## 1. Resumo

As peças de **preparação** do estudo existem: instâncias OR-Library viram MPS num build Nix (feature 001) e os binários de solver são construídos e conferidos — versão por banner, compilador por ELF, resolve um modelo-sonda (feature 002). Falta a peça que **mede**: pegar um binário conferido e uma instância, executar o solver sob limite de tempo controlado, e registrar o que aconteceu (status, objetivo, tempo, memória, gap, nós) de forma auditável.

> **Escopo revisto em 2026-11-06 (§13 D7, D8).** Duas peças que esta proposta
> trazia foram tiradas do escopo do harness:
> 1. **Leitor de resultado a partir do arquivo de solução** — adiado para o passo
>    de coleta/análise de dados (D7). O harness, por ora, grava a saída bruta do
>    solver (stdout, arquivo de solução, log) sem extrair status/objetivo de forma
>    normalizada. A leitura estável entre versões (lição das correções 004/005)
>    continua necessária, mas no momento em que os dados forem analisados.
> 2. **Verificador independente da solução** — removido (D8). O estudo mede o
>    próprio solver; recomputar a solução para "conferir a conta" de um solver
>    maduro não agrega. A conferência contra o ótimo publicado, quando útil, é
>    responsabilidade do passo de análise, não do harness.

Esta funcionalidade propõe:

1. um **executor de uma célula** (um alvo × uma instância × uma repetição): monta o comando do solver, impõe um **watchdog externo**, mede recursos, e grava os artefatos brutos da execução;
2. a execução a partir de um **arquivo de projeto experimental** (CSV versionado, feature a seguir), na ordem do arquivo, com retomada;
3. um **registro bruto imutável** por execução, com identidade completa (caminho do store, compilador, seed, limites) e proveniência.

O harness **guarda a saída bruta** de cada execução (stdout, arquivo de solução, log, medições) intacta; a extração normalizada de status/objetivo/gap/nós fica para o passo de análise (D7). Não é objetivo desta funcionalidade gerar o projeto experimental (fatores, níveis, ordem aleatória) — isso é a feature a seguir; 003 executa um projeto dado e sabe medir uma célula.

## 2. Contexto: o que já está implementado e como 003 se conecta

### 2.1 Feito (reaproveitado por 003)

| Peça | Onde | O que 003 usa |
|---|---|---|
| Instâncias OR-Library → MPS, build Nix reprodutível | `etapa2/src/pipeline/orlib_scp_to_mps.py`, `nix build .#instances` | o arquivo `<name>.mps` que o solver lê |
| Carregar o conjunto de instâncias conferindo hashes | `instances.py`: `load_instance_set`, `InstanceSet`, `read_expected` | 003 obtém os caminhos MPS por aqui; não relê hashes à mão |
| Regra de comparabilidade (mesmos modelos entre execuções) | `instances.py`: `require_same_models` | 003 garante que execuções comparadas usaram o mesmo MPS |
| Catálogo de alvos (solver, versão, compilador, executável, caminho) | `flake.nix`: `solverTargets`; `solvers.py`: `load_catalog`, `SolverTarget` | 003 identifica cada alvo e registra sua identidade por execução |
| Binário conferido: versão, compilador (ELF), resolve sonda | `solvers.py`: `probe`, `check_compiler`; `prepare_solvers.py` | 003 só mede alvos já `ready`; usa a mesma lógica de parsing de banner/objetivo da sonda |
| Log de eventos estruturado | `event_log.py`: `EventLog` | 003 emite seus eventos de execução aqui (§7.7) |
| Sonda que resolve um modelo mínimo e lê o objetivo | `solvers.py`: `probe_model_text`, `banner_version`, `objective_value` | o executor de 003 é a generalização da sonda: mesma montagem de comando e leitura de objetivo, agora sobre instâncias reais e com medição |

### 2.2 A criar nesta funcionalidade

| Peça | Arquivo novo | Papel |
|---|---|---|
| Interface `resolve(attr) -> SolverBuild` | `solvers.py` (acrescentar; hoje só existe `SolverBuildError`) | dar ao harness um binário já conferido e sua identidade, no momento da execução (feature 002 §7.9, ainda não implementada) |
| Montagem do comando por solver | `harness.py` | opções de tempo, uma thread, seed, arquivo de solução; encapsula as correções 004/005 |
| Executor de uma célula com watchdog e medição | `harness.py` | roda o solver, impõe o limite externo, mede tempo/RSS, grava artefatos brutos |
| Runner a partir do projeto, com retomada | `harness.py` (`main`) | lê o CSV de projeto, executa na ordem, grava os registros brutos |

**Fora de 003 por decisão de escopo (§1, D7/D8):** leitor de resultado a
partir do arquivo de solução (adiado para a análise) e verificador independente
da solução (removido). O harness grava a saída bruta; não normaliza status/objetivo.

### 2.3 O projeto experimental como diretriz de execução

O arquivo de projeto **não é só uma lista de execuções**: é o **projeto
experimental** (DOE) que determina *o quê* e *como* medir. Ele carrega os
fatores e seus níveis (solver, versão, instância), as repetições, as seeds, os
limites de tempo e a **ordem (já aleatorizada)** das execuções. O harness lê esse
arquivo como **diretriz** e o executa fielmente — não decide fatores, níveis,
ordem nem seeds; apenas obedece ao projeto e registra cada execução contra a
linha que a originou.

Essa separação é deliberada e atende o critério DOE da disciplina
([`../09-plano-detalhado.md`](../09-plano-detalhado.md) F1): *o quê* executar (o
arquivo de projeto, versionado e revisável **antes** de medir) fica separado de
*como* executar (o harness). Quem **gera** o projeto — escolhe fatores/níveis,
sorteia a ordem com uma seed registrada, fixa repetições — é uma feature à parte
(o gerador de projeto, DOE). 003 **consome** o projeto; não o produz.

Por que a ordem vem pronta no arquivo, e não é sorteada pelo harness: a
aleatorização é uma decisão experimental (precisa de seed registrada e ser
reproduzível e auditável antes da coleta), então pertence ao gerador do projeto.
O harness executa **na ordem do arquivo** justamente para que a ordem medida seja
exatamente a ordem revisada e commitada. Repetir uma célula em sequência seria
pseudo-replicação (mesmo estado térmico/cache); por isso o projeto embaralha a
campanha inteira e o harness respeita essa ordem.

Para desenvolver 003 antes do gerador existir, 003 aceita um projeto mínimo
escrito à mão (uma linha por célula, §7.10), e o smoke test é um projeto com
repetição 1. O **contrato** (colunas, significado, ordem obrigatória) é o mesmo
nos dois casos, de modo que trocar o projeto escrito à mão pelo gerado não muda o
harness.

## 3. Objetivos e não objetivos

**Objetivos**

1. Executar uma célula de forma reprodutível e medida, sob limite de tempo que o solver não pode furar silenciosamente.
2. Classificar o resultado sem confiar no código de saída nem no formato do log, que mudam entre versões.
3. Verificar a solução de forma independente do solver.
4. Registrar cada execução de forma imutável, com identidade e proveniência completas.
5. Executar um projeto inteiro na ordem dada, com retomada após interrupção.
6. Emitir eventos estruturados em todos os passos.

**Não objetivos**

- Gerar o projeto experimental (feature 004).
- Analisar ou agregar resultados (notebook).
- Controlar o ambiente do host (plano de energia, turbo): isso é do sistema operacional e já tem registro próprio; 003 **mede e registra** as condições, não as impõe.
- Medir em paralelo: todas as execuções são de uma thread e uma de cada vez, por desenho do estudo.

## 4. Requisitos comuns

Aplica P1–P10 de [`001-instances-pipeline.md` §4](001-instances-pipeline.md#4-requisitos-propostos-para-o-pipeline-em-código). Destaques para 003:

| Id | Como 003 atende |
|---|---|
| P1 | execução por comando (`nix run .#harness -- --design …`); nada manual |
| P2 | binários travados por caminho do store (002); instâncias travadas por hash (001) |
| P4 | cada execução grava a identidade do alvo (store path, compilador, nixpkgs) e da instância (hash) |
| P6 | opção não aceita, solução inválida, ou objetivo que não bate → execução marcada `error`; nada é descartado em silêncio |
| P7 | registros brutos imutáveis em `data/runs/<campanha>/raw/<run_id>/`; nunca reescritos |
| P8 | eventos por execução e por passo (§7.7) |
| P9 | testes da montagem de comando, do watchdog, da medição e do runner/retomada (o parsing de resultado é testado no passo de análise) |
| P10 | só compara execuções do mesmo alvo com o mesmo caminho do store (002) e o mesmo MPS (001, `require_same_models`) |

## 5. Requisitos desta funcionalidade

| Id | Requisito | Critério de aceitação |
|---|---|---|
| R1 | `resolve(attr)` devolve binário conferido + identidade | resolve faz os passos de 002 (avaliar caminho, build com `--no-link`, sonda, compilador) e recusa (`SolverBuildError`) se algo diferir do catálogo |
| R2 | Comando por solver correto | GLPK, CBC e HiGHS recebem: limite nativo, uma thread (CBC pelo build, HiGHS por opção, GLPK por construção — correção 005), seed quando aplicável, e arquivo de solução; nenhuma opção é ignorada em silêncio (conferir no log, correção 005) |
| R3 | Watchdog externo | o harness mata a execução em `limite + folga`; registra tempo observado, limite nativo, limite externo, se o watchdog disparou, e a razão de término separadamente (regra de comparação §Timeouts) |
| R4 | Medição de recursos | tempo de parede (relógio monotônico), tempo de CPU user/sys e pico de RSS via `gnu-time` (não via `wait4` do próprio Python — [`../../specs/features/001-harness-metrics.md`](../../specs/features/001-harness-metrics.md)) |
| R5 | *(adiado, D7)* Status e objetivo do arquivo de solução | no passo de análise: parser lê o arquivo de solução de cada solver (formatos estáveis, correção 004); o código de saída nunca classifica sozinho. O harness só guarda a saída bruta |
| R6 | *(adiado, D7)* Razão de término, dual, nós do log | no passo de análise: lidos do log só quando não estão na solução |
| R7 | *(adiado, D7)* Categorias de resultado | `optimal`, `feasible_no_proof`, `timeout_no_solution`, `limited_stop`, `error`, conforme [`../03-regras-comparacao.md`](../03-regras-comparacao.md); classificadas na análise a partir da saída bruta que o harness guarda |
| R8 | *(removido, D8)* Verificação independente da solução | não feita; o estudo mede o solver. Conferência contra o ótimo publicado, se útil, é da análise |
| R9 | Execução a partir do projeto, lido como diretriz | lê o CSV de projeto (§7.10) com uma linha por execução planejada; cada linha fixa solver/versão/instância/repetição/seed/limite; executa **exatamente na ordem do arquivo**; grava `runs.csv` com as colunas do projeto + as medições objetivas |
| R9b | Validar o projeto antes de executar | cabeçalho com as colunas obrigatórias; cada `build_attr` existe no catálogo (002) e cada `instance` no conjunto (001); `run_id` único; `order` estritamente crescente; `solver_seed` vazio só para GLPK. Projeto inconsistente → erro, nada é executado (P6) |
| R10 | Retomada | `--resume <dir>`: pula `run_id` já concluídos, registra a retomada; nada é sobrescrito |
| R11 | Registro bruto por execução | `raw/<run_id>/`: comando, stdout/stderr, arquivo de solução, saída do `gnu-time`, e um `run.json` com identidade, limites e medições objetivas (sem classificação normalizada; isso é da análise, D7) |
| R12 | Proveniência da campanha | commit, árvore limpa dos arquivos do instrumento, versão do Nix, hashes de `flake.nix`/`flake.lock`, host (CPU, kernel, memória), e as condições do host registradas por execução quando disponíveis |
| R13 | Eventos estruturados | catálogo da §7.7 em `events.jsonl` e stderr |
| R14 | Determinismo e seeds | seed do solver registrada por execução; GLPK não tem seed no branch-and-cut (registrar "sem seed"); CBC/HiGHS recebem a seed do projeto |
| R15 | Folga do watchdog configurável | `--watchdog-grace` (o piloto fixa o valor; D4 de [`09-plano-detalhado.md`](../09-plano-detalhado.md)) |
| R16 | Funciona com Nix sem root | o `NIX` (variável) é repassado a `resolve`, como em 002 |

## 6. Visão geral

```
designs/<nome>.csv  (feature 004; ou projeto mínimo à mão)
        │  uma linha por execução: run_id, order, solver, version, build_attr,
        │  instance, repetition, solver_seed, time_limit_seconds
        ▼
nix run .#harness -- --design designs/<nome>.csv  [--resume DIR]
        │
        │ por linha, na ordem do arquivo:
        │   1 resolve(build_attr) ───────────────► solvers.py (002): binário conferido + identidade
        │   2 load_instance_set(...) ────────────► instances.py (001): caminho do MPS
        │   3 montar comando (R2) ───────────────► harness.py: 1 thread, seed, solução, limite nativo
        │   4 executar sob watchdog + gnu-time ──► tempo de parede/CPU, RSS, exit, disparo do watchdog
        │   5 gravar raw/<run_id>/ (saída bruta: stdout, solução, log, medições) ; eventos (R13)
        ▼
data/runs/<campanha>/
  runs.csv               uma linha por execução: colunas do projeto + medições (tempo, CPU, RSS,
                         exit, watchdog) + caminho do registro bruto; SEM status/objetivo
                         normalizados (isso é da análise, D7)
  raw/<run_id>/          cmd, stdout, stderr, solução, gnu-time, run.json
  manifest.json          proveniência da campanha (R12), estado (running/completed/interrupted)
  events.jsonl
```

## 7. Desenho dos componentes

### 7.1 `resolve` e `SolverBuild` (acrescentar a `solvers.py`)

Implementa o que a feature 002 §7.9 especificou e ainda não existe:

```python
@dataclass(frozen=True)
class SolverBuild:
    target: SolverTarget
    store_path: Path
    executable: Path          # store_path / "bin" / target.executable
    banner_version: str       # da sonda executada agora

def resolve(attr, catalog, nix=None, events=None) -> SolverBuild
```

`resolve` avalia o caminho, faz `nix build --no-link` (já em cache depois da preparação), roda `probe` e `check_compiler`, e recusa com `SolverBuildError` se banner, objetivo da sonda ou compilador diferirem do catálogo. O harness chama `resolve` uma vez por alvo antes da primeira execução daquele alvo e reusa o resultado nas repetições.

### 7.2 Montagem do comando por solver (`harness.py`) — R2

Encapsula as correções 004 e 005. Para o modelo `<mps>` e o diretório de trabalho `<wd>`:

| Solver | Comando (esboço) | Uma thread | Seed | Solução |
|---|---|---|---|---|
| GLPK | `glpsol --freemps <mps> --tmlim <t> -w <wd>/sol` | por construção | sem seed (registrar) | `-w` (formato estável 4.60/5.0) |
| CBC | `cbc <mps> -seconds <t> -randomSeed <s> -solve -solution <wd>/sol` | pelo build (sem `-threads`, correção 005) | `-randomSeed` | `-solution` |
| HiGHS | `highs --options_file <wd>/opt --solution_file <wd>/sol <mps>` | `threads = 1` no arquivo de opções | `random_seed` no arquivo de opções | `--solution_file` |

O limite nativo é passado **além** do watchdog externo, não no lugar dele (o piloto GLPK furou `--tmlim 60`). O harness confere no log que cada opção foi aceita (CBC: sem `No match for`; HiGHS: `Set option …`), senão `error` (correção 005). Os flags exatos e defaults ficam na §13 D1.

### 7.3 Executor com watchdog e medição (`harness.py`) — R3, R4

- O solver roda como filho de `gnu-time` (pacote `.#gnu-time`), que grava RSS máximo e CPU user/sys num arquivo — não medir com `wait4` do Python, que incluiria o RSS do próprio harness copiado no fork ([`../../specs/features/001-harness-metrics.md`](../../specs/features/001-harness-metrics.md)).
- Tempo de parede por relógio monotônico, medido em volta do processo.
- Watchdog: `time_limit + watchdog_grace`. Ao estourar, SIGTERM e, se preciso, SIGKILL; registrar `watchdog_fired = true`, `termination = external_timeout`. Um `external_timeout` não é erro: é dado (regra de comparação; o CBC com turbo desligado pode estourar, D4 do plano).
- Registrar sempre, separados: `wall_seconds`, `cpu_user_seconds`, `cpu_sys_seconds`, `max_rss_kib`, `time_limit_seconds` (nativo), `watchdog_limit_seconds`, `watchdog_fired`, `exit_code`.

### 7.4 Leitor de resultado (adiado para a análise — D7)

Reconstrói o parsing estável entre versões (decisão da correção 004), **mas
isto é do passo de coleta/análise, não do harness** (D7). Fica aqui como
requisito futuro daquele passo:

- **status e objetivo: do arquivo de solução**, cujo formato é estável entre as versões estudadas (GLPK `-w`, CBC `-solution`, HiGHS `--solution_file`);
- **do log, só o que não está na solução:** razão de término (ex. `TIME LIMIT EXCEEDED` no GLPK), limite dual, nós de busca, tempo interno;
- **o código de saída nunca classifica sozinho** (GLPK retorna 0 também sem prova; HiGHS 1.2.2 retorna 1 no limite).

O harness **não** faz isso agora: grava a saída bruta (stdout, arquivo de
solução, log, medições) intacta em `raw/<run_id>/`, para que a análise a leia
depois sem perda. O que o harness registra em `runs.csv` são os campos
objetivos da execução (tempo, CPU, RSS, exit, disparo do watchdog, limites,
identidade), não status/objetivo normalizados.

### 7.5 (removido) Verificador independente da solução

Removido do escopo (D8). O estudo mede o próprio solver; recomputar a
cobertura/custo não agrega. A conferência contra o ótimo publicado é do passo de
análise.

### 7.6 Categorias de resultado (passo de análise, não do harness)

De [`../03-regras-comparacao.md`](../03-regras-comparacao.md). **O harness não
classifica** (D7): ele guarda a saída bruta e as medições. As categorias abaixo
são o alvo do passo de análise, listadas aqui para o registro:

| Categoria | Quando |
|---|---|
| `optimal` | solver declara prova de ótimo; objetivo e status no arquivo de solução |
| `feasible_no_proof` | há incumbente viável, sem prova (ex. parou no limite com solução) |
| `timeout_no_solution` | limite atingido sem solução viável conhecida |
| `limited_stop` | parou por memória/interrupção/outro limite ≠ timeout (causa em campo próprio) |
| `error` | falha de execução, leitura, parser, ou opção ignorada |

Um timeout é observação **censurada**: registra-se o limite e o estado, sem substituir o tempo observado pelo limite. O harness já grava o suficiente (limite, exit, disparo do watchdog, saída bruta) para que a análise classifique.

### 7.7 Eventos (R13)

| `event_kind` | Quando | Campos de `data` |
|---|---|---|
| `harness.started` / `.finished` / `.failed` | campanha inteira | `design`, `out_dir`; `runs`, `errors` (finished) |
| `design.loaded` | ler o projeto | `design`, `rows`, `factors`, `order_seed` |
| `resolve_build.started` / `.finished` / `.failed` | por alvo, 1ª vez | `attr`; `store_path`, `compiler` (finished) |
| `run_cell.started` / `.finished` / `.failed` | cada execução | `run_id`, `attr`, `instance`, `repetition`, `solver_seed`, `time_limit_seconds` |
| `command.built` | montagem do comando | `run_id`, `argv`, `one_thread_by` |
| `option.rejected` | log mostra opção ignorada | `run_id`, `option`, `evidence` |
| `watchdog.fired` | execução | `run_id`, `limit`, `grace` |
| `run_record.written` | gravação do bruto | `run_id`, `path` |
| `harness.resumed` | `--resume` | `skipped_run_ids` |

### 7.8 Registro bruto (R11, R12)

```
data/runs/<campanha>/
  manifest.json            # proveniência (R12), design usado, estado, contagem de execuções
  runs.csv                 # uma linha por execução: colunas do projeto + medições objetivas
  events.jsonl
  raw/<run_id>/
    command.txt            # argv exato
    stdout.txt  stderr.txt # saída do solver, intacta (a análise lê daqui)
    solution                # arquivo de solução do solver, intacto (a análise lê daqui)
    gnu-time.txt           # RSS e CPU medidos
    run.json               # identidade + limites + medições + exit + disparo do watchdog
```

`run.json` guarda a identidade completa (store path, compilador, nixpkgs, banner; hash do MPS) para que P10 (só comparar iguais) seja verificável depois. **Não** guarda status/objetivo normalizados — isso é derivado na análise, a partir de `solution`/`stdout`.

### 7.9 Projeto mínimo para desenvolver antes da feature do DOE

Enquanto o gerador de projeto (feature a seguir) não existe, 003 aceita um CSV escrito à mão com as colunas da §6/§7.10. O smoke test é um projeto com `repetition = 1` para as 9 células do subconjunto (3 versões × 3 instâncias), em vez de um caminho de código separado.

### 7.10 Esquema do arquivo de projeto (o contrato DOE)

O harness lê este CSV como diretriz. Uma linha por execução planejada; o
cabeçalho é obrigatório. Colunas:

| Coluna | Significado | Quem define |
|---|---|---|
| `run_id` | identificador único da execução; vira o diretório `raw/<run_id>/` e a chave de retomada (D5) | projeto |
| `order` | posição na campanha; o harness executa em ordem crescente de `order` (já aleatorizada pelo gerador) | projeto |
| `solver` | GLPK \| CBC \| HiGHS (fator) | projeto |
| `version` | release (nível do fator, aninhado no solver) | projeto |
| `build_attr` | atributo do catálogo (002) que identifica o binário; o harness resolve por aqui | projeto |
| `instance` | nome da instância MPS (001) | projeto |
| `repetition` | número da repetição desta célula | projeto |
| `solver_seed` | seed passada ao solver; vazio para GLPK (sem seed no branch-and-cut) | projeto |
| `time_limit_seconds` | limite nativo passado ao solver (o watchdog usa este + folga) | projeto |

Um arquivo irmão `designs/<nome>.json` (ou cabeçalho de comentário) guarda os
**parâmetros do projeto** — fatores, níveis, repetições, `order_seed`, commit e
versão do gerador — para que o projeto seja regenerável e auditável. O harness
**lê** esses metadados para o registro (evento `design.loaded`) mas não depende
deles para executar; a verdade operacional é o CSV.

O harness não acrescenta, remove nem reordena linhas. Se o projeto pede algo
impossível (alvo/instância inexistente, `order` repetida), recusa antes de medir
(R9b). Assim a campanha medida é, linha a linha, o projeto revisado e commitado.

## 8. Fluxos de trabalho

### 8.1 Smoke test (validar o instrumento)

```sh
nix run .#harness -- --design designs/smoke.csv --time-limit 60 --watchdog-grace 15
```

9 células (3 versões × 3 instâncias), repetição 1. Pronto quando todas executam, têm medições gravadas e a saída bruta preservada (um `external_timeout` do CBC em `scpnre1` é aceitável e vira dado). A classificação do resultado é feita depois, no passo de análise (D7).

### 8.2 Campanha

Executar o projeto gerado pelo gerador de projeto (feature DOE a seguir), com os controles do host aplicados e a árvore limpa; commitar os registros brutos sem edição.

### 8.3 Retomada

`nix run .#harness -- --design … --resume data/runs/<campanha>` pula os `run_id` concluídos e continua.

## 9. Alternativas consideradas

| Tema | Alternativa | Avaliação |
|---|---|---|
| Fonte do status | código de saída / log | muda entre versões e mente (GLPK 0 sem prova; HiGHS 1.2.2 =1 no limite); correção 004 |
| | **arquivo de solução** (proposta) | formato estável entre as versões estudadas |
| Limite de tempo | só o limite nativo do solver | o piloto mostrou que não é um limite rígido (GLPK furou `--tmlim`) |
| | **watchdog externo + limite nativo** (proposta) | limite garantido; tempo observado e razão preservados |
| Medição de RSS | `wait4` no Python | inclui o RSS do harness copiado no fork (feature 001-harness-metrics) |
| | **`gnu-time` como pai do solver** (proposta) | mede só o processo do solver |
| Confiança na solução | verificar a solução no harness | removido (D8): o estudo mede o solver; a conferência contra o ótimo publicado é da análise |
| 1 thread no CBC | `-threads 1` | ignorado em silêncio (correção 005) |
| | **garantido pelo build, registrado** (proposta) | o estudo compara execuções de 1 thread |
| Fonte da ordem | harness sorteia a ordem | aleatorização é decisão experimental (seed registrada, auditável antes da coleta): pertence ao gerador do projeto |
| | **ordem pronta no projeto; harness obedece** (proposta) | a ordem medida é a ordem revisada e commitada |

## 10. Migração e compatibilidade

- O harness anterior (`scripts/smoke_test_solvers.py`, `scripts/solver_results.py`) foi removido em `818cc7f`; volta como `etapa2/src/pipeline/harness.py`, com as correções 004/005 embutidas por desenho (comando por solver; opção ignorada → `error`). O parsing de resultado (`solver_results.py`) e a conferência contra o ótimo publicado voltam no passo de análise, não no harness (D7/D8).
- `resolve`/`SolverBuild` são acréscimos a `solvers.py`; não mudam o que já existe.
- Nenhum caminho do store muda; 003 só lê binários e instâncias já travados.

## 11. Modos de falha

| Situação | Onde é detectada | Efeito |
|---|---|---|
| Alvo resolvido ≠ catálogo (store/compilador/banner) | `resolve` | `SolverBuildError`; execução recusada |
| Projeto inconsistente (alvo/instância inexistente, `order`/`run_id` repetido) | validação do projeto (R9b) | erro antes de medir; nada é executado |
| Opção do solver ignorada | leitura do log (R2) | execução `error`, evidência registrada |
| Solver fura o limite nativo | watchdog | morto em `limite+folga`; `external_timeout`, dado preservado |
| Formato de log de uma versão muda | — | não afeta o harness: ele guarda a saída bruta; a leitura estável é da análise (D7) |
| Campanha interrompida | runner | `--resume` continua; registros concluídos intactos; manifesto `interrupted` |
| Execução compartilha estado térmico/cache (pseudo-réplica) | ordem do projeto (gerador DOE) | mitigado pela ordem aleatória do projeto; 003 executa na ordem dada |

## 12. Plano de verificação

| Verificação | Critério |
|---|---|
| Validação do projeto (R9b) | projeto com coluna faltando, `build_attr` desconhecido, `instance` inexistente, `run_id`/`order` repetido → recusado antes de medir |
| Leitura do projeto como ordem | projeto de N linhas executa em ordem crescente de `order`, exatamente; `design.loaded` registra `rows`/`order_seed` |
| Watchdog | processo-fantoche que dorme além do limite → morto em `limite+folga`, `external_timeout` |
| Medição | `gnu-time` mede um processo de RSS conhecido; o RSS não inclui o do harness |
| Comando por solver | o argv tem 1 thread/seed/solução corretos; nenhuma opção `No match for` nos logs reais |
| Runner e retomada | projeto de N linhas gera N registros na ordem do arquivo; `--resume` pula os concluídos; nada sobrescrito |
| Saída bruta preservada | `raw/<run_id>/` tem stdout, arquivo de solução e gnu-time intactos; `run.json` com identidade e medições |
| Determinismo | mesma seed → mesma saída em CBC/HiGHS (conferível na análise); GLPK registrado como sem seed |

> O parsing de status/objetivo (fixtures das correções 004) e a conferência contra o ótimo publicado são verificados no passo de **análise** (D7/D8), não aqui.

## 13. Decisões em aberto

- **D1 — flags exatos por solver.** Confirmar os nomes/valores reais (`-randomSeed` vs `-randomCbcSeed` no CBC; `random_seed`/`threads` no arquivo de opções do HiGHS; formato do `-w` do GLPK) contra os binários conferidos na feature 002. Fechar com um teste que lê os logs reais.
- **D2 — folga do watchdog (R15).** Valor inicial para o piloto (o plano sugere `max(10 s, 2 × maior estouro observado)`, D4); fechado pelo piloto.
- **D3 — gap entre solvers.** CBC informa o limite da relaxação LP; GLPK/HiGHS arredondam. 003 **registra** limite dual e nós crus; a regra comum de gap (`ceil` para custos inteiros) é da coleta/análise, não do harness. Confirmar que 003 não normaliza nada.
- **D4 — `limited_stop` por memória.** Como detectar parada por memória de forma portável no WSL (sem OOM-killer visível)? Possivelmente só por ausência de solução + exit atípico; registrar como `limited_stop` com a evidência disponível.
- **D5 — `run_id`.** Formato (ex. `<attr>__<instance>__r<rep>`), estável e legível, usado como nome de diretório e chave de retomada.
- **D6 — app Nix.** `harness` como app do flake, com `python3`, `gnu-time`, `git` e `nix` nos `runtimeInputs`; confirmar que roda da raiz do checkout como os demais apps.
- **D7 — leitor de resultado adiado (decidido 2026-11-06).** O harness não extrai status/objetivo normalizados agora; grava a saída bruta (stdout, arquivo de solução, log, medições). A leitura estável entre versões a partir do arquivo de solução (correções 004/005) é feita no passo de **coleta/análise de dados**, quando os dados forem interpretados. Motivo: a normalização só é necessária para analisar; adiá-la mantém o harness menor e não perde informação (a saída bruta fica guardada). Risco registrado: o formato do log varia entre versões, então a análise **tem de** ler do arquivo de solução, não do log — isto fica anotado para aquele passo.
- **D8 — sem verificador independente da solução (decidido 2026-11-06).** Removido. O objeto de estudo é o próprio solver; recomputar a cobertura/custo de um solver maduro para "conferir a conta" não agrega e não é o que se mede. Conferir o objetivo contra o ótimo publicado (`scp41`=429, `scpa1`=253; `scpnre1` tem referência heurística, não certificado) é útil como guarda contra erro de **pipeline** (instância errada, bug de conversão, opção ignorada), mas é responsabilidade do passo de análise, não do harness. Se mostrar-se necessário antes, entra como uma conferência leve ali, não como verificador de solução no harness.

## 14. Plano de implementação (ordem sugerida)

1. `resolve`/`SolverBuild` em `solvers.py` (+ testes) — menor peça, desbloqueia o resto.
2. Leitura e validação do projeto (R9/R9b, §7.10) + testes: projeto bom executa na ordem; projeto inconsistente é recusado.
3. `harness.py`: montagem de comando (R2) e executor com watchdog/medição (R3/R4), testados com um processo-fantoche e, quando houver binário, com o smoke de 9 células.
4. Runner a partir do CSV + retomada (R9/R10) e registro bruto (R11/R12), guardando a saída bruta sem normalizar.
5. App `.#harness` e atualização do `run-tests.sh`/plano.

> A implementação só começa depois da revisão deste documento. O parsing de
> resultado e a conferência contra o ótimo (D7/D8) ficam para o passo de análise.
> Decisões D1–D6 podem ser fechadas durante a revisão ou no início da
> implementação, com registro em `specs/decisions/`.
