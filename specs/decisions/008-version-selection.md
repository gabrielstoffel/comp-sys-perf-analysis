# Decisão 008 — seleção de versões de solver (amostragem anual)

**Data:** 2026-11-06 · **Estado:** proposta; depende da aprovação do autor e do piloto (D1) para o número final de repetições

## Contexto

A proposta da Etapa 1 e o escopo da Etapa 2 ([`../../etapa2/01-escopo.md`](../../etapa2/01-escopo.md)) estudam a **evolução** dos solvers open-source GLPK, CBC e HiGHS em Set Covering. Até aqui o recorte usava **dois pontos por solver** (um release antigo e um recente): GLPK 4.60/5.0, CBC 2.9.10/2.10.13, HiGHS 1.2.2/1.15.1 — seis builds no total.

Dois pontos mostram a diferença entre extremos, mas não a **trajetória**: não dizem *quando* o desempenho mudou, nem distinguem uma melhora contínua de um salto em um único release. O próprio escopo registra essa limitação ("mostra diferença entre endpoints, não quando nem por qual mudança ela ocorreu"). Para um estudo cujo objeto declarado é a *evolução*, dois níveis do fator `version` não respondem à pergunta.

Esta decisão define **como** escolher mais versões, de forma reproduzível, e fixa a lista resultante.

### O que "número de versões" é e não é

Não é um fator experimental: ninguém varia "quantidade de versões" e mede uma resposta. É uma **decisão de amostragem dos níveis** do fator `version` (aninhado em `solver`). A questão real é com que densidade amostrar a linha do tempo de cada projeto. Como as cadências de release diferem muito entre os três projetos, contagens **desiguais** por solver são a escolha honesta — a desigualdade vem da história real de releases, não de uma preferência.

## Regra de seleção

**Um release por ano-calendário, tomando o *último* release de cada ano, mais o release in-scope mais antigo de cada solver como baseline explícito.**

Justificativa de cada parte:

- **Um por ano:** critério reproduzível e auditável; qualquer pessoa chega à mesma lista a partir das datas upstream. Evita a escolha subjetiva de "quais releases importam", que enviesaria o resultado.
- **Último do ano** (em vez de primeiro ou meio): um instantâneo anual deve representar o estado mais evoluído que o projeto alcançou naquele ano; captura a mudança acumulada até ali. "Primeiro do ano" sub-representaria o trabalho do ano; "meio do ano" exigiria uma métrica de distância arbitrária.
- **Baseline = release in-scope mais antigo:** preserva GLPK 4.60, CBC 2.9.10 e HiGHS 1.2.2 — builds já construídos e verificados com esforço real (pilha COIN-OR de 2.9.10, [`../fixes/002`](../fixes/002-cbc-2.9.10-coin-stack.md); banner do HiGHS 1.2.2, [`../fixes/003`](../fixes/003-highs-1.2.2-version-check.md); mapeamento de toolchain da época, [`004`](004-toolchain.md)). Ancora cada linha do tempo num ponto de partida conhecido e dá resolução extra no início, onde mais interessa saber se o baseline é atípico.

A regra é aplicada uniformemente aos três solvers. As datas abaixo foram verificadas nas fontes upstream em 2026-11-06.

## Lista resultante

### GLPK — fonte: [ftp.gnu.org/gnu/glpk](https://ftp.gnu.org/gnu/glpk/) (`Last-Modified` do tarball)

| Ano | Versão | Data | Papel |
|---|---|---|---|
| 2016 | 4.60 | 2016-04-01 | baseline + último de 2016 |
| 2017 | 4.64 | 2017-12-02 | último de 2017 (havia 4.61, 4.62, 4.63) |
| 2018 | 4.65 | 2018-02-16 | único de 2018 |
| 2020 | 5.0 | 2020-12-16 | único de 2020; último release do upstream |

2019 não teve release. Após 2020 o upstream está congelado (nenhum release até 2026): isso é uma **propriedade do objeto de estudo**, não uma lacuna de dados. **4 versões.**

### CBC — fonte: [github.com/coin-or/Cbc](https://github.com/coin-or/Cbc/tags) (data do commit da tag)

