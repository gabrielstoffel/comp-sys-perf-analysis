# Decisões após o piloto 4d e próximos passos

Data: 05/12/2026. Entrega: 12/12/2026. Complementa `plano-campanha3.md`.

## TLDR

- Piloto 4d: 45 execuções, 0 erros, os 3 solvers concordam no ótimo onde os 3 terminaram.
- Só `scpd2`, `scpd4`, `scpd3` e `syn500d05s1` deixam CBC e HiGHS em 20 a 50 s.
  O resto do conjunto fica em 1 a 18 s para eles.
- O GLPK é o gargalo. Todos os solvers rodam as mesmas instâncias, então o
  GLPK define o teto de dificuldade (cerca de 900 s na versão mais nova).
- Conjunto proposto: 15 instâncias, iguais para os 3 solvers (mais as
  `syn400d06*` que o piloto 4f aceitar). Cerca de 4,3 a 6,5 h por repetição
  (8,6 a 12,9 h por bloco de 2 repetições, 600 linhas de design por bloco).
- Para ter mais instâncias médias e difíceis: gerar sintéticas 400x4000 com
  densidade 6 %, 4 sementes, e calibrar (piloto 4f, no máximo 40 min).

## Resultado do piloto 4d (versão mais nova de cada solver, 1 repetição)

| Instância | GLPK 5.0 | CBC 2.10.13 | HiGHS 1.15.1 | Leitura |
|---|---|---|---|---|
| scpa2, a3, a4 | 0,5 a 4 s | 0,6 a 1 s | 0,7 a 5 s | rápida demais |
| scpd5 | 7 s | 2 s | 8 s | rápida demais |
| scpc2, c4 | 46, 20 s | 3, 1,5 s | 10, 7 s | baixa |
| scpb3, scpb2 | 28, 92 s | 3, 9 s | 12, 15 s | média |
| scpc3, scpb4 | 206, 233 s | 7, 10 s | 14, 18 s | média |
| syn400d07s1 | 93 s | 8,5 s | 18 s | média |
| scpd2 | 472 s | 26 s | 29 s | boa |
| scpd4 | 852 s | 23 s | 20 s | boa |
| scpd3 | não termina em 1200 s (obj. 73, ótimo 72) | 30 s | 21 s | censurada no GLPK |
| syn500d05s1 | não termina em 1200 s (obj. 57, ótimo 54) | 47 s | 32 s | censurada no GLPK |

Dados: `data/processed/pilot4d/results.csv`.

## Conjunto em comum proposto (15 instâncias, mais as syn400d06 aceitas)

- Ponte com a campanha 2: `scp41`, `scpa1`, `scpb1`, `scpc1`, `scpd1`.
- Réplicas do grid 2x2: `scpa2`, `scpb2`, `scpb3`, `scpb4`, `scpc2`, `scpc3`, `scpc4`.
- Média e alta dificuldade: `scpd2`, `scpd4`, `syn400d07s1`.
- Fora por censura no GLPK: `scpd3`, `syn500d05s1`.
- Fora por serem rápidas demais: `scpa3`, `scpa4`, `scpd5`.
- Candidatas novas, a calibrar no piloto 4f: `syn400d06s1..4`.
- Total: 5 + 7 + 3 = 15 instâncias (a versão anterior deste texto dizia 17, erro de contagem).

Critério de seleção, definido antes de ver o efeito de versão: a instância entra
se o GLPK 5.0 (a versão mais rápida) termina em 600 s ou menos. Assim as
versões antigas, que são até cerca de 2x mais lentas, ainda cabem em um limite
de 1200 a 1500 s. O critério usa só o tempo de uma versão, nunca a diferença
entre versões.

## Limitação a declarar no relatório

A faixa em que os 3 solvers medem algo substancial é estreita. CBC e HiGHS
ficam entre 1 e 18 s na maior parte do conjunto. A defesa: a campanha 2 já
detectou -25 % no CBC com CV de cerca de 5 % nessa faixa, e agora há mais
instâncias como réplicas. Dificuldade não é monótona na densidade: a
`syn400d07s1` (7 %) é mais fácil para o GLPK (93 s) que `scpd2` e `scpd4` (5 %).
Por isso a calibração pode rejeitar parte das sintéticas de 6 %.

