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

## Versões candidatas selecionadas para o piloto

A seleção inicial para o piloto usa um release mais antigo e um mais recente por solver:

| Solver | Candidato antigo | Ano | Candidato recente | Ano | Intervalo |
|---|---:|---:|---:|---:|---:|
| HiGHS | 1.2.2 | 2022 | 1.15.1 | 2026 | 4 anos |
| CBC | 2.9.10 | 2019 | 2.10.13 | 2026 | 7 anos |
| GLPK | 4.60 | 2016 | 5.0 | 2020 | 4 anos |

Referências às fontes upstream: [HiGHS releases](https://github.com/ERGO-Code/HiGHS/releases) e [anúncio de binários v1.2.2](https://github.com/ERGO-Code/HiGHS/issues/746); [CBC releases](https://github.com/coin-or/Cbc/releases) e [arquivo de fontes COIN-OR](https://www.coin-or.org/download/source/Cbc/); [arquivo oficial de fontes GNU GLPK](https://ftp.gnu.org/gnu/glpk/).

### Por que esta seleção

- Dois pontos por solver permitem uma comparação preliminar entre endpoints sem tentar executar todo o histórico de versões. A Etapa 2 avalia progresso preliminar e validação do método; não exige uma varredura exaustiva de releases.
- Os pares cobrem intervalos históricos relevantes para cada projeto e usam releases numerados, não builds de distribuições Linux.
- Em cada par, a versão antiga serve como referência histórica e a recente representa o endpoint mais atual selecionado; o objetivo é comparar a diferença entre extremos, mantendo seis builds e um piloto de tamanho executável. Isso não identifica quando uma mudança de desempenho ocorreu.
- HiGHS e CBC têm releases recentes em 2026; o upstream GLPK continua na versão 5.0, publicada em 2020. Portanto, as janelas de calendário diferem e a comparação principal de evolução será dentro de cada solver. Comparações entre solvers serão secundárias.
- A escolha é para o piloto e depende de verificar construção reproduzível, execução e leitura da mesma instância MPS. Se um candidato antigo falhar nesses critérios, substituí-lo pelo release mais antigo viável e registrar a justificativa.
- Comparar apenas dois pontos mostra diferença entre endpoints, não quando nem por qual mudança ela ocorreu. Não se deve inferir uma tendência contínua a partir deles.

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
| Solvers e versões do piloto | HiGHS 1.2.2/1.15.1; CBC 2.9.10/2.10.13; GLPK 4.60/5.0, condicionais à viabilidade | Releases upstream antigos/novos para comparar endpoints; rubrica Etapa 2 pede resultados preliminares, não todos os releases |
| Instâncias públicas/sintéticas | `scp41` (200×1.000), `scpa1` (300×3.000), `scpnre1` (500×5.000); sem sintéticas no piloto | OR-Library primária; três escalas crescentes; detalhes e ressalvas em [`02-instancias.md`](02-instancias.md) |
| Fatores e níveis | Pendente | Pendente |
| Métricas primárias/secundárias | Pendente | Pendente |
| Timeout e recursos disponíveis | Pendente | Pendente |
| Diferenças de build conhecidas | Pendente | Pendente |

## Próxima ação

Preencher as decisões abertas usando a disponibilidade real de versões, instâncias e máquina. Em seguida, converter a pergunta em um protocolo de piloto pequeno, sem iniciar ainda a execução completa.
