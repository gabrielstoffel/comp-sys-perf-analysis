# O que perdemos na Etapa 2 (grupo A)

Fonte: planilha de notas da Etapa 2 enviada pelo professor (14 grupos). Este texto
separa o que as notas mostram (fato) do que são causas prováveis (hipótese). As notas
não trazem comentários por critério, então as causas abaixo precisam ser confirmadas.

## Resultado

Nota final **9,5**, segundo lugar entre 14 (o primeiro, grupo B, teve 9,7). Média ponderada
conferida: (10·1 + 10·2 + 10·1 + 10·2 + 10·2 + 10·2 + 8·2 + 9·2 + 10·2 + 9·4) / 20 = 9,5.

| Critério | Peso | Nossa nota | Grupo B (1º) | Perdido por nós (peso × falta) |
|---|---|---|---|---|
| DESC | 1 | 10 | 10 | 0 |
| RESULTS | 2 | 10 | 10 | 0 |
| DIFF | 1 | 10 | 10 | 0 |
| REPRO | 2 | 10 | 10 | 0 |
| DOE | 2 | 10 | 10 | 0 |
| LITERAL | 2 | 10 | 10 | 0 |
| **BOAS** | 2 | **8** | 10 | 4 |
| **DSBOX** | 2 | **9** | 10 | 2 |
| PRES | 2 | 10 | 9 | 0 |
| **OPIN** | 4 | **9** | 9 | 4 |

## O que as notas mostram (fato)

- Perdemos 0,5 ponto, em três critérios: **BOAS** (8), **DSBOX** (9) e **OPIN** (9).
- Contra o grupo B, a diferença de 0,2 vem inteira de BOAS (−2) e DSBOX (−1). Em PRES
  ficamos 1 ponto à frente.
- Todos os outros critérios saíram com 10.

## Causas prováveis (hipótese, a confirmar com o professor)

**BOAS: boas práticas de controle experimental (8).**
- Pseudo-replicação: as 20 repetições de cada célula rodaram na mesma sessão, na mesma
  máquina. A aula diz que isso não é réplica e deixa o IC estreito demais.
- Faltaram as verificações gráficas pedidas na aula: histograma (o professor cobrou), sequência
  no tempo, defasagem lag-1 e QQ-plot.
- Controle do ambiente limitado: WSL2 em laptop, turbo desligado no Windows, sem registro
  de temperatura, frequência ou carga de fundo.
- Uma só máquina, sem repetir em outro dia.

**DSBOX: ferramentas modernas de ciência de dados (9).**
- A análise só tinha medianas e bootstrap. Não havia modelo linear nem teste formal, e o
  ambiente de análise não tinha `statsmodels`.

**OPIN: opinião geral sobre progresso e validação (9).**
- Resultado fraco para HiGHS: instâncias fáceis demais para CBC e HiGHS (1 a 10 s), perto do
  piso de ruído, o que limita a evidência de evolução.
- Inconsistências nos slides que listei em `slides/roteiro-parcial-etapa2.md`, por exemplo a
  hipótese de densidade no GLPK (`scpb1` 5% contra `scpd1` 5%), "estabilidade medida" contra
  "não conseguimos verificar", e "único ganho inequívoco" contra o CBC também sem
  sobreposição de IC. Não sei quais delas foram corrigidas antes da apresentação.

## O que já está no plano da Etapa 3 contra isso

| Problema | O que fizemos |
|---|---|
| Pseudo-replicação | 4 blocos em sessões separadas, ordem e sementes próprias; repetições dentro do bloco só reduzem ruído e são resumidas pela média; a réplica é bloco e instância. |
| Faltam gráficos de verificação | Notebook 06: histogramas, sequência, lag-1, QQ-plot, efeito da posição de execução. |
| Sem modelo linear | Notebook 06: OLS com instância como bloco, modelo misto, teste F de interação com tamanho e densidade; `statsmodels` no ambiente. |
| Instâncias fáceis demais | 16 instâncias, iguais para os 3 solvers, escolhidas por piloto; mais versões (GLPK 6, CBC 6, HiGHS 8). |
| ICs sem fórmula de réplicas | Seção 8 do notebook: `n > (t · s_D / d)²` com `s_D` medido. |
| Linguagem do resultado nulo | "Não detectamos diferença maior que x %", nunca "são iguais". |

## O que ainda não resolvemos

- **Uma só máquina.** Os blocos replicam dia e ordem, não hardware. Declarar como limitação.
- **Registro do ambiente por bloco:** implementado depois deste texto. `log-environment.sh` grava o
  estado da máquina no início e no fim de cada sessão, e `sample-environment.sh` grava carga e
  frequência a cada minuto (`data/runs/environment-campaign3-b*`). O WSL2 só expõe a frequência
  nominal e nenhuma temperatura, então essas duas colunas não informam nada nesta máquina.
- **Faixa estreita de dificuldade para CBC e HiGHS:** o GLPK define o teto do conjunto em comum.
- **Pesos da Etapa 3 são maiores** (BOAS e DSBOX passam de 2 para 4). Os mesmos pontos fracos
  custam mais.

## Como confirmar

Pedir ao professor o feedback por critério de BOAS, DSBOX e OPIN. Sem isso, as causas acima
seguem como hipótese.
