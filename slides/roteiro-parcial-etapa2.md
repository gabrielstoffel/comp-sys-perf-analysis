# Roteiro de apresentação — Etapa 2 (Parcial)

Fonte: `slides/parcial-etapa2.html` / `parcial-etapa2.pdf` (26 slides).

## Visão geral

**Mensagem central em uma frase:** dentro de cada solver open-source de MILP, medimos
(em ambiente controlado e reprodutível) se e quando o tempo para provar o ótimo em
Set Covering melhora entre versões — GLPK melhora muito (−47 % na 4.65), CBC melhora
(−25 %), HiGHS não mostra diferença verificável.

**Arco narrativo (sugestão):**

1. Pergunta e o que mudou (slides 1–3)
2. Como medimos — rigor do método (slides 4–9)
3. O que deu errado e como o piloto resolveu (slides 10–11)
4. Resultados (slides 12–22)
5. Conclusões, reprodutibilidade, próximos passos (slides 23–26)

**Tempo sugerido:** se são ~20 min, gaste ~6 min em método, ~3 min em dificuldades/piloto,
~8 min em resultados, ~3 min em conclusão/próximos passos. Se for menos tempo, condense os
slides 6–9 (um único "como funciona o pipeline") e vá rápido pelos slides de "leitura" dos
resultados (15, 17, 19), que repetem o que a figura mostra.

**Dica geral:** o público de Análise de Desempenho valoriza (a) método de medição
defensável, (b) tratamento estatístico (IC, CV, repetições) e (c) honestidade sobre
limitações. O seu trabalho é forte nesses três pontos — destaque-os.

---

## Parte 1 — Pergunta e contexto

### Slide 1 — Título
- **O que é:** título, autor, etapa 2 (parcial).
- **Como apresentar:** 15 s. Diga o tema em uma frase: "Vou mostrar resultados
  preliminares de quanto três solvers open-source de otimização melhoraram ao longo
  das versões."

### Slide 2 — A pergunta, relembrando
- **O que diz:** a pergunta é *dentro de cada solver* (GLPK, CBC, HiGHS), o desempenho
  em Set Covering (OR-Library) melhora entre versões — e quando? Objeto = (projeto ×
  versão). Método = medição direta. Métrica principal = tempo até provar o ótimo; quem
  estoura o limite é comparado pelo **gap**, definido como `(incumbente − limite)/incumbente`.
- **Como apresentar:**
  - Relembre a Etapa 1 em 30–40 s; não releia os bullets.
  - Enfatize que a comparação é **intra-solver** e a inter-solver é secundária — isso
    antecipa uma crítica ("mas qual solver é melhor?").
  - Explique o gap com uma frase: "mede quão perto do ótimo o solver parou; 0 % = ótimo provado".
- **Pode ser perguntado:** por que só tempo até o ótimo? → é a métrica mais direta de
  "resolver o problema"; o gap cobre quem não resolve.

### Slide 3 — O que mudou desde a proposta
- **O que diz:** (1) Docker saiu do caminho de medição, pois o Nix já fixa versões e
  dependências por hash (identidade do ambiente = `flake.lock` + derivação Nix);
  (2) medição em WSL2 com turbo boost desligado no host Windows; registram-se tempo de
  parede, CPU, RSS de pico, gap e nós.
- **Como apresentar:** mostre que você **reavaliou decisões com critério**: "o container
  não tinha requisito próprio; o Nix já dá reprodutibilidade". Seja franco sobre a
  limitação: WSL2 não é máquina dedicada Linux, por isso desligou o turbo.
- **Atenção:** a redação do segundo bullet está meio solta ("WSL: Registramos…"). Fale
  como "o ambiente passou a ser WSL2 num laptop; para reduzir ruído desligamos o turbo".
- **Pode ser perguntado:** WSL2 afeta a validade? → admita como ameaça à validade; mitigada
  por repetições, ordem aleatorizada e CV baixo (~1–9 %).

---

## Parte 2 — Método

### Slide 4 — Ambiente de medição
- **O que diz:** host = laptop i5-1135G7 (4C/8T), 8 GB, Ubuntu/WSL2, turbo off. Nix:
  nixpkgs fixado (`13e53762`), 12 builds de solver + dependências travados por hash,
  regra única de build, 1 thread por execução. Por execução grava commit, hashes do
  flake, versão do Nix e host.
- **Como apresentar:** o ponto-chave é **comparabilidade**: todas as versões são
  construídas pela mesma regra, com 1 thread, então a única coisa que muda é a versão.
  A proveniência por execução permite auditar qualquer ponto.

