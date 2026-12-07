# Instâncias usadas no estudo (Etapa 2)

Todas são instâncias de **Set Covering** da **OR-Library** (J. E. Beasley, Brunel University
London). Fonte e formato: <https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html>.
Os arquivos brutos estão em `data/raw/orlib/*.txt`; o Nix os converte para `.mps` e confere o
SHA-256 de cada modelo contra `data/expected/orlib-mps.sha256`, para que todas as versões
resolvam **exatamente o mesmo modelo**.

> **Legenda.** **(dado)** = calculado dos arquivos brutos em `data/raw/orlib/` ou de
> `data/processed/*/results.csv`. **(hipótese)** = explicação plausível, não testada.

---

## 1. O problema (Set Covering)

Dados *m* elementos (linhas) e *n* subconjuntos (colunas), cada coluna com um custo, escolher o
**conjunto de colunas de menor custo total que cobre todas as linhas**.

```
minimizar    Σ_j  c_j · x_j
sujeito a    Σ_{j cobre i}  x_j  ≥ 1      para cada linha i = 1..m
             x_j ∈ {0, 1}                  para cada coluna j = 1..n
```

- **Variáveis:** *n* variáveis binárias (uma por subconjunto).
- **Restrições:** *m* restrições de cobertura.
- **Por que serve para o estudo:** modelo binário, estático e compacto; cabe em um `.mps` e roda
  por linha de comando em qualquer solver, sem código específico por solver. NP-difícil.
- **Formato do arquivo OR-Library:** `m n`; custos das *n* colunas; para cada linha, quantas
  colunas a cobrem e quais.

**Como cada característica influencia o solver (dado de contexto, mecanismo é hipótese):**
- **Tamanho (m × n):** mais variáveis e restrições deixam a relaxação linear mais cara.
- **Densidade** (fração de 1s na matriz): mais colunas cobrindo cada linha significa mais
  escolhas equivalentes, relaxações linear mais "fracas" para provar o ótimo e mais trabalho de
  cortes. Com densidade alta, uma cobertura barata usa poucas colunas (por isso o ótimo de
  scpb1 e scpd1 é pequeno: 69 e 60).
- **Custos:** nestes conjuntos os custos vão de 1 a 100 (100 valores distintos). Isso dá
  diferenças reais entre colunas, que o solver explora com limites e podas.

---

## 2. Resumo das instâncias

| Instância | Papel no estudo | Linhas × colunas | Não-zeros | Densidade | Ótimo | Resolve? |
|---|---|---|---|---|---|---|
| **scp41** | correção | 200 × 1000 | 4 009 | 2,00 % | 429 | sim, ~0,03 s |
| **scpa1** | tempo | 300 × 3000 | 18 091 | 2,01 % | 253 | sim, ~1–9 s |
| **scpb1** | tempo | 300 × 3000 | 44 921 | 4,99 % | 69 | sim, ~2–11 s |
| **scpc1** | tempo | 400 × 4000 | 32 041 | 2,00 % | 227 | sim, ~1–6 s |
| **scpd1** | tempo (sinal principal) | 400 × 4000 | 80 143 | 5,01 % | 60 | sim, ~7–202 s |
| **scpnre1** | gap no limite | 500 × 5000 | 249 448 | 9,98 % | sem ótimo provado | não em 60 s |

Estatísticas estruturais (dado, calculadas dos `.txt`):

| Instância | Colunas cobrindo cada linha (mín / média / máx) | Linhas cobertas por cada coluna (mín / média / máx) | Custos |
|---|---|---|---|
| scp41 | 11 / 20,0 / 30 | 1 / 4,0 / 11 | 1–100, média 50,0 |
| scpa1 | 40 / 60,3 / 81 | 1 / 6,0 / 17 | 1–100, média 50,6 |
| scpb1 | 119 / 149,7 / 192 | 4 / 15,0 / 29 | 1–100, média 50,6 |
| scpc1 | 58 / 80,1 / 104 | 1 / 8,0 / 21 | 1–100, média 50,9 |
| scpd1 | 162 / 200,4 / 240 | 7 / 20,0 / 39 | 1–100, média 50,9 |
| scpnre1 | 445 / 498,9 / 560 | 28 / 49,9 / 72 | 1–100, média 51,1 |

