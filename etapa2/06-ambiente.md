# Etapa 2 — DESC: descrição do ambiente de teste

Critério DESC do barema (`README.md`): host (CPU, frequência, HT, *pinning*),
Nix/`flake.lock`, revisões do `nixpkgs`, outputs e builds, e a ausência de
imagem Docker no desenho revisto. Este documento consolida o que já está
disperso em `specs/decisions/` e `specs/fixes/` num só lugar, com a evidência
de cada afirmação.

## 1. Visão geral

O estudo compara versões dos solvers MILP open-source **GLPK, CBC e HiGHS** ao
resolver instâncias de Set Covering da OR-Library. O ambiente tem duas camadas
que precisam ser descritas separadamente, porque só uma delas é fixada por
ferramenta:

- **Software (fixado e reconstruível):** as versões dos solvers, suas
  dependências e a toolchain de compilação, todas declaradas em `flake.nix` e
  travadas por hash em `flake.lock`. Reconstruível a partir de um checkout limpo.
- **Host físico (registrado, não fixado):** CPU, frequência, turbo, escalonador,
  kernel e a camada WSL. Nix não controla nenhum destes; são **registrados** em
  `manifest.json` e `environment.txt` de cada execução, e os que dá para
  controlar são controlados pelo Windows (§5).

A separação é deliberada: permite dizer, sobre qualquer diferença medida, o que
é atribuível ao software (reconstruível e idêntico entre máquinas) e o que é
ruído do host (registrado, não idêntico). Decisão em
[`../specs/decisions/002-plataforma-e-hardware.md`](../specs/decisions/002-plataforma-e-hardware.md).

## 2. Host de medição

A campanha roda numa única máquina. Comparar tempos exige uma máquina fixa:
tempos de máquinas diferentes **não** são comparados entre si (decisão 002).

| Campo | Valor | Fonte |
|---|---|---|
| CPU | 11th Gen Intel Core i5-1135G7 @ 2.40 GHz (4 núcleos, 8 threads) | `manifest.json` do piloto |
| Memória | ~3,9 GiB disponível no WSL (`mem_total_kib` 3 899 416) | `manifest.json` |
| Kernel | `5.15.167.4-microsoft-standard-WSL2`, glibc 2.44 | `manifest.json` |
| SO | Ubuntu sobre WSL2 (Windows hospedeiro) | idem |
| Arquitetura | `x86_64` | idem |

A máquina de **desenvolvimento** (onde o código e os documentos são escritos) é
outra — um i7-1355U, também WSL2 (decisão
[`006`](../specs/fixes/006-nix-sem-root.md)). Nela não se mede: o
`cache.nixos.org` não é alcançável e os builds dos solvers não cabem sem o cache
binário. Toda medição do estudo é feita no i5.

## 3. Ambiente de software fixado por Nix

### 3.1 Como o `nixpkgs` é fixado

`flake.nix` fixa o `nixpkgs` por
`github:NixOS/nixpkgs/13e53762c5afaf384d4614e94527a9ccfafe41d0` (snapshot
`26.11pre1108269`, GCC 16). A revisão é a mesma do perfil Nix que originou o
projeto; a troca do pin por tarball-de-canal para `github:` foi verificada
preservando os caminhos de saída dos nove pacotes
([`../specs/decisions/001-nixpkgs-pin.md`](../specs/decisions/001-nixpkgs-pin.md)).
`flake.lock` trava a revisão completa e o `narHash`.

### 3.2 Regra única de build

Cada solver é compilado a partir da **fonte upstream do release, sem patches de
fonte**, pela receita do `nixpkgs` travado. Só se acrescentam **opções de
compilador** necessárias para a toolchain de 2026, iguais para as duas versões de
um mesmo solver. Toda exceção está listada em
[`../specs/fixes/007-patch-rule.md`](../specs/fixes/007-patch-rule.md). A regra
existe para que uma diferença medida entre versões não inclua um patch de
distribuição que não pertence a nenhum release.

### 3.3 Os builds e seus ajustes

Para a parcial medem-se **9 builds** (3 versões por solver; decisão
[`008`](../specs/decisions/008-version-selection.md)). Cada versão antiga exigiu
um ajuste, registrado como correção:

| Build | Fonte / dependências | Ajuste de build | Correção |
|---|---|---|---|
| GLPK 4.60 | tarball GNU 4.60 | `-std=gnu17` (C23 reserva `bool`) | [001](../specs/fixes/001-glpk-4.60-c23.md) |
| GLPK 4.65 | tarball GNU 4.65 | `-std=gnu17` (mesmo caminho do 4.60) | — |
| GLPK 5.0 | tarball GNU 5.0 | `-std=gnu17`, sem os 2 patches do nixpkgs | [007](../specs/fixes/007-patch-rule.md) |
| CBC 2.9.10 | Cbc 2.9.10 + CoinUtils 2.10.15, Osi 0.107.10, Clp 1.16.12, Cgl 0.59.11 (pilha COIN-OR de 2019) | `-std=gnu++11`, `-std=gnu17` | [002](../specs/fixes/002-cbc-2.9.10-coin-stack.md) |
| CBC 2.10.8 | receita atual do nixpkgs | nenhum | — |
| CBC 2.10.13 | receita atual do nixpkgs | nenhum | — |
| HiGHS 1.2.2 | tarball tag v1.2.2 | `doInstallCheck = false` (não altera o binário) | [003](../specs/fixes/003-highs-1.2.2-version-check.md) |
| HiGHS 1.9.0 | tarball tag v1.9.0 | nenhum | — |
| HiGHS 1.15.1 | receita atual do nixpkgs | nenhum | — |