### Slide 5 — O desenho do experimento
- **O que diz:** fatores = solver × versão × instância. 4 versões por solver (12 no
  total). Seis instâncias com papéis:
  - **scp41** — correção (todas as versões devem achar o ótimo conhecido);
  - **scpa1, scpb1, scpc1, scpd1** — tempo até o ótimo (tamanho/densidade crescentes;
    scpd1 carrega o sinal mais forte);
  - **scpnre1** — gap no limite (ninguém prova o ótimo).
- **Como apresentar:** use a tabela de versões para mostrar a janela temporal. Explique
  que **cada instância tem um propósito** — isso mostra que o desenho é intencional,
  não "rodei o que tinha".

### Slide 6 — Projeto gerado por código
- **O que diz:** um único comando `make-design` define o experimento inteiro: fatorial
  completo versão × instância; repetições 20 (fáceis), 10 (scpd1), 5 (scpnre1); limite
  300 s (60 s em scpnre1); ordem aleatorizada com `order-seed`; seeds registradas.
- **Como apresentar:** não leia o comando. Aponte os 4 conceitos à direita
  (fatorial completo, repetições por célula, ordem aleatória + seeds, limites por
  instância). Termine com a nota: "nenhum número foi chutado — saem do piloto, e o CSV é
  versionado **antes** de medir".
- **Por que importa:** a ordem aleatória evita que deriva térmica/ruído do sistema se
  confunda com efeito de versão.

### Slide 7 — Do comando ao CSV gerado
- **O que diz:** o CSV tem uma linha por execução planejada (`run_id`, `order`, solver,
  versão, `build_attr`, instância, repetição, `solver_seed`, limite).
- **Como apresentar:** 30 s. É apenas a evidência concreta do slide anterior: "isto é o
  plano que o harness segue, linha a linha". Se estiver com pouco tempo, pule ou junte
  ao slide 6.

### Slide 8 — O ciclo reprodutível
- **O que diz:** cadeia `make-design → harness → collect-results → analysis`, cada etapa
  com entrada e saída versionadas. Campanha final: **1140 execuções, 0 erros, ~8 h**.
- **Como apresentar:** passe pelas quatro etapas em uma frase cada (projeto → medição
  bruta imutável → parser versionado → notebook que regenera tudo). Feche com a nota
  numérica: dá peso à campanha ("0 erros em 1140 execuções").

### Slide 9 — Como o harness mede
- **O que diz:** o harness só obedece ao desenho. O solver roda como filho do GNU time
  (RSS/CPU do solver), tempo de parede por relógio monotônico, e um **watchdog externo**
  mata o processo (SIGTERM → SIGKILL) e registra `external_timeout`. Saída bruta
  guardada intacta; status/objetivo/gap/nós são derivados depois, na análise.
- **Como apresentar:** destaque dois pontos de rigor:
  1. watchdog externo porque o limite nativo não é confiável (GLPK estourou `--tmlim`);
  2. separação medição × interpretação (nada é parseado durante a medição → não
     perturba o experimento e permite reanalisar).
- **Pode ser perguntado:** como tratou timeouts? → viram dado (`external_timeout`),
  não erro.

---

## Parte 3 — Dificuldades e piloto

### Slide 10 — Dificuldades de medição
- **O que diz:** nos primeiros testes quase não se via diferença entre versões porque
  (1) instâncias fáceis → diferença abaixo do ruído; (2) nem toda instância difícil
  ajuda (ou resolve rápido demais ou estoura o limite); (3) o formato de log muda entre
  versões, então leu-se o **arquivo de solução**, estável. Remédios: mais versões por
  solver e instâncias mais difíceis, validados em pilotos.
- **Como apresentar:** conte como história de aprendizado: "o primeiro resultado foi
  'nada muda' — e isso era um problema de **poder de medição**, não de falta de
  evolução". Esse slide mostra maturidade metodológica.
- **Atenção:** há erros de digitação no slide ("intâncias", "visualizar diferente",
  "medir a evolução entre as intâncias;"). Vale corrigir no HTML e regerar o PDF.

### Slide 11 — O piloto fixou os parâmetros
- **O que diz:** o piloto mede a variabilidade (CV) e o custo por execução. Da
  variabilidade saem as repetições (mais ruído → mais repetições para um IC estreito);
  do custo e do limite sai o orçamento e se a instância é tratada por tempo ou por gap.
- **Como apresentar:** é o slide de **planejamento de experimentos**. Mensagem: "o
  número de repetições é derivado de dados, não escolhido por conveniência". Se houver
  pergunta, cite os números: 20 / 10 / 5 repetições e 300 s / 60 s.

---

## Parte 4 — Resultados

### Slide 12 — Resultado central (scpd1) — figura
- **O que mostra:** mediana do tempo até o ótimo por versão, um painel por solver, IC
  95 % por bootstrap, só execuções que provaram ótimo, em scpd1 (400×4000, 5 %).
