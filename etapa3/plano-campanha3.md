# Plano da Etapa 3 (campanha 3)

Entrega: sábado 12/12/2026. Máquina: o mesmo laptop (i5-1135G7, WSL2, turbo off).
Orçamento de medição: cerca de 72 h (4 sessões de cerca de 15 h) mais piloto e folga.

## Objetivo

Intra-solver (GLPK, CBC, HiGHS): mais versões e mais instâncias. A comparação
entre solvers é métrica auxiliar, por isso todos rodam as mesmas instâncias. A campanha 2
mostrou GLPK -47 % (4.65), CBC -25 %, HiGHS sem diferença detectada. A etapa 3
precisa (a) localizar as mudanças com mais versões, (b) separar efeito de
tamanho, densidade e "essa instância" com réplicas de instância, (c) medir CBC e
HiGHS em instâncias que não resolvem em segundos, e (d) ajustar um modelo
linear (critério MODEL) com ICs corretos (critério STAT).

## Problema da campanha 2 que o plano corrige

- CBC e HiGHS resolvem as instâncias em 1 a 10 s: perto do ruído.
- As 20 repetições de uma célula rodaram seguidas na mesma máquina: são
  pseudo-réplicas (aula "Comparando Alternativas com ICs"). O bootstrap sobre as
  execuções gera ICs estreitos demais.
- Uma só instância por célula tamanho x densidade: não separa efeito do tipo da
  instância do efeito da instância (caso GLPK em scpb1).

## Princípios (aula do professor)

1. Réplica de verdade varia o que deveria ser irrelevante: outros dias, outras
   instâncias, outras ordens. Repetição seguida só reduz ruído e é resumida
   pela média.
2. A instância é o bloco. Comparar versão antiga (A) e nova (B) na mesma
   instância e analisar a diferença. O efeito é multiplicativo, então usar
   log(B) - log(A) (ou a razão B/A), não a subtração.
3. Poucas réplicas: IC pela t de Student (n=3: 4,30; n=4: 3,18; n=10: 2,26).
4. Número de réplicas por fórmula: n > (z * s_D / d)^2, com s_D estimado no
   piloto e d a menor diferença que queremos detectar (ex.: 10 % em log-tempo).
5. ICs sobrepostos significam "não sei", não "são iguais". Linguagem
   padronizada: "não detectamos diferença maior que x % com este IC".
6. Randomizar a ordem, registrar a ordem e verificar o efeito de ser o primeiro.
7. Olhar os dados: sequência no tempo, defasagem lag-1, histograma e QQ-plot.

## Gráficos obrigatórios (cobrados pelo professor)

Na etapa 2 faltou o **histograma**. No relatório e no notebook 06 entram, para as
medições de tempo:

1. **Histograma** do tempo (e do log-tempo), por solver e por faixa de
   dificuldade, para ver a forma da distribuição e se há mais de um modo
   (parâmetro escondido).
2. **Sequência**: tempo contra a ordem de execução, por solver e por sessão
   (deriva térmica, aquecimento, periodicidade).
3. **Defasagem lag-1**: x[i+1] contra x[i] (dependência temporal).
4. **QQ-plot normal** do log-tempo e dos resíduos do modelo linear.
5. Efeito de "ser o primeiro" do bloco (coluna `order` do design).

Cada gráfico acompanha uma frase de interpretação (programação literal).

## Desenho