| Ano | Versão | Data | Papel |
|---|---|---|---|
| 2019 | 2.9.10 | 2019-02-23 | baseline |
| 2019 | 2.10.3 | 2019-06-14 | último de 2019 |
| 2020 | 2.10.5 | 2020-03-08 | último de 2020 |
| 2022 | 2.10.8 | 2022-05-05 | último de 2022 |
| 2023 | 2.10.11 | 2023-10-25 | último de 2023 |
| 2026 | 2.10.13 | 2026-03-11 | último de 2026 |

2021, 2024 e 2025 não tiveram release. 2019 contribui **dois** pontos (baseline + último do ano), consequência deliberada da regra do baseline. **6 versões.**

### HiGHS — fonte: [github.com/ERGO-Code/HiGHS](https://github.com/ERGO-Code/HiGHS/tags) (data do commit da tag)

| Ano | Versão | Data | Papel |
|---|---|---|---|
| 2022 | 1.2.2 | 2022-04-08 | baseline |
| 2022 | 1.4.0 | 2022-11-27 | último de 2022 (havia 1.3.0) |
| 2023 | 1.6.0 | 2023-09-28 | último de 2023 (havia 1.5.x) |
| 2024 | 1.9.0 | 2024-12-21 | último de 2024 (havia 1.7.x, 1.8.x) |
| 2025 | 1.12.0 | 2025-10-25 | último de 2025 (havia 1.10, 1.11) |
| 2026 | 1.15.1 | 2026-07-02 | último de 2026 (havia 1.13, 1.14) |

2022 contribui **dois** pontos (baseline + último do ano). **6 versões.**

### Total

**15 versões** (vs. 6 hoje): GLPK 4, CBC 6, HiGHS 6. A desigualdade reflete a cadência real: GLPK congelado após 2020; CBC em manutenção lenta no ramo 2.10; HiGHS em desenvolvimento ativo e quase trimestral.

## Toolchain: desacoplar do varrimento de versões

A decisão [`004`](004-toolchain.md) faz o compilador um fator (níveis `current` e `era`) para o conjunto de endpoints. Cruzar `era` com todas as 15 versões multiplicaria a superfície de build: cada versão antiga exigiria um `nixpkgs` da época e um build que compila do zero (a máquina da campanha, i5 com ~3,9 GB, já teve OOM — [`../features/002-solver-targets.md`](../../etapa2/features/002-solver-targets.md) E5).

Portanto:

- **Eixo primário (evolução do código):** as 15 versões, todas com a toolchain `current` (GCC 16). Entre elas só muda o código do solver.
- **Eixo secundário (efeito do compilador):** os builds `era` ficam **restritos ao subconjunto de endpoints** já definido em 004 (GLPK 4.60/5.0, CBC 2.9.10, HiGHS 1.2.2). Não se acrescenta build de época para as versões novas desta decisão.

Isso mantém o desenho honesto (a pergunta "evolução do código" é respondida pelo eixo primário completo) e construível. A decisão 004 permanece válida sem alteração; esta decisão só define que o eixo `era` não cresce com as novas versões.

## Consequências para o desenho experimental

- O fator `version` passa a ter 4–6 níveis **desiguais**, aninhados em `solver`. O desenho deixa de ser fatorial balanceado: é um **desenho aninhado desbalanceado**. A análise correspondente é por **tendência/forma dentro de cada solver** (e interação versão × instância), não por efeito principal de um fator balanceado.
- O plano detalhado ([`../../etapa2/09-plano-detalhado.md`](../../etapa2/09-plano-detalhado.md) F1) e o escopo ([`../../etapa2/01-escopo.md`](../../etapa2/01-escopo.md)) precisam trocar "2 por solver" por esta amostragem anual.
- **Comparação entre solvers continua secundária:** com contagens e janelas de calendário diferentes, os três não formam um fator balanceado comparável lado a lado. A evolução *dentro* de cada solver (pergunta primária) é analisada na linha do tempo própria de cada um.
- **Custo e BOAS/REPRO:** 15 versões × instâncias × repetições é uma campanha bem maior do que a planejada. O número de repetições `r` ainda é decidido pelo piloto (D1 em 09-plano). O número final de versões **efetivamente medidas** fica condicionado à estimativa de custo/variabilidade do piloto: se a campanha não couber num tempo que permita ≥ 3 repetições e seja repetível, reduz-se a densidade (p. ex. anos alternados em HiGHS/CBC) e registra-se a redução. Não se maximiza versões à custa de não conseguir medir com repetições.

