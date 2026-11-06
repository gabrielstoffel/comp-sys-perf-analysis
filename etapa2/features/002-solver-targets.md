# Feature 002 — Alvos de solver: catálogo, preparação e verificação dos binários

| Campo | Valor |
|---|---|
| Data | 2026-11-05 |
| Estado | **proposta em revisão**; nada implementado; decisões abertas na §14 |
| Autor | Gabriel Stoffel, com assistente de IA (§17) |
| Depende de | [`001-instances-pipeline.md`](001-instances-pipeline.md) (log de eventos, convenções de `etapa2/src/`) |
| Usada por | 003 (projeto experimental: lista de alvos e fatores), 004 (harness: caminho do binário, comando por solver, identidade registrada em cada execução) |
| Critérios da Etapa 2 | REPRO (mesmos binários por hash em qualquer máquina; preparação registrada), BOAS (binário conferido antes de medir), DESC (ambiente e builds descritos a partir do catálogo), DIFF (falhas de build e de toolchain registradas) |

## 1. Resumo

O `flake.nix` já constrói dez binários de solver: seis com o `nixpkgs` atual (GCC 16) e quatro versões antigas com o compilador da época ([`../../specs/decisions/004-toolchain.md`](../../specs/decisions/004-toolchain.md)). Falta o resto da cadeia, que existia no código removido em `818cc7f` e tinha falhas:

1. um **catálogo único** dos alvos, lido pelo pipeline em Python **a partir do próprio `flake.nix`**, para que a lista de alvos não possa divergir entre Nix e Python;
2. um comando **`prepare-solvers`** que, para cada alvo, confere se a toolchain está no cache binário, constrói, cria a raiz de coleta de lixo, confere a versão pelo banner e **o compilador pelo binário**, e grava o registro **depois de cada alvo**, de modo que uma preparação interrompida continue sendo um registro completo do que foi feito;
3. verificações em `nix flake check` para os alvos atuais e um pacote separado para os alvos de época (que exigem acesso ao cache.nixos.org);
4. uma **interface** que o harness (004) usa para obter cada binário já conferido e registrar sua identidade em toda execução.

## 2. Contexto e problema

### 2.1 Estado atual (commit `fa94420`)

| O que existe | Onde |
|---|---|
| 10 alvos construídos pelo Nix, com versão conferida na avaliação (`requireVersion`) | `flake.nix`: `solvers` (6) e `eraSolvers` (4) |
| Fontes travadas por hash | `flake.lock`: 4 tarballs de solver, 4 bibliotecas COIN-OR de 2019, `nixpkgs` atual e 4 `nixpkgs` de época |
| Os 6 atuais em `nix flake check` (só build) | `checks = solvers // {…}` |
| Dois pacotes de referência fora do estudo | `cbc-2_10_12`, `highs-1_14_0` (`nixpkgs` sem alteração) |
| `gnu-time` | pacote para o harness medir RSS e CPU |
| Raízes de coleta de lixo antigas | `.nix-roots/` (ignorado pelo git), criadas pelo `prepare-solvers` removido |

| O que não existe mais (removido em `818cc7f`, consultável no commit `e01bfc4`) | Função |
|---|---|
| `scripts/solver_targets.py` | lista dos alvos em Python, padrões de banner, modelo de sonda |
| `scripts/prepare_solvers.py` | dry-run, build, raiz, verificação do banner, manifesto |
| `scripts/probe_solvers.py` + check `solver-probes` | sonda de versão em `nix flake check` |

### 2.2 Problemas encontrados com o desenho anterior

| # | Problema | Evidência |
|---|---|---|
| E1 | **Duas listas de alvos**, uma no `flake.nix` e outra em `solver_targets.py`; só o check `solver-probes` comparava as duas, e só para os seis atuais | código removido |
| E2 | **Manifesto escrito só no fim**: a preparação interrompida no i5 (HiGHS 1.2.2 de época, 2026-11-05 21:26) deixou logs por alvo mas nenhum `manifest.json`; os três builds concluídos não ficaram registrados como concluídos | [`data/runs/prepare-solvers-20261105T212613-0300/`](../../data/runs/prepare-solvers-20261105T212613-0300/) (sem `manifest.json`) |
| E3 | **Raízes desatualizadas**: nesta máquina, `.nix-roots/glpk-5_0` aponta para o GLPK 5.0 com patches (`58bsn553…`), anterior à correção 007, e não para o build atual (`zvy2kvax…`); nada avisa | `ls -l .nix-roots/` em 2026-11-05 |
| E4 | **A toolchain não é conferida no binário**: a decisão 004 afirma "GLPK 4.60 compilado com GCC 5.3.0", mas só o log de build mostra isso; o binário não é inspecionado | o ELF guarda a versão do compilador na seção `.comment` (`GCC: (GNU) 16.2.0` nos builds atuais) |
| E5 | **Builds pesados e memória pequena**: o i5 tem 3,9 GB; o HiGHS compila com 8 processos por padrão e pareceu travado aos 56 % | relato do autor; `environment.txt` do smoke de 18:13 (apagado) |
| E6 | **Banner ≠ versão**: HiGHS 1.2.2 se identifica como 1.2.1 ([`../../specs/fixes/003-highs-1.2.2-version-check.md`](../../specs/fixes/003-highs-1.2.2-version-check.md)); a regra precisa ficar explícita por alvo | correção 003 |
| E7 | **Opções de linha de comando por solver** espalhadas no harness (CBC sem `-threads`, HiGHS por arquivo de opções) | [`../../specs/fixes/005-cbc-threads-ignored.md`](../../specs/fixes/005-cbc-threads-ignored.md); `solve_command` removido |

