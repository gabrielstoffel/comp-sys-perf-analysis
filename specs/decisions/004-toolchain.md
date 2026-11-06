# Decisão 004 — compilador da época como fator do estudo

**Data:** 2026-11-05 · **Estado:** adotada; builds de época a conferir no i5

## Contexto

A proposta da Etapa 1 previa reconstruir "cada versão histórica do *solver* [...] da revisão exata do `nixpkgs` que a empacota" ([`../../proposta-etapa1.md`](../../proposta-etapa1.md) §2.1). Na Etapa 2 o projeto passou, sem registro, a compilar as seis versões com um único `nixpkgs` de 2026 (GCC 16). Isso exigiu as correções [`001`](../fixes/001-glpk-4.60-c23.md)–[`003`](../fixes/003-highs-1.2.2-version-check.md) e a regra [`007`](../fixes/007-patch-rule.md). Esta decisão registra a mudança e fecha a questão.

As duas formas respondem perguntas diferentes:

| | Compilador atual comum | Compilador da época |
|---|---|---|
| Pergunta | quanto melhorou o **código** do solver | quanto melhorou o solver **como era distribuído** |
| O que varia entre versões | só o código | código e compilador (GCC 5 em 2016, GCC 16 em 2026) |
| Risco | binário de 2016 que nenhum usuário rodou | progresso do compilador contado como progresso do solver |

Na literatura, Koch, Berthold, Pedersen e Vanaret, [*Progress in Mathematical Programming Solvers from 2001 to 2020*](https://arxiv.org/abs/2206.09787) (EURO J. Comput. Optim., 2022), executaram os binários originais de cada época no mesmo hardware novo e listam compiladores melhores como uma das fontes de progresso, separada dos algoritmos. Eles julgam o efeito do compilador pequeno, sem medi-lo diretamente.

## Decisão

O compilador vira **fator** do estudo, com dois níveis por versão antiga:

- `current`: nixpkgs travado de 2026 (GCC 16), como hoje;
- era: o release estável do NixOS vigente na data do release do solver, travado no último build do canal (`releases.nixos.org/nixos/<release>/<último>/git-revision`). Branches estáveis não trocam a versão do GCC, então um commit posterior à data do solver ainda tem o compilador da época.

| Versão | Data do release | nixpkgs da época | Compilador | Atributo |
|---|---|---|---|---|
| GLPK 4.60 | 2016-04-01 | 16.03 (`dda40aa8`) | GCC 5.3.0 | `glpk-4_60-era` |
| GLPK 5.0 | 2020-12-16 | 20.09 (`1c1f5649`) | GCC 9.3.0 | `glpk-5_0-era` |
| CBC 2.9.10 | 2019-02-23 | 18.09 (`a7e559a5`) | GCC 7.3.0 | `cbc-2_9_10-era` |
| HiGHS 1.2.2 | 2022-04-08 | 21.11 (`eabc3821`) | GCC 10.3.0 | `highs-1_2_2-era` |

CBC 2.10.13 e HiGHS 1.15.1 são de 2026: o compilador da época deles é o atual, sem build separado. As datas vêm do `Last-Modified` do tarball GNU (GLPK) e do commit da tag no GitHub (CBC, HiGHS).

Regras dos builds de época, para que só a toolchain mude:

- mesma fonte travada em `flake.lock` e nenhum patch de fonte (regra [`007`](../fixes/007-patch-rule.md));
- mesmas opções de build dos builds atuais: GLPK `--with-gmp` e `make check`; CBC com as quatro bibliotecas COIN-OR de 2019 ([`002`](../fixes/002-cbc-2.9.10-coin-stack.md)); HiGHS CMake `Release`, `BUILD_TESTING=OFF`;
- **sem** as opções `-std=` das correções 001 e 002: o dialeto padrão de cada compilador antigo é aquele para o qual o código foi escrito;
- a dependência opcional de MySQL do GLPK atual (driver de tabelas do MathProg, não usado com MPS) não entra.

O desenho resultante, por solver, cruza versão × compilador. Para o GLPK é um 2 × 2 completo menos a célula "5.0 com GCC 5" (não planejada); para CBC e HiGHS são três células (antiga/época, antiga/atual, nova/atual). Isso permite estimar o efeito do compilador na versão antiga e comparar "evolução do código" com "evolução como distribuída".

## Evidência de viabilidade

- [`../../data/runs/era-toolchain-20261105T210305-0300/report.txt`](../../data/runs/era-toolchain-20261105T210305-0300/report.txt): no i5, GCC, glibc e stdenv de 17.03, 19.03 e 22.05 estão no cache.nixos.org e um `nix build --dry-run` só construiria a sonda. As revisões finais (16.03, 18.09, 20.09, 21.11) foram escolhidas depois, pela regra de data acima, e ainda precisam da mesma conferência; o `prepare-solvers` a faz antes de compilar (abaixo).
- As revisões antigas avaliam no Nix 2.35 e os quatro atributos resolvem para os compiladores da tabela.
- Os seis builds atuais não mudaram: mesmos caminhos do store depois desta alteração.

## Como testar a compilação

```sh
nix run .#prepare-solvers -- --targets era
```

Para cada alvo, o comando faz primeiro um `nix build --dry-run`. Se o cache não tiver parte da toolchain, o alvo é marcado `SKIPPED` (com a lista no `*.dry-run.log`) em vez de compilar o GCC antigo a partir do bootstrap, o que levaria horas. `--allow-toolchain-build` desliga essa proteção. Depois do build, o binário resolve o modelo de sonda e o banner confirma a versão. Na máquina de desenvolvimento, cujo espelho de cache não guarda caminhos antigos, os quatro alvos foram corretamente pulados.

Depois: `SMOKE_TARGETS=era nix run .#smoke-test` executa as três instâncias com os quatro builds de época e confere status, objetivo e solução, como no smoke atual.

## Limitações

- O kernel, o hardware e o Nix são de 2026; "época" quer dizer compilador, glibc, binutils e bibliotecas, não o ambiente completo de um usuário daquele ano.
- Os padrões de *hardening* do stdenv mudam com a época (o 16.03 não tem as flags de *hardening* que o nixpkgs introduziu em 16.09). Isso faz parte da toolchain da época e não é igualado.
- O cache.nixos.org pode remover caminhos antigos no futuro. Depois de construídos, os binários ficam protegidos pelas raízes em `.nix-roots/`.
- O build de época não está em `nix flake check`, porque exige acesso ao cache.nixos.org que nem toda máquina tem.
