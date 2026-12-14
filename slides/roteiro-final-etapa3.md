# Roteiro de apresentação: Etapa 3 (Final)

Fonte: `slides/final-etapa3.html` e `final-etapa3.pdf` (28 slides).

## Visão geral

**Tese em uma frase:** versão nova não quer dizer mais rápido. O efeito da versão depende da
instância, e um desenho com sessões separadas e a instância como bloco separa esse efeito do
ruído.

**Arco:**

1. Pergunta e o que mudou desde a Etapa 2 (slides 1 a 3).
2. Método: objeto, ambiente, projeto, análise (slides 4 a 7).
3. Qualidade dos dados (slides 8 a 10).
4. Resultados por solver (slides 11 a 16).
5. Mecanismo: por que o tempo muda (slides 17 e 18).
6. Poder e limitações (slides 19 e 20).
7. Etapa 2 contra Etapa 3, conclusões e o que fazer (slides 21 a 23).
8. Dificuldades, reprodutibilidade, IA (slides 24 a 27).

**Tempo (20 min):** cerca de 1,5 min na parte 1, 4 min no método, 2 min na qualidade, 5 min nos
resultados, 3 min no mecanismo, 1,5 min em poder e limitações, 2 min nas conclusões e 1 min no
fechamento. Se faltar tempo, passe rápido pelos slides 8 a 10 (uma frase cada) e pelos slides 24
a 26.

**Força de cada afirmação.** Use estes graus ao falar e ao responder perguntas.

| Afirmação | Grau | Base |
|---|---|---|
| HiGHS ficou de 4% a 12% mais lento | forte | IC exclui 1; *p* Holm 0,003 na 1.13.1; detecta 2% |
| No HiGHS, a perda vem do custo da iteração | forte | iterações 0,96 [0,92; 1,01]; tempo por iteração 1,15 [1,13; 1,18] |
| GLPK: efeitos grandes por instância, de sinais opostos | forte | GLPK é determinístico; ruído de 1,6% |
| GLPK: efeito médio | não detectado | 1,00 [0,80; 1,25]; detecta só a partir de 13% |
| CBC: 23% mais rápido na média | sugerido | IC exclui 1, mas *p* Holm 0,13 |
| CBC: ganha nas fáceis e perde nas difíceis | médio | inclinação com *p* Holm 0,017 (2.10.5 e 2.10.8), cerca de 0,05 nas duas mais novas |
| CBC: raiz mais rápida, árvore mais lenta | médio | raiz 0,59×, árvore 1,16 a 1,25×; mesmo número de nós |
| Modelo de duas fases | parcial | explica 29% a 40% da variação; inclinação cai de 0,09 para 0,05 |

---

## Parte 1: pergunta e contexto

### Slide 1: Título
- 15 s. "Vou mostrar se três solvers de otimização ficaram mais rápidos ao longo das versões, e
  por quê."

### Slide 2: A pergunta
- **Diz:** dentro de cada solver, o tempo para provar o ótimo cai entre versões? Em quais
  instâncias, em que ponto da história?
- **Fale:** a suposição comum é que a versão nova é mais rápida. No CPLEX, comercial, o ganho entre
  versões já foi medido (Bixby; Achterberg e Wunderling), mas como média sobre muitas instâncias.
  A diferença aqui: código aberto, muitas versões e o efeito em cada instância. A comparação é dentro de cada
  solver; não comparamos solvers entre si.
- **Pergunta provável:** "qual solver é melhor?" → fora do escopo; compilações e configurações
  padrão diferem, então a comparação não seria justa.

### Slide 3: O que mudou desde a Etapa 2
- **Fale:** cada linha é um problema da Etapa 2 apontado pelo método das aulas e o que foi feito.
  O mais importante: as 20 repetições seguidas eram pseudo-réplicas, e uma instância por tamanho
  confundia versão com instância.
- Este slide prepara o slide 21, que fecha a comparação.

## Parte 2: método

### Slide 4: Objeto de estudo
- **Fale:** Set Covering é NP-difícil e cabe num MPS que os três leem sem código específico,
  então só a versão muda. 20 versões, de 2016 a 2027.
- **Por que medição:** um modelo analítico ou uma simulação teriam de prever a mudança da busca,
  que é justamente o que queremos observar (Jain, seleção da técnica).

