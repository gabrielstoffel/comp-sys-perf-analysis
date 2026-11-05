# Correção 006 — Nix sem root e sem acesso a `cache.nixos.org`

**Data:** 2026-11-05 · **Estado:** contornado nesta máquina · **Arquivo:** `scripts/nix-userns.sh`

## Contexto

As correções 001–005 foram feitas em **outra máquina** que a do smoke test de 01:22:

| | Smoke de 01:22 | Correções e smoke refeito |
|---|---|---|
| CPU | Intel Core i5-1135G7 (4C/8T) | Intel Core i7-1355U (2 P-cores + 8 E-cores, 12 threads lógicas) |
| Kernel WSL2 | 5.15.167.4 | 6.6.87.2 |
| Nix | 2.35.4 multiusuário (daemon) | 2.35.4 monousuário, sem root |

Fonte: `manifest.json` de cada execução e `environment.txt` do smoke refeito.

## Sintoma

Nesta máquina, `nix` não estava instalado, o usuário não tinha `sudo` sem senha e `https://cache.nixos.org` não respondia (timeout de conexão). `releases.nixos.org`, GitHub e `ftp.gnu.org` respondiam.

## Tentativas

1. **nix-portable** (Nix 2.20.6): sem binary cache, tentou construir 530 derivações desde o bootstrap e falhou porque `tarballs.nixos.org` também não respondia. Além disso, esse Nix mais antigo **reescreveu `flake.lock`** (removeu o campo `rev` do `nixpkgs`, mantendo o `narHash`). O arquivo foi restaurado com `git checkout flake.lock`; nenhuma alteração foi versionada. Abandonado.
2. **Nix 2.35.4 estático** de `releases.nixos.org` (SHA-256 conferido com o `.sha256` publicado: `ff66236d…18c3`), com o store em `~/.nixroot/nix` montado em `/nix` via `bwrap` (user namespace). **Funcionou.**

## Decisão

- [`../../scripts/nix-userns.sh`](../../scripts/nix-userns.sh) monta o store e executa qualquer comando com `nix` no `PATH`, inclusive os scripts do projeto. As instruções de instalação estão no cabeçalho do script.
- Binary cache: `NIX_SUBSTITUTER=https://mirrors.tuna.tsinghua.edu.cn/nix-channels/store`. É um espelho de `cache.nixos.org`, e a chave de confiança continua sendo **só** `cache.nixos.org-1:6NCHdD59…`, então caminhos não assinados pela NixOS seriam rejeitados. O padrão do script continua `https://cache.nixos.org`.
- Como os caminhos do store dependem só das derivações, os três builds que já existiam (GLPK 5.0, CBC 2.10.13, HiGHS 1.15.1) deram **os mesmos caminhos** do smoke de 01:22 na outra máquina (`58bsn553…`, `c7qwvkr3…`, `dxxqgvn4…`). Isso é uma verificação de reprodutibilidade do lado do software.

Uso:

```sh
NIX_SUBSTITUTER=https://mirrors.tuna.tsinghua.edu.cn/nix-channels/store \
  scripts/nix-userns.sh python3 scripts/prepare_solvers.py
NIX_SUBSTITUTER=https://mirrors.tuna.tsinghua.edu.cn/nix-channels/store \
  scripts/nix-userns.sh python3 scripts/smoke_test_solvers.py
```

## Impacto no estudo

- O espelho e o namespace afetam só **como** os binários chegam ao store, não **quais** binários são; o caminho do store é a identidade.
- O `bwrap` é uma camada a mais no caminho de execução, com custo esperado desprezível para processos limitados por CPU (não há virtualização nem filtro de syscalls). Isso não foi medido. Se a campanha final rodar nesta máquina, executar todas as células do mesmo modo.
- **Hardware:** o i7-1355U é híbrido, com P-cores e E-cores de desempenho diferente. Sem pinning, o escalonador pode colocar uma execução em qualquer tipo de núcleo, o que aumenta a variabilidade entre repetições. O WSL2 expõe CPUs virtuais, então a correspondência entre vCPU e núcleo físico não é garantida. Isso deve ser investigado no piloto de variabilidade ([`../process.md`](../process.md#4-piloto-de-variabilidade)), e a máquina da campanha final deve ser fixada e registrada. Tempos de máquinas diferentes não são comparáveis entre si.