## Piloto 4f: o que é

- Instâncias: `syn400d06s1`, `syn400d06s2`, `syn400d06s3`, `syn400d06s4`
  (400 linhas, 4000 colunas, densidade 6 %, custos 1 a 100).
- Gerador: `etapa2/src/pipeline/instances/generate_scp.py` (determinístico em
  linhas, densidade e semente).
- Script que gera e registra as instâncias: `scripts/generate-syn-instances.sh`.
- Script do piloto: `scripts/run-pilot-4f.sh`. Um único design: GLPK 5.0, CBC
  2.10.13 e HiGHS 1.15.1 nas 4 instâncias, limite 600 s para todos, 1 repetição,
  checagem `check_common` antes de medir.
- Custo: no máximo 4 x 600 s no GLPK (40 min) mais poucos minutos para CBC e HiGHS.
- Regra de aceitação: entra no conjunto se o GLPK 5.0 termina em 600 s ou menos
  e o ótimo coincide nos solvers que terminam. As demais são descartadas e
  registradas como excluídas por censura.

## Cronograma (7 dias)

| Quando | O que |
|---|---|
| 05/12 | `git pull`, `scripts/build-campaign3-versions.sh` no i5, piloto 4f (40 min) |
| 05/12 à noite | Bloco 1, cerca de 11 h |
| 06 a 08/12 | Blocos 2, 3 e 4, cerca de 11 h cada |
| 09 a 11/12 | Análise (modelo linear, histogramas), relatório e slides |
| 12/12 | Entrega |

Se a build das versões atrasar ou falhar, o corte é 3 blocos, nunca menos
instâncias nem menos análise. Cada bloco roda 2 repetições do conjunto, com
`order-seed` e `master-seed` próprios.

## Pendências

1. Confirmar que as 8 versões novas foram construídas no i5.
2. Revisar o código das instâncias e do piloto 4f (este documento acompanha).
3. Rodar o piloto 4f e fixar o conjunto final.
4. `scripts/run-campaign-3.sh` escrito (um bloco por execução: `BLOCK=1..4`). Falta
   preencher `INSTANCES_SYN06` com as instâncias aceitas no piloto 4f e commitar antes do bloco 1.
5. Notebook 06: modelo linear e gráficos de verificação, incluindo o histograma.

## Resultado do piloto 4f (05/12)

12 execuções, 0 erros, 47 min. Dados: `data/processed/pilot4f/results.csv`.

| Instância | GLPK 5.0 (limite 600 s) | CBC 2.10.13 | HiGHS 1.15.1 |
|---|---|---|---|
| syn400d06s1 | não termina (obj. 62, ótimo 59) | 272 s | 100 s |
| syn400d06s2 | não termina (obj. 50 em 599,5 s) | 28 s | 40 s |
| syn400d06s3 | não termina (obj. 56, ótimo 52) | 43 s | 30 s |
| **syn400d06s4** | **441 s (ótimo 55)** | **29 s** | **37 s** |

Pela regra fixada antes (GLPK 5.0 termina em 600 s ou menos), só `syn400d06s4`
entra. As outras três ficam excluídas por censura, `s2` por 0,5 s de margem.
O conjunto passa a ter **16 instâncias**.

## Repetições por célula (decisão após o piloto 4f)

O ruído do GLPK é cerca de 1 %, contra 10 a 15 % no CBC e no HiGHS. Repetir uma
instância pesada no GLPK quase não estreita o IC e custa horas. Fica:

- 1 repetição nas 8 instâncias em que o GLPK 5.0 leva 90 s ou mais:
  `scpd1`, `scpb2`, `scpb4`, `scpc3`, `scpd2`, `scpd4`, `syn400d07s1`, `syn400d06s4`.
- 2 repetições nas outras 8.
- 480 linhas por bloco (20 alvos). Estimativa: 5,5 a 8,3 h por bloco, 22 a 33 h
  nos 4 blocos (2 repetições em tudo custaria 10 a 16 h por bloco).