## Etapa 2 (parcial): subconjunto de 3 por solver

A lista completa (15 versões) é o alvo da campanha da Etapa 3. A **parcial**
começou com 3 por solver e, após a 1ª campanha, passou a **4 por solver** (ver
"Revisão após a 1ª campanha" abaixo).

### Subconjunto inicial de 3 por solver (1ª campanha — histórico)

Regra derivada da anual: **baseline (release in-scope mais antigo) + release mais
recente + um ponto interior próximo ao meio.** Três pontos já distinguem
"tendência contínua" de "salto em um único release".

| Solver | Subconjunto (ano) | Nº |
|---|---|---:|
| GLPK | 4.60 (2016), 4.65 (2018), 5.0 (2020) | 3 |
| CBC | 2.9.10 (2019), 2.10.8 (2022), 2.10.13 (2026) | 3 |
| HiGHS | 1.2.2 (2022), 1.9.0 (2024), 1.15.1 (2026) | 3 |

**9 builds.** O ponto interior do GLPK é 4.65 (último da série 4.x, fronteira
mais significativa que um ponto no meio da série).

### Revisão após a 1ª campanha: 4 por solver (2ª campanha)

A 1ª campanha ([`../../etapa2/09-resultados.md`](../../etapa2/09-resultados.md))
achou evolução de tempo **só no GLPK**; CBC e HiGHS ficaram planos e, no caso do
HiGHS, ruidosos. Diagnóstico: a janela de versões era curta demais onde não
havia evolução visível — CBC amostrava só a linha de manutenção 2.9→2.10, e o
HiGHS tinha um buraco de ~2 anos entre os pontos. Correção (evidência, não
cosmética): **estender a janela dos dois solvers planos e igualar em 4 versões
por solver**, para dar a cada um a mesma chance de mostrar evolução.

| Solver | 4 versões (ano) | O que mudou |
|---|---|---|
| GLPK | 4.60 (2016), **4.64 (2017)**, 4.65 (2018), 5.0 (2020) | +4.64 = **toda** a história in-scope do GLPK; resolve onde no ramo 4.x ocorreu o ganho de ~14% |
| CBC | **2.8.13 (2015)**, 2.9.10 (2019), 2.10.8 (2022), 2.10.13 (2026) | +2.8.13 estende para antes da linha 2.9/2.10 (correção [`../fixes/009`](../fixes/009-cbc-2.8.13-coin-stack.md)) |
| HiGHS | 1.2.2 (2022), **1.6.0 (2023)**, 1.9.0 (2024), 1.15.1 (2026) | +1.6.0 preenche o buraco 2022→2024; 4 pontos anuais nos anos de desenvolvimento ativo |

**12 builds** no total. Critério de escolha do 4º ponto, por solver:

- **GLPK: 4.64.** O GLPK tem só 4 releases in-scope (4.60/4.64/4.65/5.0), então
  "4 versões" usa **toda** a história — sem decisão de amostragem a fazer.
- **CBC: 2.8.13** (já em 009): o único release genuinamente mais antigo, para
  cruzar mudança algorítmica real.
- **HiGHS: 1.6.0** (último de 2023) em vez de 1.4.0 (perto demais do baseline
  de 2022) ou 1.12.0 (entre dois pontos já existentes): dá quatro pontos anuais
  bem espaçados (2022/2023/2024/2026) justamente nos anos de maior atividade do
  HiGHS, onde uma tendência apareceria.

Simetria (4 por solver) não é estética: garante que a afirmação "não houve
evolução" valha sob a mesma densidade de amostragem para os três, fechando a
objeção "o teste foi fraco demais para esse solver". GLPK segue como controle
positivo (resolveu um ganho real de ~14%), provando que o instrumento enxerga
evolução quando ela existe.

