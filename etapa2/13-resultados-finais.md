# Etapa 2 — RESULTS: resultados finais (2ª campanha)

Documento de estudo dos resultados **finais** da Etapa 2: as figuras com a
explicação ao lado, para ler sem abrir o notebook. Critério RESULTS do barème.

A **2ª campanha é a campanha final**. A 1ª campanha
([`09-resultados.md`](09-resultados.md)) foi uma iteração anterior: encontrou
evolução de tempo só no GLPK porque a janela de versões era curta e as instâncias
fáceis demais. O diagnóstico e o redesenho estão em
[`12-iteracao-campanha-2.md`](12-iteracao-campanha-2.md), que também registra o
**piloto 3** e o fechamento da árvore de decisão (sem 3ª campanha). A análise
reproduzível está em
[`../analysis/04-campaign-expanded/analysis.ipynb`](../analysis/04-campaign-expanded/analysis.ipynb); as
figuras aqui são os arquivos que o notebook grava em
`../analysis/04-campaign-expanded/figures/`.

**Como os números chegaram aqui.** Registros brutos imutáveis em
`data/runs/harness-20261107T190905-0300/` → `pipeline.analysis.results` → tabela arrumada
`data/processed/campaign2/results.csv` → notebook → estas figuras. Nada foi
editado à mão.

---

## 1. O experimento em uma frase

**Doze versões** (4 por solver: GLPK, CBC, HiGHS) resolveram **seis instâncias**
de Set Covering da OR-Library, no i5 (WSL2, turbo desligado). São **1140
execuções, 0 erros, nenhum watchdog**. As repetições por instância e o limite
seguem o piloto 2 (decisão [`009`](../specs/decisions/009-parametros-da-campanha.md),
D7):

| Instância | tam. / densidade | repetições | limite | papel |
|---|---|---:|---:|---|
| scp41 | 200×1000, 2 % | 20 | 300 s | correção (piso ~0,03 s) |
| scpa1 | 300×3000, 2 % | 20 | 300 s | tempo (fácil) |
| scpb1 | 300×3000, 5 % | 20 | 300 s | tempo |
| scpc1 | 400×4000, 2 % | 20 | 300 s | tempo (fácil) |
| scpd1 | 400×4000, 5 % | 10 | 300 s | tempo + **sinal de evolução** |
| scpnre1 | 500×5000, 10 % | 5 | 60 s | gap |

Versões: GLPK 4.60/4.64/4.65/5.0, CBC 2.8.13/2.9.10/2.10.8/2.10.13,
HiGHS 1.2.2/1.6.0/1.9.0/1.15.1 (decisão
[`008`](../specs/decisions/008-version-selection.md)).

A pergunta primária é **a evolução dentro de cada solver**: o desempenho melhora
entre versões, e *quando*? Comparar os três solvers entre si é secundário —
builds e defaults diferentes (ver [DESC](06-ambiente.md) e [DIFF](07-dificuldades.md)).

## 2. Conceitos para ler as figuras

| Termo | O que é |
|---|---|
| **Célula** | uma combinação solver × versão × instância, medida r vezes |
| **Tempo de parede** | tempo de relógio do início ao fim do processo do solver |
| **Provar ótimo** | achar a melhor solução **e** certificar que nada é melhor (`status=optimal`) |
| **Mediana** | valor do meio dos tempos; robusta a uma repetição lenta isolada |
| **CV** | desvio-padrão ÷ média (%); o ruído relativo da célula |
| **IC 95 %** | faixa onde a mediana verdadeira provavelmente está; se dois ICs se sobrepõem, a diferença pode ser só ruído |
| **Bootstrap** | como estimamos o IC da mediana: reamostrar os tempos milhares de vezes |
| **Razão vs baseline** | mediana da versão ÷ mediana da versão mais antiga do mesmo solver; < 1 = mais rápido |
| **Gap** | para quem não provou ótimo: `(incumbent − dual) / incumbent`; menor = mais perto |

## 3. Taxa de prova de ótimo (T1)

