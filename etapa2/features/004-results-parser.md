# Feature 004 — Result parser: raw solver output → one tidy analysis table

| Campo | Valor |
|---|---|
| Data | 2026-11-06 |
| Estado | **plano**; nada implementado |
| Depende de | 003-harness (grava a saída bruta por execução), `pipeline.design`, `pipeline.instances` |
| Usada por | o notebook de análise (F4 do plano), as decisões D1–D4 do piloto |
| Critérios | RESULTS, LITERAL, REPRO, DSBOX, DOE |

## 1. O que é e por que existe

O harness guarda a saída **bruta** de cada execução e **não** interpreta status,
objetivo, gap ou nós (decisão D7 em 003): `runs.csv` tem só as medições objetivas
(tempo, CPU, RSS, exit, watchdog). Para analisar a pergunta do estudo — "qual
versão prova o ótimo, e quando?" — é preciso ler, de cada execução, **o que o
solver respondeu**: provou ótimo? qual objetivo? qual limite dual / gap no limite
de tempo?

Essa resposta mora no **arquivo de solução** (e, para dual/gap, no stdout), e
**cada solver escreve num formato diferente**. Extrair isso à mão seria a
"manipulação manual de dados" que a disciplina proíbe
([`../../aulas/02-programacao-literaria.md`](../../aulas/02-programacao-literaria.md):
"evite manipulação manual de dados; use Python para processar"). O parser é a
forma correta: **código reproduzível e testado** que lê os brutos (imutáveis) e
escreve uma tabela arrumada nova, sempre rastreável de volta aos arquivos.

É a camada do meio do pipeline recomendado em aula (gera CSV → roda caixa-preta →
registra bruto → **processa** → analisa a tabela):

```
raw/<run_id>/* , runs.csv      (imutável, versionado)
   │  pipeline.analysis.results (ESTE parser) — código, testado
   ▼
data/processed/<conjunto>/results.csv   (uma linha por execução: + status, objetivo, gap)
   │  notebook de análise (F4)
   ▼
figuras, decisões D1–D4, conclusões
```

## 2. Objetivos e não objetivos

**Objetivos**
1. Ler, de cada `raw/<run_id>/`, o **status** e o **objetivo** a partir do arquivo
   de solução (formato estável entre versões, correção 004).
2. Ler do log (stdout/HiGHS.log) só o que não está na solução: **limite dual**,
   **gap bruto do solver**, **nós** — rotulados como específicos de cada solver.
3. Calcular um **gap recomputado** por uma fórmula única para os três, com a regra
   documentada (a definição do gap difere entre solvers).
4. Juntar tudo com as colunas de projeto e as medições de `runs.csv` numa tabela
   arrumada, uma linha por execução, e gravá-la em `data/processed/`.
5. Classificar cada execução numa categoria
   ([`../03-regras-comparacao.md`](../03-regras-comparacao.md)).

**Não objetivos**
- Não edita nem move nada em `raw/` nem `runs.csv` (brutos imutáveis).
- Não faz estatística, gráficos nem agregação — isso é o notebook.
- Não verifica a solução recomputando a cobertura (decisão D8: removido).
- Não decide D1–D4 — só produz a tabela que o notebook usa para decidir.

## 3. Evidência: os formatos reais (do piloto 2026-11-06)

Todos conferidos nos brutos de `data/runs/harness-20261106T175217` (scp41/scpa1,
ótimo) e `harness-20261106T180102` (scpnre1, limite de tempo).

### 3.1 Arquivo de solução — status e objetivo

**GLPK** (`--write`, igual em 4.60/4.65/5.0). Linha de comentário e, sobretudo, a
linha `s mip` legível por máquina: `s mip <rows> <cols> <status> <obj>`, em que
`<status>` é `o` (ótimo), `f` (viável sem prova) ou `n` (sem solução):
```
c Status:     INTEGER OPTIMAL
c Objective:  OBJ = 429 (MINimum)
s mip 200 1000 o 429           # ótimo: scp41
s mip 500 5000 f 34            # viável sem prova: scpnre1 (status 'f')
```

