# Cargas de trabalho

**Professor:** Lucas Mello Schnorr — Análise de Desempenho

## Conceitos e tipos

Análise de desempenho monitora o sistema submetido a uma workload. Cargas de teste comparam sistemas; **carga real** é observada em produção e geralmente não pode ser repetida; **carga sintética** é modelada a partir da real, controlável e repetível, sem necessariamente conter dados sensíveis ou volumosos.

Tipos de cargas históricas/de teste:

1. Instrução isolada (adição; hoje pouco representativa; FLOPS é parente moderno).
2. Mistura de instruções (p.ex. Gibson Mix: tipos e frequências medidas).
3. Kernels (operações frequentes, como multiplicação de matrizes, busca em árvore, inversão e ordenação).
4. Programas sintéticos/laços de exercitação (chamadas e I/O repetidos; p.ex. stress-ng).
5. Benchmarks de aplicação (subconjuntos de aplicações reais com CPU, I/O, rede e bancos de dados).

O Gibson Mix de 1959 distribui instruções por 13 classes. MIPS/MFLOPS dão um valor agregado, mas CPUs modernas incluem caches, pipelines, endereçamento e dependências que tornam instruções variáveis; não representam todo o sistema. Kernels aproximam funções comuns, porém podem não derivar de medidas reais e frequentemente ignoram I/O. Laços sintéticos são portáveis, mas pequenos e podem não representar memória/disco, page faults, cache ou ambiente multiusuário.

Benchmarks citados: LINPACK/HPL (TOP500) e SPEC CPU2017, com sub-suítes SPECspeed/SPECrate integer e floating point, aplicações computacionalmente intensivas e linguagens C, C++ e Fortran. A disponibilidade/licenciamento do SPEC deve ser conferida na fonte do benchmark.

## Seleção e caracterização

A carga deve exercitar serviços-chave do sistema sob teste (não somente o componente em estudo), usar nível de detalhe adequado, representar uso real e ser atual. Uma carga de CPU para comparar CPU pode ser pertinente; uma comparação de banco deve usar transações; sistema com vários serviços deve exercer todos.

Para construir modelo repetível: observar ambientes de usuários, identificar características-chave e desenvolver workload controlada. Componentes ficam na interface do sistema e devem agrupar usuários/requisições tão homogêneos quanto possível. Defina parâmetros (tipos de transação, instruções, tamanhos de pacote etc.) e prefira medidas dependentes da carga (número de requisições em vez de tempo decorrido, tamanho de mensagem em vez de tempo de CPU, quando apropriado). Foque características que influenciam desempenho.

## Técnicas de caracterização

1. **Média:** `x̄ = (1/n) Σ xᵢ`; alternativas: mediana, moda, média geométrica ou harmônica. Moda é adequada a categorias; se frequências forem similares, reporte vários valores de topo.
2. **Dispersão:** variância amostral `s² = Σ(xᵢ−x̄)²/(n−1)`, desvio padrão, mínimo/máximo, percentis, amplitude interquartil ou desvio absoluto médio.
3. **Coeficiente de variação:** `CV = (σ/μ) × 100%`; CV alto significa média insuficiente. Use distribuição/histograma ou separe grupos homogêneos. CV próximo de zero indica parâmetro constante.
4. **Histogramas uni/multivariados:** conte observações por intervalos. Histogramas de um parâmetro perdem dependências entre parâmetros; use multidimensionais para preservá-las.
5. **PCA:** combina variáveis em soma ponderada `y = Σ aⱼxⱼ`; PCA pode estimar pesos.
6. **Modelos de Markov:** próximo estado depende apenas do estado atual; matriz de transição representa probabilidades. Útil em filas/cargas.
7. **Clustering:** agrupa grandes conjuntos de componentes por comportamento e permite escolher representantes.

## Para o trabalho final

A carga deve permitir experimentos repetíveis e controlados e representar uso real sem dados sensíveis. Programas sintéticos e benchmarks de aplicações são opções; escolha e justifique conforme a pergunta.

**Referências:** Jain, caps. 4–6; LINPACK/HPL: https://top500.org/project/linpack/ e http://www.netlib.org/benchmark/hpl/; SPEC: https://www.spec.org/; materiais de avaliação de clustering Scikit-learn listados nos slides.