| Instância | Resultado em todas as 12 versões |
|---|---|
| scp41 (200×1000) | 100 % ótimo — mas em ~0,03 s (piso de medição; só correção) |
| scpa1 (300×3000) | 100 % ótimo (ótimo publicado 253) |
| scpb1 (300×3000) | 100 % ótimo (ótimo publicado 69) |
| scpc1 (400×4000) | 100 % ótimo (ótimo publicado 227) |
| scpd1 (400×4000) | 100 % ótimo (ótimo publicado 60) |
| scpnre1 (500×5000) | 0 % — ninguém prova ótimo em 60 s |

**O que isso já diz.** Nas cinco instâncias "limpas" a taxa de prova não separa as
versões (todas 100 %): o sinal de evolução tem de vir do **tempo**. Em scpnre1
ninguém prova: entra só pela via do **gap**. Todas as instâncias com ótimo
publicado bateram o valor — correção verificada antes de interpretar o tempo.

## 4. O resultado central: tempo até o ótimo em scpd1 (F1)

scpd1 (400×4000, 5 %) é a instância que o piloto 2 apontou como **reveladora** —
difícil o bastante para o GLPK trabalhar ~200 s. Mediana por célula com IC 95 %
por bootstrap, só execuções que provaram ótimo. Um painel por solver; comparação
**dentro** de cada solver.

![Tempo até o ótimo em scpd1, por versão, com IC 95%](../analysis/04-campaign-expanded/figures/c2-f1-time-scpd1.png)

| Solver | Versão | mediana (s) | CV | razão vs baseline |
|---|---|---:|---:|---:|
| GLPK | 4.60 | 201,9 | 0,8 % | 1,00× |
| GLPK | 4.64 | 201,9 | 2,0 % | 1,00× |
| GLPK | 4.65 | 106,4 | 1,3 % | **0,53×** |
| GLPK | 5.0 | 106,4 | 1,8 % | 0,53× |
| CBC | 2.8.13 | 8,83 | 5,1 % | 1,00× |
| CBC | 2.9.10 | 6,60 | 4,3 % | **0,75×** |
| CBC | 2.10.8 | 6,73 | 15,4 % | 0,76× |
| CBC | 2.10.13 | 6,75 | 11,4 % | 0,76× |
| HiGHS | 1.2.2 | 9,76 | 5,1 % | 1,00× |
| HiGHS | 1.6.0 | 9,82 | 5,8 % | 1,01× |
| HiGHS | 1.9.0 | 9,93 | 8,9 % | 1,02× |
| HiGHS | 1.15.1 | 10,44 | 6,7 % | 1,07× |

### Interpretação — scpd1

- **GLPK — evolução enorme e localizada.** 4.60 ≈ 4.64 ≈ 202 s, depois **106 s**
  em 4.65 e 5.0: queda de ~47 % (**0,53×**) num passo único, com CV ~1–2 % (ICs
  longe de se tocar). A melhoria está **concentrada no release 4.65** (2018), não
  distribuída. Dois endpoints (4.60 vs 5.0) veriam "metade do tempo" sem saber que
  o salto foi em 4.65 — o argumento dos 4 pontos (decisão 008) confirmado com dado
  forte.
- **CBC — evolução real no início da linha.** 2.8.13 (8,8 s) → 2.9.10 (6,6 s),
  **~25 % mais rápido (0,75×)**, e estabiliza em 2.10.x. Esta é exatamente a
  evidência que a 1ª campanha **não tinha**: ela começava em 2.9.10 e por isso via
  o CBC plano. Incluir a versão antiga 2.8.13 (2015) revelou o ganho.
- **HiGHS — sem evolução de tempo.** 9,8 → 10,4 s, ICs sobrepostos, com uma leve
  **piora** não significativa. CV 5–9 % (instrumento firme, não ruidoso): é um
  resultado honesto de *estabilidade*, não "inconclusivo". O HiGHS já nasceu
  maduro; nos anos cobertos (2022–2026) o tempo nessas instâncias não melhora.

