# Etapa 2 — RESULTS: resultados preliminares da campanha

Documento de estudo dos resultados: as figuras com a explicação ao lado, para
ler sem abrir o notebook. Critério RESULTS do barème. A análise reproduzível está
em [`../analysis/02-campaign-exploratory/analysis.ipynb`](../analysis/02-campaign-exploratory/analysis.ipynb)
(HTML em `../analysis/02-campaign-exploratory/analysis.html`); as figuras aqui são os arquivos que
o notebook grava em `../analysis/02-campaign-exploratory/figures/`.

**Como os números chegaram aqui.** Registros brutos imutáveis em
`data/runs/harness-20261106T231418-0300/` → `pipeline.analysis.results` →
tabela arrumada `data/processed/campaign/results.csv` → notebook → estas figuras.
Nada foi editado à mão.

---

## 1. O experimento em uma frase

Nove versões (3 por solver: GLPK, CBC, HiGHS) resolveram quatro instâncias de Set
Covering da OR-Library, cada combinação repetida **20 vezes** com semente
variando, limite de 60 s, no i5 (WSL2, turbo desligado). São **720 execuções, 0
erros**. Os parâmetros saíram do piloto (decisão
[`009`](../specs/decisions/009-parametros-da-campanha.md)).

A pergunta primária é **a evolução dentro de cada solver**: o desempenho melhora
entre versões, e *quando*? Comparar os três solvers entre si é secundário —
builds e defaults diferentes (ver [DESC](06-ambiente.md) e [DIFF](07-dificuldades.md)).

## 2. Conceitos para ler as figuras

| Termo | O que é |
|---|---|
| **Célula** | uma combinação solver × versão × instância, medida 20 vezes |
| **Tempo de parede** | tempo de relógio do início ao fim do processo do solver |
| **Provar ótimo** | achar a melhor solução **e** certificar que nada é melhor (`status=optimal`) |
| **Mediana** | valor do meio dos 20 tempos; robusta a uma repetição lenta isolada |
| **CV** | desvio-padrão ÷ média (%); o ruído relativo da célula |
| **IC 95 %** | faixa onde a mediana verdadeira provavelmente está; se dois ICs se sobrepõem, a diferença pode ser só ruído |
| **Bootstrap** | como estimamos o IC da mediana: reamostrar os 20 tempos milhares de vezes |
| **Gap** | para quem não provou ótimo: `(incumbent − dual) / incumbent`; menor = mais perto |
| **Censura** | um tempo que bateu nos 60 s: sabemos só que é "≥ 60 s", não quanto |

Explicação do zero em [`10-piloto.md`](10-piloto.md).

## 3. Taxa de prova de ótimo (T1)

| Instância | Resultado em todas as 9 versões |
|---|---|
| scp41 (200×1000) | 100 % ótimo — mas em ~0,03 s (piso de medição; só correção, D6) |
| scpa1 (300×3000) | 100 % ótimo |
| scpc1 (400×4000) | 100 % ótimo |
| scpnre1 (500×5000) | 0 % — ninguém prova ótimo em 60 s |

**O que isso já diz.** Nas três instâncias "limpas" a taxa de prova não separa as
versões (todas 100 %): o sinal de evolução tem de vir do **tempo**. Em scpnre1
ninguém prova: ela entra só pela via do **gap**. Ou seja, a taxa de prova sozinha
não responde à pergunta — o tempo e o gap carregam a análise.

## 4. Tempo até o ótimo, por versão (F1) — o resultado central

Mediana dos 20 tempos por célula, com IC 95 % por bootstrap (a barra vertical).
Só execuções que **provaram** ótimo. Um painel por solver; comparação **dentro**
de cada solver (as escalas entre solvers diferem).

### scpa1 (300×3000)

![Tempo até o ótimo em scpa1, por versão, com IC 95%](../analysis/02-campaign-exploratory/figures/f1-time-to-optimal-scpa1.png)

### scpc1 (400×4000)

![Tempo até o ótimo em scpc1, por versão, com IC 95%](../analysis/02-campaign-exploratory/figures/f1-time-to-optimal-scpc1.png)

**Como ler:** altura = quão rápido; inclinação entre versões = evoluiu? Barras que
se sobrepõem = sem evidência de diferença.

