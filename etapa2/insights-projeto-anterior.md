# Insights do projeto da etapa anterior — submissão parcial

**Projeto consultado:** `../last-semester-final-project-example/phase2/`  
**Tema:** comparação de gzip, bzip2, xz e zstd.  
**Material principal:** apresentação Etapa 2 de 15 páginas, scripts Docker/Bash, notebook R, gráficos e arquivos CSV de resultados.

## O que foi submetido

- Apresentação com objeto, ambiente, geração de carga, pseudocódigo do benchmark, ferramentas, métricas, dificuldades, próximos passos, cronograma e link do código.
- Dockerfile com imagem Debian identificada por digest e versões de pacotes.
- Script de execução e benchmark automatizado.
- Gerador C++ de texto sintético baseado em cadeia de Markov treinada sobre *A Tale of Two Cities*.
- Notebook R com `readr`, `dplyr`, `purrr`, `ggplot2` e `tidyr`.
- Gráficos para três tamanhos de arquivo e vários CSVs brutos de diferentes execuções.

## Práticas que podemos adaptar

1. **Entregar evidência e método juntos.** Para nossa parcial, preparar slides com ambiente, pergunta, desenho, resultados, dificuldades e próximos passos; manter scripts, dados e análise no projeto para sustentar os slides.
2. **Fixar o ambiente de execução.** Eles informaram host/CPU/RAM e fixaram imagem e pacotes. Para nós, registrar também Nix revision, versões dos seis solvers do piloto, compiladores/dependências e digest da imagem.
3. **Automatizar o ciclo completo.** O benchmark lê uma configuração, executa os casos e escreve CSV; o notebook importa resultados e gera gráficos. Para nós, separar projeto experimental, harness, logs brutos, dados parseados e análise.
4. **Registrar dificuldades reais e mudanças de método.** O grupo explica que `/dev/urandom` era uma carga imprópria para avaliar compressão e que adotou texto gerado por cadeia de Markov. Para nós, registrar problemas de build, compatibilidade MPS, estados dos solvers e extração de métricas, incluindo o que o piloto obrigou a mudar.
5. **Mostrar múltiplas escalas.** Os gráficos cobrem arquivos de 10, 100 e 1000 MB. Para Set Covering, podemos selecionar instâncias pequenas e médias que realmente variem em tamanho/dificuldade, e justificar esse recorte.

## Cuidados identificados ao inspecionar os artefatos

- **A coleta inicial teve execuções inválidas:** os três primeiros CSVs encontrados registram `original_size_b=0` e `compression_ratio_pct=inf`. O notebook os exclui com `filter(original_size_b != 0)`. Isso é uma tentativa útil de recuperação, mas uma regra de exclusão implícita pode ocultar falhas. Nosso harness deve registrar status de cada execução, validar outputs e manter falhas no conjunto de resultados com sua causa, sem descartá-las silenciosamente.
- **Tempo reportado parece ser CPU task-clock, não tempo de parede:** o script extrai o evento `task-clock` do `perf stat` e o grava em colunas chamadas `compression_time_ms`/`decompression_time_ms`. Esses conceitos não são intercambiáveis. Para o nosso tempo até prova de otimalidade, usar medida de tempo de parede definida e manter contadores de hardware como métricas separadas.
- **Ordem de execução é fixa:** o loop percorre tamanho → algoritmo → repetição. Isso pode confundir o efeito do algoritmo com ordem, aquecimento ou mudanças no host. Nosso projeto gerado deve aleatorizar a ordem dos solver × versão × instância × repetição, preservando uma seed.
- **Não há seed registrada no gerador aleatório.** O texto sintético é gerado via `std::random_device`; logo, os dados mudam entre execuções completas. Para nosso estudo, as instâncias devem ser arquivos fixos, versionados/checksummados, e seeds devem ser registradas quando houver geração sintética.
- **Logs detalhados do perf parecem ser sobrescritos:** os caminhos `perf_compress.txt` e `perf_decompress.txt` são reutilizados em cada caso; os CSVs persistem, mas não parecem guardar o detalhe individual de `perf stat`. Para nós, cada execução deve ter identificador único e seus logs brutos devem permanecer imutáveis.
- **Os gráficos mostram observações individuais em barras, sem sumários ou incerteza.** As barras são organizadas por número de observação, e eixos logarítmicos tornam algumas comparações difíceis de ler. Para nós, resumir por versão/instância com pontos ou intervalos, explicitar escala/unidades e mostrar taxa de solução/gap junto ao runtime.
- **A apresentação contém os gráficos, mas pouco comentário interpretativo nos slides extraídos.** Nosso material deve explicar o que as tendências permitem concluir, o que não permitem e como o piloto validou ou alterou o método.

## Aplicação ao nosso trabalho

Para a análise de HiGHS/CBC/GLPK, o aprendizado principal é montar uma cadeia verificável:

1. Congelar e identificar instâncias Set Covering comuns a todas as versões; validar dimensão, objetivo e leitura MPS.
2. Gerar uma matriz explícita e aleatorizada de seis versões candidatas × instâncias × três repetições; registrar seed, timeout e configuração.
3. Executar cada caso com ID próprio, guardar stdout/stderr, metadados e status sem sobrescrever arquivos.
4. Validar a saída e extrair tempo de parede, status, incumbente/bound/gap, nós e RSS. Diferenciar timeout, erro, inviabilidade e prova de ótimo.
5. Construir notebook para sumários e gráficos que mostrem variação entre repetições, diferenças por instância e taxa de solução; manter interpretação e limitações junto aos gráficos.
6. Apresentar resultados preliminares, falhas encontradas e soluções adotadas. Não chamar o piloto de tendência histórica conclusiva.

O projeto anterior serve como exemplo de organização de artefatos e apresentação de progresso, não como modelo metodológico a copiar sem adaptação.
