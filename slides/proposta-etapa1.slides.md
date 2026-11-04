---
marp: true
title: 'TF Análise de Desempenho — Etapa 1: Proposta'
author: 'Gabriel Stoffel'
paginate: true
theme: default
size: 16:9
---

<!-- _paginate: false -->

# Evolução de *Solvers* Open-Source de Programação Linear Inteira Mista

## Progresso de desempenho entre versões numa classe controlada (Set Covering)

**TF de Análise de Desempenho — Etapa 1: Proposta**
PPGC/INF/UFRGS · Prof. Lucas Mello Schnorr

Grupo: Gabriel Stoffel

---

## Contexto e motivação

*Solvers* de MILP resolvem, na prática, problemas **NP-difíceis** — logística,
escalonamento, alocação de recursos —, para os quais, no pior caso, não se
conhece algoritmo eficiente.

- São ferramentas de software que, a cada nova versão, mudam técnicas internas —
  *presolve*, planos de corte e heurísticas — e, com elas, o desempenho.
- Desde os primeiros *solvers*, nos anos **1960** (o *branch-and-bound* de Land
  & Doig), esse desempenho melhorou muito, tanto pelo **hardware** quanto pelo
  **software**.
- A comparação entre *solvers* é bastante discutida na literatura — **Hans
  Mittelmann** (ASU) mantém um *ranking* público de referência (Plato/ASU).
- Desta forma, vamos analisar **quanto cada projeto open-source evoluiu ao longo
  dos anos**, fazendo uma análise de seu **desempenho histórico**.

---

## 1. Descrição do objeto computacional

O objeto de estudo são os *solvers* open-source de Programação Linear Inteira
Mista (MILP) **HiGHS**, **CBC** e **GLPK**. Todos resolvem o mesmo tipo de
problema — modelos com variáveis inteiras — mas com bases algorítmicas e ritmos
de evolução diferentes. Como nos interessa a evolução, o objeto é a **família
(projeto × versão)** de cada *solver*.

- **HiGHS** (MIT): o mais recente e de desenvolvimento mais ativo, com
  lançamentos frequentes; combina *simplex*/pontos interiores e
  *branch-and-cut*.
- **CBC** (EPL): *branch-and-cut* maduro, muito usado; evolui devagar, com
  poucos lançamentos.
- **GLPK** (GPL): clássico, implementa *simplex* e *branch-and-cut*.

---

## 2. Escolha do método de análise

O método de análise escolhido é a **medição em ambiente real**: dados concretos
e reprodutíveis do desempenho de cada versão do *solver*, medidos diretamente em
um ambiente controlado.

- A análise não será uma simulação nem uma modelagem analítica, mas a **execução
  direta** de cada *solver*: resolvemos as mesmas instâncias com cada versão.
- Registramos o **tempo** e os **recursos** efetivamente consumidos em cada
  execução.
- O custo é **baixo**: os *solvers* são
  gratuitos e uma única máquina basta.

---

## 2. Ambiente e ferramentas de medição

A medição roda em um **ambiente controlado e reprodutível**, com um conjunto
enxuto de ferramentas.

- **Container Docker construído pelo Nix** (via `dockerTools`): a imagem é
  identificada pelo seu **hash de conteúdo (digest)**, garantindo que todos
  executem exatamente a mesma imagem. Software reprodutível e portável —
  **Docker + Nix**.
- **Versões fixadas pelo Nix**: cada versão histórica do *solver* é reconstruída
  da revisão exata do `nixpkgs` que a empacota (o que `apt` não garante).
- **Máquina dedicada**: fixamos a frequência da CPU para que a velocidade não
  mude durante os testes e os tempos sejam comparáveis. Desligamos também o
  *hyper-threading* e prendemos o *solver* a um único núcleo. Reduz o ruído
  (melhor esforço; o container compartilha o kernel do host).
- **Harness de medição**: invoca cada *solver* por linha de comando, aplica um
  *timeout* (1 hora) e grava a saída bruta; `/usr/bin/time -v` mede tempo e pico
  de memória (RSS).

---

## 3. Justificativa da escolha

Para medir a evolução com clareza, fixamos **uma única classe de problema**: o
*Set Covering* (cobertura de conjuntos), um problema clássico de otimização
inteira.

- Variar o tipo de problema, o tamanho e a versão ao mesmo tempo impediria saber
  a que atribuir cada diferença de tempo. Fixando a classe, restam como fatores
  apenas a **versão** e o **tamanho/densidade** da instância, permitindo atribuir
  as diferenças com segurança.
- O trabalho se concentra em analisar os resultados de uma medição dos *solvers*
  em si, não fazendo simulação ou modelagem analítica.
- Comparar *solvers* já é comum; medir **quanto cada projeto open-source
  evoluiu** ao longo das versões é uma pergunta menos explorada.
- **Por que Set Covering, e não outro problema**: é um modelo binário, estático e
  compacto — cabe inteiro num arquivo `.mps` padrão e roda direto por linha de
  comando, sem exigir código específico de cada *solver*.

---

## 4. Definição das métricas

Coletadas em cada execução (*solver* × versão × instância × repetição):

- **Tempo até a solução ótima**: tempo de parede até provar otimalidade (≤ 1 h).
  É a métrica principal.
- **Tempo até a 1ª solução factível**: primeira solução válida encontrada.
- ***Gap* de otimalidade**: distância relativa entre a solução e o limite no
  *timeout*.
- **Número de nós**: nós da árvore de *branch-and-bound* explorados.
- **Pico de memória**: máximo de RAM (RSS) durante a execução.
- **Taxa de instâncias resolvidas**: fração resolvida dentro do limite de tempo.

---

## 4. Registro e cálculo das métricas

- **Métricas derivadas do eixo temporal**: fator de aceleração, curva de
  progresso (desempenho por ano) e estabilidade do *ranking*.
- **Registro em camadas**:
  1. **Logs brutos** — saída de cada execução, imutável, com versão, instância e
     *seed*.
  2. **Dados tabulados** — métricas extraídas dos logs por um *parser* versionado.
  3. **Pipeline de dados** — extrai os dados dos logs dos *solvers* e regenera os
     resultados de forma reproduzível.
- **Agregação**: média geométrica deslocada; os *timeouts* são registrados.
- **Configuração default** em todos os *solvers*, com ≥ 3 repetições por caso.

---

## 5. Preparação dos dados de teste

A carga de trabalho são instâncias do *Set Covering*: escolher o conjunto mais
barato de subconjuntos que cobre todos os elementos. Vêm de duas fontes:

- **Instâncias públicas — OR-Library (Beasley)**: coleção consagrada de
  *Set Covering*.
- **Gerador sintético paramétrico**: cria instâncias variando **um fator por
  vez** — tamanho (nº de elementos × subconjuntos), densidade da matriz de
  cobertura e estrutura de custo.
- **Reprodutibilidade**: cada instância sintética tem **semente registrada**.

---

<!-- _paginate: false -->

# Obrigado

**Perguntas?**
