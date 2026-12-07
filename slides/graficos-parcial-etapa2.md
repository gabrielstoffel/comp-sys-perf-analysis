# Gráficos da Etapa 2 (Parcial) — como foram gerados, o que mostram e por quê

Este documento explica cada figura dos slides `parcial-etapa2`. As imagens vêm de
`analysis/05-final/figures/` e são geradas pelo caderno `analysis/05-final/analysis.ipynb`
(`nix run .#analysis`). Os caminhos das imagens abaixo são relativos a `slides/`.

> **Legenda de honestidade.** Onde o texto diz **(dado)**, o número vem direto de
> `data/processed/campaign2/results.csv` (1140 execuções). Onde diz **(hipótese)**, é uma
> explicação plausível que **ainda não foi testada** — apresente como hipótese, não como fato.

---

## 0. Base comum a todos os gráficos

**Pergunta original (Etapa 1):** dentro de cada solver MILP open-source (GLPK, CBC, HiGHS), o
desempenho em Set Covering melhora entre versões — e quando? Métrica principal: **tempo até
provar o ótimo**; comparação **dentro** de cada solver.

**Como os números chegam ao gráfico (cadeia comum):**

1. `make-design` gera `designs/campaign2.csv` (uma linha por execução planejada).
2. `harness` roda cada linha e grava a saída bruta imutável.
3. `collect-results` lê a saída bruta e produz `data/processed/campaign2/results.csv`.
4. O caderno lê esse CSV, filtra e agrega, e salva PNG e PDF de cada figura.

**Agregação usada em todos os gráficos de tempo** (função `timing()` do caderno):

- Considera **só execuções com `status == optimal`** (provaram o ótimo). Nesta campanha, todas
  as execuções das cinco instâncias de tempo provaram o ótimo (1140 execuções, 0 erros, nenhum
  watchdog).
- Para cada célula (solver × versão × instância): **mediana** do `wall_seconds` e **IC 95 % por
  bootstrap da mediana** (`bootstrap_ci_median`).
- **Mediana, não média:** robusta a execuções atípicas; o bootstrap não assume normalidade.
- **Eixo y começa em 0** (`set_ylim(bottom=0)`), de propósito, para a altura não exagerar
  diferenças.
- **Cada painel na sua própria escala** (`sharey=False`): os solvers diferem em ordens de
  grandeza (GLPK ~200 s vs. CBC ~7 s em scpd1); uma escala comum esconderia a evolução de quem
  é rápido.
- **Regra de leitura:** não se afirma diferença menor que o IC.

**Versões (antigo → recente):** GLPK 4.60 · 4.64 · 4.65 · 5.0 — CBC 2.8.13 · 2.9.10 · 2.10.8 ·
2.10.13 — HiGHS 1.2.2 · 1.6.0 · 1.9.0 · 1.15.1. Repetições: 20 (scp41, scpa1, scpb1, scpc1),
10 (scpd1), 5 (scpnre1); limite de 300 s (60 s em scpnre1).

**Uma observação importante para explicar os resultados (dado).** As instâncias de tempo são
resolvidas quase no nó raiz da árvore de busca. Nas colunas `nodes` do CSV, a mediana de CBC é
**0 nós** na maioria das células (100 em CBC 2.8.13 / scpd1) e a do HiGHS é de **1 a 18 nós**.
Ou seja, o tempo dessas instâncias é dominado por **presolve + relaxação linear + planos de
corte + heurísticas** do nó raiz, e não por uma grande busca em árvore. (O GLPK não tem a coluna
de nós preenchida.) Isso ajuda a entender por que mudanças internas de um release podem ter
efeitos tão desiguais.

---

## 1. F1 — Resultado central: tempo até o ótimo em scpd1

![Tempo até o ótimo em scpd1, por versão, com IC 95% — um painel por solver](../analysis/05-final/figures/c2-f1-time-scpd1.png)

Arquivo: `analysis/05-final/figures/c2-f1-time-scpd1.{png,pdf}` · Slides 12–13.

### Como foi gerado
- Função `plot_timing(t_scpd1, "scpd1", "c2-f1-time-scpd1")`, com `plt.subplots(1, 3)`: um painel
  por solver.
- Cada versão é um **ponto com barra de erro** (`errorbar`), **sem linha ligando os pontos**:
  versão é uma categoria discreta e ordenada; uma linha sugeriria tempo interpolado entre
  releases que nunca foram medidos.
