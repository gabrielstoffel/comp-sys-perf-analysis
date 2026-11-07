# Etapa 2 — OPIN: validação das escolhas da proposta

Critério OPIN do barema (`README.md`): avaliação do progresso e validação das
escolhas da proposta. Este documento revê cada decisão central da Etapa 1 e a
classifica em **mantida**, **ajustada** ou **trocada**, com o porquê e a
evidência. A regra: dizer o que mudou e com base em quê, não defender a proposta
original por inércia.

## Quadro-resumo

| Escolha da Etapa 1 | Situação | Em uma linha |
|---|---|---|
| Objeto: evolução de GLPK/CBC/HiGHS em Set Covering | **mantida** | pergunta e classe de problema continuam as mesmas |
| Instâncias OR-Library (scp41, scpa1, scpnre1) | **ajustada** | papéis redefinidos pelo piloto; +scpc1 como 2º ponto de tempo |
| Nix para fixar builds | **mantida** | confirmado viável; é a espinha da reprodutibilidade |
| Docker + Nix | **trocada** | Docker removido do caminho de medição |
| Dois pontos por solver | **trocada** | amostragem anual (até 15 versões); parcial mede 3 por solver |
| Build com `nixpkgs` da época de cada versão | **trocada** | toolchain comum (GCC 16); época vira fator secundário |
| Status lido do log / código de saída | **trocada** | status e objetivo vêm do arquivo de solução |
| Métrica primária = tempo | **ajustada** | taxa de prova de ótimo + tempo; gap para instâncias censuradas |
| Meta de precisão fixa (≈5 %) | **trocada** | reportar o IC; sem limiar fixo |

## Mantidas

### Objeto e classe de problema

A pergunta — como o desempenho de versões de GLPK, CBC e HiGHS evolui em Set
Covering — não mudou ([`01-escopo.md`](01-escopo.md)). O piloto confirmou que os
três solvers leem a mesma formulação MPS e devolvem o ótimo publicado (429 em
scp41, 253 em scpa1), o que valida a premissa de que a comparação é sobre a mesma
coisa. **Mantida.**

### Nix como fixador de builds

A Etapa 1 escolheu Nix para declarar versões e dependências. A Etapa 2 confirmou
que isso funciona inclusive para os casos difíceis: reconstruir releases de
2016–2019 com fontes e hashes fixos, e obter **caminhos de store idênticos** em
duas máquinas diferentes (verificação de reprodutibilidade do lado do software,
[`../specs/fixes/006-nix-sem-root.md`](../specs/fixes/006-nix-sem-root.md)). As
dificuldades 001–003 e 007 foram resolvidas sem abandonar o Nix. **Mantida, e
validada na prática.**

## Ajustadas

### Papéis das instâncias

A Etapa 1 tratava as três instâncias como três escalas de tempo comparáveis. O
piloto mostrou que não são: scp41 resolve em ~0,039 s (piso de medição, serve só
para **conferir correção**), scpa1 é a única que dá tempo limpo, e scpnre1
**nunca** prova ótimo em 60 s (comparada por **gap**). A escolha de instâncias foi
mantida mas com **papéis redefinidos por evidência** (decisões D3/D6 em
[`../specs/decisions/009-parametros-da-campanha.md`](../specs/decisions/009-parametros-da-campanha.md)),
e **acrescentou-se scpc1** para o tempo não depender de uma só instância (D5).
**Ajustada.**

### Hierarquia de métricas

A proposta privilegiava tempo. As regras de comparação
([`03-regras-comparacao.md`](03-regras-comparacao.md)) e o piloto mostraram que
tempo sozinho censura ou exclui quem não prova ótimo. A métrica primária passou a
ser **taxa de prova de ótimo + tempo até a prova** (complementares), com **gap**
para as instâncias que estouram o limite — um timeout é observação censurada, não
tempo de conclusão. **Ajustada.**

## Trocadas

### Docker + Nix → só Nix no caminho de medição

O professor questionou a necessidade das duas camadas. Nix já fixa dependências e
versões; o container não tinha requisito próprio para a medição local e
acrescentaria uma camada no caminho de execução. Docker foi **removido** do build
e da execução; a identidade do software passa a ser `flake.lock` + output Nix, não
um digest de imagem ([`05-decisao-ambiente.md`](05-decisao-ambiente.md)).
**Trocada**, em resposta direta ao feedback.