**CBC** (`-solution`, igual em 2.9.10/2.10.x). A **primeira linha** diz tudo:
```
Optimal - objective value 429.00000000          # ótimo
Stopped on time - objective value 29.00000000    # parou no limite, com incumbent
```
Outros prefixos possíveis de CBC (tratar explicitamente; confirmar no piloto se
aparecerem): `Infeasible`, `Integer infeasible`, `Stopped on ...`.

**HiGHS** (`--solution_file`, igual em 1.2.2/1.15.1). Bloco `Model status` + um
`Objective` na seção de solução primal:
```
Model status
Optimal                   # (ou "Time limit reached", "Infeasible")

# Primal solution values
Feasible
Objective 429
```

### 3.2 Do log (stdout / HiGHS.log) — limite dual, gap, nós

Só quando não há prova de ótimo (no ótimo, o dual = objetivo). Formatos **bem**
diferentes:

**CBC** stdout — o limite é a relaxação LP (`best possible`), **não** arredondado:
```
Cbc0010I After 700 nodes, 255 on tree, 29 best solution, best possible 21.379416 (41.75 seconds)
```
Pegar o **último** `best possible` e o número de `nodes`. (O gap que o CBC imprime
em `Gap:` é relativo ao limite, como fração — diferente de GLPK/HiGHS.)

**HiGHS** (stdout ou HiGHS.log) — bloco `Solving report`:
```
  Primal bound      29
  Dual bound        24
  Gap               17.24% (tolerance: 0.01%)
  Nodes             ...
```

**GLPK** stdout — última linha de progresso `mip = <incumbent> >= <dual> <gap>%`:
```
+  7016: mip =   3.400000000e+01 >=   2.200000000e+01  35.3% (221; 14)
```
Pegar o **último** par `(incumbent, dual)`. O 2.º número de `(221; 14)` é
"subproblemas removidos" (nós), específico do GLPK.

> **Diferença de definição do gap (importante, não normalizar errado).** Em
> scpnre1 os limites duais diferem porque os solvers reportam coisas diferentes:
> CBC dá a relaxação LP (21.379), GLPK arredonda para 22, HiGHS para 24. Por isso
> o parser **guarda o dual cru de cada um** e, separadamente, calcula um **gap
> recomputado** por uma fórmula única, para que a comparação use a mesma conta.

## 4. Desenho do módulo — `etapa2/src/pipeline/results.py`

Segue o estilo da casa (`.kiro/steering/code-style.md`): funções planas, passo a
passo, comentários do porquê, `log: Logger | None = None`.

### 4.1 Tipos

```python
from dataclasses import dataclass

# status normalizado, vindo do arquivo de solução + razão de término
# (03-regras-comparacao.md). Um e só um por execução.
STATUS_OPTIMAL = "optimal"                    # solver provou ótimo
STATUS_FEASIBLE_LIMIT = "feasible_limit"      # incumbente, parou no limite sem prova
STATUS_TIMEOUT_NO_SOLUTION = "timeout_no_solution"
STATUS_INFEASIBLE = "infeasible"
STATUS_ERROR = "error"                        # falha de execução/leitura/parser

@dataclass(frozen=True)
class SolverResult:
    """O que uma execução respondeu, lido da saída bruta. Objetivo e dual são
    None quando não existem (ex. sem solução)."""
    status: str
    objective: float | None          # incumbente, do arquivo de solução
    dual_bound: float | None          # do log, só quando não há prova
    solver_gap_raw: str | None        # o texto de gap que o solver imprimiu
    nodes: int | None                 # específico do solver (comparar só dentro)
    evidence: str                     # a linha que decidiu o status (auditoria)
```

### 4.2 Leitores por solver (puros, testáveis sem solver)

A função pública despacha por solver; cada leitor recebe os textos já lidos:

