# Etapa 2 — DIFF: dificuldades encontradas e soluções adotadas

Critério DIFF do barema (`README.md`): lista de dificuldades e das soluções
adotadas. Cada item abaixo tem um registro completo em `specs/fixes/`, com
sintoma, causa, alternativas consideradas, mudança e verificação. Esta é a
tabela-resumo; o link leva ao registro.

As dificuldades se agrupam em três temas recorrentes, úteis para o relatório:

- **Toolchain de 2026 × código antigo** (001, 002, 007): releases de 2016–2019
  não compilam no padrão C/C++ do GCC 16 nem contra as bibliotecas da série nova.
- **Formato de log/saída muda entre releases** (003, 004, 005, 008): o estudo
  compara justamente releases de anos diferentes, então qualquer sinal lido do
  log precisa ser estável entre versões — e vários não são.
- **Ambiente de execução** (006): Nix sem root e sem cache binário na máquina de
  desenvolvimento.

## Tabela de dificuldades

| # | Dificuldade | Causa raiz | Solução adotada | Registro |
|---|---|---|---|---|
| 001 | GLPK 4.60 não compila (`'bool' cannot be defined via typedef`) | GCC 16 usa C23 por padrão; `bool` virou palavra reservada; o MiniSat de 2016 faz `typedef int bool` | Compilar com `-std=gnu17` (dialeto da época), sem tocar na fonte | [001](../specs/fixes/001-glpk-4.60-c23.md) |
| 002 | CBC 2.9.10 não compila (`CbcSolverUsefulData does not name a type`) | Era compilado contra a pilha COIN-OR da série 2.10 do nixpkgs, API incompatível | Montar a árvore como o tarball oficial: Cbc 2.9.10 + CoinUtils/Osi/Clp/Cgl de 2019, numa derivação só | [002](../specs/fixes/002-cbc-2.9.10-coin-stack.md) |
| 003 | HiGHS 1.2.2 falha na instalação (`versionCheckHook`) e reporta versão errada | `--version` não existe em 1.2.2; o binário se identifica como 1.2.1 (upstream não atualizou o patch) | `doInstallCheck = false`; verificação de versão passa a resolver um modelo-sonda e ler o banner por regex; `reported_version` registrado | [003](../specs/fixes/003-highs-1.2.2-version-check.md) |
| 004 | Harness não classificava HiGHS 1.15.1 (resultados ótimos virando `unclassified`/`timeout`) | Regexes esperavam o formato de log antigo; HiGHS 1.15 imprime outro | Status e objetivo passam a vir do **arquivo de solução** (formato estável entre versões); o log só para o que não está nele; nunca classificar pelo código de saída | [004](../specs/fixes/004-harness-highs-parsing.md) |
| 005 | `-threads 1` ignorado em silêncio pelo CBC (`No match for threads`) | O comando `threads` só existe com `--enable-cbc-parallel`, que nenhum build usa | Remover a flag; a garantia de uma thread vem do build, registrada em `manifest.json` | [005](../specs/fixes/005-cbc-threads-ignored.md) |
| 006 | Nix sem root e sem acesso a `cache.nixos.org` na máquina de desenvolvimento | `cache.nixos.org` inalcançável; sem `sudo`; build do bootstrap inviável | Nix 2.35.4 estático (SHA-256 conferido), store em `/nix` via `bwrap` (user namespace); espelho de cache só na config local, chave oficial mantida | [006](../specs/fixes/006-nix-sem-root.md) |
| 007 | Assimetria de build: GLPK 5.0 com 2 patches, 4.60 com nenhum | Receita do nixpkgs aplica patches de Sage/Debian ao 5.0; uma diferença medida incluiria mudança de nenhum release | Regra única: fonte upstream sem patches, só opções de compilador iguais entre as versões de um solver; ambos GLPK passam a usar `glpkUpstream` | [007](../specs/fixes/007-patch-rule.md) |
| 008 | Aviso falso de "opção rejeitada" em HiGHS 1.2.2/1.9.0 | A checagem exigia o eco `Set option …`, recurso só de versões recentes; as antigas aceitam em silêncio | Inverter a lógica: procurar a **mensagem de rejeição** (estável entre versões), não a de aceitação; ler stdout + stderr + `HiGHS.log` | [008](../specs/fixes/008-highs-option-check-false-warning.md) |

## Lição transversal

Três das oito correções (004, 005, 008) são variações do mesmo erro: **supor que
um formato de log vale para todas as versões**. A 005 anotou "HiGHS imprime
`Set option`"; a 008 descobriu que isso só vale no HiGHS recente e corrigiu a
lição — o sinal estável entre versões é a **mensagem de erro/rejeição**, não a de
sucesso. Num estudo que compara releases de anos diferentes, qualquer suposição
de formato de saída tem de ser conferida contra os binários reais de cada versão,
não contra uma só.

## Impacto no estudo

Nenhuma dificuldade comprometeu dados de medição válidos: as que afetaram
resultados (004 no smoke de 01:22, 007 no GLPK 5.0 com patches) foram detectadas
antes da campanha, e os dados afetados estão identificados nos registros como
não utilizáveis. As demais (001–003, 006) são de build/ambiente, anteriores a
qualquer medição. A 008 era ruído de log que nunca descartou medição.

---

*Revisão (AGENTS.md): este documento atende ao princípio de rastreabilidade —
cada dificuldade aponta para um registro datado com evidência e verificação — e
de honestidade sobre o impacto (quais dados ficam inutilizáveis e por quê). É
consolidação, sem afirmação nova não lastreada nos registros de `specs/fixes/`.*
