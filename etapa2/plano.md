# Plano de trabalho — Etapa 2 (parcial)

## Objetivo da etapa

Mostrar progresso efetivo da análise de desempenho e validar os métodos escolhidos na proposta: comparação de versões open-source de HiGHS, CBC e GLPK em instâncias de Set Covering.

A sequência prioriza validar o desenho e a coleta em pequena escala antes de investir na bateria completa.

Insights da submissão parcial do semestre anterior estão resumidos em [`insights-projeto-anterior.md`](insights-projeto-anterior.md).

**Plano detalhado e atualizado da entrega, com o porquê de cada passo e o critério que ele atende: [`09-plano-detalhado.md`](09-plano-detalhado.md).** A sequência abaixo é o roteiro original, mantido como registro.

## Sequência de trabalho

1. **Definir pergunta e escopo.** Escolher as versões de HiGHS, CBC e GLPK, além de um conjunto controlado de instâncias de Set Covering. A seleção preliminar é `scp41`, `scpa1` e `scpnre1` da OR-Library; ver [`01-escopo.md`](01-escopo.md) e [`02-instancias.md`](02-instancias.md). Manter o escopo inicial executável e explicável; confirmar compatibilidade no piloto.
2. **Definir regras de comparação.** Regras preliminares para estados, métricas primárias/secundárias, gap e dados censurados por timeout estão em [`03-regras-comparacao.md`](03-regras-comparacao.md). O piloto fechará limite de tempo, repetições e eventual agregado; taxa de prova de ótimo e resultados por instância acompanham os tempos.
3. **Executar piloto de viabilidade.** Os dados OR-Library agora estão disponíveis e GLPK 5.0 converteu/resolveu `scp41` e `scpa1`; `scpnre1` atingiu o limite experimental de 60 s com incumbent. Resultados e artefatos estão em [`04-piloto-viabilidade.md`](04-piloto-viabilidade.md) e `data/runs/pilot-glpk-5.0/README.md` (removido; ver commit `017717e`). A decisão de ambiente revê Docker + Nix para Nix sem Docker no benchmark; o piloto de versões segue pendente para HiGHS/CBC e demais builds.
   - Atualização de 2026-11-05: os seis builds compilam e o harness do smoke test foi corrigido; os comandos estão em [`../specs/run-smoke-test.md`](../specs/run-smoke-test.md). Correções, métricas e o processo de referência estão em [`../specs/`](../specs/README.md); próximo passo: piloto de variabilidade ([`../specs/process.md`](../specs/process.md#4-piloto-de-variabilidade)).
4. **Finalizar projeto experimental.** A partir do piloto, registrar fatores, níveis, repetições, seeds, timeout e ordem em arquivo de projeto gerado. Aleatorizar a ordem e preservar logs brutos sem alterações.
5. **Registrar ambiente real.** Capturar CPU, sistema operacional, versões/builds e dependências dos solvers, versão Nix, `flake.lock`, hashes e identificadores dos outputs, afinidade e frequência. Documentar controles indisponíveis e suas implicações; não há imagem de benchmark a identificar por digest no desenho atual.
6. **Construir análise junto com a coleta.** Manter logs brutos, dados extraídos e análise em camadas separadas. Usar notebook para regenerar tabelas e gráficos preliminares, registrando interpretação e incertezas.
7. **Preparar apresentação da Etapa 2.** Apresentar ambiente, resultados preliminares, dificuldades e soluções, e mudanças motivadas pelo piloto.

## Riscos metodológicos a acompanhar

- Revisões antigas diferentes de `nixpkgs` podem mudar também compilador, dependências ou flags de build. Registrar essas diferenças, pois podem influenciar resultados atribuídos às versões do solver.
- A média geométrica deslocada não será métrica primária; se usada, sua regra e o tratamento de resultados censurados devem ser definidos antes da análise final. Sempre mostrar taxa de prova de ótimo e resultados por instância.
- Controles como frequência fixa, hyper-threading desligado e pinning dependem da máquina disponível. Registrar o estado real em vez de presumir que o controle foi aplicado.
- As métricas e o desenho devem ser revistos após o piloto; mudanças precisam ser documentadas e justificadas.

## Estado

- [ ] Item 1 — pergunta e escopo (rascunho iniciado; decisões pendentes)
- [x] Item 2 — regras preliminares de comparação documentadas; limites e repetições ficam para o piloto
- [ ] Item 3 — piloto comparativo: builds 6/6 e smoke test 18/18 no i5-1135G7 ([`../specs/process.md`](../specs/process.md#3-smoke-test)); falta reconferir GLPK 5.0 após a correção 007 e o piloto de variabilidade
- [ ] Item 4 — projeto experimental
- [ ] Item 5 — registro de ambiente
- [ ] Item 6 — análise reprodutível
- [ ] Item 7 — apresentação

O detalhamento do item 1 começa em [`01-escopo.md`](01-escopo.md).