Os números (mediana em segundos; CV é o ruído relativo):

| Solver | Versão | scpa1 mediana | CV | scpc1 mediana | CV |
|---|---|---:|---:|---:|---:|
| GLPK | 4.60 | 9,42 s | 1,3 % | 6,19 s | 3,4 % |
| GLPK | 4.65 | 8,09 s | 1,6 % | 5,43 s | 2,3 % |
| GLPK | 5.0 | 8,08 s | 1,5 % | 5,49 s | 1,8 % |
| CBC | 2.9.10 | 1,20 s | 23,0 % | 1,12 s | 9,1 % |
| CBC | 2.10.8 | 1,17 s | 10,1 % | 1,12 s | 9,6 % |
| CBC | 2.10.13 | 1,22 s | 9,0 % | 1,12 s | 10,3 % |
| HiGHS | 1.2.2 | 7,59 s | 17,4 % | 4,65 s | 22,1 % |
| HiGHS | 1.9.0 | 7,61 s | 17,5 % | 4,21 s | 20,8 % |
| HiGHS | 1.15.1 | 7,35 s | 19,8 % | 4,51 s | 18,0 % |

### Interpretação, solver a solver

**GLPK — a única evolução de tempo clara.** É o mais lento, mas de longe o mais
**estável** (CV 1–3 %, barras minúsculas). De 4.60 para 4.65 o tempo cai ~14 %
(9,42 → 8,09 s); de 4.65 para 5.0 **não muda** (8,09 → 8,08 s; os ICs se tocam).
A leitura: o ganho do GLPK aconteceu **dentro da série 4.x**, não na virada para
o 5.0. Dois endpoints (4.60 vs 5.0) veriam só "14 % mais rápido" e esconderiam
*quando* — é o argumento da decisão 008 (três pontos, não dois) confirmado com
dado real.

**CBC — o mais rápido, e plano.** ~1,1–1,2 s, com as três versões dentro das
barras umas das outras (razões 0,98–1,02×). Sem evidência de mudança de tempo de
2019 (2.9.10) a 2026 (2.10.13) nessas instâncias. O CV alto do baseline em scpa1
(23 %) é um sinal de outra coisa: a versão é tão rápida que o tempo começa a se
misturar ao ruído de medição — perto do piso, o relógio manda mais que o solver.

**HiGHS — ruidoso, sem tendência.** CV 17–22 %, barras largas. As medianas sobem
e descem poucos % entre versões, mas **todos os ICs se sobrepõem** — não há
evolução de tempo que o intervalo sustente. O ruído em si é um achado: o HiGHS é
mais sensível à semente/ao ambiente que os outros (coerente com D2, em que variar
a semente dominou a variância).

**Robustez.** As conclusões coincidem em scpa1 e scpc1 — dois tamanhos à mesma
densidade. O segundo ponto de tempo (scpc1, decisão D5) **confirmou** o padrão em
vez de contradizê-lo, o que dá confiança de que não é artefato de uma instância só.

## 5. Razão nova/antiga (quanto mudou, em um número)

Mediana de cada versão ÷ mediana do baseline do mesmo solver. < 1 = mais rápido
que o baseline.

| Solver | baseline | interior | recente |
|---|---|---|---|
| GLPK | 4.60 = 1,00× | 4.65 = 0,86× | 5.0 = 0,86× (scpa1) / 0,89× (scpc1) |
| CBC | 2.9.10 = 1,00× | 2.10.8 = 0,98–1,00× | 2.10.13 = 1,00–1,02× |
| HiGHS | 1.2.2 = 1,00× | 1.9.0 = 0,90–1,00× | 1.15.1 = 0,97× |

Um ganho de ~14 % num solver estável (GLPK) é **maior que o IC** — é real. Os
~0–10 % de CBC/HiGHS **competem com o ruído** das suas medições e não devem ser
lidos como evolução.

## 6. Instância difícil: gap no limite (F3)

![scpnre1: gap recomputado aos 60 s, por versão](../analysis/02-campaign-exploratory/figures/f3-scpnre1-gap-at-limit.png)

Em scpnre1 ninguém prova ótimo em 60 s, então comparamos por **gap recomputado**
(fórmula única, preservando o dual cru de cada solver).

