# Etapa 2 — Piloto de variabilidade

**Data:** 2026-11-06 · **Estado:** a executar no i5 · **Executa:** `scripts/run-pilot.sh` (na máquina i5)

> Este documento é para ser **lido e estudado antes de rodar o piloto e ao
> analisar os dados**. Ele explica (1) o que é o piloto e por que ele existe,
> (2) exatamente o que ele mede, (3) como vamos ler os dados — com uma explicação
> de estatística do zero, porque as decisões dependem disso — e (4) o que cada
> decisão (D1–D4) vai fixar. Nenhum número do experimento final é escolhido "no
> olho": cada um sai de uma regra definida **antes** de ver os dados.

---

## 1. O que é o piloto e por que ele existe

O estudo quer comparar a **evolução** de GLPK, CBC e HiGHS entre versões, medindo
quanto tempo cada versão leva para resolver instâncias de Set Covering
([`01-escopo.md`](01-escopo.md)). Antes de rodar o experimento grande (a
*campanha*), precisamos responder uma pergunta mais básica:

> **Quando eu meço a mesma coisa duas vezes, o resultado é o mesmo? Se não, o
> quanto ele varia?**

Isso importa porque uma medição de tempo **nunca** é exata: a mesma versão
resolvendo a mesma instância duas vezes dá tempos ligeiramente diferentes (o
sistema operacional, o cache, a frequência da CPU, outros processos). A esse
"tremor" damos o nome de **ruído de medição**. Se não soubermos o tamanho do
ruído, não há como dizer se "a versão nova é 3% mais rápida" é um achado real ou
apenas o tremor.

O **piloto** é um experimento pequeno cujo único objetivo é **medir esse ruído** e,
com ele, decidir os parâmetros do experimento grande. Ele não serve para concluir
nada sobre qual solver é melhor. É o que a disciplina chama de boa prática:

> "Não planeje experimentos grandes demais. Faça etapas menores, depure,
> identifique fatores insignificantes e amplie conforme necessário."
> ([`../aulas/09-projeto-de-experimentos.md`](../aulas/09-projeto-de-experimentos.md))

E a regra de ouro, do mesmo material:

> "É preciso separar os efeitos dos fatores do ruído."

O piloto mede o ruído para que, na campanha, consigamos separar o efeito "versão"
do tremor da medição.

### Onde o piloto se encaixa

```
smoke test (feito)        -> o instrumento funciona? (1 execução por célula)
PILOTO (este documento)   -> quanto varia a medição? quantas repetições bastam?
campanha (Etapa 3)        -> a comparação de fato, com os parâmetros que o piloto fixou
```

O smoke test já confirmou que o instrumento está correto (os 9 solvers resolvem
`scp41` e dão o ótimo 429). O piloto é o próximo degrau: medir a variabilidade.

---

## 2. O que o piloto mede (o desenho)

O piloto é gerado por código (`pipeline.design.make_design`, o mesmo gerador da
campanha) e executado pelo harness (`pipeline.harness.run_harness`). São três projetos
(*designs*), cada um um arquivo CSV versionado em `designs/`:

| Projeto | Instâncias × versões | Repetições (r) | Semente | Para medir |
|---|---|---:|---|---|
| `pilot-fixed` | `scp41`, `scpa1` × 9 versões | 5 | fixa | **ruído de medição** (mesma computação repetida) |
| `pilot-varying` | `scp41`, `scpa1` × 9 versões | 5 | variando | **variabilidade algorítmica + ruído** (CBC/HiGHS mudam com a semente; GLPK não tem semente) |
| `pilot-scpnre1` | `scpnre1` × 9 versões | 3 | variando | **gap no limite de tempo** e **estouro do limite pelo CBC** |

Por que estes:

- **Duas instâncias de escala diferente** (`scp41` pequena, `scpa1` média): o ruído
  pode depender do tamanho do problema. `scpnre1` (a maior) vai num projeto à
  parte porque provavelmente nenhuma versão prova o ótimo em 60 s — ali medimos
  *gap*, não *tempo até o ótimo*.