## 3. Objetivos e não objetivos

**Objetivos**

1. Uma única fonte da lista de alvos e de seus atributos (solver, versão, toolchain, compilador esperado, executável, banner), lida por Nix e por Python.
2. Preparar uma máquina com um comando, sem compilar toolchains antigas por engano, deixando um registro completo mesmo se interrompido.
3. Conferir, antes de medir, que cada binário é o esperado: caminho do store, versão pelo banner, compilador pelo ELF, e que resolve um modelo mínimo.
4. Detectar e corrigir raízes desatualizadas.
5. Dar ao harness uma interface simples para obter um binário conferido e sua identidade.
6. Emitir eventos estruturados em todos os passos (P8).

**Não objetivos**

- Mudar como os solvers são compilados (regra 007, decisão 004): os caminhos do store devem continuar os mesmos.
- Executar instâncias do estudo ou medir tempos (004).
- Definir fatores e níveis do experimento (003); 002 só expõe a lista de alvos e seus atributos.
- Acrescentar versões de solver (ver §8.3 para como seria).

## 4. Requisitos comuns

Aplica P1–P10 de [`001-instances-pipeline.md` §4](001-instances-pipeline.md#4-requisitos-propostos-para-o-pipeline-em-código):

| Id | Como 002 atende |
|---|---|
| P1 | preparação e verificação por comando (`nix run .#prepare-solvers`); nada manual |
| P2 | fontes e `nixpkgs` travados em `flake.lock`; catálogo derivado do `flake.nix` |
| P3 | os builds são do Nix; o catálogo exportado é JSON determinístico |
| P4 | cada alvo é identificado por caminho do store (e `drvPath`); o registro da preparação e cada execução do harness gravam essa identidade |
| P5 | caminhos esperados dos alvos atuais conferidos por `nix flake check`; os de época, por pacote próprio |
| P6 | alvo com toolchain fora do cache, banner diferente, compilador diferente ou sonda falha → alvo marcado como falho; nada segue com substituto |
| P7 | sem dados brutos nesta funcionalidade |
| P8 | eventos por alvo e por passo (§7.7) |
| P9 | testes de unidade do catálogo, do parser de banner, do parser de `.comment`, do parser de dry-run e do registro incremental |
| P10 | o harness (004) só compara execuções feitas com o mesmo caminho do store para um alvo; 002 fornece a identidade |

## 5. Requisitos desta funcionalidade

| Id | Requisito | Critério de aceitação |
|---|---|---|
| R1 | Catálogo único de alvos no `flake.nix` | atributo `solverTargets` (JSON) com os 10 alvos e os campos da §7.1; o Python não tem lista própria |
| R2 | Catálogo legível pelo Python | `load_catalog()` lê `nix eval --json .#solverTargets` (ou o arquivo gerado, §14 D1) e valida os campos |
| R3 | Catálogo e pacotes coerentes | um check falha se um alvo do catálogo não tem pacote, ou vice-versa, ou se a versão difere |
| R4 | Seleção de alvos | `current`, `era`, `all`, por solver (`solver:GLPK`) ou lista de atributos; nome desconhecido é erro |
| R5 | Proteção de cache | antes de construir, `nix build --dry-run`; se houver derivações a construir além do solver e de downloads de fonte, o alvo é pulado com a lista registrada, salvo `--allow-toolchain-build` |
| R6 | Build com raiz | `nix build --out-link .nix-roots/<attr>`; caminho do store registrado |
| R7 | Raízes desatualizadas | antes de construir, comparar o destino de `.nix-roots/<attr>` com o `outPath` avaliado; diferença → evento `gc_root.stale` e a raiz é atualizada pelo build |
| R8 | Versão pelo banner | sonda mínima resolvida pelo binário; versão extraída pelo padrão do solver igual a `reported_version` do catálogo |
| R9 | Compilador pelo binário | versões em `GCC: (GNU) x.y.z` da seção `.comment` do executável (e das bibliotecas do solver no próprio output) incluem a versão esperada do catálogo; todas as encontradas são registradas (regra exata: §14 D4) |
| R10 | Sonda resolve corretamente | status ótimo e objetivo 1 no modelo de sonda (`min x1 + x2`, `x1 + x2 ≥ 1`, binárias) |
| R11 | Registro incremental | `data/runs/prepare-<stamp>/manifest.json` reescrito de forma atômica depois de cada alvo; interrupção deixa o manifesto com os alvos concluídos e o estado `interrupted` |
| R12 | Proveniência do registro | commit, árvore limpa (`git status` dos arquivos do instrumento), versão do Nix, hashes de `flake.nix` e `flake.lock`, opções do Nix (`cores`, `max-jobs`, `offline`), máquina |
| R13 | Eventos estruturados | catálogo da §7.7 em `events.jsonl` e stderr |
| R14 | `nix flake check` | check `solver-probes` para os 6 atuais (R8–R10) e `solver-catalog` (R3) |
| R15 | Alvos de época verificáveis à parte | pacote `.#era-probes` que roda R8–R10 nos 4 de época, fora do `nix flake check` |
| R16 | Interface para o harness | `resolve(attr) -> SolverBuild` com caminho conferido, executável e identidade (§7.9) |
| R17 | Builds pesados em pouca memória | opção `--cores N` repassada ao Nix e registrada (padrão: §14 D5) |
| R18 | Funciona com Nix sem root | variável `NIX` aceita um comando com prefixo (`scripts/nix-userns.sh nix`), como antes |

## 6. Visão geral

```
flake.nix
  solvers (6) + eraSolvers (4)  ──►  solverTargets (JSON: atributos de cada alvo)
        │                                   │
        │ nix build                         │ nix eval --json
        ▼                                   ▼
  /nix/store/<hash>-<solver>-<versão>   etapa2/src/pipeline/solvers.py
        ▲                                   │  load_catalog, select, probe, compiler_versions
        │                                   ▼
        │                 nix run .#prepare-solvers  (por alvo, em ordem)
        │                   1 avaliar outPath/drvPath
        │                   2 conferir raiz .nix-roots/<attr>   (gc_root.stale?)
        │                   3 dry-run: toolchain no cache?      (senão: skipped)
        └───────────────────4 nix build --out-link .nix-roots/<attr>
                            5 sonda: banner == reported_version, objetivo 1
                            6 ELF .comment: GCC esperado presente
                            7 manifest.json reescrito (atômico) + eventos
                                    │
              ┌─────────────────────┼──────────────────────────┐
              ▼                     ▼                          ▼
   data/runs/prepare-<stamp>/   nix flake check            harness (004)
   manifest.json, logs,         solver-catalog,            resolve(attr) → SolverBuild
   events.jsonl                 solver-probes (6)          grava identidade por execução
                                .#era-probes (4, à parte)
```

## 7. Desenho dos componentes

### 7.1 Catálogo de alvos (`flake.nix`: `solverTargets`)

Um atributo do flake, ao lado de `packages`, gerado a partir das mesmas expressões que constroem os pacotes:

```nix
solverTargets = {
  glpk-4_60 = {
    solver = "GLPK"; version = "4.60"; release_date = "2016-04-01";
    toolchain = "current"; nixpkgs = "13e53762c5af"; compiler = "16.2.0";
    executable = "glpsol"; reported_version = "4.60";
    out_path = solvers.glpk-4_60.outPath;   # avaliado, não construído
  };
  glpk-4_60-era = { …; toolchain = "nixos-16.03"; nixpkgs = "dda40aa8d18c"; compiler = "5.3.0"; … };
  …
};
```

| Campo | Tipo | Origem | Uso |
|---|---|---|---|
| `attr` (chave) | texto | nome do pacote | identificação em todo o pipeline |
| `solver` | `GLPK` \| `CBC` \| `HiGHS` | catálogo | comando, banner, agrupamento |
| `version` | texto | `package.version` (conferido por `requireVersion`) | fator do estudo |
| `release_date` | data ISO | catálogo (fonte: `Last-Modified` do tarball GNU; data do commit da tag no GitHub) | eixo temporal; regra de época (decisão 004) |
| `toolchain` | `current` \| `nixos-AA.MM` | catálogo | fator do estudo (compilador) |
| `nixpkgs` | 12 caracteres do commit | `flake.lock` | proveniência |
| `compiler` | versão do GCC | `stdenv.cc.cc.version` da toolchain usada, avaliado | R9 |
| `executable` | `glpsol` \| `cbc` \| `highs` | catálogo | caminho `<out>/bin/<executable>` |
| `reported_version` | texto | catálogo; igual a `version`, exceto HiGHS 1.2.2 → `1.2.1` (correção 003) | R8 |
| `out_path` | caminho do store | `outPath` avaliado | R7, R3, identidade esperada |

`compiler` e `out_path` são **avaliados**, não escritos à mão: mudar o `nixpkgs` atualiza os dois automaticamente. `release_date` e `reported_version` são os únicos campos escritos à mão, cada um com a fonte em comentário.

Os pacotes de referência `cbc-2_10_12` e `highs-1_14_0` não são alvos do estudo e ficam fora do catálogo (manter ou remover: §14 D6). `gnu-time` e `instances` também ficam fora.

### 7.2 Módulo Python (`etapa2/src/pipeline/solvers.py`)

```python
@dataclass(frozen=True)
class SolverTarget:          # uma entrada do catálogo, validada
    attr: str; solver: str; version: str; release_date: date
    toolchain: str; nixpkgs: str; compiler: str
    executable: str; reported_version: str; out_path: Path

def load_catalog(nix: NixCommand, events: EventLog) -> dict[str, SolverTarget]
def select_targets(catalog, spec: str) -> list[SolverTarget]          # R4
def banner_version(solver: str, text: str) -> str | None              # R8
def probe(target, binary: Path, events) -> ProbeResult                # R8, R10
def compiler_versions(elf_files: list[Path]) -> dict[Path, list[str]] # R9
def resolve(attr: str, nix: NixCommand, events) -> SolverBuild        # R16 (§7.9)
```

**Validação do catálogo:** campos obrigatórios presentes e com o tipo certo; `solver` conhecido; `attr` termina em `-era` se e só se `toolchain != "current"`; `out_path` sob `/nix/store/`; `release_date` válida; nenhum `version` repetido para o mesmo `(solver, toolchain)`. Erro → `CatalogError` com o atributo e o campo.

**Seleção (R4):** `current` (os 6 de toolchain atual), `era` (os 4 de época), `all` (10), `solver:<nome>` (todas as builds de um solver), ou lista separada por vírgulas de atributos, preservando a ordem dada. Repetições removidas; nome desconhecido → erro com a lista de válidos.

### 7.3 Sonda de versão (R8, R10)

Modelo mínimo, igual ao anterior, que todos os solvers leem:

```
NAME PROBE
ROWS
 N OBJ
 G C1
COLUMNS
 MARKER MARKER INTORG
 X1 OBJ 1 C1 1
 X2 OBJ 1 C1 1
 MARKER MARKER INTEND
RHS
 RHS C1 1
BOUNDS
 BV BND X1
 BV BND X2
ENDATA
```

Executado num diretório temporário, com limite de 60 s:

| Solver | Comando | Banner observado | Padrão |
|---|---|---|---|
| GLPK | `glpsol --freemps probe.mps -w probe.sol` | `GLPSOL: GLPK LP/MIP Solver, v4.60` / `GLPSOL--GLPK LP/MIP Solver 5.0` | `GLPK LP/MIP Solver,?\s+v?(\d+\.\d+(?:\.\d+)?)` |
| CBC | `cbc probe.mps -solve -quit` | `Version: 2.9.10` | `Version:\s*(\d+\.\d+(?:\.\d+)?)` |
| HiGHS | `highs --solution_file probe.sol probe.mps` | `Running HiGHS 1.2.1 [date: …]` / `Running HiGHS 1.15.1 (git hash: n/a)` | `(?:Running HiGHS\|HiGHS version)\s+(\d+\.\d+\.\d+)` |

Resultado (`ProbeResult`): código de saída, versão encontrada, objetivo lido da saída, `ok`, e o texto completo da saída (gravado como `<attr>.probe.txt`). A sonda passa se a versão encontrada é `reported_version` e o objetivo é 1. O comando de HiGHS roda com o diretório temporário como diretório de trabalho, para que o `Highs.log` padrão não vá para o checkout.

A leitura do objetivo da sonda usa um padrão simples por solver (`Objective:  obj = 1` no GLPK, `Objective value: 1` no CBC, `Objective value : 1` no HiGHS). O parser completo de status e solução é do harness (004), não desta funcionalidade.

### 7.4 Compilador pelo binário (R9)

O GCC grava `GCC: (GNU) <versão>` na seção ELF `.comment` de cada objeto que compila; o ligador junta as strings. Proposta:

- arquivos inspecionados: `<out>/bin/<executable>` e `<out>/lib/*.so*` do próprio output (CBC 2.9.10 carrega as bibliotecas COIN-OR do próprio output; HiGHS tem `libhighs.so`);
- leitura: parser próprio da seção `.comment` (cabeçalho ELF64, tabela de seções), sem depender de `readelf`; alternativa: `readelf -p .comment` do `binutils` fixado (§14 D3);
- registro: todas as versões encontradas por arquivo;
- aprovação: a versão `compiler` do catálogo aparece em todos os arquivos inspecionados (regra exata: §14 D4, porque objetos de inicialização da glibc podem trazer outra versão).

Valores conhecidos: os seis atuais trazem só `GCC: (GNU) 16.2.0` (conferido em 2026-11-05 em `glpk-4_60`, `highs-1_15_1`). Os de época ainda não foram inspecionados (construídos só no i5).

### 7.5 Comando `prepare-solvers`

`nix run .#prepare-solvers -- [opções]`, executado da raiz do checkout. Opções:

| Opção | Efeito |
|---|---|
| `--targets SPEC` | seleção (§7.2); padrão `all` (§14 D2) |
| `--allow-toolchain-build` | constrói mesmo com toolchain fora do cache |
| `--cores N` | repassa `--option cores N` ao Nix e registra |
| `--offline` | `--offline` no Nix: só o que já está no store |
| `--rebuild` | `--rebuild` no Nix: reconstrói e compara (verificação de reprodutibilidade, não de rotina) |
| `--out-dir DIR` | diretório do registro; padrão `data/runs/prepare-<stamp>` |
| `--no-timestamps` | eventos sem `data.timestamp` |

Passos, **um alvo por vez**, na ordem da seleção:

1. **Avaliar** `outPath` e `drvPath` do pacote (`nix eval`); comparar `outPath` com o `out_path` do catálogo (iguais por construção; diferença indica erro no flake).
2. **Conferir a raiz**: se `.nix-roots/<attr>` existe e aponta para outro caminho → `gc_root.stale` (antigo, novo). O build do passo 4 atualiza a raiz.
3. **Dry-run** (`nix build --dry-run .#<attr>`): listar derivações a construir; ignorar o próprio solver e downloads de fonte (`*-source.drv`, `*.tar.*.drv`, `*.tgz.drv`). Se sobrar alguma → `toolchain.not_cached` com a lista; alvo `skipped` (salvo `--allow-toolchain-build`). Se o caminho já está no store, o dry-run não lista nada e o build é imediato.
4. **Build**: `nix build --no-update-lock-file --print-build-logs --print-out-paths --out-link .nix-roots/<attr> .#<attr>`, saída para `<attr>.build.log` e para o terminal. Código de saída ≠ 0 → `failed`.
5. **Sonda** (§7.3) → `<attr>.probe.txt`.
6. **Compilador** (§7.4).
7. **Registrar**: atualizar a entrada do alvo e reescrever `manifest.json` (escrita em arquivo temporário + `os.replace`, atômica).

Ctrl+C: o processo do Nix recebe o sinal; o alvo em andamento fica `interrupted`; o manifesto é reescrito com `status: interrupted` e o comando sai com 130. Alvos já concluídos continuam `ready` no registro.

Código de saída: 0 se todos os alvos selecionados ficaram `ready`; 1 se algum ficou `skipped`, `failed` ou `mismatch`; 2 para erro de uso ou de catálogo; 130 para interrupção.

### 7.6 Registro da preparação (`data/runs/prepare-<stamp>/`)

| Arquivo | Conteúdo |
|---|---|
| `manifest.json` | §7.6.1; reescrito depois de cada alvo |
| `events.jsonl` | eventos da §7.7 |
| `<attr>.dry-run.log` | comando e saída do dry-run |
| `<attr>.build.log` | comando, saída do build, código de saída |
| `<attr>.probe.txt` | saída completa da sonda |

#### 7.6.1 `manifest.json`

```json
{
  "format_version": 1,
  "purpose": "prepare and verify solver binaries; no benchmark measurements",
  "status": "running | completed | interrupted",
  "started": "2026-11-06T10:00:00.000-03:00",
  "updated": "…",
  "selection": "all",
  "options": {"allow_toolchain_build": false, "cores": 2, "offline": false, "rebuild": false},
  "provenance": {
    "commit": "…", "instrument_clean": true, "changed_instrument_files": [],
    "flake_nix_sha256": "…", "flake_lock_sha256": "…",
    "nix_version": "nix (Nix) 2.35.4", "nix_command": ["nix", "…"],
    "host": {"hostname": "…", "kernel": "…", "cpu_model": "…", "mem_total_kib": 3899416}
  },
  "targets": [
    {
      "attr": "glpk-4_60-era", "solver": "GLPK", "version": "4.60", "toolchain": "nixos-16.03",
      "expected_out_path": "/nix/store/zcy03zvy…-glpk-4.60", "drv_path": "…",
      "status": "ready | skipped | failed | mismatch | interrupted | pending",
      "gc_root": ".nix-roots/glpk-4_60-era", "gc_root_was_stale": false,
      "toolchain_derivations_to_build": [],
      "build_exit_code": 0, "build_seconds": 412.3,
      "probe": {"ok": true, "banner_version": "4.60", "objective": 1.0, "exit_code": 0},
      "compiler": {"expected": "5.3.0", "found": {"bin/glpsol": ["5.3.0"]}, "ok": true},
      "logs": {"dry_run": "glpk-4_60-era.dry-run.log", "build": "…", "probe": "…"}
    }
  ]
}
```

Todos os alvos selecionados aparecem desde o início com `status: pending`, para que o registro mostre também o que não chegou a ser tentado.

`mismatch` = construído, mas banner, objetivo da sonda ou compilador diferem do catálogo.

#### 7.6.2 Índice

Cada preparação ganha uma linha em `data/runs/README.md` (recriado: o anterior foi apagado em `2b45414`), com data, máquina, commit, seleção, resultado e para que serve. A linha é escrita à mão no commit do registro, como antes; gerar a linha por código: §14 D8.

### 7.7 Eventos

| `event_kind` | Quando | Campos de `data` |
|---|---|---|
| `load_catalog.started` / `.finished` / `.failed` | leitura do catálogo | `source`; `targets` (finished) |
| `prepare_solvers.started` / `.finished` / `.failed` | comando inteiro | `selection`, `options`, `out_dir`; `ready`, `skipped`, `failed`, `mismatch` (finished) |
| `prepare_target.started` / `.finished` / `.failed` | cada alvo | `attr`, `solver`, `version`, `toolchain`; `status`, `store_path` (finished) |
| `gc_root.stale` | passo 2 | `attr`, `points_to`, `expected` |
| `toolchain.not_cached` | passo 3 | `attr`, `derivations` |
| `toolchain.cached` | passo 3 | `attr`, `paths_to_fetch` |
| `build_solver.started` / `.finished` / `.failed` | passo 4 | `attr`, `drv_path`; `store_path`, `exit_code` |
| `probe.finished` | passo 5 | `attr`, `banner_version`, `expected_version`, `objective`, `ok` |
| `compiler.checked` | passo 6 | `attr`, `expected`, `found`, `ok` |
| `manifest.written` | passo 7 | `path`, `status` |
| `prepare_solvers.interrupted` | Ctrl+C | `attr` em andamento |

### 7.8 Checks do Nix

| Check / pacote | Em `nix flake check` | O que faz |
|---|---|---|
| `solver-catalog` | sim | para cada alvo do catálogo existe pacote e vice-versa; `version` igual; `executable` existe no pacote (para os 6 atuais, já construídos pelo check) |
| `solver-probes` | sim | sonda (R8, R10) e compilador (R9) nos 6 atuais, com o mesmo `pipeline.solvers` |
| os 6 builds atuais | sim (já existe) | build |
| `.#era-probes` | **não** | mesma verificação nos 4 de época; `nix build .#era-probes` numa máquina que alcança o cache.nixos.org |

Os checks rodam o código de `etapa2/src` dentro do sandbox, sem rede, como `pipeline-tests`.

### 7.9 Interface para o harness (R16)

```python
@dataclass(frozen=True)
class SolverBuild:
    target: SolverTarget
    store_path: Path         # resolvido agora
    executable: Path         # store_path / "bin" / target.executable
    banner_version: str      # da sonda executada agora

def resolve(attr, nix, events) -> SolverBuild
```

`resolve` faz os passos 1, 4 (com `--no-link`; já em cache depois da preparação, leva menos de 1 s), 5 e 6 para um alvo e recusa (`SolverBuildError`) se algo diferir. O harness chama `resolve` para cada alvo do projeto antes da primeira execução e grava, por execução: `attr`, `store_path`, `drv_path`, `banner_version`, `compiler` encontrado, `toolchain`, `nixpkgs`. Regra de comparabilidade de 004: duas execuções do mesmo alvo só entram na mesma análise com o mesmo `store_path` (análogo a `require_same_models`).

A montagem do **comando de resolução** de cada solver (opções de tempo, semente, uma thread, arquivo de solução; correções 004 e 005) fica em 004, que é quem conhece instâncias e limites. 002 só garante o binário.

### 7.10 Nix sem root e memória pequena

- `NIX` (variável de ambiente) é dividida com `shlex` e usada como prefixo de todo comando Nix, como antes (`NIX="scripts/nix-userns.sh nix"`). O próprio `nix-userns.sh` e o `bootstrap-nix-userns.sh` voltam do commit `e01bfc4` para `scripts/` (§14 D7), sem mudança.
- `--cores N` limita os processos de compilação de cada build. No i5 (8 CPUs lógicas, 3,9 GB), recomendação inicial: `--cores 2` para os alvos de época, que compilam do zero; os atuais já estão no store. Valor efetivo de `cores` e `max-jobs` registrado no manifesto (`nix config show`).

## 8. Fluxos de trabalho

### 8.1 Preparar uma máquina

```sh
git clone … && cd … && git checkout <commit>
nix flake check                                # 6 atuais: build, catálogo, sonda, compilador
nix run .#prepare-solvers -- --targets all --cores 2
#   → data/runs/prepare-<stamp>/ ; commitar com uma linha no índice
nix build .#era-probes                         # opcional: mesma verificação nos 4 de época
```

### 8.2 Preparação interrompida

Rodar o mesmo comando de novo. Os alvos já no store passam em segundos (dry-run vazio, build imediato); o novo registro mostra todos `ready`. O registro interrompido continua válido como evidência do que foi feito até a interrupção.

### 8.3 Acrescentar uma versão de solver

1. Fonte travada como `inputs.<solver>-<versão>-src` no `flake.nix`; derivação seguindo a regra 007 (e, se antiga, a de época, decisão 004).
2. Entrada no `solverTargets` com `release_date` e `reported_version` e suas fontes.
3. `nix flake check` (catálogo e sonda) e `prepare-solvers --targets <attr>`.
4. Registrar em `specs/decisions/` por que a versão entra.

### 8.4 Atualizar o `nixpkgs` atual

Muda `out_path` e possivelmente `compiler` dos 6 atuais. O catálogo se atualiza sozinho; `prepare-solvers` reconstrói; o harness não compara execuções com `store_path` diferentes. Exige decisão registrada, porque muda o fator "toolchain atual".

## 9. Alternativas consideradas

| Tema | Alternativa | Avaliação |
|---|---|---|
| Fonte da lista de alvos | lista em Python, conferida contra o flake por um check (desenho anterior) | duas fontes; o check só cobria os 6 atuais (E1) |
| | arquivo `targets.json` commitado, lido pelo Nix e pelo Python | uma fonte, mas `out_path` e `compiler` teriam de ser escritos à mão ou gerados e commitados |
| | **atributo `solverTargets` no flake, lido por `nix eval --json`** (proposta) | uma fonte; campos derivados avaliados; custo: o Python precisa do Nix para ler o catálogo (aceitável: os binários também precisam) |
| Registro | manifesto no fim (anterior) | perde o registro numa interrupção (E2) |
| | **reescrita atômica após cada alvo** (proposta) | registro sempre consistente; custo desprezível |
| | log de eventos como único registro | completo, mas exige reconstruir o estado; o manifesto é o resumo legível |
| Compilador | confiar no log de build | o log não fica junto do binário e não é conferido (E4) |
| | **seção `.comment` do ELF** (proposta) | evidência no próprio binário; independente do log |
| Época em `nix flake check` | incluir | quebra `nix flake check` em máquinas sem acesso ao cache.nixos.org (esta máquina usa o espelho TUNA, que não guarda caminhos antigos) |
| | **pacote `.#era-probes` à parte** (proposta) | verificação disponível sem tornar o check dependente da rede |

## 10. Migração e compatibilidade

- Os 10 caminhos do store não mudam: só se acrescentam atributos (`solverTargets`, checks, `era-probes`, app). Conferência: `nix eval` dos 10 `outPath` antes e depois.
- `.nix-roots/` existentes são reaproveitados; as desatualizadas (como `glpk-5_0` → `58bsn553…` nesta máquina) são detectadas (R7) e atualizadas pelo build.
- Os registros `prepare-solvers-20261105T212613-0300` e `-215502-0300` (formato anterior) ficam como estão; o formato novo tem `format_version: 1`.
- O app `prepare-solvers` volta com o mesmo nome, outro código; o anterior está no commit `e01bfc4`.

## 11. Modos de falha

| Situação | Onde é detectada | Efeito |
|---|---|---|
| Alvo no catálogo sem pacote, ou o contrário | `solver-catalog`; `load_catalog` | check falha; comando sai com 2 |
| Campo do catálogo ausente ou inválido | `load_catalog` | `CatalogError` com atributo e campo |
| Toolchain antiga fora do cache | dry-run | alvo `skipped`, lista registrada; nenhum GCC compilado do zero |
| Build falha | passo 4 | alvo `failed`, log guardado; segue para o próximo alvo |
| Build lento ou sem memória | operador (Ctrl+C) | alvo `interrupted`, manifesto consistente; rodar de novo com `--cores` menor |
| Raiz aponta para build antigo | passo 2 | `gc_root.stale`; raiz atualizada |
| Banner diferente de `reported_version` | sonda | alvo `mismatch` |
| Sonda não resolve ou objetivo ≠ 1 | sonda | alvo `mismatch` |
| Binário compilado por outro GCC | `.comment` | alvo `mismatch` |
| Caminho resolvido pelo harness ≠ preparado | `resolve` (004) | execução recusada |
| `.comment` removida (binário com `strip` completo) | `.comment` | `compiler.found` vazio → `mismatch` (regra §14 D4) |

## 12. Plano de verificação

| Verificação | Critério |
|---|---|
| Catálogo | os 10 alvos com todos os campos; `compiler` = 16.2.0 nos atuais e 5.3.0 / 9.3.0 / 7.3.0 / 10.3.0 nos de época; `out_path` igual ao `nix eval` |
| Validação do catálogo | testes com entradas sem campo, com tipo errado, `-era` com `toolchain = current`, solver desconhecido |
| Seleção | `current`, `era`, `all`, `solver:CBC`, lista; ordem preservada; nome desconhecido |
| Banner | os cinco formatos observados (GLPK 4.60 e 5.0, CBC, HiGHS 1.2 e 1.15) e textos sem banner |
| `.comment` | ELF de teste gerado no teste ou um binário real do store; arquivo sem a seção; arquivo não ELF |
| Dry-run | saídas com só o solver, com fonte, com toolchain a construir, vazias |
| Registro incremental | manifesto válido depois de cada alvo simulado; interrupção simulada deixa `interrupted` e os concluídos `ready` |
| `nix flake check` | passa com `solver-catalog` e `solver-probes`; falha com um `reported_version` alterado (teste negativo manual) |
| Caminhos do store | os 10 iguais antes e depois |
| Ponta a ponta (dev) | `prepare-solvers --targets current` passa; `--targets era` marca os 4 como `skipped` (espelho sem toolchains antigas), sem compilar nada |
| Ponta a ponta (i5) | `prepare-solvers --targets all --cores 2` com os 10 `ready`; `nix build .#era-probes` passa; compilador dos de época confirmado no ELF |

## 13. Tarefas propostas

Uma por vez, com revisão antes da seguinte (como em 001).

| # | Tarefa | Requisitos | Pronto quando |
|---|---|---|---|
| T1 | `solverTargets` no `flake.nix` e check `solver-catalog` | R1, R3 | `nix eval --json .#solverTargets` lista os 10 com os campos; check passa; caminhos do store inalterados |
| T2 | `pipeline/solvers.py`: `SolverTarget`, `load_catalog`, validação, `select_targets` | R2, R4 | testes de validação e seleção passam |
| T3 | Sonda e banner | R8, R10 | testes com os cinco banners; sonda real nos 6 atuais nesta máquina |
| T4 | Compilador pela seção `.comment` | R9 | testes com ELF real e casos inválidos; 16.2.0 nos 6 atuais |
| T5 | Check `solver-probes` e pacote `.#era-probes` | R14, R15 | `nix flake check` passa; teste negativo falha |
| T6 | Comando `prepare-solvers`: dry-run, raiz, build, registro incremental, eventos, app no flake; `scripts/nix-userns.sh` de volta | R5–R7, R11–R13, R17, R18 | testes do registro e do dry-run; ponta a ponta nesta máquina (`current` ready, `era` skipped) |
| T7 | `resolve()` para o harness | R16 | testes; resolve os 6 atuais nesta máquina |
| T8 | No i5: `prepare-solvers --targets all`, `era-probes`, registro e índice `data/runs/README.md` | todos | 10 `ready`, registro commitado e indexado |

## 14. Decisões para revisão

| # | Questão | Proposta | Alternativas |
|---|---|---|---|
| D1 | Como o Python lê o catálogo | `nix eval --json .#solverTargets` a cada uso | gerar `etapa2/src/catalog.json` por um comando e commitar (lê sem Nix, mas é cópia que pode divergir) |
| D2 | Seleção padrão de `prepare-solvers` | `all` (10) | `current` (6), como antes; `era` só quando pedido |
| D3 | Ler `.comment` | parser próprio (ELF64, ~40 linhas, sem dependência) | `readelf -p .comment` do `binutils` fixado no `nixpkgs` |
| D4 | Regra do compilador | aprovado se a versão esperada aparece em **todos** os arquivos inspecionados; outras versões presentes são registradas, não reprovam | exigir que **só** a versão esperada apareça (pode reprovar por objetos da glibc compilados por outro GCC); só no executável |
| D5 | `--cores` padrão | sem padrão (vale a configuração do Nix da máquina); recomendação documentada de `--cores 2` no i5 | padrão 2 sempre; padrão = metade dos núcleos |
| D6 | Pacotes `cbc-2_10_12` e `highs-1_14_0` | remover do flake (não são alvos; vieram do inventário inicial) | manter como referência fora do catálogo |
| D7 | `nix-userns.sh` e `bootstrap-nix-userns.sh` | restaurar de `e01bfc4` em `scripts/`, sem mudança | reescrever em `etapa2/src/`; documentar só o procedimento |
| D8 | Linha do índice `data/runs/README.md` | escrita à mão no commit do registro | gerada pelo comando (sugestão impressa no fim) |
| D9 | Nome do comando | `prepare-solvers` | `prepare-targets`, `solvers prepare` |
| D10 | Diretório do registro | `data/runs/prepare-<stamp>/` | `data/builds/<stamp>/`, separado das execuções de medição |

## 15. Limitações

- A conferência do compilador pela `.comment` mostra qual GCC compilou os objetos, não flags nem a glibc; as flags ficam no log de build e na derivação (`nix derivation show`).
- O catálogo depende do Nix para ser lido (D1).
- Os alvos de época dependem de o cache.nixos.org manter as toolchains de 2016–2022. Depois de construídos, ficam protegidos pelas raízes em `.nix-roots/` na máquina onde foram construídos; uma máquina nova pode não conseguir reconstruí-los se o cache remover esses caminhos.
- A sonda confere versão e uma resolução trivial; não substitui o smoke test do harness com as instâncias do estudo.
- `release_date` é escrita à mão, com fonte registrada.

## 16. Arquivos afetados

| Arquivo | Mudança |
|---|---|
| `flake.nix` | `solverTargets`; checks `solver-catalog` e `solver-probes`; pacote `era-probes`; app `prepare-solvers`; remoção de `cbc-2_10_12` e `highs-1_14_0` (D6) |
| `etapa2/src/pipeline/solvers.py` | novo: catálogo, seleção, sonda, compilador, `resolve` |
| `etapa2/src/pipeline/prepare_solvers.py` | novo: comando |
| `etapa2/src/tests/test_solvers.py`, `test_prepare_solvers.py` | novos |
| `scripts/nix-userns.sh`, `scripts/bootstrap-nix-userns.sh` | restaurados (D7) |
| `data/runs/README.md` | recriado como índice |
| `README.md`, `specs/decisions/004-toolchain.md` | comandos de preparação; referência ao catálogo |

## 17. Uso de IA

Documento redigido com um assistente de IA (Kiro), em interação passo a passo, a partir do `flake.nix` atual, do código removido (commit `e01bfc4`), dos registros de compilação do i5 e das correções 003, 005 e 007. A proposta será revisada e iterada pelo autor antes de qualquer implementação.
