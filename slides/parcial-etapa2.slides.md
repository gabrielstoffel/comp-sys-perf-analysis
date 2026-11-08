---
marp: true
title: 'TF Análise de Desempenho — Etapa 2: Parcial'
author: 'Gabriel Stoffel'
paginate: true
theme: default
size: 16:9
---

<!-- _paginate: false -->

# Evolução de *Solvers* Open-Source de Programação Linear Inteira Mista

## Resultados preliminares: quanto cada projeto evoluiu entre versões (Set Covering)

**TF de Análise de Desempenho — Etapa 2: Parcial**
PPGC/INF/UFRGS · Prof. Lucas Mello Schnorr

Grupo: Gabriel Stoffel

---

## A pergunta, relembrando

**Dentro de cada solver** MILP open-source (GLPK, CBC, HiGHS), o desempenho em
instâncias de Set Covering da OR-Library **melhora entre versões — e quando?**

- O objeto é a família **(projeto × versão)** de cada solver.
- Método: **medição direta** em ambiente controlado — resolver as mesmas
  instâncias com cada versão e registrar tempo e recursos.
- Comparação é **dentro** de cada solver; entre solvers é secundária (builds e
  *defaults* diferentes).
- Métrica principal: **tempo de parede até provar o ótimo**.

---

## O que mudou desde a proposta (Etapa 1)

A Etapa 1 previa **Docker + Nix**, *timeout* de 1 h e comparação entre solvers.
A validação durante a parcial ajustou três escolhas, por evidência:

- **Docker saiu do caminho de medição.** O Nix já fixa versões e dependências
  por *hash*; o container não tinha requisito próprio para a medição local. A
  identidade do ambiente vem do `flake.lock` e da derivação Nix, não de um
  *digest* de imagem.
- **Métricas ajustadas ao WSL2.** Frequência, turbo, temperatura e *pinning* não
  são expostos pelo kernel convidado — registramos o que dá (tempo, CPU, RSS,
  gap, nós) e declaramos o resto como limitação.
- **Comparação dentro do solver**, não um *ranking* entre solvers.

> Autoavaliação completa (OPIN) em `etapa2/08-validacao-das-escolhas.md`.

---

## DESC — ambiente de medição

Duas camadas, descritas em separado porque só uma é fixada por ferramenta:

- **Software (fixado, reconstruível):** versões, dependências e *toolchain* em
  `flake.nix`, travadas por *hash* em `flake.lock` (`nixpkgs` `13e53762`, GCC 16).
  Reconstruível de um *checkout* limpo.
- **Host (registrado, não fixado):** i5-1135G7 @ 2.40 GHz, ~3,9 GiB, kernel
  `5.15…WSL2`, Ubuntu sobre Windows. Gravado em `manifest.json` por execução.

| Fixado por Nix | Registrado por execução |
|---|---|
| versões dos 12 *builds*, deps, *flags* | commit, *hashes* de `flake.nix`/`.lock` |
| regra única de *build* (fonte *upstream*) | versão do Nix, host (CPU, kernel, RAM) |
| 1 *thread* por execução | tempo, CPU, RSS, status, objetivo, gap, nós |

Medição só no **i5**; o *dev box* (i7) não alcança o cache e não compila os *builds*.

---

## O desenho do experimento (DOE)

**Fatores:** solver × versão × instância. **12 versões, 4 por solver** (janela
mais larga que a proposta), e seis instâncias com papéis distintos.

| Solver | Versões (antigo → recente) |
|---|---|
| GLPK | 4.60 · 4.64 · 4.65 · 5.0 |
| CBC | 2.8.13 · 2.9.10 · 2.10.8 · 2.10.13 |
| HiGHS | 1.2.2 · 1.6.0 · 1.9.0 · 1.15.1 |

- **Código gera o projeto** (`make-design`): fatores, níveis, repetições, ordem
  **aleatorizada**, *seeds* registradas → `designs/*.csv` + `.json`.
- **Controle experimental (BOAS):** ≥ 5–20 repetições por célula, *timeout*,
  turbo desligado pelo Windows, ruído medido (CV por célula).
- Parâmetros **fixados por piloto**, não estimados.