- **Semente fixa × variando** (só CBC e HiGHS têm semente): comparar os dois diz
  se a variação vem só do relógio (ruído) ou também do próprio algoritmo mudando
  de caminho conforme a semente. GLPK não tem semente no branch-and-cut, então
  suas repetições medem só ruído de tempo — isso fica registrado.
- **Ordem aleatória:** o gerador embaralha todas as execuções (ver §5). Repetições
  da mesma célula **não** rodam em sequência, senão compartilhariam estado térmico
  e de cache e não seriam repetições independentes (*pseudo-replicação*, um erro
  que a disciplina aponta).

### O que é "r"

**`r` é o número de repetições de cada célula** — quantas vezes medimos a mesma
combinação (versão × instância). Se `r = 5`, cada versão resolve cada instância
cinco vezes. Precisamos de `r > 1` por um motivo simples: **com uma única medição
não há como saber o quanto ela varia.** Cinco medições de `scp41` com GLPK 5.0 nos
dão cinco tempos; a dispersão entre eles é a estimativa do ruído daquela célula.

No piloto usamos `r = 5` (ou 3 em `scpnre1`, que é caro) só para **estimar** o
ruído. O `r` da **campanha** é calculado a partir dessa estimativa — é a decisão
D1, explicada na §4.

---

## 3. Como vamos ler os dados — estatística do zero

Esta seção explica os conceitos de estatística que as decisões usam, sem supor
que você lembra das aulas. Todos operam sobre uma coisa só: **os tempos de parede
(`wall_seconds`) das repetições de uma mesma célula.**

Imagine que GLPK 5.0 resolveu `scpa1` cinco vezes e deu:

```
12.9, 13.4, 12.7, 13.1, 13.9   (segundos)
```

### 3.1 Média (o centro)

A **média** é a soma dividida pela quantidade. É o "valor típico".

```
média = (12.9 + 13.4 + 12.7 + 13.1 + 13.9) / 5 = 13.2 s
```

Símbolo comum: `x̄` ("x barra"). É a nossa melhor estimativa do tempo "verdadeiro"
daquela célula.

### 3.2 Desvio-padrão (o espalhamento)

O **desvio-padrão** mede o quanto os valores se afastam da média, na mesma unidade
(segundos). Pequeno = as medições se repetem perto umas das outras; grande = elas
pulam bastante.

Como se calcula (não precisa fazer à mão, o pandas faz, mas é bom ver):

1. a diferença de cada valor para a média: `12.9 − 13.2 = −0.3`, `13.4 − 13.2 = 0.2`, …
2. eleva cada uma ao quadrado (para não cancelar sinais): `0.09, 0.04, 0.25, 0.01, 0.49`
3. tira a média desses quadrados (dividindo por `n−1 = 4`, convenção para amostra):
   `(0.09+0.04+0.25+0.01+0.49)/4 = 0.22`
4. tira a raiz quadrada: `√0.22 ≈ 0.47 s`

Então: média 13.2 s, desvio-padrão ≈ 0.47 s. Símbolo comum: `s` (ou `σ`).

### 3.3 Coeficiente de variação (CV) — o ruído relativo

O desvio-padrão sozinho é difícil de comparar entre células: 0.47 s é muito para
uma célula de 1 s e pouco para uma de 60 s. Por isso usamos o **coeficiente de
variação**, que é o desvio-padrão **dividido pela média** — um número sem unidade,
geralmente em porcentagem:

```
CV = desvio-padrão / média = 0.47 / 13.2 ≈ 0.036 = 3.6 %
```

**O CV é a medida central do piloto.** Ele diz "as medições desta célula variam
cerca de 3.6% em torno do valor típico". Um CV de 3–5% é baixo (medição estável);
um CV de 30% é alto (medição barulhenta, precisa de muitas repetições para ter
confiança). Calculamos o CV **por célula** e olhamos a distribuição de CVs.

### 3.4 Intervalo de confiança (IC) — o quanto confiamos na média

Medimos `r` vezes e tiramos a média. Mas essa média é, ela própria, uma
estimativa: se repetíssemos o piloto, daria um valor um pouco diferente. O
**intervalo de confiança de 95%** é uma faixa em torno da média que, na
interpretação usual, "captura o valor verdadeiro em 95% das vezes que repetirmos o
procedimento". Quanto mais estreita a faixa, mais confiamos na média.