| Solver | gap @ 60 s (as 3 versões) | incumbent | dual |
|---|---:|---:|---:|
| HiGHS | 17,2 % | 29 | 24,0 |
| CBC | 26,3 % | 29 | 21,38 (relaxação LP) |
| GLPK | 35,3 % | 34 | 22,0 |

**Leitura.** A ordem reproduz o piloto: HiGHS chega mais perto, depois CBC, depois
GLPK. Mas o achado mais forte é o que **não** varia: dentro de cada solver, as
três versões dão o **mesmo** gap, o mesmo incumbent e o mesmo dual. Em 60 s, numa
instância que ninguém resolve, **a versão não muda onde o solver chega**. A
evolução, se existe, está em *resolver mais rápido o que já resolvem* (seção 4),
não em *chegar mais longe no que não resolvem*.

Os incumbents e duais diferem entre solvers (daí recomputar o gap por uma fórmula
só): CBC usa a relaxação LP crua (21,38), HiGHS e GLPK usam limites arredondados.
O gap que cada solver imprime não é a mesma conta — por isso não se compara o gap
cru deles diretamente.

## 7. Memória de pico (secundária)

| Solver | versão | RSS mediano (scpa1) |
|---|---|---:|
| GLPK | 4.60 / 4.65 / 5.0 | ~9,3–9,6 MiB |
| CBC | 2.9.10 / 2.10.8 / 2.10.13 | ~31 MiB |
| HiGHS | 1.2.2 | 165 MiB |
| HiGHS | 1.9.0 | 123 MiB |
| HiGHS | 1.15.1 | 162 MiB |

A memória separa os três por ordem de grandeza e é bem mais **estável** que o
tempo. O HiGHS troca memória por velocidade. Curiosamente, a memória mostra no
HiGHS um sinal que o tempo esconde no ruído (1.9.0 gasta ~25 % menos). É
diagnóstico, não o objetivo — mas ilustra por que se registra mais de uma métrica:
a resposta de serviço (tempo) pode ser ruidosa enquanto um recurso interno
(memória) é limpo.

## 8. Resumo dos achados

1. **GLPK** melhora ~14 % na série 4.x e estabiliza no 5.0; é lento mas
   estabilíssimo. Única evolução de tempo que o IC sustenta.
2. **CBC** é o mais rápido e plano entre 2019 e 2026 nessas instâncias.
3. **HiGHS** é rápido mas ruidoso, sem tendência de tempo distinguível do ruído.
4. Na instância difícil (scpnre1) a **versão não altera** o gap, incumbent ou
   dual de cada solver em 60 s.
5. Memória: GLPK ≪ CBC ≪ HiGHS, estável; sinal limpo no HiGHS (1.9.0 mais enxuto).

## 9. Limitações (ameaças à validade)

- **Uma máquina** (i5, WSL2); tempos não comparáveis a outras máquinas. WSL
  esconde frequência/turbo/pinning do Linux; turbo controlado manualmente pelo
  Windows ([`06-ambiente.md`](06-ambiente.md)).
- **Ruído alto** em HiGHS/CBC (CV até 23 %); por isso o IC acompanha toda mediana
  e não se afirma diferença menor que ele.
- **Entre solvers** a comparação é secundária: defaults e builds diferentes (CBC
  com a pilha COIN-OR de 2019; versões antigas compiladas com GCC 16 — [DIFF](07-dificuldades.md)).
- **Três pontos por solver** localizam a mudança como "antes/depois do meio", não
  mais fino; a campanha completa de 15 versões (Etapa 3) refina a trajetória.
- "Último do ano" pode ser um release só de correção; uma linha plana não prova
  "sem evolução" (decisão [008](../specs/decisions/008-version-selection.md)).
- Set Covering, três/quatro instâncias: não generalizar para todo MILP nem para
  toda a classe Set Covering.

---

*Revisão (AGENTS.md): aplica reportar-a-incerteza (IC por bootstrap em toda
figura de tempo, nenhuma afirmação menor que o intervalo — aula 01), comparação
honesta dentro do solver (aula 05/09), tratamento de censura em scpnre1 (não
trocar o tempo observado pelo limite), e reprodutibilidade (toda figura traça à
tabela arrumada e aos registros brutos — aula 08). Todos os números conferidos
contra `data/processed/campaign/results.csv`.*
