# Proposta — Etapa 1

**Evolução de *Solvers* Open-Source de Programação Linear Inteira Mista:
progresso de desempenho entre versões numa classe controlada (Set Covering)**

Gabriel Stoffel — Universidade Federal do Rio Grande do Sul, Porto Alegre, RS
TF de Análise de Desempenho — PPGC/INF/UFRGS — Prof. Lucas Mello Schnorr

> **Nota de reconstrução.** O documento original desta proposta foi perdido.
> Este texto foi reconstruído a partir dos slides apresentados
> (`slides/proposta-etapa1.html` e `slides/proposta-etapa1.slides.md`) e não
> acrescenta conteúdo além do que consta neles. Em caso de divergência, valem os
> slides.

## Contexto e motivação

*Solvers* de MILP resolvem, na prática, problemas NP-difíceis, como logística,
escalonamento e alocação de recursos, para os quais, no pior caso, não se
conhece algoritmo eficiente.

São ferramentas de software que, a cada nova versão, mudam técnicas internas
(*presolve*, planos de corte e heurísticas) e, com elas, o desempenho. Desde os
primeiros *solvers*, nos anos 1960 (o *branch-and-bound* de Land & Doig), esse
desempenho melhorou muito, tanto pelo hardware quanto pelo software.

A comparação entre *solvers* é bastante discutida na literatura. Hans
Mittelmann (ASU) mantém um *ranking* público de referência (Plato/ASU). Este
trabalho analisa quanto cada projeto open-source evoluiu ao longo dos anos, por
meio de uma análise de seu desempenho histórico.

## 1. Descrição do objeto computacional

O objeto de estudo são os *solvers* open-source de Programação Linear Inteira
Mista (MILP) **HiGHS**, **CBC** e **GLPK**. Todos resolvem o mesmo tipo de
problema (modelos de otimização com variáveis inteiras), mas com bases
algorítmicas e ritmos de evolução diferentes. Como interessa a evolução, o
objeto é a família **(projeto × versão)** de cada *solver*.

| *Solver* | Licença | Características |
|----------|---------|-----------------|
| HiGHS | MIT | O mais recente e de desenvolvimento mais ativo, com lançamentos frequentes. Combina *simplex*/pontos interiores na relaxação linear e *branch-and-cut* na parte inteira. |
| CBC | EPL | *Solver* de *branch-and-cut* maduro e amplamente usado. Evolui devagar, com poucos lançamentos. |
| GLPK | GPL | *Solver* clássico que implementa *simplex* e *branch-and-cut*. |

## 2. Escolha do método de análise

O método escolhido é a **medição em ambiente real**: dados concretos e
reprodutíveis do desempenho de cada versão do *solver*, medidos diretamente em
um ambiente controlado.

- A análise não é uma simulação nem uma modelagem analítica, e sim a execução
  direta de cada *solver*: as mesmas instâncias são resolvidas com cada versão.
- Registram-se o tempo e os recursos efetivamente consumidos em cada execução.
- O custo é baixo: os *solvers* são gratuitos e uma única máquina basta.

### 2.1 Ambiente e ferramentas de medição

A medição roda em um ambiente controlado e reprodutível, com um conjunto enxuto
de ferramentas.

- **Container Docker construído pelo Nix.** O Nix gera a imagem (via
  `dockerTools`), identificada pelo seu hash de conteúdo (*digest*), o que
  garante que todos executem exatamente a mesma imagem.
- **Versões fixadas pelo Nix.** Cada versão histórica do *solver* é reconstruída
  da revisão exata do `nixpkgs` que a empacota, algo que um `apt install` não
  garante.
- **Máquina dedicada.** A frequência da CPU é fixada para que a velocidade do
  processador não mude durante os testes e os tempos sejam comparáveis. O
  *hyper-threading* é desligado e o *solver* é preso a um único núcleo. Isso
  reduz o ruído das medições (melhor esforço: o container compartilha o kernel
  do host).
- **Harness de medição.** Invoca cada *solver* por linha de comando, aplica um
  *timeout* de 1 hora e grava a saída bruta; `/usr/bin/time -v` mede o tempo e o
  pico de memória (RSS).

### 2.2 Justificativa da escolha

Para medir a evolução com clareza, fixa-se uma única classe de problema: o
*Set Covering* (cobertura de conjuntos), um problema clássico de otimização
inteira.

- Variar o tipo de problema, o tamanho e a versão ao mesmo tempo impediria saber
  a que atribuir cada diferença de tempo. Com a classe fixa, restam como fatores
  apenas a **versão** e o **tamanho/densidade** da instância, o que permite
  atribuir as diferenças com segurança.
- O trabalho se concentra em analisar os resultados de uma medição dos *solvers*
  em si, sem simulação ou modelagem analítica.
- Comparar *solvers* já é comum; medir quanto cada projeto open-source evoluiu
  ao longo das versões é uma pergunta menos explorada.
- **Por que Set Covering, e não outro problema:** é um modelo binário, estático
  e compacto. Cabe inteiro num arquivo `.mps` padrão e roda direto por linha de
  comando, sem exigir código específico de cada *solver*.

## 3. Definição das métricas

Coletadas em cada execução (*solver* × versão × instância × repetição):

| Métrica | Definição |
|---------|-----------|
| **Tempo até a solução ótima** (principal) | Tempo de parede até provar otimalidade (≤ 1 h). |
| Tempo até a 1ª solução factível | Tempo até a primeira solução válida encontrada. |
| *Gap* de otimalidade | Distância relativa entre a solução e o limite no *timeout*. |
| Número de nós | Nós da árvore de *branch-and-bound* explorados. |
| Pico de memória | Máximo de RAM (RSS) durante a execução. |
| Taxa de instâncias resolvidas | Fração resolvida dentro do limite de tempo. |

### 3.1 Registro e cálculo das métricas

- **Métricas derivadas do eixo temporal:** fator de aceleração, curva de
  progresso (desempenho por ano) e estabilidade do *ranking*.
- **Registro em camadas:**
  1. *Logs* brutos: saída de cada execução, imutável, com versão, instância e
     *seed*.
  2. Dados tabulados: métricas extraídas dos *logs* por um *parser* versionado.
  3. Pipeline de dados: extrai os dados dos *logs* dos *solvers* e regenera os
     resultados de forma reprodutível.
- **Agregação:** média geométrica deslocada; os *timeouts* são registrados.
- **Configuração:** *default* em todos os *solvers*, com ≥ 3 repetições por
  caso.

## 4. Preparação dos dados de teste

A carga de trabalho são instâncias do *Set Covering*: escolher o conjunto mais
barato de subconjuntos que cobre todos os elementos. Elas vêm de duas fontes:

- **Instâncias públicas — OR-Library (Beasley):** coleção consagrada de *Set
  Covering*.
- **Gerador sintético paramétrico:** cria instâncias variando um fator por vez:
  tamanho (nº de elementos × subconjuntos), densidade da matriz de cobertura e
  estrutura de custo.
- **Reprodutibilidade:** cada instância sintética tem semente registrada.