A largura do IC depende de três coisas:

- o **desvio-padrão** `s` (mais ruído → faixa mais larga);
- o número de repetições **`r`** (mais repetições → faixa mais estreita);
- um fator da tabela **t de Student** `t`, que depende de `r` (corrige o fato de
  termos poucas amostras).

A **meia-largura** do IC de 95% (a "margem de erro" para cada lado da média):

```
meia-largura = t · s / √r
```

`√r` no denominador é a razão de repetir medir ajudar: dobrar o número de
repetições **não** corta o erro pela metade, corta por `√2 ≈ 1.41`. Para cortar o
erro pela metade é preciso **quatro vezes** mais repetições. Por isso não adianta
repetir infinitamente — há um ponto de retorno decrescente, e é ele que a D1
procura.

### 3.5 Por que mostramos todos os pontos, não só a média

Com poucas repetições (5), uma barra de média esconde o que aconteceu. A
disciplina ([`../aulas/01-apresentacao-de-resultados.md`](../aulas/01-apresentacao-de-resultados.md))
pede mostrar a dispersão: no notebook de análise, cada célula aparece com os
pontos individuais **e** a média com o IC, nunca só a média. Um resultado aleatório
sempre vem com seu intervalo de confiança.

---

## 4. As decisões que o piloto fecha (D1–D4)

Cada decisão tem uma **regra definida agora, antes de ver os dados**. Isso é
deliberado: se escolhêssemos o número de repetições depois de olhar os resultados,
poderíamos (sem querer) escolher o que favorece uma conclusão. Fixar a regra antes
é a prática honesta. Cada decisão vira um arquivo em `specs/decisions/` com os
números do piloto que a sustentam.

### D1 — Quantas repetições (`r`) na campanha?  → **r = 20**

**Pergunta:** quantas vezes cada célula precisa ser medida para a média ser
confiável o bastante para distinguir as versões?

**Como decidimos (sem meta fixa de precisão).** A disciplina **não** prescreve um
limiar de erro (ex. 5%); o que ela exige é *reportar o intervalo de confiança* e
não afirmar diferenças menores que ele (aula 01), mantendo o experimento
finalizável (aula 09: "não planeje experimentos grandes demais"). Então olhamos o
trade-off entre precisão e custo, usando o CV da pior célula de scpa1 (~15%, com
semente variando — ver D2) e os tempos medidos no piloto:

| `r` | precisão (meia-largura IC 95%) | custo da campanha (scpa1+scpnre1, 9 versões) |
|---:|---|---|
| 5 | ±19% | ~50 min |
| 10 | ±11% | ~1,7 h |
| **20** | **±7%** | **~3,3 h** |
| 36 | ±5% | ~6 h |

A curva `t·CV/√r` tem retorno decrescente: dobrar de 10 para 20 melhora de ±11%
para ±7%; chegar a ±5% exigiria r≈36 (o dobro do tempo por um terço de melhora).

**Decisão: r = 20.** Resolve as diferenças de ~10–15% que o piloto sugere entre
versões (§7), cabe numa sessão de ~3 h, e a incerteza (±7% na pior célula) é
reportada em toda figura — não escondida. Mínimo 3 (piso para ter dispersão). Se
o tempo apertar, reduzir as repetições de **scpnre1** primeiro: ele domina o custo
(cada run gasta os 60 s do limite) e é comparado por **gap**, que no piloto foi
idêntico entre repetições — muito menos ruidoso que o tempo.

> Por que não fixar ±5%: com o ruído deste ambiente (WSL, turbo controlado só pelo
> Windows), ±5% custaria ~6 h e mesmo assim dependeria de o CV não subir. Preferir
> um experimento finalizável e repetível com incerteza **declarada** a um
> "perfeito" que pode não terminar é o que a disciplina recomenda. A alta
> variabilidade em si é um achado sobre o ambiente de medição, registrado como
> limitação.

### D2 — Semente fixa ou variando na campanha?

