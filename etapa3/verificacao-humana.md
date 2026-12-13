# Roteiro de verificação humana (Etapa 3)

A spec (§5.3, item 5) pede que os resultados obtidos com IA sejam verificados por um membro humano. Este roteiro
diz o que conferir, contra qual fonte e como. Marque cada item ao concluir. No fim, a seção 8 diz o que registrar
na declaração de IA.

Tempo total: cerca de 2h30. Se faltar tempo, faça os itens marcados com **[P]** (prioridade), cerca de 1h15.

Comandos a partir da raiz do repositório. O venv está em `/tmp/nbvenv`. Se a máquina reiniciou, recrie com
`python3 -m venv /tmp/nbvenv && /tmp/nbvenv/bin/pip install pandas polars matplotlib statsmodels scipy nbconvert ipykernel pytest`.

---

## 1. Os dados são o que dizemos (15 min)

- [ ] **[P]** 1920 execuções, todas no ótimo, e o mesmo ótimo em cada instância:
  ```
  /tmp/nbvenv/bin/python -c "
  import pandas as pd, glob
  d = pd.concat(pd.read_csv(f) for f in sorted(glob.glob('data/processed/campaign3-b*/results.csv')))
  print(len(d), d.status.value_counts().to_dict())
  print('ótimos distintos por instância:', d.groupby('instance').objective.apply(lambda s: s.round(6).nunique()).max())"
  ```
  Esperado: `1920 {'optimal': 1920}` e `1`.
- [ ] Abra um registro bruto qualquer em `data/runs/<sessão>/<execução>/stdout.txt` e confira que o tempo e o
  objetivo batem com a linha correspondente em `results.csv`.
- [ ] `git log --stat -- data/runs | head` mostra que os brutos só foram adicionados, nunca editados.

## 2. O código regenera o que está no relatório (15 min)

- [ ] **[P]** Rode os testes: `cd etapa2/src && /tmp/nbvenv/bin/python -m pytest -q` (esperado: 231 passam).
- [ ] **[P]** Rode os dois cadernos e confira que nenhuma tabela mudou:
  ```
  /tmp/nbvenv/bin/jupyter nbconvert --execute --to html analysis/06-campaign3/analysis.ipynb
  /tmp/nbvenv/bin/jupyter nbconvert --execute --to html analysis/07-mecanismo/analysis.ipynb
  git status --short analysis/*/tables
  ```
  Esperado: nada listado. (Os PDFs das figuras mudam só no carimbo de data; desfaça com
  `git checkout analysis/*/figures/*.pdf`.)

## 3. O código faz o que dizemos (25 min)

Leia as funções abaixo e confira com a descrição do relatório (Seção 5, "Análise").

- [ ] **[P]** `etapa2/src/pipeline/analysis/compare_stats.py`, `log_ratio_summary` e `mean_ci`: média dos logs das
  razões, IC com *t* de Student e `n − 1` graus de liberdade, e `exp` no fim (média geométrica).
- [ ] `compare_stats.py`, `detectable_ratio` e `replicates_needed`: a fórmula da menor razão detectável (Tabela de poder).
- [ ] **[P]** No caderno 06, seção 5, a célula que aplica Holm (`multipletests(..., method="holm")`) e sobre quantas comparações
  (17).
- [ ] `etapa2/src/pipeline/design/make_design.py`: o projeto é fatorial completo, com ordem sorteada por semente.
  Compare com um CSV em `designs/campaign3-b1.csv`.
- [ ] `etapa2/src/pipeline/analysis/results.py`, `_read_glpk_raw`: a correção do leitor do GLPK 4.57.
- [ ] No caderno 07, seção 4: a decomposição `ln t = ln iterações + ln tempo por iteração` e o IC de cada parte.

## 4. Cada número do texto tem fonte (40 min)

Abra `report/relatorio.pdf` ao lado do caderno exportado (`analysis/06-campaign3/analysis.html` e
`analysis/07-mecanismo/analysis.html`). Para cada número, ache a fonte. Anote na margem qualquer número sem fonte.