- Marcador distinto por solver (círculo, quadrado, triângulo) para ler em preto e branco.
- Ponto = mediana de 10 repetições; barra = IC 95 % por bootstrap.

### Por que usamos este gráfico
- scpd1 é a instância que o **piloto 2** apontou como reveladora: é a mais difícil que ainda
  resolve (GLPK ~200 s), então a diferença entre versões fica acima do ruído.
- Um painel por solver implementa diretamente a decisão da Etapa 1 de **comparar dentro de cada
  solver**.
- Ponto + IC (em vez de só a mediana) permite ao público julgar se duas versões são mesmo
  diferentes.

### Conexão com a proposta original
Responde diretamente "melhora entre versões — e quando?". A palavra **quando** é respondida
pelos 4 pontos por solver: a queda aparece entre dois releases vizinhos. Na Etapa 1 a proposta
era medir "quanto cada projeto evoluiu"; este é o gráfico que dá o número.

### O que mostra (dado, scpd1)
| Solver | Versões (mediana, s) | Razão vs. mais antiga |
|---|---|---|
| GLPK | 4.60: 201,9 · 4.64: 201,9 · **4.65: 106,4** · 5.0: 106,4 | **0,53×** (−47 %) |
| CBC | 2.8.13: 8,8 · **2.9.10: 6,6** · 2.10.8: 6,7 · 2.10.13: 6,8 | 0,75× (−25 %) |
| HiGHS | 1.2.2: 9,8 · 1.6.0: 9,8 · 1.9.0: 9,9 · 1.15.1: 10,4 | ~1,0× (sem ganho) |

- **GLPK:** um único degrau, concentrado no 4.65 (2018); 4.60 = 4.64 e 4.65 = 5.0. CV ~1–2 %,
  ICs muito longe de se tocar.
- **CBC:** queda de 2.8.13 para 2.9.10 e depois estabiliza.
- **HiGHS:** plano, com leve alta em 1.15.1 que os ICs não sustentam.

### Por que provavelmente obtivemos isso
- **GLPK (hipótese):** o salto é de um release só e os tempos são muito estáveis (CV ~1 %), o
  que aponta para uma **mudança de algoritmo/implementação** no 4.65 — não para ruído ou para
  compilação, já que todas as versões do GLPK usam a mesma regra de build. Qual mudança foi
  exatamente não está verificado; as notas de release do GLPK 4.65 são o próximo passo. Como o
  ganho é grande na instância difícil e pequeno nas fáceis, é coerente com uma melhoria que
  escala com o tamanho do problema (ex.: operações sobre a matriz esparsa na relaxação linear).
- **CBC (hipótese, com ressalva):** o salto está entre 2.8.13 (2015) e 2.9.10 (2019), onde
  também muda a pilha COIN-OR (CoinUtils/Osi/Clp/Cgl), que faz o trabalho pesado do nó raiz.
  **Ressalva de validade:** o 2.8.13 só compila com flags extras e, segundo o comentário no
  `flake.nix`, o `configure` dele pode cair para `-O` em vez de `-O3`. Parte do "ganho" poderia
  ser diferença de otimização do compilador, não do solver. Vale checar antes de afirmar.
- **HiGHS (hipótese):** é um projeto mais novo e já maduro em 2022 (1.2.2); nesta classe de
  problemas pequena e quase resolvida no nó raiz, as melhorias de 1.2→1.15 não aparecem. Não
  dá para afirmar "não melhorou": a janela e as instâncias podem simplesmente não exercitar o
  que mudou.

### Como apresentar
Explique primeiro a leitura (x = versão, ponto = mediana, barra = IC, cada painel na sua escala),
depois mostre os três padrões: **degrau** (GLPK), **queda e platô** (CBC), **plano** (HiGHS).

---

## 2. F2 — Robustez: GLPK

![GLPK: tempo até o ótimo por versão, por instância](../analysis/05-final/figures/c2-f2-ratio-GLPK.png)

Arquivo: `c2-f2-ratio-GLPK.{png,pdf}` · Slides 14–15.

### Como foi gerado
- Laço `for solver in SOLVERS`, uma figura por solver, com `plt.subplots(1, 4)`: um painel por
  instância de tempo (scpa1, scpb1, scpc1, scpd1).
- **Barras** (não pontos): cada barra é a mediana de uma versão; barra de erro = IC 95 %.
  Escala linear em segundos, sem normalizar nem usar log; eixo y de cada painel começa em 0.