**Pergunta:** a campanha deve usar a mesma semente em todas as repetições, ou
variar a semente?

**Regra:** comparar o CV de `pilot-fixed` com o de `pilot-varying` em CBC e HiGHS.
Se o CV com semente variando for **claramente maior**, a campanha usa sementes
variando (porque aí o resultado vale para *a versão*, não para uma semente de
sorte). Se forem parecidos, semente fixa basta e é mais simples.

### D3 — Limite de tempo de `scpnre1`?

**Pergunta:** 60 s é suficiente para a instância grande, ou nenhuma versão chega
perto de provar o ótimo nesse tempo?

**Regra:** se nenhuma versão prova ótimo em 60 s, manter 60 s e comparar por
**gap** (resultado censurado — ver §6), **ou** testar 300 s em poucas repetições,
conforme o orçamento de tempo permitir.

### D4 — Folga do watchdog?

**Contexto:** o harness mata a execução em `limite + folga`. Sabemos (feature 008)
que o CBC estoura o limite nativo, principalmente com o turbo desligado — ele só
confere o tempo entre etapas de trabalho.

**Regra:** medir o estouro (`tempo observado − limite`) de todas as execuções que
pararam por limite; definir **folga = max(10 s, 2 × maior estouro observado)**. O
estouro é registrado como dado, nunca escondido.

---

## 5. Aleatorização e sementes (por que a ordem importa)

O gerador embaralha **todas** as execuções do piloto com uma semente registrada
(`order_seed`), e o harness roda o arquivo exatamente nessa ordem. Dois motivos:

- **Reduzir viés:** se rodássemos todas as execuções de GLPK, depois todas de CBC,
  uma mudança lenta no ambiente (aquecimento do notebook) viraria "diferença entre
  solvers". Embaralhar espalha esse efeito.
- **Evitar pseudo-replicação:** repetições da mesma célula em sequência
  compartilham cache e temperatura; não são independentes. Embaralhadas, elas caem
  em momentos diferentes da campanha.

A semente é registrada para que o arquivo seja **regenerável byte a byte** — outra
pessoa roda o gerador com a mesma semente e obtém o mesmo projeto.

---

## 6. Conceitos que aparecem nos resultados

- **Tempo de parede (`wall_seconds`):** tempo de relógio do início ao fim do
  processo do solver. É a métrica primária de tempo.
- **Prova de ótimo:** o solver não só achou a melhor solução, provou que é a
  melhor. A **taxa de prova de ótimo** é a fração de execuções que provaram, por
  célula.
- **Censura (timeout):** quando o solver para no limite sem provar ótimo, não
  sabemos quanto tempo levaria — só que é *mais* que o limite. Isso é uma
  observação **censurada**: registramos o limite e o estado, **não** fingimos que
  o tempo de conclusão foi o limite. Para esses casos comparamos o **gap** (o quão
  perto do ótimo chegou), não o tempo.
- **Gap:** distância relativa entre a melhor solução encontrada (*incumbent*) e o
  melhor limite que o solver provou (*dual bound*): `(incumbent − dual) / incumbent`.
  Gap 0% = provou ótimo. Regras em [`03-regras-comparacao.md`](03-regras-comparacao.md).
- **Pico de RSS (`max_rss_kib`):** maior memória residente usada. Métrica
  secundária; comparável mesmo quando os tempos são curtos demais (foi o único
  padrão estável no smoke test).

---

## 7. Controle de ruído no i5 (importante, e uma limitação honesta)

A maior fonte de ruído numa carga limitada por CPU é a **frequência variável** da
CPU (Turbo Boost): a mesma execução pode rodar a 2.4 GHz ou a 4.2 GHz conforme a
temperatura e a carga, mudando o tempo em 1.5–2× sem nada a ver com o solver.

O WSL2 (Linux dentro do Windows) **não controla nem enxerga** a frequência
([`../specs/decisions/003-metricas-indisponiveis-wsl.md`](../specs/decisions/003-metricas-indisponiveis-wsl.md)).
O controle precisa ser feito **no Windows**, desligando o Turbo Boost pelo plano de
energia **antes** de rodar o piloto:

