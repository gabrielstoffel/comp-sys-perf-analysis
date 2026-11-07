# Decisão 009 — parâmetros da campanha, fixados pelo piloto (D1–D4, D6)

**Data:** 2026-11-06 · **Estado:** decidido com base no piloto · **Fonte dos números:** notebook `analysis/etapa2-pilot.ipynb` sobre `data/processed/pilot/results.csv` (campanhas `harness-20261106T175217/175635/180102`)

## Contexto

O piloto ([`../../etapa2/10-piloto.md`](../../etapa2/10-piloto.md)) mediu a
variabilidade da medição no i5 (3 campanhas, 207 execuções: scp41 e scpa1 ×
9 versões com semente fixa e variando, r=5; scpnre1 × 9 versões, r=3) para fixar
os parâmetros da campanha. O piloto validou o instrumento (207/207 `process_exit`,
nenhum erro, nenhum watchdog disparado; todas as execuções de scp41/scpa1 deram o
ótimo publicado 429/253). As decisões abaixo saem de regras aplicadas aos dados,
não de escolha a dedo.

Métrica central: **coeficiente de variação (CV)** do tempo de parede por célula
(desvio-padrão / média), sobre execuções que provaram ótimo. A precisão de uma
média é a meia-largura do IC de 95%, `t·CV/√r`.

## D2 — modo de semente: **variando**

**Evidência.** CV médio do tempo em scpa1, CBC e HiGHS (os que têm semente):

| modo | CV médio |
|---|---|
| semente fixa | 3,6 % |
| semente variando | 12,1 % (pior célula 15,1 %) |

**Decisão.** A campanha usa **sementes variando**. O salto de 3,6 % para 12,1 %
mostra que o tempo do solver depende de fato da semente — é variabilidade
algorítmica real, não só ruído de relógio. Medir com uma semente fixa reportaria o
desempenho de *uma semente de sorte*, não da *versão*. GLPK não tem semente no
branch-and-cut; suas repetições medem só ruído de tempo (registrado).

## D1 — repetições por célula: **r = 20**

**Evidência.** Usando o CV da pior célula de scpa1 com semente variando (15,1 %,
o pior caso realista, coerente com D2) e os tempos medidos no piloto:

| r | precisão (meia-largura IC 95 %) | custo da campanha (scpa1+scpnre1, 9 versões) |
|---:|---|---|
| 10 | ±10,8 % | ~1,7 h |
| **20** | **±7,2 %** | **~3,3 h** |
| 36 | ±5,1 % | ~6 h |

**Decisão.** **r = 20** (mínimo 3). *Sem meta fixa de precisão:* a disciplina não
prescreve um limiar (aula 09/05); exige **reportar o IC** e não afirmar diferenças
menores que ele (aula 01), mantendo o experimento finalizável (aula 09, "não
planeje experimentos grandes demais"). r=20 dá ±7 % na pior célula, cabe em
~3,3 h, e resolve as diferenças de ~10–15 % entre versões que o piloto sugere
(§7 do piloto). Chegar a ±5 % exigiria r≈36 (~6 h), o dobro do tempo por um terço
de melhora (curva √r) — não justificável aqui.

**Limitação registrada.** Com o ruído deste ambiente (WSL, turbo controlado só
pelo Windows), ±5 % não é atingível em orçamento razoável. A incerteza de ±7 % é
**reportada** em toda figura, não escondida. A alta variabilidade é, ela própria,
um achado sobre o ambiente de medição.

## D3 — limite de tempo de scpnre1: **manter 60 s, comparar por gap**

**Evidência.** Em scpnre1, **nenhuma** das 9 versões provou ótimo em 60 s (27/27
`feasible_limit`). Gaps recomputados (mediana, fórmula única preservando o dual
cru de cada solver):

| solver | gap @ 60 s |
|---|---|
| HiGHS | 17,2 % |
| CBC | 26,3 % |
| GLPK | 35,3 % |

**Decisão.** Manter **60 s** e comparar scpnre1 por **gap** (observação censurada —
não se substitui o tempo observado pelo limite). Testar 300 s em poucas
repetições fica como opção da Etapa 3 se houver orçamento. Entre solvers o gap só
é comparável com a mesma fórmula (feita); as definições cruas diferem (CBC usa a
relaxação LP 21,38; GLPK/HiGHS arredondam).

## D4 — folga do watchdog: **10 s**

**Evidência.** Maior estouro observado (tempo de parede − limite nativo) entre as
execuções que pararam no limite: **1,49 s**. Nenhuma execução foi morta pelo
watchdog em todo o piloto.

**Decisão.** Folga = `max(10 s, 2 × maior estouro)` = **10 s** (o piso domina). O
receio do CBC estourar muito com turbo desligado (correção/feature 008) **não** se
materializou neste piloto. O estouro continua registrado como dado, não escondido.

## D6 — papel de scp41: **só verificação de correção**

**Evidência.** scp41 resolve em ~0,039 s (próximo ao custo de iniciar o processo);
o CV varia de 1 % a 36 % entre células — reflete o piso de medição, não ruído do
solver.

**Decisão.** scp41 serve só para **conferir correção** (bate o ótimo 429), não
para comparar tempos. A falta de uma instância intermediária entre scp41 e scpa1
fica como limitação; candidatas para a campanha/Etapa 3: `scpb1`, `scpc1`.

## Consequências

- Gerar o projeto da campanha com `r=20`, sementes variando, limite 60 s
  ([`../../etapa2/11-proximos-passos.md`](../../etapa2/11-proximos-passos.md) §3).
- Decisão humana ainda aberta: o **conjunto de instâncias** da campanha (manter as
  três ou acrescentar uma intermediária) — §2 dos próximos passos.
- Toda figura da análise reporta o IC; nenhuma conclusão afirma diferença menor
  que a incerteza medida.