- O nome do arquivo ainda diz `ratio`, mas o gráfico mostra **tempo absoluto** (o caderno
  trocou de razão para segundos para não esconder a escala).

### Por que usamos
O F1 usa uma só instância. Se o resultado valesse só para scpd1 seria um acaso da instância. O
F2 testa se o padrão **se repete em tamanhos e densidades diferentes**. Também é o gráfico que
revela **interações** versão × instância.

### Conexão com a proposta
A Etapa 1 fixou "uma única classe de problema" variando tamanho e densidade como únicos fatores
além da versão. O F2 é exatamente esse eixo: mesma classe (Set Covering), 4 combinações
tamanho/densidade.

### O que mostra (dado, GLPK, mediana em s)
| Instância | 4.60 | 4.64 | 4.65 | 5.0 | 4.65 / 4.60 |
|---|---|---|---|---|---|
| scpa1 (300×3000, 2 %) | 9,41 | 9,31 | 8,11 | 8,10 | 0,86× |
| scpb1 (300×3000, 5 %) | 8,36 | 8,26 | **10,59** | 10,58 | **1,27×** (mais lento) |
| scpc1 (400×4000, 2 %) | 6,24 | 6,17 | 5,46 | 5,49 | 0,88× |
| scpd1 (400×4000, 5 %) | 201,88 | 201,88 | 106,40 | 106,42 | 0,53× |

- O degrau aparece **sempre no 4.65** e o 5.0 não muda nada depois.
- Em três instâncias o GLPK fica mais rápido e o ganho cresce com a dificuldade (12–14 % nas
  fáceis, 47 % em scpd1).
- **Exceção:** em scpb1 fica ~27 % **mais lento**, com CV ~1 %: não é ruído.

### Por que provavelmente obtivemos isso
- Um único release (4.65) que muda o comportamento de todas as instâncias é consistente com uma
  mudança no código do solver, e não com variações de máquina.
- **A explicação da densidade ("scpb1 é densa") precisa de cuidado.** Os slides atribuem a
  piora à densidade de 5 %, mas **scpd1 também tem 5 %** e nela o GLPK melhora muito. Portanto
  densidade sozinha não explica. O que distingue scpb1 é ser **densa e pequena** (300×3000)
  e, no GLPK, ter uma solução ótima muito pequena (custo 69). **(hipótese)** a mudança do 4.65
  muda a trajetória de busca e, em scpb1, essa nova trajetória é pior. Só o log/contagem de nós
  do GLPK confirmaria. Apresente como hipótese, a confirmar na Etapa 3.

---

## 3. F2 — Robustez: CBC

![CBC: tempo até o ótimo por versão, por instância](../analysis/05-final/figures/c2-f2-ratio-CBC.png)

Arquivo: `c2-f2-ratio-CBC.{png,pdf}` · Slides 16–17. Geração, motivo e conexão idênticos ao
GLPK (seção 2).

### O que mostra (dado, CBC, mediana em s)
| Instância | 2.8.13 | 2.9.10 | 2.10.8 | 2.10.13 |
|---|---|---|---|---|
| scpa1 | 2,07 | 1,17 | 1,17 | 1,22 |
| scpb1 | 3,15 | 3,03 | **1,87** | 1,92 |
| scpc1 | 2,02 | 1,12 | 1,12 | 1,10 |
| scpd1 | 8,83 | 6,60 | 6,73 | 6,75 |

- Em **todas** as instâncias o CBC mais novo é mais rápido que o 2.8.13 (razão 0,55–0,96×).
- O ganho é **cedo**: 2.8.13 → 2.9.10; depois fica estável. Exceção: em scpb1 há uma segunda
  queda em 2.10.8 (3,03 → 1,87 s).

### Por que provavelmente obtivemos isso
- **(hipótese)** o primeiro salto vem da atualização da pilha COIN-OR e de melhorias nos cortes
  e heurísticas do Cgl/Cbc entre 2015 e 2019. O sinal da memória acompanha: o 2.8.13 usa ~35 %
  mais memória de pico que a linha nova (ver seção 7).
- **Ressalva de build:** ver a ressalva da flag `-O` do 2.8.13 na seção 1. Pode inflar o
  primeiro salto.
- O platô 2.9 → 2.10 é compatível com as versões 2.9.x/2.10.x serem releases de manutenção.
- Só aparece porque **incluímos o 2.8.13**: a primeira campanha começava em 2.9.10 e "não via
  evolução". É o melhor argumento a favor de ter alongado a janela de versões (slide 10).