**Medianas de tempo até o ótimo (dado, campanha 2, em s; versão mais antiga → mais nova):**

| Instância | GLPK | CBC | HiGHS |
|---|---|---|---|
| scp41 | 0,03 → 0,03 | 0,07 → 0,03 | 0,03 → 0,07 |
| scpa1 | 9,41 → 8,10 | 2,07 → 1,22 | 7,58 → 7,24 |
| scpb1 | 8,36 → 10,58 | 3,15 → 1,92 | 7,59 → 8,98 |
| scpc1 | 6,24 → 5,49 | 2,02 → 1,10 | 4,56 → 4,41 |
| scpd1 | 201,88 → 106,42 | 8,83 → 6,75 | 9,76 → 10,44 |

Repetições por instância: 20 (scp41, scpa1, scpb1, scpc1), 10 (scpd1), 5 (scpnre1). Limite de
300 s (60 s em scpnre1). Todas as execuções das cinco primeiras terminaram em `optimal`.

---

## 3. Origem e organização da OR-Library

Segundo a página da OR-Library:

- **Conjuntos 4, 5, 6 e A–E** vêm de J. E. Beasley, "An algorithm for set covering problems",
  *European Journal of Operational Research* 31 (1987) 85–93; os conjuntos 4, 5 e 6 são
  originalmente do artigo de Balas e Ho. Para esses arquivos, **o valor ótimo está no artigo**.
- **Conjuntos E–H "NR"** (`scpnre*`, `scpnrf*`, `scpnrg*`, `scpnrh*`) vêm de J. E. Beasley, "A
  lagrangian heuristic for set-covering problems", *Naval Research Logistics* 37 (1990)
  151–164. Para esses arquivos **só há valores heurísticos** no artigo, não ótimos provados.
- **Cuidado com o nome:** `scpe1` (conjunto E de 1987) **não** é `scpnre1` (conjunto E de
  1990). Têm tamanhos e papéis bem diferentes.

---

## 4. Cada instância em detalhe

### scp41 — a instância de correção
- **Características (dado):** 200 × 1000, densidade 2 %, cada linha coberta por 11–30 colunas,
  ótimo 429 (conjunto 4).
- **Comportamento (dado):** resolve em ~0,03 s em quase todas as versões (0,07 s em CBC 2.8.13
  e HiGHS 1.15.1).
- **Por que usamos:** ela **não mede tempo**. Está abaixo do piso de medição (o custo de
  iniciar o processo e ler o modelo domina). O papel é **correção**: confirmar que cada uma
  das 12 versões acha o ótimo conhecido (429) antes de interpretar qualquer tempo. Nas 240
  execuções, o objetivo foi sempre 429.
- **Conexão com a proposta:** a Etapa 1 pediu validar as medições; esta é a verificação de
  sanidade barata.

### scpa1 — tempo, pequena e esparsa
- **Características (dado):** 300 × 3000, densidade 2,01 %, 18 091 não-zeros, cada linha coberta
  por 40–81 colunas, ótimo 253 (conjunto A).
- **Comportamento (dado):** CBC ~1,2 s, HiGHS ~7,2–7,6 s, GLPK ~8,1–9,4 s.
- **Papel:** tempo até o ótimo. É a primeira instância "de verdade": resolve, mas rápido.
  Mostra o início do sinal (GLPK 9,4 → 8,1 s, ~14 %) que o ruído quase engole.
- **Observação (dado):** aqui o CV do CBC/HiGHS chega a 17–23 %, perto do piso de medição; por
  isso o IC é necessário.

### scpb1 — tempo, pequena e densa
- **Características (dado):** mesmas dimensões de scpa1 (300 × 3000), mas **densidade 4,99 %**
  (44 921 não-zeros) e cada linha coberta por 119–192 colunas; ótimo 69 (conjunto B).
- **Papel:** isolar o efeito da **densidade** mantendo o tamanho. Comparando scpa1 × scpb1 só
  muda a densidade; comparando scpb1 × scpd1 muda o tamanho.
- **Por que é importante (dado):** é onde o GLPK **piora** a partir do 4.65 (8,3 → 10,6 s, 1,27×,
  CV ~1 %), contrariando o padrão das outras. Também é onde o CBC tem uma segunda queda (2.10.8,
  3,03 → 1,87 s).
