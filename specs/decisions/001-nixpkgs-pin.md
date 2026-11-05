# Decisão 001 — como o `nixpkgs` é fixado

**Data:** 2026-11-05 · **Estado:** adotada

## Contexto

`flake.nix` fixava o `nixpkgs` pelo tarball de canal `releases.nixos.org/nixpkgs/nixpkgs-26.11pre1108269.13e53762c5af/nixexprs.tar.zst`, com `narHash`. Era o mesmo snapshot do perfil Nix inicial ([`../../etapa2/05-decisao-ambiente.md`](../../etapa2/05-decisao-ambiente.md)). O pin era correto e verificado por hash, mas é uma forma pouco usual. A maioria dos projetos usa `github:NixOS/nixpkgs/<rev>`, em que qualquer leitor abre a árvore e o histórico exatos daquela revisão.

## Decisão

Usar `github:NixOS/nixpkgs/13e53762c5afaf384d4614e94527a9ccfafe41d0`, a **mesma revisão**.

## Verificação de que nada mudou

O tarball de canal e a árvore git da mesma revisão não são byte a byte iguais: o canal acrescenta metadados. Por isso o `narHash` mudou (`ey4jOibb…` para `pgG/CO+t…`). A troca foi testada numa cópia do projeto antes de aplicada:

- os caminhos de saída dos nove pacotes (seis solvers, `gnu-time`, `cbc-2_10_12`, `highs-1_14_0`) ficaram **idênticos**;
- as derivações dos checks (`unit-tests`, `solver-probes`) ficaram idênticas;
- no `flake.lock`, só a entrada `nixpkgs` mudou; as fontes dos solvers não foram tocadas.

Portanto a troca muda só a forma de buscar o código do nixpkgs, não o que é construído.

## Consequência

Fixar o `nixpkgs` agora depende de `github.com` (ou de um cache que já tenha a fonte), e não mais de `releases.nixos.org`.