---

## 4. F2 — Robustez: HiGHS

![HiGHS: tempo até o ótimo por versão, por instância](../analysis/05-final/figures/c2-f2-ratio-HiGHS.png)

Arquivo: `c2-f2-ratio-HiGHS.{png,pdf}` · Slides 18–19.

### O que mostra (dado, HiGHS, mediana em s)
| Instância | 1.2.2 | 1.6.0 | 1.9.0 | 1.15.1 |
|---|---|---|---|---|
| scpa1 | 7,58 | 7,47 | 7,39 | 7,24 |
| scpb1 | 7,59 | 9,01 | 9,26 | 8,98 |
| scpc1 | 4,56 | 4,19 | 4,16 | 4,41 |
| scpd1 | 9,76 | 9,82 | 9,93 | 10,44 |

- Barras praticamente da mesma altura, ICs sobrepostos: **sem evolução distinguível**, nem de
  ganho nem de perda. Em scpb1 a versão 1.2.2 parece mais rápida, mas o CV desta instância
  (~8–10 %) torna a leitura incerta.

### Por que provavelmente obtivemos isso
- **(hipótese)** HiGHS já estava maduro em 2022 para esse tipo de problema. As melhorias de
  1.2 → 1.15 concentram-se em outros recursos (paralelismo, outras classes de MIP) que um
  teste de **1 thread** em Set Covering pequeno quase não exercita.
- A mediana de nós é de 1 a 18 em todas as versões: o trabalho está no nó raiz, que mudou pouco.
- **Cuidado de linguagem:** "não detectamos diferença com este IC e esta janela". Não é o mesmo
  que "o HiGHS não melhorou".
- CV baixo mas não nulo (5–9 % em scpd1; até ~22 % em scpc1) torna honesto dizer que o
  instrumento enxerga o GLPK (CV ~1 %), mas tem menos resolução para o HiGHS.

---

## 5. F2b — Entre solvers (secundário)

![Tempo absoluto até o ótimo por solver-versão, um painel por instância](../analysis/05-final/figures/c2-f2b-between-solvers.png)

Arquivo: `c2-f2b-between-solvers.{png,pdf}` · Slide 21.

### Como foi gerado
- `plt.subplots(1, 4)`: um painel por instância; **uma barra por solver-versão** em ordem de
  release; cores: GLPK azul, CBC verde, HiGHS vermelho.
- Mediana do tempo até o ótimo, escala linear, **cada painel na sua escala**. Escala log foi
  descartada porque achata diferenças reais de magnitude; escala linear compartilhada seria
  dominada pelo GLPK em scpd1.
- Sem barras de erro (diferença para o F2).

### Por que usamos
Só por curiosidade e para dar contexto. A Etapa 1 definiu a comparação entre solvers como
**secundária**, porque builds e defaults diferem. O gráfico existe para o público não perguntar
"mas e entre eles?" sem resposta.

### O que mostra (dado)
Ordem aproximada: **CBC < HiGHS ≲ GLPK** nas instâncias menores; em scpd1, GLPK (~106–202 s) é
~16–30× o CBC (~7 s). Exemplo em scpa1 (versões mais novas): CBC ~1,2 s, HiGHS ~7,2 s, GLPK
~8,1 s.

### Por que provavelmente obtivemos isso
- **(hipótese)** CBC resolve essas instâncias com muito poucos nós (mediana 0) usando cortes e
  heurísticas fortes do nó raiz em uma pilha otimizada (COIN-OR com `-O3`), enquanto o GLPK
  tem um simplex e um branch-and-cut mais simples.
- O HiGHS carrega mais infraestrutura (e ~120–150 MiB de memória) e, com 1 thread, não usa o
  que o torna forte em outras classes de problema.
- **Não use como ranking.** Defaults, builds e até as pilhas de bibliotecas (CBC 2.8.13/2.9.10
  com bibliotecas de época) são diferentes. Isso muda o ponto de partida de cada solver.

---

## 6. Resultado sem figura nos slides: scpnre1 (gap no limite)

Slide 22 mostra isto em texto, sem imagem. Vale ter a tabela à mão.

