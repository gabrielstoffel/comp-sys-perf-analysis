# TF de Análise de Desempenho

**Análise Comparativa da Evolução de *Solvers* Open-Source de MILP**
Gabriel Stoffel — Análise de Desempenho — PPGC/INF/UFRGS

Especificação do trabalho (requisitos, critérios e regras): [`ENUNCIADO.md`](ENUNCIADO.md).

## Situação atual: Etapa 2 (Parcial, peso 20)

| Etapa | Peso | Situação |
|-------|------|----------|
| 1. Proposta | 10 | Entregue (ver seção "Etapa 1" abaixo) |
| 2. Parcial | 20 | **Em andamento** |
| 3. Final com relatório (ACM `sample-acmsmall.tex`) | 70 | Pendente |

### Plano de execução da Etapa 2

O roteiro de trabalho e o detalhamento inicial de pergunta/escopo estão em [`etapa2/plano.md`](etapa2/plano.md) e [`etapa2/01-escopo.md`](etapa2/01-escopo.md). A escolha de usar Nix sem Docker no caminho de medição está registrada em [`etapa2/05-decisao-ambiente.md`](etapa2/05-decisao-ambiente.md).

O processo completo do estudo (da pergunta à comunicação), as correções feitas e as funcionalidades do harness estão em [`specs/`](specs/README.md); comece por [`specs/process.md`](specs/process.md).

Para preparar, construir e verificar as seis versões selecionadas dos solvers em uma máquina, execute `python3 scripts/prepare_solvers.py`. O comando reutiliza builds já presentes no store do Nix, cria raízes locais em `.nix-roots/` para evitar que a coleta de lixo remova os binários, e salva manifesto e logs em `data/runs/prepare-solvers-*`. Em outra máquina, use o mesmo comando a partir de um checkout que contenha `flake.lock`; após baixar dependências, `python3 scripts/prepare_solvers.py --offline` pode confirmar a preparação sem rede. Em máquina sem Nix instalado e sem root, use [`scripts/nix-userns.sh`](scripts/nix-userns.sh) ([`specs/fixes/006-nix-sem-root.md`](specs/fixes/006-nix-sem-root.md)).

O smoke test (`python3 scripts/smoke_test_solvers.py`) executa uma vez cada solver × versão × instância e confere status, objetivo, solução e métricas. A última execução aprovou as 18 células: [`data/runs/smoke-20261105T094842-0300/summary.md`](data/runs/smoke-20261105T094842-0300/summary.md). Os testes do parsing rodam com `python3 -m unittest discover -s tests`.

## Requisitos e critérios da Etapa 2

Objetivo: mostrar progresso efetivo e validar os métodos, discutindo se as
escolhas da proposta (HiGHS/CBC/GLPK × versões, Set Covering, Nix para fixar
builds e métricas) foram adequadas. A proposta inicial de Docker + Nix foi
revista; a justificativa está em [`etapa2/05-decisao-ambiente.md`](etapa2/05-decisao-ambiente.md).

| Critério | Peso | O que precisa existir neste projeto | Feito |
|----------|------|-------------------------------------|-------|
| DESC | 1.0 | Descrição do ambiente de teste: host (CPU, frequência, HT, *pinning*), Nix/`flake.lock`, revisões do `nixpkgs`, outputs e builds; explicar que não há imagem Docker no desenho revisto | [ ] |
| RESULTS | 2.0 | Gráficos e tabelas preliminares das métricas principais (tempo até ótimo, taxa de resolvidas, *gap*, nós, memória), com tendências e comparações entre versões | [ ] |
| DIFF | 1.0 | Lista de dificuldades encontradas e soluções adotadas | [ ] |
| REPRO | 2.0 | Scripts versionados que reconstroem o ambiente e rodam os experimentos; logs brutos imutáveis | [ ] |
| DOE | 2.0 | Código que gera o projeto experimental (fatores, níveis, repetições, ordem aleatorizada) | [ ] |
| LITERAL | 2.0 | Caderno de programação literal (Org-mode, R Markdown, Quarto ou Jupyter) com análise e interpretação | [ ] |
| BOAS | 2.0 | Controle experimental: aleatorização da ordem, ≥ 3 repetições, registro de *seeds*, *timeout*, controle de ruído | [ ] |
| DSBOX | 2.0 | Ferramentas modernas de ciência de dados (p. ex. tidyverse/ggplot2 ou pandas/polars) | [ ] |
| PRES | 2.0 | Slides da Etapa 2 | [ ] |
| OPIN | 4.0 | Avaliação do professor sobre progresso e validação | — |

Requisitos transversais que valem desde já (ver `ENUNCIADO.md` §5–6):

- **Versionamento** (§5.2, §6): o projeto é um repositório git; dados brutos de cada execução ficam versionados em `data/runs/`.
- **Uso de IA** (§5.3): a declaração abaixo precisa cobrir os seis itens
  exigidos (agente, condições, dados fornecidos, metodologia, validação humana,
  partes produzidas com IA) e ser atualizada a cada etapa.
- **Entrega** (§6): arquivo `.tgz` com o diretório de trabalho completo.

## Etapa 1 (Proposta) — entregue

### Conteúdo

- `proposta-etapa1.md` — documento da proposta (objeto, método e métricas).
  O original foi perdido; esta versão foi reconstruída a partir dos slides.
- `slides/` — apresentação:
  - `proposta-etapa1.html` — deck (fonte).
  - `proposta-etapa1.pdf` — deck exportado para PDF.
  - `proposta-etapa1.slides.md` — versão alternativa em Marp.
  - `build-pdf.sh` + `docker-compose.yml` — geração do PDF (ver abaixo).

## Geração do PDF (Gotenberg)

O PDF dos slides é gerado a partir do HTML usando o
[Gotenberg](https://gotenberg.dev/docs/convert-with-chromium/convert-html-to-pdf),
um serviço que roda o **Chromium headless** em container para converter HTML em
PDF (uma página por slide, no tamanho 1280×720).

```bash
cd slides
./build-pdf.sh            # gera proposta-etapa1.pdf
```

O script detecta um Gotenberg já em execução em `localhost:3000` ou, se houver
Docker, sobe um container efêmero (`gotenberg/gotenberg:8`), converte e o
encerra. Alternativamente:

```bash
cd slides
docker compose up -d       # sobe o Gotenberg
./build-pdf.sh
docker compose down
```

## Uso de ferramentas de IA (requisito §5.3)

Declaramos, de forma transparente, o uso de uma ferramenta de IA (assistente de
código baseado em modelo de linguagem) no apoio a este trabalho:

- **Onde foi usada:**
  1. **Scripts de geração do PDF** (`slides/build-pdf.sh`, `docker-compose.yml`)
     — automação da conversão HTML→PDF via Gotenberg.
  2. **Análise dos requisitos da especificação do trabalho** — leitura da
     especificação e do barema para organizar a proposta em torno dos critérios
     (DESC, CHOI, METR).
- **Condições de uso:** interação **passo a passo**, com validação humana a cada
  etapa (não autonomia plena).