- **Cuidado:** os slides explicam a piora do GLPK por ser "densa". Mas scpd1 também tem ~5 % e o
  GLPK melhora ali. A explicação mais honesta é "densa e pequena", como **hipótese**.

### scpc1 — tempo, média e esparsa
- **Características (dado):** 400 × 4000, densidade 2,00 %, 32 041 não-zeros, cada linha coberta
  por 58–104 colunas, ótimo 227 (conjunto C).
- **Comportamento (dado):** CBC ~1,1 s, HiGHS ~4,2–4,6 s, GLPK ~5,5–6,2 s.
- **Papel:** variar o **tamanho** mantendo a densidade de scpa1 (2 %). Junto com scpa1 mostra o
  que acontece ao crescer de 300×3000 para 400×4000 com densidade fixa.
- **Observação:** curiosamente é mais rápida que scpa1 para HiGHS e GLPK, apesar de maior. Isso
  lembra que **tamanho e densidade não bastam** para prever dificuldade — a estrutura dos custos
  e da cobertura também conta (hipótese).

### scpd1 — tempo, a mais difícil que resolve (sinal principal)
- **Características (dado):** 400 × 4000, **densidade 5,01 %**, 80 143 não-zeros, cada linha
  coberta por 162–240 colunas, cada coluna cobre em média 20 linhas, ótimo 60 (conjunto D).
- **Comportamento (dado):** GLPK ~202 s (4.60/4.64) → ~106 s (4.65/5.0); CBC ~6,6–8,8 s; HiGHS
  ~9,8–10,4 s. Nenhuma execução estoura 300 s (a mais lenta do piloto foi ~232 s).
- **Papel:** é a instância que **carrega o sinal de evolução**. O piloto 2 a escolheu porque
  faz o GLPK trabalhar por minutos e, assim, a diferença entre versões fica muito acima do
  ruído (CV ~1–2 %). Por ser a mais cara, tem **r = 10** (r=20 custaria ~4 h só nela).
- **Limitação (dado):** CBC e HiGHS resolvem em <11 s, então a evidência de evolução deles vem
  de diferenças pequenas.
- **Risco:** o GLPK (~202 s) está relativamente perto do limite de 300 s. Uma instância
  ligeiramente mais difícil já seria censurada.

### scpnre1 — gap no limite (a que ninguém resolve)
- **Características (dado):** **500 × 5000, densidade 9,98 %**, 249 448 não-zeros (3× scpd1),
  cada linha coberta por 445–560 colunas. Conjunto "NRE" do artigo de 1990, que só traz valores
  **heurísticos**, não ótimos provados.
- **Comportamento (dado):** em 60 s nenhuma execução prova o ótimo (100 % `feasible_limit`).
  A melhor solução achada por CBC e HiGHS tem custo 29; a do GLPK, 34. Limites inferiores:
  HiGHS 24, CBC ~21,4–21,7, GLPK 22. Gaps: HiGHS 17,2 %, CBC ~26 %, GLPK 35,3 %.
- **Papel:** representar a classe de problemas que **ninguém resolve no tempo dado**. A
  métrica passa a ser o **gap**, não o tempo. A pergunta é: a versão nova chega mais perto?
- **Resultado (dado):** não. Dentro de cada solver, a versão não muda o gap. Isso é
  informativo: a evolução é "resolver mais rápido o que já resolve", não "alcançar mais".
- **Por que 60 s e r = 5:** é barata de rodar, pois todas estouram o limite; r=5 basta porque
  o gap é muito estável (CV baixo). Mantida igual à primeira campanha para ser comparável.

---

## 5. Por que esse conjunto (a lógica do desenho)

| Pergunta | Instâncias que respondem |
|---|---|
| Cada versão acha o ótimo certo? | scp41 (e os ótimos publicados das outras quatro) |
| O padrão se repete em tamanhos diferentes? | scpa1 (300×3000) vs scpc1 (400×4000), mesma densidade 2 % |
| A densidade altera o padrão? | scpa1 vs scpb1 (300×3000, 2 % vs 5 %); scpc1 vs scpd1 (400×4000, 2 % vs 5 %) |
| Onde a evolução fica visível acima do ruído? | scpd1 |
| O que acontece quando nada resolve? | scpnre1 (gap) |