| Nível | Decisão |
|---|---|
| Blocos (sessões) | 4 sessões de cerca de 15 h, em dias diferentes. Cada uma é um design completo, com ordem aleatória própria (`--order-seed` distinto) e seeds distintas. Qualquer prefixo de blocos completos continua válido. |
| Instâncias | **Um único conjunto, o mesmo para todos os solvers e todas as versões** (fatorial completo solver x versão x instância; é o que o `make-design` gera). Necessário porque a comparação entre solvers é uma métrica auxiliar. O conjunto é escolhido pelo piloto 4d: réplicas por tipo (a, b, c, d) mais as instâncias onde o GLPK ainda termina e CBC/HiGHS levam dezenas de segundos. Verificado por `python3 -m pipeline.design.check_common designs/campaign3-b*.csv` (falha se algum solver, versão ou bloco tiver conjunto, repetições ou limite diferente). |
| Versões | 20 alvos: GLPK 6 (4.57, 4.60, 4.62, 4.64, 4.65, 5.0), CBC 6 (2.8.13, 2.9.10, 2.10.5, 2.10.8, 2.10.12, 2.10.13), HiGHS 8 (1.2.2, 1.4.2, 1.6.0, 1.7.2, 1.9.0, 1.11.0, 1.13.1, 1.15.1). As 8 novas são construídas por `scripts/build-campaign3-versions.sh` (no i5, fora de medições). Só entram as que constroem e passam no probe; substitutos previstos no script. |
| Repetições | 1 a 2 por (versão, instância) dentro do bloco; valor final pela fórmula do item 4. |
| Limites | Por instância, iguais para os três solvers (definidos pelo piloto 4d). |
| Análise | Modelo misto: log(tempo) ~ versão * (tamanho + densidade) + (1 | instância) + (1 | bloco). Razões pareadas por instância. ICs pela t de Student. |

Cada bloco é um `designs/campaign3-bN.csv`. A coluna `source_run` dos resultados
identifica o bloco; não precisa de mudança no harness.

## Estimativa de custo (a refinar com o piloto)

- Tempo medido na campanha 2: cerca de 4,0 h. O piloto 4 mostrou overhead do
  harness cerca de zero; não usar o fator 2x.
- GLPK em scpd1: 154 s em média por execução; é o maior custo (3 a 4 h por bloco
  com 3 a 4 instâncias d e 6 versões).
- Nível difícil de CBC/HiGHS: cerca de 250 s por execução.
- Meta: cerca de 15 h reais por bloco; 4 blocos = 60 h; folga de 12 h.

## Piloto 4 (o que ele decide)

1. Dificuldade: quais instâncias candidatas (scpnre2..5, scpnrf2..5, scpd2..5,
   sintéticas) ficam na janela de 60 a 600 s para CBC e HiGHS.
2. Censura: se scpd2..5 estouram 300 s no GLPK.
3. Variância: s_D (log-razão entre versões e entre sessões) para fixar
   repetições e blocos pela fórmula.
4. Overhead do harness: medido no piloto 4, cerca de zero (a soma dos tempos de
   parede bate com a duração real). Uma sessão de 15 h são 15 h de solver.

## Cronograma

| Quando | O quê |
|---|---|
| 29-30/11 | Registrar instâncias, escrever script do piloto 4, escolher e construir versões novas. |
| 01/12 | Rodar o piloto 4 (cerca de 3 h) e analisar. |
| 02/12 | Fixar o desenho, gerar e commitar `designs/campaign3-b1..b4`. |
| 02/12 a 07/12 | Rodar as 4 sessões. Em paralelo: notebook 06 (modelo linear e gráficos de verificação) testado nos dados da campanha 2. |
| 07 a 10/12 | Análise final, relatório (ACM) e slides. |
| 11/12 | Folga. |

Corte se atrasar: menos versões ou menos instâncias, nunca menos blocos
(replicação) nem a análise.

## Limitações a declarar

- Uma única máquina (laptop, WSL2): a conclusão vale para ela.
- Blocos em dias diferentes mitigam deriva, mas não substituem outras máquinas.
- OR-Library: instâncias de uma classe (Set Covering).

## Registro: árvore de trabalho suja no início das sessões (verificado em 12/12/2026)

Os registros de ambiente de início de sessão (`data/runs/environment-campaign3-b*-start.txt`)
contam de 2 a 4 caminhos não versionados no momento da medição. Isso não afetou o
instrumento: o `manifest.json` de cada uma das quatro sessões registra
`"instrument_clean": true` e `"changed_instrument_files": []`, isto é, nenhum arquivo do
*harness*, do flake ou dos leitores estava alterado em relação ao commit registrado. Os
caminhos sujos eram arquivos produzidos pela própria campanha (registros de ambiente e
saídas ainda não commitadas da sessão anterior). Os *hashes* do `flake.nix` e do
`flake.lock` são os mesmos nas quatro sessões.