---

## O ciclo reprodutível (REPRO · DSBOX · LITERAL)

Registros brutos imutáveis → tabela arrumada → caderno → figuras. Nada editado à
mão; toda figura traça de volta aos dados brutos.

```
make-design  →  designs/*.csv        (projeto experimental, versionado)
   harness   →  data/runs/harness-*  (saída bruta imutável + manifest + eventos)
collect-results → data/processed/*/results.csv   (uma linha por execução)
  notebook  →  analysis/*.ipynb → HTML + figuras   (pandas + matplotlib)
```

- O *harness* **recusa medir com a árvore do instrumento suja** (`instrument_clean`):
  garante que o código medido é o committado.
- Análise re-executável: `nix run .#analysis` regenera o HTML do zero.
- **1140 execuções, 0 erros, nenhum *watchdog*** na campanha final.

---

## Como chegamos aqui: iteração honesta

A **1ª campanha** (9 versões, instâncias fáceis, 60 s) viu evolução **só no
GLPK**. Diagnóstico — não cosmético:

- **Janela de versões curta** (CBC só 2.9→2.10; HiGHS com buraco de ~2 anos).
- **Instâncias fáceis demais** (1–9 s): diferenças de versão abaixo do ruído.

Correção, por evidência, validada por **pilotos**:

- **4 versões por solver** (inclui CBC 2.8.13 de 2015; GLPK 4.64; HiGHS 1.6.0).
- Instância mais difícil **scpd1** (400×4000, 5 %) — piloto mostrou que **revela**
  evolução que as fáceis escondiam.

> O **GLPK** serve de **controle positivo**: o instrumento enxerga evolução quando
> ela existe.

---

## RESULTS — o resultado central (scpd1)

Mediana do tempo até o ótimo, IC 95 % por *bootstrap*, só execuções que provaram
ótimo. Comparação **dentro** de cada solver.

![w:1000](../analysis/figures/final/c2-f1-time-scpd1.png)

---

## RESULTS — leitura do resultado central

| Solver | antigo → recente | razão vs. baseline | CV |
|---|---|---|---|
| **GLPK** | 202 s → **106 s** em 4.65 | **0,53×** (−47 %) | ~1 % |
| **CBC** | 8,8 s → 6,6 s em 2.9.10 | 0,75× (−25 %) | ~5 % |
| **HiGHS** | 9,8 s → 10,4 s | ~1,0× (sem ganho) | 5–9 % |

- **GLPK:** queda enorme e **localizada no release 4.65** (2018) — dois *endpoints*
  esconderiam *quando* o ganho aconteceu.
- **CBC:** melhora real **no início da linha**, só visível porque incluímos 2.8.13;
  a 1ª campanha começava em 2.9.10 e por isso o via plano.
- **HiGHS:** **sem evolução de tempo**, com IC estreito — *estabilidade* honesta,
  não "inconclusivo".

---

## RESULTS — robustez entre instâncias

A razão vs. baseline por versão, uma linha por instância. O padrão se confirma —
e aparece uma **interação versão × instância**.

![w:1000](../analysis/figures/final/c2-f2-ratio-across-instances.png)

---

## RESULTS — robustez: o que a figura mostra

- **GLPK** melhora em 4.65 em **todas** as instâncias de 2 % de densidade, e o
  ganho **cresce com a dificuldade** (0,86× em scpa1 → 0,53× em scpd1).
- **Exceção reveladora:** em **scpb1** (5 %, pequena) o 4.65 fica **mais lento**
  (1,27×, CV ~1 %) — a mudança ajuda esparsas e atrapalha numa densa pequena.
  É um achado de **interação**, não ruído.
- **CBC:** ganho de 2.8.13→2.9.10 em todas as instâncias.
- **HiGHS:** ~1,0× em tudo, consistente.

> Só emerge porque medimos **várias instâncias e versões** — não dois *endpoints*.

---

## RESULTS — instância difícil e memória

**scpnre1 (gap no limite, 60 s):** ninguém prova ótimo; comparação por gap
recomputado. Ordem **HiGHS (17 %) < CBC (26 %) < GLPK (35 %)**, e **a versão não
muda o gap** dentro de cada solver. A evolução está em *resolver mais rápido o
que já resolvem*, não em *chegar mais longe no que não resolvem*.