### Dois pontos por solver → amostragem anual

Dois endpoints mostram a diferença entre extremos, mas não a **trajetória**: não
dizem *quando* o desempenho mudou nem distinguem melhora contínua de um salto num
release. Para um estudo cujo objeto é a *evolução*, isso não responde à pergunta.
Adotou-se uma regra reproduzível — **um release por ano, o último do ano, + o
baseline mais antigo** —, dando até 15 versões (contagens desiguais, refletindo a
cadência real: GLPK congelado após 2020, HiGHS quase trimestral). A **parcial**
mede um subconjunto de **3 por solver** (baseline + recente + interior), que já
distingue tendência de salto
([`../specs/decisions/008-version-selection.md`](../specs/decisions/008-version-selection.md)).
**Trocada.**

### Build com `nixpkgs` da época → toolchain comum

A proposta reconstruiria cada versão "da revisão exata do `nixpkgs` que a
empacota". Isso confunde "versão do solver" com "versão do compilador": uma
diferença medida incluiria o progresso do GCC (GCC 5 em 2016 → GCC 16 em 2026). O
eixo primário passou a compilar **todas as versões com a toolchain atual** (só o
código do solver varia), e o "compilador da época" virou **fator secundário**
restrito aos endpoints, para estimar separadamente o efeito do compilador
([`../specs/decisions/004-toolchain.md`](../specs/decisions/004-toolchain.md); a
literatura — Koch et al., 2022 — trata o compilador como fonte de progresso
separada dos algoritmos). **Trocada**, para não atribuir ao solver o que é do
compilador.

### Status pelo log / código de saída → arquivo de solução

A proposta e o primeiro harness liam status e objetivo do log e do código de
saída. O formato do log **muda entre releases** (correção 004: HiGHS 1.15 virou
`unclassified`), e o código de saída engana (GLPK retorna 0 também sem ótimo;
HiGHS 1.2.2 retorna 1 no limite de tempo). A fonte passou a ser o **arquivo de
solução**, cujo formato é estável entre as versões estudadas; o log serve só para
o que não está nele
([`../specs/fixes/004-harness-highs-parsing.md`](../specs/fixes/004-harness-highs-parsing.md)).
**Trocada.**

### Meta de precisão fixa → reportar o IC

Uma versão anterior do plano fixava uma meta de ~5 % de meia-largura. O piloto
mediu, na pior célula com semente variando, CV de 15,1 % — atingir ±5 % exigiria
r≈36 (~6 h), o dobro do tempo por um terço de melhora (curva √r). A disciplina
**não prescreve um limiar** (aulas 05/09); exige **reportar o IC** e não afirmar
diferenças menores que ele (aula 01). Fixou-se **r = 20** (±7 %, ~3,3 h) e
abandonou-se a meta fixa, declarando a incerteza em toda figura
([`../specs/decisions/009-parametros-da-campanha.md`](../specs/decisions/009-parametros-da-campanha.md)
D1). **Trocada.**

## Escolhas novas, validadas por evidência do piloto

Não eram da Etapa 1; o piloto as fixou (decisão 009):

- **Sementes variando** (D2): CV sobe de 3,6 % (fixa) para 12,1 % (variando) —
  a semente é variabilidade algorítmica real, não ruído. Medir com semente fixa
  reportaria o desempenho de uma semente de sorte, não da versão.
- **Limite de 60 s mantido** (D3): com scpnre1 censurada e comparada por gap.
- **Folga de watchdog 10 s** (D4): maior estouro observado 1,49 s; nenhum
  watchdog disparou no piloto.

## Progresso até aqui (para a avaliação)

Instrumento completo e validado (instâncias→MPS, 9 builds conferidos, harness com
watchdog e registro bruto imutável, gerador de projeto DOE, parser de resultados,
ambiente de análise fixado); piloto de variabilidade executado no i5 (207
execuções, 0 erros, 0 watchdogs) e analisado em notebook; parâmetros da campanha
fixados por evidência. Pendentes: rodar a campanha e escrever RESULTS/slides.

---

*Revisão (AGENTS.md): este documento aplica o princípio de tornar explícitas as
escolhas e suas premissas, e de revê-las contra a evidência (piloto, literatura,
feedback) em vez de defender a proposta por inércia. Cada "trocada/ajustada"
aponta a decisão registrada que a sustenta.*