- **Como apresentar:** primeiro explique **como ler** o gráfico (eixo x = versões
  antigo → recente; ponto = mediana; barra = IC 95 %; cada painel na sua escala; compara
  só dentro do solver). Depois deixe 5 s de silêncio e vá para o próximo slide.

### Slide 13 — Leitura do resultado central
| Solver | Antigo → recente | Razão | CV |
|---|---|---|---|
| GLPK | 202 s → 106 s (4.65) | 0,53× (−47 %) | ~1 % |
| CBC | 8,8 s → 6,6 s (2.9.10) | 0,75× (−25 %) | ~5 % |
| HiGHS | 9,8 s → 10,4 s | ~1,0× | 5–9 % |

- **Como apresentar:**
  - GLPK: queda concentrada numa única versão (4.65); CV de 1 % → é real.
  - CBC: ganho claro e depois estabiliza.
  - HiGHS: sem ganho — e isso é um **resultado medido** (estabilidade), não um
    "inconclusivo" por falta de dados.
- **Cuidado de linguagem:** nos slides 13 e 23 você diz "estabilidade medida", mas nos
  slides 19 e 23 diz "não conseguimos verificar". Escolha uma formulação e mantenha:
  sugiro "**não detectamos diferença** com este IC e esta janela de versões".

### Slides 14–15 — Robustez GLPK (figura + leitura)
- **Mensagem:** o tempo cai na maioria das instâncias e o ganho cresce com a
  dificuldade. **Exceção em scpb1:** fica ~27 % mais lento (8,3 s → 10,6 s), com CV ~1 %
  e ICs que não se sobrepõem → efeito real.
- **Hipótese apresentada:** scpb1 é pequena e densa; a mudança do 4.65 que ajuda as
  esparsas adiciona um custo (presolve/cortes) que não se paga ali. **Deixe claro que é
  hipótese**, a ser verificada na Etapa 3.
- **Como apresentar:** este é o achado mais interessante (interação versão × instância).
  Dê tempo a ele. Frase útil: "a mesma mudança de código ajuda em umas instâncias e
  atrapalha em outras".
- ⚠️ **Inconsistência para checar antes de apresentar:** o slide 15 diz que scpb1 é
  densa (5 %) "contra 2 % das demais", mas o slide 12 diz que **scpd1 também é 5 %** — e
  o GLPK melhora muito em scpd1. Isso enfraquece a hipótese "densa ⇒ fica mais lenta" e
  contradiz o slide 20 ("fica mais rápido nas instâncias de 2 % de densidade… maior em
  scpd1"). Verifique as densidades reais no notebook e ajuste a hipótese (ex.: densidade
  **e** tamanho pequeno), ou esteja pronto para responder a essa pergunta.

### Slides 16–17 — Robustez CBC (figura + leitura)
- **Mensagem:** o tempo cai em todas as instâncias, cedo na linha de versões, e depois
  estabiliza. ICs não se sobrepõem → evolução real.
- **Como apresentar:** rápido (~30 s). É o caso "limpo", útil como contraste com GLPK
  (exceção) e HiGHS (sem efeito). Mencione que o ganho só apareceu ao **alongar a
  janela** até a 2.8.13 — liga com o slide 10.

### Slides 18–19 — Robustez HiGHS (figura + leitura)
- **Mensagem:** versões muito próximas e ICs sobrepostos; não dá para afirmar ganho nem
  perda no período 2022–2026 (1.2.2 → 1.15.1).
- **Como apresentar:** não peça desculpas pelo resultado nulo. "Um resultado nulo bem
  medido também é informação." Conecte aos próximos passos: instâncias mais difíceis e
  timeouts maiores podem expor diferenças que as instâncias atuais escondem (HiGHS
  resolve scpd1 em ~10 s — pode estar no regime em que o ruído domina).

### Slide 20 — O que a figura mostra (síntese de robustez)
- **O que é:** resumo em 4 bullets dos três solvers.
- **Como apresentar:** use como slide de transição; 30 s. Reforce o termo
  "**interação** versão × instância" no GLPK.

### Slide 21 — Entre solvers (secundário)
- **O que mostra:** tempo absoluto por solver-versão, um painel por instância, escala
  linear. CBC < HiGHS ≲ GLPK; em scpd1, GLPK ≈ 20× o CBC.
- **Como apresentar:** **comece pela ressalva**: é descritivo, não ranking — builds e
  defaults diferentes impedem comparação justa. Mostrar isso evita a pergunta "então qual
  é o melhor?" virar discussão sobre o que você não se propôs a medir.

