# Funcionalidade 006 — ambiente de análise fixado

**Data:** 2026-11-05 · **Estado:** implementado (notebook ainda não existe) · **Arquivo:** `flake.nix` (`devShells.default`, `apps.analysis`)

## Motivação

1. **Elo que faltava na cadeia de reprodutibilidade.** Os dados brutos e os solvers estão fixados, mas o notebook de análise (tabelas, figuras, ICs) usaria o pandas e o matplotlib que estivessem instalados na máquina. Versões diferentes podem mudar resultados de agregação ou a aparência das figuras sem registro.
2. **Risco no `devShell` antigo.** Ele punha no `PATH` `pkgs.cbc`, `pkgs.glpk` e `pkgs.highs` do nixpkgs, ou seja **CBC 2.10.12, GLPK 5.0 com patches e HiGHS 1.14.0**. Dois desses não são versões do estudo e o terceiro não segue a regra de build ([`../fixes/007-patch-rule.md`](../fixes/007-patch-rule.md)). Quem entrasse em `nix develop` e chamasse `cbc` rodaria um solver fora do estudo sem perceber.

## Comportamento

- `nix develop` abre um shell com Python 3 (pandas, polars, matplotlib, JupyterLab, nbconvert, ipykernel), GNU time e git, todos do `nixpkgs` travado, e define `PROJECT_FLAKE_REV`. **Nenhum solver fica no `PATH`.** Os binários do estudo só são usados pelos caminhos do store, via harness. Versões no store em 2026-11-05: pandas 3.0.4, polars 1.42.1, matplotlib 3.11.2.
- `nix run .#analysis` executa todo notebook em `analysis/*.ipynb` (`jupyter nbconvert --execute --to html`) com esse mesmo ambiente e grava o HTML ao lado. Enquanto não houver notebook, termina com `analysis: no notebooks in analysis/ yet`.
- Os pacotes `cbc-2_10_12` e `highs-1_14_0` continuam no flake só como registro do inventário original ([`../../etapa2/05-decisao-ambiente.md`](../../etapa2/05-decisao-ambiente.md)), marcados como fora do estudo.

## Escolha Jupyter versus Quarto

Jupyter (`.ipynb`) está no nixpkgs com todas as dependências Python e é aceito pelo critério LITERAL. Quarto também atende, mas acrescenta uma ferramenta a mais (e, para PDF, LaTeX). Se o relatório final for feito em Quarto, basta acrescentá-lo ao `devShell`.

## Verificação

Dentro de `nix develop`: `import pandas, polars, matplotlib, nbconvert` funciona, `command -v cbc glpsol highs` não encontra nada, e `PROJECT_FLAKE_REV` está definido. `nix run .#analysis` sem notebook termina com a mensagem esperada.
