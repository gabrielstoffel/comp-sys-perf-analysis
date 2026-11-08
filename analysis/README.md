# Análise — um caderno por execução

Cada pasta é uma execução do estudo, em ordem cronológica. O nome diz o que a
distingue: **exploratory** = desenho estreito (menos versões de solver e menos
instâncias); **expanded** = desenho largo (mais versões e instâncias, após o
redesenho). Dentro de cada pasta: `analysis.ipynb` (caderno), `analysis.html`
(renderizado) e `figures/`.

Para ler o resultado final, vá direto a **`05-final/`**. As demais mostram como
chegamos lá — a iteração honesta que o parcial pede documentar.

| Pasta | Versões | Instâncias | Limite | Papel |
|---|---|---|---|---|
| [`01-pilot-exploratory/`](01-pilot-exploratory/) | 9 (3/solver) | scp41, scpa1, scpnre1 | 60 s | piloto: fixar repetições, semente e via-gap |
| [`02-campaign-exploratory/`](02-campaign-exploratory/) | 9 (3/solver) | 4 | 60 s | 1ª campanha: evolução só no GLPK |
| [`03-pilot-expanded/`](03-pilot-expanded/) | 12 (4/solver) | scpb1, scpd1 | 300 s | piloto: validar o redesenho (instância mais difícil) |
| [`04-campaign-expanded/`](04-campaign-expanded/) | 12 (4/solver) | 6 | 300 s | 2ª campanha: a medição final |
| [`05-final/`](05-final/) | 12 (4/solver) | piloto 2 + campanha 2 | — | análise final consolidada |

## Por que duas iterações (estreita → larga)

A 1ª campanha (estreita) viu evolução de tempo só no GLPK. Diagnóstico: janela de
versões curta e instâncias fáceis demais (1–9 s) escondiam as diferenças de CBC e
HiGHS. O desenho **expandido** corrige os dois — 4 versões por solver e a
instância mais difícil scpd1 — e revela a evolução que a estreita não via. O
porquê, com a árvore de decisão pré-registrada, está em
[`../etapa2/12-iteracao-campanha-2.md`](../etapa2/12-iteracao-campanha-2.md); o
RESULTS final em
[`../etapa2/13-resultados-finais.md`](../etapa2/13-resultados-finais.md).

## Como regenerar

`nix run .#analysis` executa cada `analysis/*/analysis.ipynb` e grava o
`analysis.html` ao lado, com o ambiente Python travado pelo flake (pandas,
matplotlib). As figuras de cada caderno vão para a sua própria pasta `figures/`.

---

*Revisão (AGENTS.md): a reorganização preserva a cadeia de reprodutibilidade
(cada caderno aponta para a sua tabela em `data/processed/` e grava nas suas
`figures/`); os nomes tornam explícito o fator que muda entre execuções (tamanho
do desenho), ajudando a leitura. Nenhum dado ou número foi alterado — só a
organização dos arquivos.*