### Slide 5: Ambiente e coleta
- **Fale:** comparabilidade. Mesma regra de compilação via Nix, uma thread, turbo desligado,
  watchdog externo. A saída bruta fica intacta; o resultado é lido depois.
- **Pergunta provável:** WSL2 compromete? → é uma limitação declarada (slide 20). A ausência de
  deriva se apoia no ruído de 1,6% do GLPK, que é determinístico.

### Slide 6: Projeto experimental
- **Fale:** resposta, fator primário (versão), fator secundário (instância, a separar).
  Fatorial completo. As instâncias foram escolhidas por pilotos com a versão mais nova, sem
  olhar diferenças entre versões.
- Destaque: a réplica está entre sessões e instâncias. Repetições na mesma sessão entram pela
  média. 1920 execuções, todas no ótimo.

### Slide 7: Análise
- **Fale:** a instância multiplica o tempo, então comparamos razões na mesma instância. O resumo
  é a média geométrica das razões.
- **Pergunta provável:** "normalizar não é um erro?" → o erro visto em aula é a média aritmética
  de razões, que muda conforme a base. A média geométrica não depende da base: trocar a base só
  inverte a razão (0,77 vira 1,30).
- Student com 15 instâncias, Holm para 18 comparações. IC que cobre 1 é "não detectado", não
  "igual".

## Parte 3: qualidade

### Slides 9 a 11
- **Slide 8:** os picos do histograma são grupos de instâncias, por isso a comparação é dentro
  de cada instância.
- **Slide 9:** ruído de 1,6% no GLPK e 12% no CBC e no HiGHS. As caudas do CBC vêm da semente.
- **Slide 10:** sem deriva. As 60 primeiras execuções do GLPK na sessão 4 ficaram 3% acima
  (aquecimento). Foram mantidas; sem elas nenhuma razão muda mais que 0,5%.

## Parte 4: resultados

### Slide 11: O tempo de cada versão, em segundos
- **Fale:** antes das razões, os segundos. Uma linha por instância. HiGHS: as linhas sobem juntas.
  CBC: as fáceis descem, `scpd2` e `scpd4` sobem. GLPK: as linhas se cruzam (`scpd1` triplica e volta).
- **Por que está aqui:** mostra a escala real e, sem nenhuma conta, o padrão que as razões resumem.

### Slide 12: Efeito da versão
- **Fale:** visão geral dos três painéis. GLPK sem efeito médio detectado; CBC sugerido; HiGHS
  mais lento.

### Slide 13: HiGHS
- **Fale:** o resultado mais sólido. A perda se acumula, com o maior salto na 1.11.0, e é igual
  em toda instância.
- **Cuidado:** não diga "o HiGHS piorou". Medimos só tempo até o ótimo em cobertura binária.

### Slide 14: GLPK
- **Fale:** a média esconde efeitos grandes de sinais opostos. 40% do tempo na sintética de 6%,
  o triplo na `scpd1` nas versões 4.60 a 4.64.
- Mostra o valor de medir muitas versões: sem a 4.57, a 4.65 parecia ter dobrado a velocidade.

### Slide 15: CBC
- **Fale:** nas seis mais fáceis, 40% a 78% do tempo; nas difíceis, 1,4 e 1,5 vez. Por isso o
  ganho médio não passa na correção.

### Slide 16: A hipótese que se inverteu
- **Fale:** esperávamos ganhos maiores nas difíceis. O CBC faz o contrário, com três medidas de
  dificuldade diferentes.
- **Pergunta provável:** "a dificuldade não é circular?" → a dificuldade é medida pelos *outros
  dois* solvers, então o ruído do próprio CBC não aparece dos dois lados. O gap de integralidade,
  que não depende de tempo, dá o mesmo sinal.

## Parte 5: mecanismo

### Slide 17: O teste da dificuldade
- **Fale:** "No CBC, a cada instância dez vezes mais difícil, a vantagem da versão nova cai pela metade, e a
  dificuldade explica 73% da diferença entre instâncias (*p* < 0,001). No GLPK e no HiGHS, a inclinação é zero."
- **Pergunta provável:** "por que log?" → a dificuldade vai de 3 s a 200 s; em log, cada passo é "10 vezes mais
  difícil" e o efeito vira "dobra" ou "cai pela metade".