### Slide 22 — Instância difícil e memória
- **O que diz:** scpnre1 (limite 60 s): ninguém prova ótimo; gap HiGHS 17 % < CBC 26 % <
  GLPK 35 %, e **a versão não muda o gap** dentro de cada solver. Conclusão: a evolução
  está em resolver mais rápido o que já resolvem, não em chegar mais longe no que não
  resolvem. Memória de pico: GLPK ~9 MiB ≪ CBC ~31 MiB ≪ HiGHS ~120–150 MiB; CBC 2.8.13
  gasta ~35 % mais que a linha nova.
- **Como apresentar:** duas ideias — (1) "evolução = velocidade, não alcance" (frase
  forte para guardar); (2) memória é métrica secundária, mais estável que o tempo.
- **Ressalva:** com limite de apenas 60 s e 5 repetições, o gap é um retrato limitado;
  isso reforça o "aumentar timeout" da Etapa 3.

---

## Parte 5 — Fechamento

### Slide 23 — Conclusões preliminares
1. **GLPK:** evolução forte e localizada (~47 % na 4.65), cresce com a dificuldade; único
   ganho inequívoco pelo IC.
2. **CBC:** evolução real no início da linha (~25 %), revelada ao alongar a janela.
3. **HiGHS:** sem evolução de tempo verificável em 2022–2026.
- **Como apresentar:** repita os três números e pare. É o slide que o avaliador vai
  lembrar. Use a palavra "preliminar": são resultados com 4 versões por solver e 6
  instâncias.
- **Nota:** o slide 23 chama o GLPK de "único solver com ganho que o IC sustenta de forma
  inequívoca", mas o slide 17 diz que o CBC também tem ICs não sobrepostos. Reformule
  (ex.: "ganho mais forte") para não se contradizer.

### Slide 24 — Reprodutibilidade e uso de IA
- **O que diz:** git, dados brutos versionados em `data/runs/`, cadeia auditável,
  `nix run .#analysis` regenera tudo; IA usada na escrita, no design do código e nos
  slides.
- **Como apresentar:** seja direto e transparente sobre o uso de IA — diga **para quê**
  e que **as medições e conclusões são verificáveis** pela cadeia reprodutível.

### Slide 25 — Próximos passos (Etapa 3)
- Mais versões por solver (localizar *quando* cada mudança ocorre); aumentar o timeout;
  instâncias mais difíceis se necessário.
- **Como apresentar:** ligue cada item a uma limitação mostrada: mais versões → localizar
  a mudança no GLPK/CBC; timeout maior → gap em scpnre1; instâncias difíceis → HiGHS
  sem sinal. Se tiver tempo, acrescente "testar a hipótese da densidade no GLPK".

### Slide 26 — Obrigado / Perguntas
- Deixe esse slide aberto durante as perguntas. Se quiser, volte ao slide 13 (tabela) ou
  20 (síntese) para responder.

---

## Perguntas prováveis e respostas curtas

| Pergunta | Resposta sugerida |
|---|---|
| Por que só Set Covering? | Isola a variável "versão": uma classe, binária, estática, cabe num `.mps` e roda por CLI sem código específico por solver. |
| WSL2 e laptop invalidam as medições? | É uma ameaça à validade; mitigada por turbo off, 1 thread, ordem aleatória, repetições e CV baixo (1–9 %). |
| Por que mediana e não média? | Mediana é robusta a outliers; IC por bootstrap não assume normalidade. |
| Por que 20/10/5 repetições? | Vieram do piloto: CV e custo por execução de cada instância. |
| O que acontece com timeouts? | Registrados como `external_timeout` (dado, não erro); instâncias que estouram são avaliadas por gap. |
| HiGHS não melhorou? Isso é plausível? | Na janela 2022–2026 e nessas instâncias, não detectamos diferença; instâncias/limites maiores podem mudar isso (Etapa 3). |
| O resultado do GLPK em scpb1 é ruído? | Não: CV ~1 % e ICs não se sobrepõem; a causa é hipótese (presolve/cortes), a confirmar. |
| Qual solver é melhor? | Fora do escopo; o slide 21 é descritivo, com builds e defaults diferentes. |
| As versões foram compiladas igualmente? | Sim, regra única de build via Nix, nixpkgs fixado por hash. |

## Checklist de correções nos slides (antes de apresentar)

1. Slide 10: typos ("intâncias", "visualizar diferente", ponto e vírgula final).
2. Slide 3: reescrever o bullet "WSL:" para ficar claro.
3. Slides 15 / 12 / 20: conferir densidades (scpb1 5 % vs scpd1 5 %) e alinhar a hipótese.
4. Slides 13 / 19 / 23: uniformizar "estabilidade medida" vs "não verificável".
5. Slide 23: "único ganho inequívoco" vs slide 17 (CBC também sem sobreposição de IC).
6. Slide 7: `solver_seed` do exemplo (20261127) vs `master-seed` (20261107) — confirme que
   é derivada por repetição, caso perguntem.