**Memória de pico (secundária):** GLPK ~9 MiB ≪ CBC ~31 MiB ≪ HiGHS ~120–150 MiB;
mais estável que o tempo. CBC 2.8.13 (pilha COIN-OR de 2015) gasta ~35 % mais que
a linha nova — sinal que acompanha o ganho de tempo.

---

## DIFF — dificuldades e soluções

Oito correções registradas (`specs/fixes/`), em três temas:

| Tema | Exemplo | Solução |
|---|---|---|
| *Toolchain* 2026 × código antigo | GLPK 4.60 não compila (C23 reserva `bool`) | `-std=gnu17`, sem tocar a fonte |
| | CBC 2.9.10 vs. pilha COIN-OR nova | montar a pilha COIN-OR de 2019/2015 |
| Formato de log muda entre *releases* | HiGHS 1.15 vira `unclassified` | ler o **arquivo de solução**, não o log |
| | "opção rejeitada" falsa no HiGHS antigo | procurar a **mensagem de rejeição** |
| Ambiente | Nix sem *root* nem cache no *dev box* | Nix estático + store via `bwrap` |

> **Lição transversal:** num estudo que compara *releases* de anos diferentes,
> todo sinal lido do log tem de ser **estável entre versões** — o sinal confiável
> é a mensagem de **erro**, não a de sucesso.

---

## Encerramento da iteração (sem 3ª campanha)

Um **piloto 3** testou instâncias ainda mais densas (scpe1, scpnrf1) para ver se
havia uma que forçasse **CBC/HiGHS** a dezenas de segundos **e ainda resolvesse**:

- **scpe1** resolve em 1–3,5 s → piso (não separa versões).
- **scpnrf1** estoura o limite para GLPK/CBC → **tempo censurado** (mede o
  *watchdog*, não o solver); só o HiGHS resolve, perto do teto.

**Decisão pré-registrada:** árvore de decisão fechada pelo ramo "só instâncias de
gap → limitação". A **campanha 2 é a final**; o teste de evolução de tempo de
CBC/HiGHS fica para a Etapa 3, com a evidência anexada.

---

## Conclusões preliminares

O redesenho **funcionou**: a campanha final vê evolução que a 1ª não via.

1. **GLPK** — evolução **forte e localizada** (~47 % em 4.65), que cresce com a
   dificuldade. Único solver com ganho que o IC sustenta de forma inequívoca.
2. **CBC** — evolução **real no início da linha** (~25 %), revelada por alongar a
   janela de versões (2.8.13).
3. **HiGHS** — **sem evolução de tempo** distinguível (2022–2026), IC estreito:
   um *null* publicável de estabilidade.
4. **Interação versão × instância** (GLPK 4.65) — achado que exige múltiplas
   instâncias e versões.

---

## Reprodutibilidade e uso de IA

- **Versionamento:** repositório git; dados brutos de cada execução em
  `data/runs/`, versionados.
- **Cadeia auditável:** `make-design` → `harness` → `collect-results` → notebook;
  cada figura traça aos registros brutos. `nix run .#analysis` regenera tudo.
- **Uso de IA (§5.3):** assistente de código como par de programação, **passo a
  passo com validação humana**; só o conteúdo do repositório como entrada;
  decisões lastreadas em piloto/dados; cada *diff* e cada número conferidos pelo
  autor antes de entrar no estudo. Declaração completa no `README.md`.

---

## Próximos passos (Etapa 3)

- **Trajetória completa de versões** (mais pontos por solver) para localizar
  melhor *quando* cada ganho aconteceu.
- **Instância que estresse CBC/HiGHS** a dezenas de segundos e ainda resolva —
  o teste de evolução de tempo deles ficou em aberto.
- Eixo secundário **"compilador da época"** nos *endpoints*.
- **Relatório final** no *template* ACM (`sample-acmsmall.tex`).

---

<!-- _paginate: false -->

# Obrigado

**Perguntas?**

Projeto, dados e análise reprodutíveis no repositório.