```python
def read_result(solver: str, solution_text: str, log_text: str,
                log: Logger | None = None) -> SolverResult:
    """Interpreta a saída bruta de UMA execução. Puro: recebe os textos, não
    toca em disco. Despacha para o leitor do solver; um solver desconhecido ou
    uma saída ilegível vira STATUS_ERROR com a evidência registrada."""
    log = log or NullLogger()
    if solver == "GLPK":
        result = _read_glpk(solution_text, log_text)
    elif solver == "CBC":
        result = _read_cbc(solution_text, log_text)
    elif solver == "HiGHS":
        result = _read_highs(solution_text, log_text)
    else:
        log.error("result.invalid", solver=solver, reason="unknown solver")
        return SolverResult(STATUS_ERROR, None, None, None, None,
                            evidence=f"unknown solver {solver!r}")
    log.info("result.read", solver=solver, status=result.status,
             objective=result.objective)
    return result
```

**GLPK** — a linha `s mip` decide o status; o objetivo vem dela; o dual do log:
```python
_GLPK_SMIP = re.compile(r"^s mip \d+ \d+ ([ofn]) (\S+)", re.MULTILINE)
_GLPK_PROGRESS = re.compile(r"mip =\s*([-\d.eE+]+)\s*>=\s*([-\d.eE+]+)")

def _read_glpk(solution_text, log_text):
    match = _GLPK_SMIP.search(solution_text)
    if match is None:
        return SolverResult(STATUS_ERROR, None, None, None, None,
                            evidence="no 's mip' line in GLPK solution")
    code, obj = match.group(1), float(match.group(2))

    # 'o' = ótimo provado, 'f' = viável sem prova, 'n' = sem solução.
    if code == "o":
        status, objective = STATUS_OPTIMAL, obj
    elif code == "f":
        status, objective = STATUS_FEASIBLE_LIMIT, obj
    else:
        return SolverResult(STATUS_TIMEOUT_NO_SOLUTION, None, None, None, None,
                            evidence=match.group(0))

    dual = None
    progress = _GLPK_PROGRESS.findall(log_text)   # pega o último par, se houver
    if progress:
        dual = float(progress[-1][1])
    return SolverResult(status, objective, dual, None, None, evidence=match.group(0))
```

**CBC** — a primeira linha do arquivo de solução:
```python
_CBC_FIRST = re.compile(r"^(Optimal|Stopped on time|Infeasible|Integer infeasible"
                        r"|Stopped on \w+)\b.*?objective value\s+([-\d.]+)?", re.I)
_CBC_BEST_POSSIBLE = re.compile(r"best possible\s+([-\d.]+)")
_CBC_NODES = re.compile(r"After (\d+) nodes")

def _read_cbc(solution_text, log_text):
    first = solution_text.splitlines()[0] if solution_text.strip() else ""
    head = first.lower()
    if head.startswith("optimal"):
        status = STATUS_OPTIMAL
    elif head.startswith("stopped on time"):
        status = STATUS_FEASIBLE_LIMIT        # tem incumbente, parou no limite
    elif "infeasible" in head:
        status = STATUS_INFEASIBLE
    else:
        return SolverResult(STATUS_ERROR, None, None, None, None,
                            evidence=first or "empty CBC solution")

    objective = _float_or_none_from(first)    # "... objective value 429.0"
    dual = None
    best = _CBC_BEST_POSSIBLE.findall(log_text)   # relaxação LP; último valor
    if best:
        dual = float(best[-1])
    nodes = _last_int(_CBC_NODES, log_text)
    return SolverResult(status, objective, dual, None, nodes, evidence=first)
```