## 5. Robustez: o padrão nas outras instâncias de tempo (F2)

As mesmas razões vs baseline, por instância, para ver se o padrão de scpd1 se
sustenta em tamanhos/densidades diferentes.

![Evolução por solver, razão vs baseline, por instância (small multiples)](../analysis/04-campaign-expanded/figures/c2-f2-ratio-grid.png)

| Solver | Versão | scpa1 (2 %) | scpb1 (5 %) | scpc1 (2 %) | scpd1 (5 %) |
|---|---|---:|---:|---:|---:|
| GLPK | 4.65 | 0,86× | **1,27×** | 0,88× | **0,53×** |
| GLPK | 5.0 | 0,86× | 1,27× | 0,88× | 0,53× |
| CBC | 2.9.10 | 0,57× | 0,96× | 0,55× | 0,75× |
| CBC | 2.10.8 | 0,57× | 0,59× | 0,55× | 0,76× |
| HiGHS | 1.15.1 | 0,96× | 1,18× | 0,97× | 1,07× |

(baseline de cada solver = 1,00×; valores da versão mais recente mostrados como amostra)

### Leitura

- **GLPK — ganho que cresce com a dificuldade, com uma interação reveladora.** O
  4.65 melhora em todas as instâncias de **2 % de densidade** (scpa1 0,86×, scpc1
  0,88×, scpd1 0,53×) e o efeito **cresce com a dificuldade** (dramático em scpd1).
  A exceção importa: em **scpb1** (5 %, pequena) o 4.65 fica **mais lento**
  (**1,27×**, CV ~1 %). É uma **interação versão × instância** genuína, não ruído:
  a mudança do 4.65 ajuda instâncias esparsas e atrapalha numa densa pequena. Só
  aparece porque medimos várias instâncias e versões.
- **CBC — evolução real, só visível com 2.8.13.** Melhora de 2.8.13→2.9.10 em todas
  (0,55–0,96×) e de novo em 2.10.8 para scpb1 (0,59×). A 1ª campanha, começando em
  2.9.10, não tinha como ver — é o ganho direto de alongar a janela de versões.
- **HiGHS — plano, consistente.** ~1,0× (ou levemente pior) em quase tudo; a única
  exceção é scpb1 (1,18×), de novo *piora*, não melhora. Sem evolução de tempo que
  o IC sustente, coerente entre instâncias.

## 6. Instância difícil: gap no limite (F3)

Em scpnre1 ninguém prova ótimo em 60 s; comparamos por **gap recomputado** (fórmula
única, preservando o dual cru de cada solver).

| Solver | gap @ 60 s (as 4 versões) |
|---|---:|
| HiGHS | 17,2 % |
| CBC | 25,1–26,3 % |
| GLPK | 35,3 % |

**Leitura.** A ordem reproduz a 1ª campanha e o piloto: HiGHS chega mais perto,
depois CBC, depois GLPK. O achado mais forte é o que **não** varia: dentro de cada
solver, as quatro versões dão praticamente o **mesmo** gap. (Único movimento: CBC
2.8.13 em 25,1 % vs 26,3 % das demais — minúsculo.) Em 60 s, numa instância que
ninguém resolve, **a versão não muda onde o solver chega**. A evolução está em
*resolver mais rápido o que já resolvem* (scpd1), não em *chegar mais longe no que
não resolvem*.

## 7. Memória de pico (secundária)

RSS mediano em scpa1 (MiB):

| Solver | versões | RSS mediano |
|---|---|---:|
| GLPK | 4.60–5.0 | ~9,3–9,6 |
| CBC | 2.8.13 | ~42 |
| CBC | 2.9.10–2.10.13 | ~31 |
| HiGHS | 1.2.2 | ~151 |
| HiGHS | 1.6.0 / 1.9.0 | ~117–119 |
| HiGHS | 1.15.1 | ~143 |

