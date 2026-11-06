# Etapa 2 — Item 1: pergunta e escopo

## Contexto

A proposta da Etapa 1 compara a evolução histórica dos solvers open-source HiGHS, CBC e GLPK em uma classe controlada de problemas: Set Covering. A unidade de comparação é a combinação **solver × versão**, executada sobre instâncias comuns.

## Pergunta de pesquisa — rascunho

> Como o desempenho de versões selecionadas de HiGHS, CBC e GLPK varia ao resolver três instâncias públicas de Set Covering com dimensões distintas?

Esta pergunta é consistente com o recorte atual. O conjunto pequeno não controla tamanho e densidade de forma independente; portanto, os resultados não permitirão atribuir diferenças causalmente a uma dessas propriedades. A seleção está documentada em [`02-instancias.md`](02-instancias.md); o protocolo ainda depende do piloto e das demais decisões pendentes.

## Escopo preliminar

### Incluído

- Solvers: HiGHS, CBC e GLPK.
- Problema: Set Covering, com arquivos de entrada comuns aos três solvers.
- Comparação principal: versões selecionadas dentro de cada projeto.
- Carga inicial: `scp41`, `scpa1` e `scpnre1`, da OR-Library; ver justificativa e limitações em [`02-instancias.md`](02-instancias.md). Instâncias sintéticas e ferroviárias ficam fora do piloto inicial.
- Fatores de interesse: solver/versão e instância. As dimensões variam entre os casos, mas tamanho e densidade não são fatores experimentais controlados separadamente.
- Métricas preliminares: taxa de prova de ótimo e tempo de parede até a prova como primárias; incumbent e limite dual/gap, nós e pico de memória como secundárias se comparáveis. Regras e limitações em [`03-regras-comparacao.md`](03-regras-comparacao.md).

### Fora do escopo inicial

- Comparar todas as versões já publicadas ou todos os tipos de MILP.
- Avaliar qualidade/adequação para domínios de aplicação além de Set Covering.
- Atribuir causalmente toda diferença apenas ao algoritmo do solver, caso compiladores, dependências ou flags variem entre builds.

## Versões: amostragem anual da linha do tempo de cada solver

A seleção de versões segue a regra reproduzível fixada em
[`../specs/decisions/008-version-selection.md`](../specs/decisions/008-version-selection.md):
**um release por ano-calendário, o último do ano, mais o release in-scope mais
antigo de cada solver como baseline.** Como o objeto de estudo é a *evolução*,
dois pontos por solver (o recorte inicial, abaixo) não bastam: mostram a
diferença entre extremos, não a trajetória nem *quando* o desempenho mudou. A
amostragem anual dá a cada solver uma trajetória na sua própria linha do tempo.

As cadências de release diferem muito, então as contagens por solver são
**desiguais por desenho** — a desigualdade vem da história real, não de uma
preferência. Lista resultante (datas verificadas nas fontes upstream em
2026-11-06; detalhe e tie-breaks em 008):

| Solver | Versões (ano) | Nº |
|---|---|---:|
| GLPK | 4.60 (2016), 4.64 (2017), 4.65 (2018), 5.0 (2020) | 4 |
| CBC | 2.9.10 (2019), 2.10.3 (2019), 2.10.5 (2020), 2.10.8 (2022), 2.10.11 (2023), 2.10.13 (2026) | 6 |
| HiGHS | 1.2.2 (2022), 1.4.0 (2022), 1.6.0 (2023), 1.9.0 (2024), 1.12.0 (2025), 1.15.1 (2026) | 6 |

GLPK está congelado após 5.0 (2020): a ausência de releases é parte do achado,
não uma lacuna. **15 versões** no total (vs. 6 do recorte inicial).