**HiGHS** — bloco `Model status` + `Objective` na solução; dual/gap no log:
```python
_HIGHS_STATUS = re.compile(r"Model status\s*\n\s*(.+)")
_HIGHS_OBJ = re.compile(r"^Objective\s+([-\d.eE+]+)", re.MULTILINE)
_HIGHS_DUAL = re.compile(r"Dual bound\s+([-\d.eE+]+)")
_HIGHS_GAP = re.compile(r"Gap\s+([\d.]+%)")
_HIGHS_NODES = re.compile(r"^\s*Nodes\s+(\d+)", re.MULTILINE)

def _read_highs(solution_text, log_text):
    status_match = _HIGHS_STATUS.search(solution_text)
    model_status = status_match.group(1).strip().lower() if status_match else ""
    obj_match = _HIGHS_OBJ.search(solution_text)
    objective = float(obj_match.group(1)) if obj_match else None

    if model_status == "optimal":
        status = STATUS_OPTIMAL
    elif "time limit" in model_status:
        status = STATUS_FEASIBLE_LIMIT if objective is not None else STATUS_TIMEOUT_NO_SOLUTION
    elif "infeasible" in model_status:
        status = STATUS_INFEASIBLE
    else:
        return SolverResult(STATUS_ERROR, objective, None, None, None,
                            evidence=f"HiGHS model status {model_status!r}")

    dual = _float_or_none(_HIGHS_DUAL, log_text)
    gap_raw = _first_group(_HIGHS_GAP, log_text)
    nodes = _last_int(_HIGHS_NODES, log_text)
    return SolverResult(status, objective, dual, gap_raw, nodes,
                        evidence=f"Model status: {model_status}")
```

(Helpers `_float_or_none`, `_last_int`, `_first_group`, `_float_or_none_from`
ficam no fim do módulo, pequenos e planos.)

### 4.3 Gap recomputado — uma fórmula para os três

```python
def recomputed_gap(objective: float | None, dual_bound: float | None) -> float | None:
    """Gap relativo comum: (incumbente - dual) / |incumbente|, para minimização.
    None quando falta um dos dois. Os custos são inteiros, mas NÃO arredondamos o
    dual aqui — guardamos o dual cru de cada solver e aplicamos a mesma conta; a
    regra de ceil(dual) para custos inteiros, se usada, fica documentada no
    notebook (03-regras-comparacao.md), não escondida no parser."""
    if objective is None or dual_bound is None or objective == 0:
        return None
    return (objective - dual_bound) / abs(objective)
```

### 4.4 Montagem da tabela — lê o disco, junta com runs.csv

```python
RESULT_COLUMNS = DESIGN_COLUMNS + MEASUREMENT_COLUMNS + (
    "status", "objective", "dual_bound", "gap_recomputed", "solver_gap_raw",
    "nodes", "result_evidence",
)

def collect(run_dir: Path, log: Logger | None = None) -> list[dict]:
    """Lê runs.csv de uma campanha e, para cada linha, lê os brutos de
    raw/<run_id>/, interpreta o resultado e devolve a linha arrumada.
    Não altera nada em run_dir; só lê. Uma execução cujo bruto falte vira
    STATUS_ERROR, nunca é descartada em silêncio (P6)."""
    log = log or NullLogger()
    tidy = []
    for base in _read_runs_csv(run_dir / "runs.csv"):
        raw = run_dir / "raw" / base["run_id"]
        solution_text = _read_optional(raw / "solution")
        log_text = _read_optional(raw / "stdout.txt") + "\n" + _read_optional(raw / "HiGHS.log")
        result = read_result(base["solver"], solution_text, log_text, log=log)
        tidy.append(_merge(base, result))
    log.info("results.collected", run_dir=str(run_dir), rows=len(tidy))
    return tidy

def write_processed(run_dirs: list[Path], out_path: Path, log: Logger | None = None) -> None:
    """Junta uma ou mais campanhas numa tabela em data/processed/<conjunto>/results.csv.
    Registra a campanha de origem em cada linha (coluna 'source_run'), para
    rastrear a linha até o bruto."""
    ...
```

### 4.5 CLI + app Nix (consome, não altera, o pipeline)

```python
def main(argv=None) -> int:
    # --runs data/runs/harness-A,data/runs/harness-B   (uma ou mais campanhas)
    # --out  data/processed/pilot/results.csv
    ...
```
App `.#collect-results` no flake (como `.#make-design`/`.#harness`), `runtimeInputs
= [python3 git]` — **não precisa de nix** (só lê arquivos locais).

