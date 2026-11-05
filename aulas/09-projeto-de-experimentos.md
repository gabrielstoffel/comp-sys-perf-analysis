# Projeto de experimentos

**Professor:** Lucas M. Schnorr — Análise de Desempenho

> Objetivo: maximizar informação com o menor número de experimentos. Replicação aumenta confiabilidade; aleatorização reduz viés. Projeto ruim não é consertado por estatística sofisticada.

## Conceitos

- **Resposta:** resultado do experimento, frequentemente uma métrica de desempenho (throughput, tempo de resposta).
- **Fator:** parâmetro que afeta a resposta; **nível/tratamento:** valor do fator (CPU, memória, carga etc.).
- **Fatores primários:** efeitos que queremos quantificar. **Secundários:** afetam desempenho, mas não são estudados em detalhe.
- **Replicação:** repetição de experimentos para estimar variação aleatória.
- **Projeto experimental:** conjunto de combinações fator-nível e repetições.
- **Interação:** efeito de um fator depende do nível de outro. Exemplo sem interação: mudar A de 3→5 em B1 e 6→8 em B2; com interação, em B2 muda 6→9.

## Fontes de erro de projeto

1. Ignorar erro experimental: medições variam; é preciso separar efeitos de fatores do ruído.
2. Não controlar parâmetros importantes: fatores não estudados também afetam resposta.
3. Não isolar efeitos ao variar fatores sem estrutura.
4. Usar *one-factor-at-a-time* (OFAT): cobertura pequena, não detecta interação e desperdiça repetições.
5. Ignorar interações (p.ex. benefício de cache depende do tamanho do programa).
6. Planejar experimentos demais: designs grandes custam caro. Faça etapas menores, depure, identifique fatores insignificantes e amplie conforme necessário.

## Réplicas e dados

Pseudo-replicação é tratar observações dependentes como réplicas independentes. Experimentos consecutivos podem compartilhar aquecimento/temperatura, violando pressupostos de independência e inflando graus de liberdade e falsos positivos.

- **Experimental:** manipula fatores e controla condições; permite evidência causal mais forte.
- **Observacional:** observa sem controle ou atribuição aleatória; identifica associação, não causalidade definitiva.

Defina se o estudo é descritivo, exploratório, preditivo ou teste de hipótese. Defina a resposta relevante; registre entradas controláveis e não controláveis (ambiente, interferência externa etc.). Métricas agregadas complexas devem guardar dados suficientes para verificar seu cálculo.

## Workflow e regressão

Um workflow típico gera arquivo CSV com combinações de fatores, executa o sistema/caixa-preta, registra resultados e metadados e analisa a tabela resultante (p.ex. R `lm`, `aov`). Examine sequência, defasagem, histograma e gráfico normal para verificar padrões nos resíduos.

Modelo linear simples: `Y = a + bX + ε`. Com dois fatores, pode-se incluir interação: `Y = a + b₁X₁ + b₂X₂ + b₁₂X₁X₂ + ε`. Verifique independência dos resíduos; modelo linear pode ser aproximação inicial mesmo quando o fenômeno não é linear.

## Designs fatoriais

### Dois níveis

Escolha nível baixo/alto por fator, frequentemente codificados −1/+1. Testar todas as combinações de `p` fatores requer `2^p` execuções antes das réplicas. Variar fatores simultaneamente permite detectar interações; os códigos são convenções, não valores numéricos reais.

### Fatoriais fracionários e screening

Com muitos fatores, `2^p × r` pode ser inviável (o slide ilustra 8 fatores e 5 repetições = 1280). Designs fracionários `2^(p−k)` distribuem as combinações usando menos execuções, com limitações/aliasing a considerar. Designs Plackett–Burman servem para triagem de efeitos principais, não interações.

Com mais de dois níveis, ANOVA é interpretável com um ou dois fatores; muitos fatores/níveis tornam análise difícil. Designs completos combinam todos os níveis, mas amostragem arbitrária pode ser desbalanceada e enviesada.

O material mostra R com `FrF2`, `pb` e `fac.design`, além de aleatorização, sementes e replicações. Recomenda Rcmdr/RcmdrPlugin.DoE para não precisar memorizar comandos: entenda princípios e pressupostos. ANOVA separa efeitos do ruído, sob hipóteses como homoscedasticidade e normalidade ou amostras grandes.

**Referências:** Jain, cap. 16, §§16.1–16.3; Smith e Lowenthal, “Jigsaw”, HPDC 2021, https://doi.org/10.1145/3431379.3460635; Millani e Schnorr, Euro-Par 2016 Workshops, https://doi.org/10.1007/978-3-319-58943-5_47.