| Solver | Gap mediano em 60 s | Melhor solução | Limite inferior (dual) |
|---|---|---|---|
| HiGHS | **17,2 %** | 29 | 24 |
| CBC | 26,3 % (25,1 % no 2.8.13) | 29 | ~21,4–21,7 |
| GLPK | 35,3 % | 34 | 22 |

- **Como foi gerado:** mediana do `gap_recomputed` por célula; o gap é recalculado com uma
  fórmula única, `(incumbente − limite)/incumbente`, para que seja comparável (cada solver
  reporta o gap de um jeito).
- **Por que usamos:** a Etapa 1 previa o gap como métrica para quem estoura o limite. scpnre1
  nunca resolve em 60 s (nenhuma das 60 execuções chega ao ótimo).
- **Resultado:** a ordem entre solvers é HiGHS < CBC < GLPK, e **a versão não muda o gap dentro
  de cada solver**. A evolução observada está em resolver mais rápido o que já resolve, não em
  chegar mais longe no que não resolve.
- **Por que (hipótese):** HiGHS e CBC acham a solução de custo 29 (a referência heurística da
  literatura), mas o HiGHS prova um limite inferior melhor (24 vs ~21,5). O GLPK acha uma
  solução pior (34) e um limite fraco (22). Em 60 s, ninguém chega perto de fechar o gap, então
  a diferença entre versões não aparece.
- **Ressalva:** limite de 60 s e 5 repetições; o gap é um retrato limitado, e a Etapa 3 prevê
  aumentar o timeout.

## 7. Resultado sem figura: memória de pico (scpa1)

Mediana do RSS de pico por célula (GNU time), em scpa1: GLPK ~9 MiB ≪ CBC ~31 MiB ≪ HiGHS
~120–150 MiB; CBC 2.8.13 gasta ~35 % mais que a linha 2.9/2.10. Métrica secundária, mas mostra
por que se registra mais de uma métrica (o HiGHS "troca memória por velocidade" — hipótese).

---

## 8. Figuras extras (não estão nos slides)

### Grade 3×4 — `c2-f2-ratio-grid`
![Grade solver × instância](../analysis/05-final/figures/c2-f2-ratio-grid.png)

A mesma informação das três figuras por solver (seções 2–4), numa grade (linhas = solvers,
colunas = instâncias). Foi usada em versões anteriores do slide. Útil como visão geral única,
mas pequena demais para projetar; por isso o deck usa uma figura por solver.

### Piloto 2 — `p2-time-per-version`
![Piloto 2: tempo por versão em scpb1 e scpd1](../analysis/05-final/figures/p2-time-per-version.png)

Tempo mediano por versão de scpb1 e scpd1 com r=3. É o gráfico que **fixou os parâmetros da
campanha** (slide 11): mostrou que as duas instâncias resolvem (nenhuma estoura 300 s), que
scpd1 é a cara (GLPK ~200 s) e a que carrega o sinal (GLPK ~2×), e que o CV permite escolher
r=10 para scpd1. Use se quiser mostrar "de onde vieram os parâmetros".

---

## 9. Perguntas prováveis sobre os gráficos

| Pergunta | Resposta curta |
|---|---|
| Por que pontos e não linha no F1? | Versão é categoria discreta; uma linha sugeriria tempo interpolado entre releases não medidos. |
| Por que o eixo y começa em 0? | Para a altura das barras não exagerar diferenças. |
| Por que cada painel na sua escala? | Os solvers diferem em ordens de grandeza; escala comum esconderia a evolução do mais rápido. |
| O que é o IC 95 %? | Intervalo bootstrap da mediana. Se dois ICs não se sobrepõem, a diferença é maior que o ruído. |
| Por que mediana e não média? | Robusta a execuções atípicas. |
| E as execuções que estouram o limite? | Nesta campanha, as de tempo não estouraram nenhuma vez; scpnre1 é analisada por gap. |
| O ganho do GLPK é real? | Sim: CV ~1 %, ICs não se sobrepõem, o mesmo degrau no 4.65 em 4 instâncias. A causa interna é hipótese. |
| O ganho do CBC é do solver ou do compilador? | Não separamos: o 2.8.13 usa uma pilha antiga e flags especiais de build. Ressalva a declarar. |
| Por que o HiGHS não melhora? | Resultado nulo medido; hipóteses: já maduro, 1 thread, instâncias resolvidas no nó raiz. Não é prova de ausência de evolução. |
| Por que o GLPK piora em scpb1? | Não sabemos. A hipótese da densidade é fraca porque scpd1 também tem 5 %. |