É o **fatorial 2×2 tamanho × densidade** (a: 300×3000/2 %, b: 300×3000/5 %, c: 400×4000/2 %,
d: 400×4000/5 %) mais uma instância de correção (scp41) e uma de gap (scpnre1). Isso implementa
a decisão da Etapa 1 de **fixar uma classe de problema** e deixar apenas versão e
tamanho/densidade variarem.

**Por que instâncias da OR-Library e não geradas?** São públicas, consagradas e com **ótimo
conhecido** (conjuntos A–D e 4), o que permite verificar a correção. (A proposta previa também
um gerador sintético; a campanha final usa só OR-Library.)

---

## 6. Instâncias testadas no piloto 3 e descartadas

O piloto 3 procurou uma instância que forçasse CBC e HiGHS a dezenas de segundos **e ainda
resolvesse**. Nenhuma serviu, e isso fechou a árvore de decisão sem uma terceira campanha.

| Instância | Características (dado) | Resultado no piloto 3 (dado) | Por que descartada |
|---|---|---|---|
| **scpe1** | 50 × 500, densidade 19,66 %, **custo unitário (todos 1)**, ótimo 5 | resolve em ~1,3 s (CBC), ~2,1 s (HiGHS), ~3,1 s (GLPK) | **Piso**: fácil demais; diferenças de versão ficam abaixo do ruído. |
| **scpnrf1** | 500 × 5000, densidade 19,97 %, 499 314 não-zeros | HiGHS resolve (~225 s, ótimo 14); CBC acha 14 mas não prova; GLPK acha só 17; ambos estouram o limite | **Censurada** para GLPK e CBC: o tempo observado seria o limite, não o tempo real. |

**Lição (dado):** entre "resolve em segundos" (scpe1) e "estoura o limite" (scpnrf1) não existe,
ao nosso alcance, uma instância no meio que force CBC/HiGHS e ainda resolva. É a base do
"trabalho futuro" (mais versões, timeout maior, instâncias mais difíceis).

---

## 7. Limitações das instâncias (ameaças à validade)

- **Uma só classe (Set Covering) e 5 instâncias de tempo:** não generalizar para todo MILP.
- **CBC e HiGHS não são estressados:** resolvem scpd1 em <11 s, então as medições deles ficam
  mais perto do ruído do que as do GLPK.
- **Interações versão × instância** (GLPK em scpb1) só aparecem com várias instâncias, mas com
  apenas uma instância por célula tamanho × densidade não dá para separar o efeito de
  tamanho, densidade e "essa instância específica".
- **Uma instância por combinação:** `scpa1..scpa5` etc. existem na OR-Library; usamos só a
  primeira de cada conjunto. Variar instâncias do mesmo conjunto separaria "a instância" do
  "tipo de instância".
- **Limite de 300 s:** instâncias um pouco mais difíceis que scpd1 seriam censuradas para o GLPK.

---

## 8. Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| Por que Set Covering? | Binário, estático, compacto, roda por CLI em qualquer solver; isola o fator "versão". |
| Por que essas seis? | Papéis distintos: correção (scp41), tempo em grade 2×2 tamanho × densidade (a–d), gap (nre1). |
| Por que só uma instância de cada conjunto? | Orçamento: 1140 execuções ≈ 8 h. Limitação declarada. |
| Por que scp41 se resolve em 0,03 s? | Não é para medir tempo; é para checar correção do ótimo (429). |
| Por que scpd1 tem só 10 repetições? | É a mais cara (GLPK ~200 s); o piloto mostrou que r=10 dá IC de ±7–10 % na pior célula. |
| Por que scpnre1 tem 60 s? | Ninguém resolve; mede-se o gap no limite, barato e comparável à 1ª campanha. |
| Como garantem que todos resolvem o mesmo modelo? | O Nix converte `.txt` → `.mps` e confere o SHA-256 contra `data/expected/orlib-mps.sha256`. |
| O que é "ótimo publicado"? | Valor ótimo do artigo de Beasley (1987) para scp4, A–E. Para scpnre1 só há valor heurístico. |