Os 12 são subconjunto dos 15 da Etapa 3; nada medido aqui é descartado depois.
Limitação: quatro pontos ainda localizam a mudança de forma grosseira; a Etapa 3
adensa para a trajetória completa.

## Alternativas consideradas

| Alternativa | Avaliação |
|---|---|
| Manter 2 por solver | não responde à pergunta de evolução; não mostra *quando* muda |
| N fixo e igual por solver (p. ex. 6 cada) | força GLPK a inventar pontos quase idênticos (congelado após 2020) e descarta história do HiGHS; simetria artificial |
| "Releases que importam" escolhidos a dedo | não reproduzível; enviesa para releases "interessantes" |
| **Um por ano, último do ano, + baseline** (adotada) | critério reproduzível; contagens desiguais justificadas pela história real; preserva builds já verificados |
| Primeiro do ano como tie-break | sub-representa o trabalho acumulado no ano |

## Limitações

- "Último do ano" pode cair num release só de correção, sem mudança algorítmica. Uma linha plana entre dois desses pontos **não** é necessariamente evidência de "sem evolução" — podem ser dois builds quase idênticos. Isso é declarado na análise; a reprodutibilidade da regra vale mais que escolher releases "interessantes" a dedo.
- As datas usadas são `Last-Modified` do tarball GNU (GLPK) e data do commit da tag (CBC, HiGHS); para CBC/HiGHS a data da tag pode diferir em dias da publicação do release.
- O número final de versões medidas depende do piloto (acima); esta lista é o alvo, não um compromisso de campanha.
- As versões antigas são compiladas com GCC 16 no eixo primário (regra [`007`](../fixes/007-patch-rule.md) e correções 001–003 podem ser necessárias para as novas versões antigas de CBC/GLPK). Cada ajuste necessário vira uma correção em `specs/fixes/`.

## Estado de verificação dos 3 builds da parcial (2026-11-06)

As fontes de GLPK 4.65, CBC 2.10.8 e HiGHS 1.9.0 foram fixadas no `flake.lock`
(narHash e datas conferidas: 2018-02-16, 2022-05-05, 2024-12-21). Na máquina de
desenvolvimento (WSL2, Ubuntu 26.04):

- **Verificado:** os 9 alvos de solver **avaliam** sem erro (`nix flake check`
  completou a fase de avaliação e produziu `.drv` válidos para os três novos); os
  guardas `requireVersion` passaram, ou seja, os tarballs reportam de fato as
  versões 4.65 / 2.10.8 / 1.9.0.
- **Não verificado nesta máquina:** que os três **compilam e ligam**. O
  `cache.nixos.org` não é alcançável deste host, então `nix flake check` cairia
  no build a partir do bootstrap stage0 (877 derivações), inviável aqui e que
  ainda esbarra em hosts inalcançáveis (ex.: `download.savannah.gnu.org`) no meio
  do bootstrap.

**Pendência:** rodar `nix flake check` numa máquina com acesso ao cache binário
(ou com a toolchain já no store) para confirmar o build dos três. GLPK 4.65 é
baixo risco (mesmo caminho de build do 4.60, que funciona); CBC 2.10.8 e
HiGHS 1.9.0 usam a receita atual do nixpkgs (como 2.10.13 e 1.15.1) e podem
exigir um ajuste — nesse caso, uma correção em `specs/fixes/`, como foram as
001–003 para as versões antigas originais.

## Próximos passos

1. Aprovação do autor desta lista e da regra.
2. Fixar as fontes por hash em `flake.nix` (inputs `*-src`), uma por versão nova; derivações seguindo a regra 007.
3. Acrescentar as entradas no catálogo `solverTargets` com `release_date` e `reported_version` (fontes em comentário), conforme [`../../etapa2/features/002-solver-targets.md`](../../etapa2/features/002-solver-targets.md) §8.3.
4. `nix flake check` após cada solver; registrar qualquer ajuste de build em `specs/fixes/`.
5. Atualizar `etapa2/01-escopo.md` e `etapa2/09-plano-detalhado.md` para a amostragem anual.
