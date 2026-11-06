# Como executar o smoke test

> **Obsoleto desde 2026-11-05 (commit `818cc7f`).** O código descrito aqui (`scripts/`, `tests/`, `nix run .#smoke-test`, `nix run .#prepare-solvers`) foi removido; o pipeline está sendo reconstruído em [`../etapa2/src/`](../etapa2/src/) a partir das funcionalidades em [`../etapa2/features/`](../etapa2/features/README.md). Este documento fica como registro.

O smoke test executa uma vez cada célula solver × versão × instância (6 × 3 = 18) e confere build, versão, leitura do MPS, status, objetivo, verificação da solução e métricas. Ele valida o instrumento e não produz resultados comparativos ([`process.md`](process.md#3-smoke-test)).

Os comandos são os mesmos em qualquer máquina **Linux x86_64**. Os solvers, o Python, o GNU time e o git usados pelo harness vêm do `nixpkgs` travado em `flake.lock`, não do sistema. A máquina só precisa fornecer Nix e, para conferir a versão, o checkout do projeto.

## 1. Pré-requisito: Nix

Escolha **um** dos casos.

**A. Nix já instalado** (multiusuário ou monousuário). Use `nix` diretamente nos passos abaixo. Se flakes não estiverem habilitados no `nix.conf`, acrescente `--extra-experimental-features 'nix-command flakes'` logo após `nix`.

**B. Sem Nix e sem root.** Requer `bwrap` (bubblewrap) e user namespaces sem privilégio (`unshare --user --map-root-user true` deve funcionar). Configure uma vez:

```sh
scripts/bootstrap-nix-userns.sh
```

O script baixa Nix 2.35.4 de `releases.nixos.org`, confere o SHA-256 fixado no script e cria o store em `~/.nixroot/nix`. Depois, prefixe todo comando Nix com `scripts/nix-userns.sh`. O wrapper já habilita flakes.

**Rede restrita.** Se `cache.nixos.org` não responder, configure um espelho **só nessa máquina**, em `~/.config/nix/nix.conf`, sem alterar o repositório. Exemplo usado na máquina de desenvolvimento:

```
substituters = https://mirrors.tuna.tsinghua.edu.cn/nix-channels/store
trusted-public-keys = cache.nixos.org-1:6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY=
```

A chave continua sendo a oficial da NixOS, então o espelho não pode introduzir binários diferentes. Para um único comando, `NIX_SUBSTITUTER=<url>` tem o mesmo efeito no caso B. No caso A multiusuário, alterar substituters exige que o usuário esteja em `trusted-users`.

## 2. Preparar os solvers (uma vez por máquina)

Na raiz do checkout:

```sh
nix run .#prepare-solvers                       # caso A
scripts/nix-userns.sh nix run .#prepare-solvers # caso B
```

Constrói ou baixa os seis alvos, confere o banner de versão de cada um e cria raízes em `.nix-roots/` contra coleta de lixo. Na primeira vez, compila GLPK 4.60, CBC 2.9.10, CBC 2.10.13, HiGHS 1.2.2 e HiGHS 1.15.1, o que leva vários minutos. Depois, reutiliza o store. Grava um registro em `data/runs/prepare-solvers-<data>/`; use `-- --out-dir <dir>` para gravá-lo em outro lugar. Termina com código 0 e a linha `All six solver binaries are ready.`

O mesmo commit deve produzir os **mesmos caminhos** `/nix/store/...` em qualquer máquina. Compare com os do registro da máquina de referência:

| Alvo | Caminho esperado |
|---|---|
| GLPK 4.60 | `/nix/store/1gvmjaz03cnd9y39bhf1fhmp4zdvfy90-glpk-4.60` |
| GLPK 5.0 | `/nix/store/zvy2kvaxj9f76dpfwfhbf3g326r2y0ar-glpk-5.0` |
| CBC 2.9.10 | `/nix/store/wg64qd90zycf4wws7qj80xi6sz4vbka2-cbc-2.9.10` |
| CBC 2.10.13 | `/nix/store/c7qwvkr3l6v1wi21mqgzvygk4pym03gm-cbc-2.10.13` |
| HiGHS 1.2.2 | `/nix/store/cl0jjfmd13wc94askd5y22lk3imc3bav-highs-1.2.2` |
| HiGHS 1.15.1 | `/nix/store/dxxqgvn4gxsl35kjgsqh0gks7f6lg117-highs-1.15.1` |

Um caminho diferente indica derivação diferente (outro `flake.lock`, `flake.nix` alterado ou outra arquitetura) e precisa ser investigado antes de medir.

Para conferir tudo de uma vez, sem medir:

```sh
nix flake check                                 # caso A
scripts/nix-userns.sh nix flake check           # caso B
```

Constrói os seis solvers, roda os testes do harness no sandbox e confere o banner de cada binário ([`features/004-flake-checks.md`](features/004-flake-checks.md)). Termina com código 0 se o ambiente está correto. A primeira vez pode levar bem mais que o `prepare-solvers`, porque também baixa ou compila o ambiente de análise.

## 3. Executar o smoke test

```sh
nix run .#smoke-test                            # caso A
scripts/nix-userns.sh nix run .#smoke-test      # caso B
```

Leva cerca de 7 minutos com o limite padrão de 60 s, pois as 6 células de `scpnre1` atingem o limite. Variáveis opcionais (prefixar o comando, por exemplo `SMOKE_TIME_LIMIT_SECONDS=5 nix run .#smoke-test`):

| Variável | Padrão | Efeito |
|---|---|---|
| `SMOKE_TIME_LIMIT_SECONDS` | `60` | limite do solver; o watchdog mata o processo em limite + 10 s |
| `SMOKE_SEED` | `20261105` | semente da ordem aleatória das execuções |
| `SMOKE_SOLVER_SEED` | não definido | semente de CBC e HiGHS; sem ela, cada solver usa a sua padrão |
| `SMOKE_OUT_DIR` | `data/runs/smoke-<data>` | diretório de saída; use um caminho fora do repositório para execuções descartáveis |
| `SMOKE_OFFLINE` | `0` | `1` passa `--offline` ao Nix (exige tudo já no store) |
| `BENCH_REQUIRE_HOST_CONTROLS` | `0` | `1` recusa executar no WSL sem o plano `solver-benchmark` ativo, na tomada |
| `BENCH_HOST_SAMPLER` | `1` | `0` desliga a amostragem do desempenho do Windows (1 por segundo) |
| `ALLOW_DIRTY` | `0` | `1` permite executar com mudanças não commitadas em `scripts/`, `tests/`, `flake.*`, `data/raw`, `data/processed`; a execução fica marcada como suja no manifest |

Para rodar em segundo plano e sobreviver ao fechamento do terminal:

```sh
nohup nix run .#smoke-test > /tmp/smoke.log 2>&1 &
tail -f /tmp/smoke.log
```

**Árvore limpa.** O smoke test recusa executar (código 2) se houver mudanças não commitadas nos arquivos do instrumento, e lista quais são. Faça commit antes de uma execução que vai ser usada, ou use `ALLOW_DIRTY=1` só para testes ([`features/005-clean-tree-guard.md`](features/005-clean-tree-guard.md)).

**No WSL, controles pelo Windows.** Antes de uma execução que vai ser usada, ative o plano de energia sem turbo e exija os controles; depois, volte ao plano anterior ([`features/008-windows-host-controls.md`](features/008-windows-host-controls.md)):

```sh
scripts/windows-power-plan.sh activate
BENCH_REQUIRE_HOST_CONTROLS=1 nix run .#smoke-test
scripts/windows-power-plan.sh restore
```

Com o turbo desligado, as execuções ficam mais lentas (no i7-1355U, cerca de 2,7× em `scpa1` no CBC). Não use o computador durante a execução e deixe-o na tomada.

## 4. Conferir o resultado

- Código de saída 0 e última linha `18/18 cells passed all checks`. Linhas `CHECK:` indicam quais células falharam e por quê.
- No diretório de saída: `summary.md` (tabela legível), `results.csv` (uma linha por execução; colunas em [`features/001-harness-metrics.md`](features/001-harness-metrics.md)), `manifest.json` (commit, Nix, Python, seeds, hashes, ordem), `environment.txt` (CPU, kernel, carga) e `raw/<alvo>/<instância>/` com logs e soluções brutos.
- Testes do parsing: incluídos em `nix flake check`. Sem Nix, `python3 -m unittest discover -s tests`.

## Ambiente de desenvolvimento e análise

`nix develop` abre um shell com Python (pandas, polars, matplotlib, Jupyter), GNU time e git fixados. Os solvers ficam fora do `PATH` de propósito. `nix run .#analysis` executa os notebooks de `analysis/` nesse ambiente ([`features/006-analysis-env.md`](features/006-analysis-env.md)).

Se o resultado vai ou não para o repositório é decisão de quem executa. A saída padrão fica em `data/runs/`, que o git **não** ignora.

## O que depende da máquina

Os binários e as ferramentas não dependem da máquina. Hardware, kernel, frequência e carga dependem e são registrados em `environment.txt`/`manifest.json`, mas não controlados. Por isso o resultado de status, objetivo e verificação deve ser o mesmo em qualquer máquina, e os tempos não.

Limitações: só `x86_64-linux` está declarado no flake ([`decisions/002-plataforma-e-hardware.md`](decisions/002-plataforma-e-hardware.md)). O caso B depende de user namespaces; algumas distribuições os bloqueiam (por exemplo, a restrição do AppArmor no Ubuntu 24.04 fora do WSL), e aí é preciso instalar Nix com root ou liberar a restrição.
