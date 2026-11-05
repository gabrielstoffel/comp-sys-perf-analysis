# Apresentação de resultados e gráficos

**Disciplina:** Análise de Desempenho de Sistemas Computacionais  
**Professor:** Lucas Mello Schnorr

## Objetivo

Comunicar resultados de análise com clareza para apoiar decisões. Uma análise obscura é tão inútil quanto não fazer análise; cabe ao analista simplificar dados complexos com palavras, imagens e gráficos bem escolhidos.

Gráficos resumem, destacam e reforçam conclusões, mas também podem enganar. A palestra recomendada foi *Alberto Cairo — How Charts Lie: Getting Smarter About Visual Information* (2019 Great Lakes Business Intelligence & Big Data Summit): https://www.youtube.com/watch?v=Low28hx4wyk.

## Variáveis e escolha do gráfico

- **Qualitativas/categóricas:** subclasses mutuamente exclusivas, ordenadas (p.ex. supercomputadores → minicomputadores → microcomputadores) ou não ordenadas (p.ex. tipo de carga).
- **Quantitativas:** numéricas, discretas (contagens) ou contínuas (tempo de resposta, peso).
- **Linha:** relação entre variáveis contínuas.
- **Barras/colunas:** variável independente discreta ou qualitativa.
- Histogramas são apropriados para distribuições contínuas; a escolha deve refletir a natureza dos dados.

## Boas práticas

### Reduzir o esforço de leitura

- Prefira rótulos diretos em curvas e barras a caixas de legenda, quando legíveis.
- Faça o gráfico ser compreensível por si só: use palavras, nomes completos, contexto, unidades e escalas explícitas.
- Mantenha uma mensagem principal e remova decoração e informação redundante.

### Convenções e legibilidade

- Eixo independente em x e dependente em y; escalas lineares e uniformes, crescendo da esquerda para a direita e de baixo para cima.
- Use origem (0,0), salvo justificativa clara. Mostre eixos, divisões e origem; evite quebras de eixo sem indicação explícita.
- Identifique curvas e barras sem ambiguidade. Evite misturar variáveis sem relação ou usar vários eixos y.
- Grades devem ajudar a estimar valores, sem poluir.
- As cores e os objetos devem continuar distinguíveis em tela, vídeo e impressão em preto e branco.

### Quantidade e escalas

- Como referência: no máximo seis curvas em gráfico de linhas, dez barras e oito fatias (o professor recomenda evitar gráficos de pizza); histogramas devem ter observações suficientes por classe (ao menos cinco no material).
- Ajuste a escala para evitar regiões vazias ou irrelevantes sem distorcer diferenças.
- Compare curvas na mesma escala quando a comparação fizer sentido.
- Use intervalos de confiança/barras de erro para resultados aleatórios e médias. Histogramas de probabilidade devem representar valores entre 0 e 1; escolha de largura de classe muda a aparência da distribuição.

## Erros e gráficos enganosos

- Linha sugere valores intermediários interpolados; não a use para categorias sem continuidade.
- Um eixo vertical truncado em gráfico de barras amplifica diferenças pequenas. Origem diferente de zero pode ser adequada em alguns gráficos, mas precisa estar visível e justificada.
- Exibir throughput e tempo de resposta juntos pode dramatizar a mesma tendência quando são métricas dependentes. Avalie se as métricas trazem informação independente.
- Mostrar apenas médias oculta variabilidade; sobreposição de intervalos é uma indicação de que diferenças podem não ser distinguíveis, sem constituir por si só um teste formal.
- Classes de histograma muito largas ocultam variação; muito estreitas produzem ruído.

## Checklist para gráficos

### Dados

- Tipo de gráfico adequado; aproximação/interpolação justificável e método declarado.
- Pontos suficientes para definir curvas; intervalos de confiança presentes quando necessários.
- Passos do histograma adequados e probabilidades corretamente representadas.

### Objetos e anotações

- Objetos legíveis, escala/cor acessíveis, eixos nomeados e unidades explícitas.
- Rótulos claros e autocontidos; orientação convencional; origem justificada; sem quebras ocultas.
- Ordem de barras segue convenção relevante (alfabética, temporal ou ordenada por valor).
- Cada curva/barra identificável; cruzamentos sem ambiguidade.

### Informação e contexto

- Poucas curvas; cada objeto acrescenta informação; gráfico relevante e preferível a uma representação menos clara.
- Símbolos definidos no texto; título informativo; figura citada e comentada no texto.
- Remova elementos sem perda de legibilidade ou informação. A representação deve ser elegante.

## Referências

- Raj Jain, *The Art of Computer Systems Performance Analysis*, cap. 10, Wiley, 1991.
- Lucas M. Schnorr e Jean-Marc Vincent, *Literate Programming and Statistics* (CMP595).
- Jean-Yves Le Boudec, *Performance Evaluation of Computer and Communication Systems*, 2010: https://leboudec.github.io/perfeval/.
