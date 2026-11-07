# Etapa 2 — iteração da 2ª campanha e plano de contingência

**Atualizado em:** 2026-11-07 · Decisões: [`../specs/decisions/008-version-selection.md`](../specs/decisions/008-version-selection.md) (versões), [`../specs/decisions/009-parametros-da-campanha.md`](../specs/decisions/009-parametros-da-campanha.md) (parâmetros, D5–D7) · Resultados da 1ª campanha: [`09-resultados.md`](09-resultados.md)

Este documento registra **por que** existe uma segunda campanha, o que mudou em
relação à primeira, e a **árvore de decisão pré-registrada**: o que faremos
conforme os resultados da 2ª campanha. Pré-registrar a contingência (antes de ver
os números) é o ponto — evita decisão *post-hoc* e torna o raciocínio auditável.

## Por que uma 2ª campanha

A 1ª campanha ([`09-resultados.md`](09-resultados.md)) encontrou evolução de tempo
**só no GLPK**; CBC e HiGHS ficaram planos/ruidosos. Diagnóstico (não cosmético):

1. **Janela de versões curta demais** onde não havia evolução visível — o CBC
   amostrava só a linha de manutenção 2.9→2.10; o HiGHS tinha um buraco de ~2 anos.
2. **Instâncias fáceis demais** — resolviam em 1–9 s, então diferenças entre
   versões ficavam abaixo do ruído de medição.

A 2ª campanha corrige os dois, por evidência (não para "forçar" um resultado):

- **Versões: 12, 4 por solver** (simétrico), decisão 008:
  - GLPK 4.60 / 4.64 / 4.65 / 5.0 (toda a história in-scope do GLPK);
  - CBC **2.8.13** / 2.9.10 / 2.10.8 / 2.10.13 (estende para 2015, correção 009);
  - HiGHS 1.2.2 / **1.6.0** / 1.9.0 / 1.15.1 (preenche 2022→2024).
- **Instância mais difícil:** scpd1 (400×4000, 5 %), acrescentada e **validada
  pelo piloto 2**: resolve em 300 s, bate o ótimo publicado 60, e **revela
  evolução** — o GLPK cai ~204 s→108 s em 4.64→4.65, invisível na scpa1 fácil.

O GLPK permanece como **controle positivo**: o instrumento enxerga evolução
quando ela existe (resolveu um ganho de ~2× com CV de 1–8 %).

## Parâmetros da 2ª campanha (fixados pelo piloto 2, D7)

Script: [`../run-campaign-2.sh`](../run-campaign-2.sh). 12 versões × 6 instâncias.

| Instância | tam. / densidade | repetições | limite | papel |
|---|---|---:|---:|---|
| scp41 | 200×1000, 2 % | 20 | 300 s | correção |
| scpa1 | 300×3000, 2 % | 20 | 300 s | tempo (fácil) |
| scpb1 | 300×3000, 5 % | 20 | 300 s | tempo |
| scpc1 | 400×4000, 2 % | 20 | 300 s | tempo (fácil) |
| scpd1 | 400×4000, 5 % | 10 | 300 s | tempo + **sinal de evolução** |
| scpnre1 | 500×5000, 10 % | 5 | 60 s | gap |

Custo estimado ~4,2 h (tempos/execução medidos no piloto 2 × r). Cada parâmetro
sai do piloto, não de estimativa. Pilotos: [`../run-pilot-2.sh`](../run-pilot-2.sh),
notebook [`../analysis/etapa2-pilot2.ipynb`](../analysis/etapa2-pilot2.ipynb).

## Limitação conhecida, a confirmar na análise

O piloto 2 mostrou que scpd1, embora difícil para o **GLPK** (~200 s), ainda é
resolvido por **CBC e HiGHS em < 10 s**. Ou seja, nenhuma instância atual exerce
as diferenças de versão de CBC/HiGHS — o mesmo ponto cego da 1ª campanha para eles.
A 2ª campanha deve, então, produzir um resultado forte para o GLPK e um resultado
**honesto** (talvez ainda plano) para CBC/HiGHS. A análise vai dizer qual.

## Árvore de decisão pré-registrada (antes de ver os resultados)

Definido **agora**, enquanto a 2ª campanha roda, para não decidir depois de olhar
os números:

1. **Rodar a 2ª campanha** ([`../run-campaign-2.sh`](../run-campaign-2.sh)) — em
   andamento no i5.
2. **Analisar** com o notebook (`collect-results` → `data/processed/campaign2/`;
   estender `analysis/` com as figuras T1/F1–F7, comparando 1ª × 2ª campanha).
3. **Decidir conforme o resultado:**
   - **Se bom** — a 2ª campanha mostra evolução distinguível (ao menos GLPK forte,
     e CBC/HiGHS resolvidos com IC que separa ou nega evolução de forma clara):
     **encerrar a medição da Etapa 2** e escrever os entregáveis (RESULTS atualizado,
     DIFF/OPIN, slides, `.tgz`). A ausência de evolução em CBC/HiGHS, se os ICs a
     sustentam, é um **achado**, não uma falha.
   - **Se ruim** — CBC/HiGHS continuam indistinguíveis do ruído *e* há suspeita de
     que a instância é a causa (eles resolvem rápido demais): executar
     **[`../run-pilot-3.sh`](../run-pilot-3.sh)** (instâncias mais densas scpe1 /
     scpnrf1) para achar uma que os faça trabalhar dezenas de segundos **e** ainda
     resolva. Conforme o piloto 3:
       - achou instância no ponto certo → **campanha 3** acrescentando-a (mesmos
         12 solvers, parâmetros fixados pelo piloto 3);
       - só instâncias de gap (como é provável para scpnrf1) → **registrar como
         limitação**: "nenhuma instância ao nosso alcance estressa CBC/HiGHS e ainda
         é resolúvel; teste de evolução desses dois adiado para a Etapa 3", com a
         evidência do piloto 3 anexada.

O piloto 3 e a campanha 3 **já estão preparados** (scpe1/scpnrf1 no pipeline,
`run-pilot-3.sh` pronto), então o caminho "se ruim" é imediato — não exige
reconstrução.

## Critério de "bom" vs "ruim" (para não ser subjetivo depois)

- **Bom:** pelo menos um solver com evolução de tempo cujo IC 95 % (bootstrap) não
  cruza a linha de "sem mudança" (GLPK já qualifica pelo piloto); e, para os
  demais, ICs estreitos o bastante para afirmar "plano" com honestidade.
- **Ruim:** CBC/HiGHS com ICs largos demais para dizer se evoluíram ou não (ruído
  domina) **e** tempos de solve baixos (< ~15 s) que sugerem que a instância, não o
  solver, é o limitante.

A distinção importa porque "plano com IC estreito" é um resultado publicável
(não evoluiu); "plano com IC largo" é inconclusivo (instrumento fraco) e aí sim o
piloto 3 se justifica.

---

*Revisão (AGENTS.md): este documento aplica o princípio de pré-registrar o
desenho e a contingência (aula 09 / pesquisa reprodutível), separar achado de
inconclusivo por critério explícito (aula 01/05), e manter a decisão rastreável.
Nenhum número de campanha aqui ainda — só o plano, datado, antes dos resultados.*
