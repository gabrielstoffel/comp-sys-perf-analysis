# Boas práticas para experimentos computacionais de alto desempenho — capítulo

**Autores:** Vinícius Garcia Pinto, Lucas Leandro Nesi e Lucas Mello Schnorr  
**Instituto de Informática, UFRGS — Porto Alegre, Brasil**

> Nota: este arquivo resume a transcrição do capítulo fornecida junto aos slides. A transcrição integral dos slides está em [arquivo separado](13-boas-praticas-hpc-slides.md).

## Resumo

Minicurso sobre análise de desempenho de aplicações paralelas HPC. Objetivos: controlar variabilidade experimental, controlar parâmetros em Linux e analisar dados de maneira reprodutível com linguagens e ferramentas modernas.

## 1. Introdução

Experimentos testam hipóteses e teorias e devem permitir que outros pesquisadores refaçam observações. Controle de variáveis e registro das não controláveis tornam observações mais confiáveis. Em um computador, isso vai da BIOS ao sistema operacional e frameworks; em clusters inclui rede de interconexão.

O controle aumenta burocracia, preparação e tempo, mas torna efeitos e conclusões mais significativos, facilita relato e reprodução e permite retrabalhar dados sem repetir experimentos. Scripts devem substituir tratamento manual na preparação de estatísticas, gráficos e tabelas.

O minicurso divide-se em controle/coleta e análise. O experimento é primeiro executado automaticamente a partir de um projeto experimental com fatores e respostas; depois dados registrados são analisados offline. Isolar fases possibilita múltiplas análises e força registro amplo, pois recuperar configurações esquecidas pode exigir repetir todo o estudo.

## 2. Controle e coleta

Experimentos HPC usam aplicações paralelas em nós ligados por rede. Indeterminismo concorrente, anomalias e complexidade de hardware/software aumentam variabilidade. O indeterminismo é inerente ao paralelismo; anomalias ocorrem em qualquer camada. Para reduzir variabilidade, controla-se a complexidade e configurações da plataforma.

### 2.1 Metodologia experimental

Defina objetivo, fatores controláveis e respostas. Exemplo: aplicação paralela, resposta de tempo/aceleração; fatores: processos, nós, frequência e rede.

- Projeto simples varia um fator por vez, sem interações.
- Fatorial completo estuda combinações e interações, mas pode custar muito.
- Fatorial fracionário estuda subconjunto estruturado de combinações.

Registre o projeto como tabela: colunas são fatores, linhas são configurações, células são níveis. Aleatorize a ordem para amortecer anomalias. Um script lê a tabela, executa a aplicação, captura respostas e contexto em arquivos.

### 2.2 Controle de complexidade

Medidas possíveis, dependendo do objeto:

- Binding fixo de threads para evitar migração não observada; detectar NUMA e fixar distribuição.
- Controlar frequência/governor e considerar Turbo Boost.
- Considerar desativar Hyper-Threading em cargas limitadas por CPU; aplicações memory-bound podem se comportar diferentemente.
- Configurar rede TCP/Ethernet conforme a interconexão, em vez de presumir defaults adequados.

Estas são recomendações contextuais, não um preset universal.

### 2.3 Registrar plataforma automaticamente

Coletar por execução, junto dos resultados. Exemplos Linux:

- `lstopo` (topologia/cache/NUMA/cores/dispositivos), `cpufreq-info` (frequência/governor), driver pstate, `lspci` e `ip` para rede.
- `ompi-info` para configuração MPI; `ldd` para bibliotecas ligadas; `env` para variáveis; `nm` para símbolos; usar também hash do binário para identificar artefatos.

Registro manual apenas do modelo de CPU/RAM pode ser incompleto: frequência/governor podem mudar durante a execução.

### 2.4 Dependências e ambiente

Clusters compartilhados não permitem que cada usuário administre pacotes do sistema. Spack instala software no diretório do usuário, gerencia versões, opções e dependências coexistentes. O capítulo demonstra versões/opções diferentes de Boost com OpenMPI ou MPICH.

Spack não controla todo o SO. Kadeploy3 provisiona sistemas nativamente com PXE/TFTP e mecanismos de reboot; containers Linux (CharlieCloud, Singularity) dão pilha controlada sem reboot/privilégio, com impacto de desempenho geralmente pequeno segundo estudos citados.

### 2.5 Estudo de caso Chameleon

O exemplo usa Chameleon/StarPU para fatoração de Cholesky, com matrizes 4800×4800 e 9600×9600, escalonadores `random` e `dmdas`, três repetições e projeto aleatorizado gerado em R (`DoE.base`). Um script shell lê CSV, configura `STARPU_SCHED`, executa `time_dpotrf_tile`, salva stdout por configuração e agrega tempos.

A transcrição fornecida tem prováveis erros de digitação no comando e nos nomes de variáveis (`schduler`/`scheduler`, argumento de tamanho), portanto trate o trecho como ilustração conceitual, não como receita testada.

## 3. Análise de dados

A análise acontece após a coleta, frequentemente em outra máquina. É iterativa: exploração identifica perguntas que podem motivar nova bateria experimental. Estratégia sistematizada deve permitir reexecução, revisão do fluxo, reconstrução de valores e memória da origem de figuras e conclusões.

### 3.1 Programação literária

Knuth propõe gerar uma representação legível por humanos e outra executável a partir do mesmo documento. Org-mode/Emacs e Babel permitem blocos de várias linguagens encadeados, com saídas incorporadas. Exemplo: shell gera números aleatórios; R/ggplot2 usa os dados para gráfico e estatísticas. Também são citados R Markdown e IPython/Jupyter.

A checklist de gráficos inclui adequação do gráfico, interpolação, intervalos de confiança, bins, legibilidade, escalas/unidades, rótulos, origem/quebras, ordem de barras, legendas, quantidade de curvas, conteúdo, título, citação e comentário no texto. Consulte [notas sobre apresentação de resultados](01-apresentacao-de-resultados.md).

### 3.2 Compartilhamento e preservação

Disponibilize código fonte, dados de entrada/saída e análise. CSV é formato simples para valores brutos; Org, R Markdown ou IPython podem guardar narrativa e análise. Considere acessibilidade, versionamento, volume e preservação: GitHub/GitLab/Bitbucket, páginas pessoais, Figshare e Zenodo são exemplos. DOI facilita citação; releases consolidados ajudam a preservar versões.

## 4. Conclusão

Boas práticas de controle/coleta e análise ajudam a produzir resultados críveis. Recomendações precisam ser adaptadas a experimentos limitados por rede, I/O, RAM, GPU ou outros componentes e julgadas criticamente. O capítulo aponta repositório colaborativo de diretivas: https://gitlab.com/schnorr/experiments.

## Referências selecionadas da transcrição

- Jain, *The Art of Computer Systems Performance Analysis*, 1991.
- Knuth, “Literate Programming”, *The Computer Journal*, 1984.
- Gamblin et al., “The Spack Package Manager”, SC 2015.
- Jeanvoine et al., “Kadeploy3”, 2013.
- Priedhorsky e Randles, “Charliecloud”, SC 2017.
- Kurtzer et al., “Singularity”, PLOS ONE, 2017.
- Pinto, Nesi e Schnorr, materiais do minicurso de boas práticas para experimentos HPC, 2020.
