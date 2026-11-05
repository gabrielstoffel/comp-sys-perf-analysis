# Pesquisa reprodutível para cientistas da computação

**Professor:** Lucas Mello Schnorr — Análise de Desempenho

## Crise e inconsistências

Os slides citam exemplos de resultados conflitantes e erros de análise, incluindo a controvérsia Reinhart–Rogoff sobre dívida e crescimento: uma planilha de trabalho continha erros de código, exclusão seletiva de dados e ponderação incomum. O caso mostra que debate científico pode corrigir resultados com consequências políticas.

Causas sociais da baixa reprodutibilidade incluem fraude/conflito de interesses, incentivos baixos para replicar, competição e revisão por pares que não escala. Causas metodológicas/técnicas incluem vieses, relato seletivo, análise fraca, erros de manipulação ou computação e indisponibilidade de código/dados. Questionar resultados anteriores faz parte do processo científico; rigor, honestidade e transparência são essenciais à credibilidade.

## Por que computação importa

Computadores são instrumentos científicos, mas sistemas reais são complexos e implementados por humanos: modelos não equivalem à realidade. Planilhas e interfaces point-and-click podem esconder erros; atualizações, dependências, bugs, formatos automáticos e pilhas de software tornam trabalhos frágeis. Resultados também variam com hardware, paralelismo, aproximações numéricas e workload.

Um algoritmo pode ser avaliado em cargas específicas que determinam tempo e qualidade; “desempenho do algoritmo” não é independente dos dados. ML pode sofrer overfitting e afetar decisões sociais, exigindo transparência e análise dos dados usados.

## Do experimento à publicação

A cadeia de proveniência inclui pergunta científica, protocolo, código de experimento, dados medidos, processamento, análise, sumários, figuras, tabelas, texto e artigo publicado. O leitor precisa conseguir auditar as transformações desde as observações.

Recomendações:

- Registrar procedimentos, scripts, dados e ambiente.
- Controlar ambientes complexos (containers/ambientes declarativos), workflows e dependências.
- Monitorar aleatoriedade, bibliotecas, arredondamento e não determinismo.
- Compartilhar materiais com identificadores persistentes quando possível; considerar preservação, acesso, privacidade e limitações de armazenamento.
- Incentivar avaliação de artefatos, revisão aberta, treinamento e mudanças no sistema de publicação/financiamento.

## Exemplos de ferramentas e comunidades

Jupyter, VisTrails, Sumatra e Org-mode para documentos computacionais, proveniência e cadernos; Docker, Singularity, ReproZip, Spack, Guix/Nix para ambientes; workflows e plataformas distribuídas para experimentação; GitHub/GitLab, arXiv/HAL, Figshare/Zenodo para código, artigos e dados. Nenhuma ferramenta resolve sozinha as dimensões culturais e metodológicas.

## Reprodutibilidade e mudança de cultura

Os slides distinguem práticas de reprodutibilidade e replicabilidade conforme a comunidade e recomendam transparência diária, verificação/validação, versões públicas, dados/código e descrição dos artefatos. A taxonomia ACM citada no material de apoio define repetibilidade (mesma equipe e configuração), replicabilidade (equipe diferente, mesma configuração) e reprodutibilidade (equipe diferente, configuração diferente).

A principal vantagem esperada é maior confiança, auditabilidade, reutilização e visibilidade. A adoção requer formação em estatística e projeto experimental, ferramentas e incentivos.

## Referências citadas

- J. P. Ioannidis, “Why Most Published Research Findings Are False”, 2005.
- Collberg et al., *Measuring Reproducibility in Computer Systems Research*: http://reproducibility.cs.arizona.edu/.
- Herndon, Ash e Pollin, crítica à planilha Reinhart–Rogoff, 2013.
- V. Stodden, SC 2015 (figuras/material citado).