## 5. Categoria de resultado (03-regras-comparacao.md)

| Categoria | Regra (do que o parser lê) |
|---|---|
| `optimal` | GLPK `s mip ... o`; CBC `Optimal`; HiGHS `Model status Optimal` |
| `feasible_limit` | GLPK `f`; CBC `Stopped on time` com objetivo; HiGHS `Time limit reached` com objetivo |
| `timeout_no_solution` | limite atingido e nenhum objetivo na solução |
| `infeasible` | solver declara inviável (investigar: as instâncias são viáveis) |
| `error` | arquivo de solução ausente/ilegível, solver desconhecido, sem linha de status |

Um `external_timeout` do harness (watchdog) é ortogonal: vem de `runs.csv`
(`termination`), e combina com o status lido (ex. CBC morto pelo watchdog sem
gravar solução → `error` + `termination=external_timeout`).

## 6. Plano de testes (fixtures = brutos reais do piloto)

`etapa2/src/tests/test_results.py`, usando como fixtures os arquivos reais já
versionados em `data/runs/harness-2026110617*`:

| Teste | Fixture | Espera |
|---|---|---|
| GLPK ótimo | glpk-5_0 scp41 | `optimal`, obj 429 |
| GLPK viável sem prova | glpk-5_0 scpnre1 | `feasible_limit`, obj 34, dual 22 (do log) |
| CBC ótimo | cbc-2_10_13 scp41 | `optimal`, obj 429 |
| CBC parou no tempo | cbc-2_10_13 scpnre1 | `feasible_limit`, obj 29, dual 21.379 |
| HiGHS ótimo | highs-1_2_2 scp41 | `optimal`, obj 429 |
| HiGHS limite de tempo | highs-1_15_1 scpnre1 | `feasible_limit`, obj 29, dual 24, gap "17.24%" |
| gap recomputado | obj 29, dual 21.379 | ≈ 0.263 |
| solução ausente | diretório sem `solution` | `error`, nada descartado |
| solver desconhecido | "SCIP" | `error` |
| round-trip da tabela | uma campanha do piloto | nº de linhas == nº de linhas de runs.csv; toda coluna preenchida |

Os três formatos são **estáveis entre as versões estudadas** (confirmado:
4.60==5.0, 2.9.10==2.10.13, 1.2.2==1.15.1), então um fixture por formato cobre as
três versões daquele solver; ainda assim incluímos uma versão antiga e uma nova de
cada, para travar essa estabilidade contra regressões.

## 7. Modos de falha

| Situação | Efeito |
|---|---|
| Arquivo de solução ausente (CBC morto pelo watchdog) | `error` com evidência; execução continua na tabela |
| Formato de log muda numa versão futura | status/objetivo (da solução) não afetados; só dual/gap/nós (do log) podem faltar → None, registrado |
| Dual ausente | `gap_recomputed = None`; `dual_bound = None`; não inventa |
| Objetivo não bate com o ótimo publicado (scp41=429, scpa1=253) | o parser **não** valida isso; é conferência do notebook (guarda contra erro de pipeline) |

## 8. Ordem de implementação

1. `read_result` + os três leitores + helpers, com os testes da §6 (puro, sem I/O).
2. `recomputed_gap` + teste.
3. `collect` / `write_processed` + teste de round-trip sobre uma campanha do piloto.
4. `main` + app `.#collect-results`; gerar `data/processed/pilot/results.csv` das
   três campanhas do piloto.
5. Conferir à mão algumas linhas contra os brutos (auditoria), e seguir para o
   notebook (F4).

## 9. O que isto entrega dos critérios

- **RESULTS/DOE:** produz a tabela de respostas (status, objetivo, gap) que vira
  as figuras T1/F1–F7 e alimenta D1–D4.
- **REPRO/LITERAL:** processamento por código testado, brutos intactos, cada linha
  rastreável ao `raw/<run_id>/` de origem; nada manual.
- **DSBOX:** a tabela arrumada é a entrada direta de pandas/polars no notebook.