Referências às fontes upstream: [HiGHS releases](https://github.com/ERGO-Code/HiGHS/releases) e [anúncio de binários v1.2.2](https://github.com/ERGO-Code/HiGHS/issues/746); [CBC releases](https://github.com/coin-or/Cbc/releases) e [arquivo de fontes COIN-OR](https://www.coin-or.org/download/source/Cbc/); [arquivo oficial de fontes GNU GLPK](https://ftp.gnu.org/gnu/glpk/).

### Recorte inicial de dois endpoints (histórico)

O piloto partiu de um release antigo e um recente por solver — HiGHS 1.2.2/1.15.1,
CBC 2.9.10/2.10.13, GLPK 4.60/5.0 (seis builds). Esses endpoints continuam no
estudo como baseline e release mais recente de cada solver; a amostragem anual
acrescenta os pontos intermediários.

### Por que esta seleção

- A regra anual é **reproduzível**: qualquer pessoa chega à mesma lista a partir das datas upstream, sem escolher "releases que importam" a dedo (o que enviesaria o resultado).
- Os pontos intermediários respondem *quando* o desempenho mudou — a limitação explícita do recorte de dois endpoints.
- Releases numerados do upstream, não builds de distribuições Linux.
- Janelas de calendário e cadências diferem entre projetos, então a comparação principal de evolução é **dentro** de cada solver; comparações entre solvers são secundárias (contagens desiguais não formam um fator balanceado).
- O número de versões **efetivamente medidas** depende do custo/variabilidade estimados no piloto e do `r` definido em D1; se a campanha não couber com ≥ 3 repetições repetíveis, reduz-se a densidade e registra-se a redução (008).
- Se um release falhar na construção/execução reproduzível ou na leitura da mesma instância MPS, substituí-lo pelo release viável mais próximo e registrar a justificativa.
- O eixo de toolchain da época ([`../specs/decisions/004-toolchain.md`](../specs/decisions/004-toolchain.md)) **não** cresce com as novas versões: fica restrito ao subconjunto de endpoints; as 15 versões são medidas com a toolchain atual (eixo primário de evolução do código).

### Outras decisões ainda abertas

1. **Instâncias:** a seleção pública inicial foi definida; confirmar no piloto o parser, a conversão comum para os solvers e a viabilidade de execução. Não há geração sintética planejada para o piloto.
2. **Unidade do estudo:** a comparação principal será evolução dentro de cada solver, comparação entre solvers, ou ambas? Comparações entre projetos podem ser secundárias devido às diferenças de defaults e builds.
3. **Configurações:** usar defaults de cada versão, como propõe a Etapa 1, ou harmonizar limites/opções comuns? Defaults preservam a experiência típica do usuário, mas podem mudar historicamente.
4. **Viabilidade:** as versões escolhidas compilam e executam no ambiente? O MPS e a semântica do Set Covering são aceitos igualmente?
5. **Recursos:** qual máquina estará disponível e quanto tempo de execução total pode ser reservado?

## Critério para fechar o escopo

O escopo estará pronto para orientar o piloto quando houver uma tabela com:

| Decisão | Valor definido | Justificativa/evidência |
|---|---|---|
| Solvers e versões | **Parcial: 3 por solver (9 builds)** — GLPK 4.60/4.65/5.0, CBC 2.9.10/2.10.8/2.10.13, HiGHS 1.2.2/1.9.0/1.15.1. Campanha completa (Etapa 3): 15 | Subconjunto nested da regra anual em [`../specs/decisions/008-version-selection.md`](../specs/decisions/008-version-selection.md) (baseline + recente + interior); 3 pontos já mostram trajetória e cabem com repetições no i5 |
| Instâncias públicas/sintéticas | `scp41` (200×1.000), `scpa1` (300×3.000), `scpnre1` (500×5.000); sem sintéticas no piloto | OR-Library primária; três escalas crescentes; detalhes e ressalvas em [`02-instancias.md`](02-instancias.md) |
| Fatores e níveis | Pendente | Pendente |
| Métricas primárias/secundárias | Pendente | Pendente |
| Timeout e recursos disponíveis | Pendente | Pendente |
| Diferenças de build conhecidas | Pendente | Pendente |

## Próxima ação

Preencher as decisões abertas usando a disponibilidade real de versões, instâncias e máquina. Em seguida, converter a pergunta em um protocolo de piloto pequeno, sem iniciar ainda a execução completa.