Observações que vão para as limitações do relatório:

- **"CBC 2.9.10"** significa Cbc 2.9.10 **com** a pilha COIN-OR de 2019; diferenças
  para 2.10.13 incluem mudanças no LP (Clp) e nos cortes (Cgl), não só no
  branch-and-cut do Cbc. Fiel a "CBC como distribuído", mas precisa ser dito.
- **HiGHS 1.2.2** se identifica no banner como **1.2.1** (o upstream não atualizou
  `HIGHS_VERSION_PATCH` na tag); rotular como 1.2.2 e registrar em nota.
- As versões antigas são compiladas com **GCC 16**, não com o compilador da época:
  o fator "versão" mede o código do solver sob toolchain comum. O eixo "compilador
  da época" existe como fator secundário restrito aos endpoints
  ([`../specs/decisions/004-toolchain.md`](../specs/decisions/004-toolchain.md)),
  fora da parcial.

### 3.4 Threads: uma thread por execução

O estudo mede execuções **sequenciais** (uma thread). Como esse controle depende
do solver, não de uma flag uniforme:

- **GLPK** é sequencial por construção.
- **CBC** não habilita `--enable-cbc-parallel` em nenhum dos builds, então o
  comando `-threads` nem existe; passá-lo era inócuo e foi removido
  ([005](../specs/fixes/005-cbc-threads-ignored.md)).
- **HiGHS** recebe `threads=1` no arquivo de opções, aceito nas três versões.

`threads: 1` fica registrado no `manifest.json`.

## 4. Sem Docker no caminho de medição

A proposta da Etapa 1 previa Docker + Nix. A Etapa 2 **removeu o Docker** do
caminho de build e execução: Nix já fixa dependências e versões, e a segunda
camada (container) não tinha requisito próprio para a medição local. Os binários
rodam nativamente no host. A identidade do ambiente de software é dada por
`flake.lock`, pelo output/derivação Nix e pelas informações de build — não por um
digest de imagem. Justificativa completa, respondendo ao feedback do professor,
em [`05-decisao-ambiente.md`](05-decisao-ambiente.md).

## 5. Métricas de hardware indisponíveis no WSL2

O kernel do WSL2 roda como convidado do Hyper-V, que **não expõe** ao Linux as
interfaces de várias métricas de hardware. Isto foi diagnosticado com evidência
(drivers, flags da CPU, `/sys`, `dmesg`) em
[`../specs/decisions/003-metricas-indisponiveis-wsl.md`](../specs/decisions/003-metricas-indisponiveis-wsl.md).

| Indisponível no WSL2 | Disponível e usado |
|---|---|
| Frequência / governor (`cpufreq` ausente) | Tempo de parede (relógio monotônico) |
| Estado do turbo (`intel_pstate` ausente) | CPU de usuário e de sistema (GNU time) |
| Frequência real (sem APERF/MPERF) | Pico de RSS (GNU time / `getrusage`) |
| Temperatura (sem `coretemp`) | Status, objetivo, limite dual, gap, nós |
| Contadores de hardware (PMU ausente) | Verificação da solução |
| Pinning em núcleo físico; SMT real; `steal` | — |

Consequências registradas: o tempo de parede inclui tempo que o Windows tome
(invisível, `steal` = 0), e a frequência em que o solver rodou não é visível do
Linux. O controle de **turbo** e de frequência mínima é feito **pelo Windows**,
manualmente, antes de medir (plano de energia: processor max state 99 %, min
100 %), e anotado no caderno de laboratório — o harness atual não o força.
Pinning, SMT e temperatura continuam sem solução no WSL2; são limitações do
estudo, não defeitos do harness.

## 6. Como reconstruir e conferir

A partir de um checkout limpo do commit do estudo, numa máquina Linux x86_64 com
acesso ao `cache.nixos.org` (ou com a toolchain já no store):

```sh
# reconstruir e verificar os 9 builds (build + probe-solve + conferência do banner)
nix run .#prepare-solvers -- --targets current

# conferir ambiente de software + testes do pipeline + integridade das instâncias
nix flake check

# instâncias OR-Library -> MPS, byte-idênticas às committadas
nix build .#instances -o result-instances
```

`prepare-solvers` grava manifesto e logs por alvo em `data/runs/prepare-*`. Cada
execução de medição grava em `data/runs/harness-*/` o `manifest.json`
(provenance: commit, hashes de `flake.nix`/`flake.lock`, versão do Nix, host),
os registros brutos imutáveis, e `events.jsonl`. O harness recusa medir com a
árvore do instrumento suja (`instrument_clean`), garantindo que o código medido
é o committado.

## 7. Limitações do ambiente (resumo para o relatório)

1. Binários das versões antigas compilados com toolchain de 2026, não a da época
   (intencional; eixo primário mede o código).
2. CBC 2.9.10 carrega a pilha COIN-OR de 2019; a comparação com 2.10.x inclui
   LP/cortes, não só o branch-and-cut.
3. HiGHS 1.2.2 se reporta como 1.2.1 nos logs.
4. WSL2 esconde frequency/turbo/temperatura/pinning; o tempo de parede inclui
   tempo do Windows. Turbo controlado manualmente pelo Windows.
5. Uma única máquina (i5); tempos não comparáveis a outras máquinas.
6. Plataforma declarada só `x86_64-linux`.

---

*Revisão (AGENTS.md): este documento atende ao princípio de registrar fatores,
níveis e condições de ambiente, e de ser honesto sobre limitações. Cada
afirmação de hardware vem de `manifest.json`/`environment.txt` reais ou de um
registro de decisão com evidência, não de memória. Não há medição nova aqui, só
consolidação com proveniência.*