1. Abrir "Opções de energia" / plano de energia no Windows.
2. Em "Gerenciamento de energia do processador":
   - **Estado máximo do processador = 99%** (isso desliga o Turbo Boost nos Intel);
   - **Estado mínimo do processador = 100%** (sem reduzir abaixo do nominal).
3. Opcional: desativar a suspensão automática para a campanha não ser interrompida.
4. Rodar o piloto com o notebook na tomada, outros programas fechados, sem usar a
   máquina durante a execução.

> **Limitação registrada:** o harness atual **não** aplica nem confere esse
> controle automaticamente (a versão anterior fazia; foi removida na reconstrução).
> Então o controle é **manual** e deve ser anotado no caderno de laboratório. Se o
> turbo ficar ligado, os tempos terão ruído extra e o CV medido será maior — o que
> apenas aumenta o `r` recomendado por D1 (o método continua honesto, só mais
> conservador). Reautomatizar esse controle é um passo futuro.

Outras limitações do WSL (sem pinning em núcleo físico, sem controle de SMT, sem
temperatura, sem contadores de hardware) estão em
[`../specs/decisions/003-metricas-indisponiveis-wsl.md`](../specs/decisions/003-metricas-indisponiveis-wsl.md)
e entram como ameaças à validade no relatório.

---

## 8. Como rodar o piloto no i5

Tudo num comando, a partir da raiz do checkout:

```sh
scripts/run-pilot.sh
```

O que ele faz, em ordem (detalhes no próprio script):

1. **prepara os 9 solvers** (`nix run .#prepare-solvers -- --targets current`):
   constrói, resolve o modelo-sonda e confere o compilador de cada binário.
2. **gera os três projetos** (`nix run .#make-design …`) em `designs/`:
   `pilot-fixed.csv`, `pilot-varying.csv`, `pilot-scpnre1.csv`, cada um com seu
   `.json` de parâmetros.
3. **executa cada projeto** (`nix run .#harness -- --design …`): mede cada célula
   sob o GNU time e o watchdog, grava `data/runs/harness-<stamp>/` com `runs.csv`,
   `raw/<run_id>/`, `manifest.json` e `events.jsonl`.

Antes de rodar: aplicar o controle de turbo no Windows (§7), notebook na tomada,
árvore git limpa (os projetos gerados devem ser commitados antes de medir).

Depois de rodar: commitar os três registros de `data/runs/` e anotar no caderno de
laboratório a data, o controle de energia aplicado e qualquer anomalia (ex.: um
`external_timeout` do CBC em `scpnre1` — isso é dado esperado, ver D4).

---

## 9. O que fazer com os dados (a análise que fixa os parâmetros)

Depois que o piloto roda, a análise (no notebook `analysis/`, a construir) faz,
nesta ordem:

1. **Conferir a integridade:** contar execuções por célula contra o projeto (nada
   faltando, nada duplicado); listar o estado de todas, inclusive falhas e
   timeouts; nunca filtrar em silêncio.
2. **Por célula**, calcular média, desvio-padrão e **CV** do `wall_seconds`
   (apenas sobre execuções que provaram ótimo — tempos de timeout são censurados e
   não entram na média de tempo).
3. **D1:** pegar o CV da pior célula (ou um percentil alto), aplicar
   `r ≥ (t·CV/0.05)²` iterando `t`, e fixar o `r` da campanha (entre 3 e 10).
4. **D2:** comparar a distribuição de CV entre `pilot-fixed` e `pilot-varying` em
   CBC/HiGHS; decidir o modo de semente.
5. **D3:** ver se alguma versão provou ótimo em `scpnre1` em 60 s; decidir manter
   60 s (comparar por gap) ou testar 300 s.
6. **D4:** medir o maior estouro do limite; fixar a folga do watchdog.
7. **Registrar cada decisão** em `specs/decisions/` com o número que a sustenta, e
   só então gerar o projeto da campanha com esse `r`, semente e limites.

O importante: **os parâmetros da campanha não são escolhidos à mão — eles saem
dessas regras aplicadas aos dados do piloto.** É isso que torna o experimento
final defensável e auditável (REPRO, §5.2 do enunciado).
