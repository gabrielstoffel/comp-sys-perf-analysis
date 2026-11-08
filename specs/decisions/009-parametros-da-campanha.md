# Decisão 009 — parâmetros da campanha, fixados pelo piloto (D1–D4, D6)

**Data:** 2026-11-06 · **Estado:** decidido com base no piloto · **Fonte dos números:** notebook `analysis/01-pilot-exploratory/analysis.ipynb` sobre `data/processed/pilot/results.csv` (campanhas `harness-20261106T175217/175635/180102`)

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

## D5 — conjunto de instâncias: **{scp41, scpa1, scpc1, scpnre1}**

**Contexto.** O piloto deixou o tempo medido apoiado em uma única instância limpa
(scpa1): scp41 é piso de correção (D6) e scpnre1 nunca prova ótimo em 60 s (D3).
Uma conclusão sobre evolução de versões baseada num só ponto de tempo é frágil.

**Evidência — dimensões e densidade (conferidas dos arquivos brutos, não de
memória; nº de não-zeros = inteiros no arquivo − cabeçalho − custos − linhas de
contagem):**

| instância | linhas × colunas | não-zeros | densidade | papel |
|---|---|---:|---:|---|
| scp41 | 200 × 1000 | 4009 | 2,0 % | piso de correção (D6) |
| scpa1 | 300 × 3000 | 18091 | 2,0 % | tempo (único ponto limpo no piloto) |
| scpb1 | 300 × 3000 | 44921 | 5,0 % | candidata — mais densa |
| scpc1 | 400 × 4000 | 32043 | 2,0 % | **adicionada** — segundo ponto de tempo |
| scpnre1 | 500 × 5000 | 249448 | 10,0 % | gap no limite (D3) |

As densidades batem com os parâmetros publicados da OR-Library (conjuntos 4/A/B/C/
NRE: 2/2/5/2/10 %). A densidade, mais que o tamanho bruto, governa a dificuldade
em cobertura de conjuntos.

**Decisão.** Acrescentar **scpc1**, fechando o conjunto em **{scp41, scpa1, scpc1,
scpnre1}**. scpc1 tem a **mesma densidade** de scpa1 (2 %) e é ~33 % maior — é um
segundo nível controlado de *tamanho* a densidade fixa. Isso faz o tempo-até-ótimo
por versão apoiar-se em dois pontos limpos (3000 e 4000 colunas) e testa se a
tendência de evolução dos solvers se mantém ao escalar a instância.

**Por que não scpb1.** scpb1 é 2,5× mais densa que scpa1; é provável que fique
*na fronteira* dos 60 s (células misturando `optimal` e `feasible_limit` entre
repetições), o que suja a métrica de tempo e duplica em parte o papel de scpnre1
(comparação por gap). scpc1, à mesma densidade de scpa1, deve resolver no mesmo
regime de segundos.

**Custo.** scpc1 ~33 % maior que scpa1 à mesma densidade ⇒ tempo de solve da mesma
ordem (segundos). A r=20, 9 versões, acrescenta grosso modo a fatia de scpa1 —
ordem de **+1 h**, dentro do orçamento de ~4 h (D1). Se alguma versão estourar os
60 s em scpc1, essas células ficam limitadas a 60 s × 20 × nº-versões e são
reportadas por gap como scpnre1 — custo ainda limitado.

**Limitação registrada.** O tempo de solve de scpc1 **não** foi medido no piloto;
a decisão apoia-se no perfil tamanho/densidade. Se for preciso certeza antes de
gastar ~1 h, o movimento limpo é incluir scpc1 num piloto curto primeiro; dado o
folga de orçamento, incluí-la direto na campanha é aceitável e está declarado.

## D6 — papel de scp41: **só verificação de correção**

**Evidência.** scp41 resolve em ~0,039 s (próximo ao custo de iniciar o processo);
o CV varia de 1 % a 36 % entre células — reflete o piso de medição, não ruído do
solver.

**Decisão.** scp41 serve só para **conferir correção** (bate o ótimo 429), não
para comparar tempos. A falta de uma instância intermediária entre scp41 e scpa1
fica como limitação; candidatas para a campanha/Etapa 3: `scpb1`, `scpc1`.

## D7 — 2ª campanha: instâncias novas e parâmetros, fixados pelo piloto 2

**Contexto.** A 1ª campanha achou evolução de tempo só no GLPK; por isso
acrescentaram-se versões (4 por solver, decisão 008) e instâncias mais difíceis.
O **piloto 2** ([`scripts/run-pilot-2.sh`], `data/processed/pilot2/results.csv`, notebook
`analysis/03-pilot-expanded/analysis.ipynb`) mediu as duas instâncias novas em 12 versões,
r=3, 300 s, sementes variando (72 execuções, 0 erros).

**Evidência.**

| instância | status | ótimo (publicado) | tempo/execução | pior CV |
|---|---|---|---|---|
| scpb1 | 36/36 `optimal` | 69 ✓ | 1–13 s | 19,8 % (uma célula HiGHS) |
| scpd1 | 36/36 `optimal` | 60 ✓ | GLPK ~200 s (máx 232 s < 300 s); demais < 11 s | 17,8 % |

Achado central: em **scpd1**, o GLPK cai de ~204 s (4.60/4.64) para ~108 s
(4.65) — ~2× — com CV de 1–8 %. O mesmo passo em scpa1 (fácil) era 9,4→8,1 s,
quase dentro do ruído. **A instância mais difícil faz a evolução aparecer**, que
era a hipótese do redesenho. Confirma também que scpd1/scpb1 **resolvem** (não
são instâncias de gap).

**Decisão (parâmetros da 2ª campanha, em `scripts/run-campaign-2.sh`):**

- **scpb1**: instância de tempo, **r=20** (barata, ~1–13 s).
- **scpd1**: instância de tempo, **r=10** a 300 s. É a cara (~200 s no GLPK) e a
  que carrega o sinal; o salto de 2× domina o CV de ~8 %, então r=10 (~2 h,
  meia-largura IC ~±7–10 % na pior célula) resolve as diferenças grandes sem o
  custo de ~4 h do r=20. As células ruidosas são do HiGHS, onde as diferenças
  são pequenas de qualquer modo.
- **scpnre1**: **60 s, r=5**, inalterada (instância de gap, comparável à 1ª
  campanha).
- Instâncias fáceis (scp41, scpa1, scpb1, scpc1): 300 s de guarda, **r=20**.
- **Custo total estimado ~4,2 h** (tempos/execução medidos no piloto × r).

Nenhum parâmetro é estimado a dedo: cada um sai dos números do piloto 2.

## Consequências

- Gerar o projeto da campanha com `r=20`, sementes variando, limite 60 s,
  instâncias `scp41,scpa1,scpc1,scpnre1` (D5) —
  ([`../../etapa2/11-proximos-passos.md`](../../etapa2/11-proximos-passos.md) §3).
  Automatizado em `scripts/run-campaign.sh`.
- Toda figura da análise reporta o IC; nenhuma conclusão afirma diferença menor
  que a incerteza medida.