A memória separa os três por ordem de grandeza e é mais estável que o tempo. O
HiGHS troca memória por velocidade. O CBC 2.8.13 (pilha COIN-OR de 2015) gasta
~35 % mais memória que a linha 2.9/2.10 — um sinal de evolução que acompanha o
ganho de tempo. É diagnóstico, não o objetivo, mas ilustra por que se registra mais
de uma métrica.

## 8. Resumo dos achados

O redesenho **funcionou**: a 2ª campanha vê evolução que a 1ª não via.

1. **GLPK — evolução forte e localizada.** Tempo cai ~47 % em 4.65 (2018) em scpd1
   (e 12–14 % nas instâncias de 2 %), CV ~1 %. Ganho de um release específico, que
   **cresce com a dificuldade** da instância — invisível nas fáceis.
2. **CBC — evolução real no início da linha**, revelada ao incluir 2.8.13 (2015):
   ~25–45 % mais rápido em 2.9.10/2.10.8. O ganho direto de alongar a janela.
3. **HiGHS — sem evolução de tempo distinguível** (2022–2026), com ICs que a
   sustentam (CV 5–9 %, não "instrumento fraco"). Resultado honesto de
   *estabilidade*, não inconclusivo.
4. **Interação versão × instância:** GLPK 4.65 acelera instâncias esparsas e
   **desacelera** a scpb1 densa (1,27×) — achado que só emerge com múltiplas
   instâncias e versões.
5. Na instância difícil (scpnre1) a **versão não altera** o gap de cada solver em
   60 s; ordem HiGHS < CBC < GLPK.
6. Memória: GLPK ≪ CBC ≪ HiGHS, estável; CBC 2.8.13 mais gastão que a linha nova.

## 9. Limitações (ameaças à validade)

- **Instâncias não estressam CBC/HiGHS a tempos altos.** scpd1 força o GLPK (~200 s)
  mas CBC/HiGHS a resolvem em < 11 s; a evidência de evolução deles vem de
  diferenças menores (ainda com IC honesto). O **piloto 3** (scpe1/scpnrf1) foi
  executado para achar uma instância que os forçasse a dezenas de segundos **e
  ainda resolvesse**: não existe ao nosso alcance — scpe1 é piso (1–3,5 s) e
  scpnrf1 estoura o limite para GLPK/CBC (tempo censurado), resolvendo só no HiGHS,
  e perto do teto. Isso fecha a árvore de decisão (sem 3ª campanha) e **adia o
  teste de evolução de tempo de CBC/HiGHS para a Etapa 3**
  ([`12-iteracao-campanha-2.md`](12-iteracao-campanha-2.md)).
- **Uma máquina** (i5, WSL2); tempos não comparáveis a outras máquinas. WSL esconde
  frequência/turbo/pinning; turbo controlado manualmente pelo Windows
  ([`06-ambiente.md`](06-ambiente.md)).
- **Ruído** em HiGHS/CBC nas instâncias fáceis (CV até ~23 % perto do piso); por
  isso o IC acompanha toda mediana e não se afirma diferença menor que ele.
- **Entre solvers** a comparação é secundária: defaults e builds diferentes (CBC
  2.8.13 com a pilha COIN-OR de 2015; versões antigas compiladas com GCC 16 —
  [DIFF](07-dificuldades.md)).
- **Quatro pontos por solver** localizam a mudança como "entre releases vizinhos",
  não mais fino; a trajetória completa fica para a Etapa 3.
- Set Covering, seis instâncias: não generalizar para todo MILP nem para toda a
  classe Set Covering.

---

*Revisão (AGENTS.md): aplica reportar-a-incerteza (IC por bootstrap em toda figura
de tempo, nenhuma afirmação menor que o intervalo — aula 01), comparação honesta
dentro do solver e separação achado × inconclusivo por critério explícito
(aula 05/09), tratamento de censura em scpnre1 e no piloto 3 (não trocar o tempo
observado pelo limite), e reprodutibilidade (toda figura traça à tabela arrumada e
aos registros brutos — aula 08). Todos os números conferidos contra
`data/processed/campaign2/results.csv`.*