| Seção do relatório | Números a conferir | Fonte |
|---|---|---|
| Resumo | 11% (HiGHS), 23% (CBC), efeito do GLPK | `06/tables/efeito-versao.tex` |
| 2 Objeto de estudo | versões e anos | `06/tables/versoes.tex` |
| 4 Projeto | 16 instâncias, tamanhos, densidades | `06/tables/instancias.tex` |
| 4 Projeto | 1920 execuções, 4 sessões | item 1 acima |
| 6.1 Qualidade | ruído de 1,6% (GLPK) e 11% (CBC e HiGHS); 60 execuções de aquecimento; 0,5% | caderno 06, seções 2 a 4 e 5.1 |
| 6.2 Efeito da versão | **[P]** razões, IC e *p* de Holm | `06/tables/efeito-versao.tex` |
| 6.3 Efeito por instância | **[P]** 40%, triplo na `scpd1`, 1,4 e 1,5 vez no CBC | caderno 06, seção 6 (mapas de calor) |
| 6.3 Dificuldade | inclinações, R² | `06/tables/dificuldade.tex` (caderno 06, seção 7.4), `07/tables/gap-regressao.tex` |
| 6.4 Mecanismo | **[P]** 30% menos iterações, 12% e 15% mais caras | `07/tables/decomposicao.tex` |
| 6.4 Mecanismo | raiz 60%, árvore 1,2 vez, correlação 0,8, critérios do modelo | caderno 07, seção 6 |
| 6.5 Poder | 2%, 11%, 12%; instâncias para 10% | `06/tables/poder.tex` |
| 8 Conclusões | **[P]** tabela de trade-off; 6% e 11% (HiGHS); gap de 8%, 40% a 85%, 0,8 a 1,5 vez (CBC) | `06/tables/efeito-versao.tex`; gap por instância no caderno 07, seção 3; razão por instância no mapa do CBC (Figura do relatório, coluna 2.10.13) |

## 5. As figuras dizem o que o texto diz (15 min)

Para cada figura do relatório:
- [ ] o texto cita a figura e o que ele afirma se vê nela;
- [ ] eixos com nome e unidade, escala log onde há razões, linha de referência em 1;
- [ ] ICs presentes onde a grandeza é aleatória (efeito da versão, decomposição);
- [ ] a legenda (`\caption`) descreve a figura sem repetir o texto.

## 6. Você sabe defender o raciocínio (20 min)

Sem olhar o texto, responda em voz alta. Se travar, releia a seção indicada.
- [ ] **[P]** Por que a média geométrica das razões e não a média aritmética? (Seção 5)
- [ ] **[P]** Por que a réplica é a sessão e a instância, e não a repetição seguida? (Seção 4)
- [ ] **[P]** Por que Holm, e o que muda no CBC sem ele? (Seção 5, 6.2)
- [ ] Por que a dificuldade é medida pelos *outros* solvers? (Seção 5)
- [ ] O que a decomposição separa, e por que ela explica a perda igual do HiGHS? (6.4)
- [ ] O que o modelo de duas fases explica e o que não explica? (6.4)
- [ ] Por que mais sessões não estreitariam o IC do GLPK? (6.5)
- [ ] Por que o resultado da Etapa 2 no GLPK estava certo e a conclusão estava errada? (Discussão)

## 7. Texto, referências e slides (20 min)

- [ ] **[P]** Leia o relatório inteiro uma vez, do começo ao fim. Marque frases que você não escreveria ou não
  entende.
- [ ] Cada referência existe e diz o que o texto atribui a ela (Bixby, Achterberg e Wunderling, Lodi e Tramontani,
  Holm, Jain, Beasley).
- [ ] A declaração de IA descreve o que de fato aconteceu.
- [ ] Os números dos slides batem com os do relatório (slides 11 a 22).

## 8. O que registrar

Depois da verificação, diga ao agente o que você fez. Ele inclui no parágrafo "Verificação humana" da declaração
de IA. Exemplo, se você fizer tudo:

> O autor executou de novo os testes e os dois cadernos e confirmou que as tabelas não mudaram; conferiu a contagem
> e o estado das execuções; leu as funções de estatística, de projeto e de leitura dos registros; conferiu cada
> número do relatório contra as tabelas e os cadernos; e leu o relatório e os slides por inteiro.

Registre só o que foi feito. Se algum item ficou de fora, deixe-o fora da frase.
