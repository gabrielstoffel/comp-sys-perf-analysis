# Funcionalidade 005 — guarda de árvore limpa

**Data:** 2026-11-05 · **Estado:** implementado · **Arquivos:** `scripts/provenance.py`, `scripts/smoke_test_solvers.py`, `scripts/prepare_solvers.py`, `flake.nix`

## Motivação

Os solvers são identificados por caminhos do store, mas o harness também faz parte do instrumento: decide status, gap e validade das soluções. `nix run .#smoke-test` executa `scripts/*.py` a partir do checkout. Antes, uma edição não commitada mudava os resultados sem mudar nenhum caminho do store, e só dava para descobrir isso depois, lendo `git status` no manifest.

## Comportamento

- **Arquivos do instrumento:** `scripts/`, `tests/`, `flake.nix`, `flake.lock`, `data/raw/`, `data/expected/`, `data/processed/`. Mudanças em documentação, slides ou `data/runs/` não contam.
- **Bloqueio:** o smoke test **recusa executar** (código 2) se houver mudanças não commitadas, inclusive arquivos novos não rastreados, nesses caminhos. A mensagem lista os arquivos.
- **Exceção explícita:** `ALLOW_DIRTY=1` permite uma execução de desenvolvimento, que fica marcada como suja no manifest. O log também avisa.
- **Registro** em `manifest.json` de toda execução:

| Campo | Conteúdo |
|---|---|
| `project_commit` | `git rev-parse HEAD` |
| `flake_rev` | `self.rev` do flake (só existe com árvore limpa) ou `self.dirtyRev` (`<rev>-dirty`), passado pelo app em `PROJECT_FLAKE_REV` |
| `instrument_clean` | `true` se não há mudanças nos arquivos do instrumento |
| `dirty_run_allowed` | `true` se `ALLOW_DIRTY=1` foi usado |
| `instrument_changes` | linhas do `git status --porcelain` nesses caminhos |
| `instrument_sha256` | hash de caminho + conteúdo de todos os arquivos do instrumento; identifica o código exato mesmo numa execução suja |
| `git_status_before_run` | `git status --porcelain` completo |

- `prepare-solvers` registra o mesmo bloco (`provenance`), mas não bloqueia: ele não mede, só constrói e confere versões.

## Alternativa considerada

Empacotar os scripts como derivação e registrar o caminho do store. Isso identifica o código pela mesma via dos solvers, mas a saída precisaria ser gravada fora do store, e cada edição de script exigiria reconstrução. A guarda com hash dá a mesma rastreabilidade com menos mudanças, e o `flake_rev` liga a execução ao commit.

## Verificação

- [`../../tests/test_provenance.py`](../../tests/test_provenance.py) cria um repositório git temporário: árvore limpa executa; edição em documento não bloqueia; script modificado bloqueia e muda o hash; script novo não rastreado bloqueia; `ALLOW_DIRTY=1` libera.
- Com as mudanças desta funcionalidade ainda não commitadas, `nix run .#smoke-test` recusou executar e listou os seis arquivos alterados.
