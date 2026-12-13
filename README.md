# O tempo de solução de GLPK, CBC e HiGHS entre versões

Trabalho da disciplina Análise de Desempenho de Sistemas Computacionais (UFRGS, PPGC/INF).
Mede se o tempo para provar o ótimo em problemas de *Set Covering* cai entre versões de três
solvers de programação inteira mista de código aberto: 20 versões, 16 instâncias, 1920 execuções em
quatro sessões.

- Relatório final: [`report/relatorio.pdf`](report/relatorio.pdf)
- Apresentação final: [`slides/final-etapa3.html`](slides/final-etapa3.html) (PDF ao lado)
- Repositório: https://github.com/gabrielstoffel/comp-sys-perf-analysis (ramo `main`)

## Arquivo de entrega e repositório completo

O arquivo `.tgz` enviado no Moodle tem o limite de 16 MB, então leva só o necessário para avaliar o trabalho e
refazer a análise final: código, projetos experimentais, as 16 instâncias usadas, as tabelas processadas, os
registros brutos das quatro sessões da campanha 3 (sem os arquivos de solução, cujo conteúdo já está nas tabelas
processadas), os cadernos 06 e 07, o relatório e os slides. Nele, os cadernos 06 e 07 rodam e geram as mesmas
tabelas do relatório.

O repositório completo está em **https://github.com/gabrielstoffel/comp-sys-perf-analysis** (ramo `main`), com:

- o histórico de versões (git);
- os 231 testes de unidade, em `etapa2/src/tests/`;
- todas as instâncias da OR-Library e as sintéticas descartadas nos pilotos, em `data/raw/orlib/`;
- os registros brutos das etapas anteriores (pilotos e campanhas 1 e 2), em `data/runs/`;
- os arquivos de solução de todas as execuções, em `data/runs/*/raw/*/solution`;
- as notas de planejamento da Etapa 3, em `etapa3/`.

Para trabalhar com tudo: `git clone https://github.com/gabrielstoffel/comp-sys-perf-analysis.git`.

## Resultado em uma frase por solver

- **HiGHS:** as versões após a 1.2.2 são até 11% mais lentas, igualmente em instâncias fáceis e difíceis.
- **CBC:** a partir da 2.9, cerca de metade do tempo nas instâncias fáceis e até 1,5 vez o tempo nas difíceis.
- **GLPK:** sem tendência; a versão mais rápida muda conforme a instância.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `etapa2/src/pipeline/` | Código do estudo (gerador do projeto, *harness*, leitores de solução, estatística). Ficou nesta pasta desde a Etapa 2 e é o código usado também na Etapa 3. |
| `etapa2/src/tests/` | 231 testes de unidade (só no GitHub; fora do pacote de entrega). |
| `designs/` | Projetos experimentais (um CSV e um JSON de proveniência por campanha; `campaign3-b1` a `b4` são as quatro sessões finais). |
| `data/raw/orlib/` | Instâncias originais da OR-Library, com `SHA256SUMS`. |
| `data/expected/` | *Hashes* esperados dos arquivos MPS. |
| `data/runs/` | Registros brutos e imutáveis: um diretório `harness-*` por sessão, com saída de cada execução, `manifest.json` (commit, *hashes* do flake) e registros de ambiente. |
| `data/processed/` | Uma tabela `results.csv` por campanha, extraída dos registros brutos. |
| `analysis/` | Cadernos Jupyter. **O `06-campaign3` e o `07-mecanismo` são os finais**: o 06 mede quanto o tempo muda entre versões, e o 07 explica por quê (gap de integralidade, iterações e fases do CBC, lidos dos logs brutos). Juntos geram todas as figuras e tabelas do relatório. Os de 01 a 05 são das etapas anteriores e ficam como histórico; para executá-los, use o repositório completo. |
| `report/` | Relatório em LaTeX (classe `acmart`). |
| `slides/` | Apresentações das três etapas (HTML 1280×720 e PDF). |
| `etapa3/` | Roteiro de verificação humana dos resultados (no GitHub, também as notas de planejamento). |
| `scripts/` | Pilotos, campanhas, retomada de sessão, coleta e registro de ambiente. |

## Reproduzir

### Análise (figuras e tabelas), a partir dos dados já medidos

Com Nix:

```sh
nix run .#analysis
```

Sem Nix, com Python 3.11 ou mais novo:

```sh
python3 -m venv .venv
.venv/bin/pip install pandas polars matplotlib statsmodels scipy nbconvert ipykernel
.venv/bin/jupyter nbconvert --execute --to html analysis/06-campaign3/analysis.ipynb analysis/07-mecanismo/analysis.ipynb
git diff --stat analysis/06-campaign3/tables   # vazio: as tabelas saíram idênticas
```

As duas formas geram as mesmas tabelas (conferido com versões diferentes das bibliotecas).

### Testes (no repositório completo)

```sh
cd etapa2/src && python3 -m pytest -q          # ou scripts/run-tests.sh
```

### Medição (exige Linux com Nix; foi feita num i5-1135G7 sob WSL2)

```sh
scripts/build-campaign3-versions.sh            # compila as 20 versões
BLOCK=1 scripts/run-campaign-3.sh              # uma sessão; repetir com BLOCK=2, 3 e 4
scripts/resume-campaign-3.sh                   # retoma uma sessão interrompida
scripts/collect-campaign-3.sh                  # gera data/processed/campaign3-b*/results.csv
```

### Relatório

```sh
cd report
latexmk -pdf relatorio.tex                     # ou: tectonic -X compile relatorio.tex
```

### Slides

```sh
slides/build-pdf.sh slides/final-etapa3.html                  # com Docker (Gotenberg)
python slides/render-pdf-playwright.py slides/final-etapa3.html  # sem Docker (Playwright)
```

## Licenças

- Código: MIT ([`LICENSE`](LICENSE)).
- Dados produzidos neste trabalho (`designs/`, `data/runs/`, `data/processed/`), figuras e textos:
  CC BY 4.0 ([`LICENSE-data`](LICENSE-data)).
- `report/acmart.cls`, `report/ACM-Reference-Format.bst` e `report/LICENSE`: da ACM, sob a licença deles.

## Dados de terceiros

As instâncias de *Set Covering* (`data/raw/orlib/`) são da **OR-Library**, mantida por
J. E. Beasley (Brunel University London), usadas aqui como dados públicos de carga de trabalho:

- OR-Library: http://people.brunel.ac.uk/~mastjjb/jeb/info.html
- *Set Covering* (formato): https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html
