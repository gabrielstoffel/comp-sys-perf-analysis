# Boas práticas para experimentos computacionais de alto desempenho — slides

**Minicurso 8:** Vinícius Garcia Pinto, Lucas Leandro Nesi e Lucas Mello Schnorr — 17 abr. 2020.

## Objetivo e contexto

Experimentos computacionais (de uma máquina a clusters) precisam de análise de dados, às vezes em grande escala. O minicurso busca tornar medições mais confiáveis e conclusões mais ricas/perenes, controlando variabilidade, parâmetros Linux e análise reprodutível.

Controle experimental tem custo de preparação, burocracia e tempo, mas melhora a qualidade das conclusões, facilita relato e reprodução e permite reanálise sem nova bateria experimental.

## Fase 1: controle e coleta

### Projeto experimental

Defina fatores (variáveis de controle), níveis e respostas. Exemplo de aplicação paralela: makespan, energia e balanceamento; fatores incluem processos, nós, frequência e rede.

- OFAT varia um fator por vez, sem estudar interações.
- Fatorial completo cobre combinações e interações, mas cresce combinatoriamente.
- Fatorial fracionário reduz custo.
- Aleatorize a ordem para absorver anomalias inesperadas. Scripts podem ler CSV do projeto, executar cada configuração, coletar respostas e organizar resultados.

### Reduzir complexidade/variabilidade

Conforme o experimento: fixar binding de threads, observar NUMA, controlar frequência/governor, considerar turbo boost e hyperthreading, configurar rede/TCP de modo adequado. Fixar condições reduz variabilidade, mas as escolhas dependem da pergunta e precisam ser registradas.

### Registrar ambiente

Automatize coleta junto a cada execução:

- Hardware: `lstopo`/hwloc, `cpufreq-info`, `ip`, `lspci`.
- Software: `ompi-info`, `ldd`, `env`, `nm` e assinaturas de binários.
- Guarde revisões, configurações e demais dados específicos do experimento.

Use gerenciadores de dependências (slides exemplificam Spack) para instalar versões/opções coexistentes. Para controlar o SO inteiro, são citados provisionamento nativo Kadeploy3 e containers como CharlieCloud; esses exemplos são históricos e a escolha atual deve refletir a infraestrutura disponível.

## Fase 2: análise

Analise offline em fluxo iterativo. Automatize transformações para poder reexecutar etapas, revisar a cadeia e saber como cada figura/valor foi produzido. Programação literária combina código, anotações, expectativas e interpretação; exemplos incluem Org-mode, R Markdown e Jupyter. CSV é sugerido para dados brutos/estruturados.

Companion de artigo deve incluir caderno, código fonte, dados brutos e processados. Considere plataformas versionadas e repositórios de dados, volumes, acesso e preservação.

## Checklist de gráficos

Inclui seleção de visualização, interpolação, confiança, bins, legibilidade em P&B/vídeo, escalas/unidades, rótulos/eixos/origem, ordem de barras, legendas, número de curvas, informação relevante, título, referência/comentário no texto e elegância. Consulte [apresentação de resultados](01-apresentacao-de-resultados.md) para checklist detalhado.

## Reprodutibilidade

O material atribui à terminologia ACM:

- Repetibilidade: mesma equipe e mesma configuração.
- Replicabilidade: equipe diferente e mesma configuração.
- Reprodutibilidade: equipe diferente e configuração diferente.

A pergunta final é como validar/refutar achados em hardware diferente. Práticas experimentais precisam de julgamento crítico: listas de controle não são universais.

## Referências e recursos

- Pinto, Nesi e Schnorr, minicurso de 2020; artigo do capítulo em [arquivo adjacente](14-boas-praticas-hpc-capitulo.md).
- Jain, *The Art of Computer Systems Performance Analysis*.
- Montgomery & Runger, *Applied Statistics and Probability for Engineers*.
- Grolemund & Wickham, *R for Data Science*.
- Tutorial: https://github.com/viniciusvgp/boas-praticas/.
- Licença indicada nos slides: CC BY-SA 4.0.