### Slide 18: Decomposição
- **Fale:** tempo = iterações × tempo por iteração, lido dos logs. Separa "a busca mudou" de
  "cada passo ficou mais caro". Os ICs estão nas barras.
- HiGHS: só o custo do passo muda, por isso a perda é igual em toda instância. GLPK: muda o
  caminho de busca. CBC: menos iterações, cada uma mais cara.

### Slide 19: CBC, raiz e árvore
- **Fale:** a raiz ficou mais rápida, a árvore não. Instâncias com gap maior passam mais tempo na
  árvore e perdem o ganho.
- **Meta do modelo:** explicar a tendência, não prever cada instância. Três critérios: a
  inclinação cai no resíduo, a variação explicada contra a razão constante, e o erro típico.
  Resultado parcial: explica cerca de metade.
- **Pergunta provável:** "R² de 29% a 40% é bom?" → é contra o modelo de razão constante, com
  zero parâmetros por instância. O modelo não foi ajustado para prever.
- **Hipótese rejeitada:** "a 2.10 corta menos na raiz". A fração do gap fechada na raiz é
  parecida.

## Parte 6: poder e limitações

### Slide 20: O que o desenho detecta
- **Fale:** HiGHS detecta 2%; GLPK e CBC só a partir de 12% e 13%. Mais sessões não ajudariam: a
  variação vem da interação versão × instância. Só mais instâncias estreitariam o IC.

### Slide 21: Limitações
- Leia só os títulos. Uma máquina, uma classe de problema, faixa de dificuldade estreita,
  bibliotecas COIN-OR de cada época no CBC.

## Parte 7: fechamento

### Slide 22: O que a Etapa 2 dizia e o que se sustenta
- **Fale:** o número da Etapa 2 no GLPK foi reproduzido (0,53× contra a 4.60 na `scpd1`). O que
  mudou foi a conclusão: era a recuperação de uma piora. No CBC, o ganho virou um trade-off. No
  HiGHS, "sem diferença" virou uma perda detectada.
- É o argumento de que o método novo valeu: a medição da Etapa 2 se repete, mas o desenho
  melhor muda a conclusão.

### Slide 23: Conclusões
- **Fale:** a tabela de ganha, perde e por quê. Nenhum solver confirma que a versão nova é mais
  rápida nesses problemas.

### Slide 24: O que fazer com isso
- **Fale:** a regra geral é medir nas próprias instâncias. Depois, uma regra por solver: no HiGHS,
  versão anterior à 1.11.0; no CBC, o gap de integralidade decide (abaixo de cerca de 8%, a 2.10
  ganha); no GLPK, uma execução por versão basta, porque ele é determinístico. Para quem mede, as
  cinco práticas.
- **Pergunta provável:** "o limiar de 8% é confiável?" → vem de 16 instâncias e é aproximado; nas
  nove abaixo dele a 2.10 ganhou em todas.

### Slides 25 a 28
- **Dificuldades:** instâncias que desafiassem CBC e HiGHS sem estourar o GLPK; o leitor do
  GLPK 4.57; as sessões interrompidas.
- **Reprodutibilidade:** os dados brutos são imutáveis; o caderno 06 gerou tabelas idênticas fora
  do Nix.
- **IA:** a IA auxiliou na operacionalização; desenho, decisões e medições são nossos.

---

## Perguntas difíceis

- **"Por que não mais sessões?"** → o desvio entre instâncias do GLPK quase não mudou de uma para
  quatro sessões. O limite é o número de instâncias.
- **"Holm não é conservador demais?"** → é, e está nas limitações. Sem correção, o CBC passaria;
  por isso dizemos "sugerido".
- **"O efeito do CBC não é das bibliotecas?"** → pode ser em parte; cada versão usa as
  bibliotecas COIN-OR da sua época. Está nas limitações e nos próximos passos.
- **"Como sabem que não é ruído térmico?"** → o GLPK é determinístico e tem ruído de 1,6%, e o
  gráfico de sequência não mostra deriva.
- **"Correlação 0,8 entre parcela da árvore e gap prova causa?"** → não. O modelo de duas fases é
  explicativo, e explica só metade da tendência.
