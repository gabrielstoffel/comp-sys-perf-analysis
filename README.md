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

O plano detalhado da entrega, com o porquê de cada passo e o critério que ele atende, está em [`etapa2/09-plano-detalhado.md`](etapa2/09-plano-detalhado.md). O roteiro de trabalho e o detalhamento inicial de pergunta/escopo estão em [`etapa2/plano.md`](etapa2/plano.md) e [`etapa2/01-escopo.md`](etapa2/01-escopo.md). A escolha de usar Nix sem Docker no caminho de medição está registrada em [`etapa2/05-decisao-ambiente.md`](etapa2/05-decisao-ambiente.md).

### Documentos da Etapa 2

Entregáveis e documentos de apoio desta etapa:

- **DESC** — ambiente de teste: [`etapa2/06-ambiente.md`](etapa2/06-ambiente.md)
- **DIFF** — dificuldades e soluções: [`etapa2/07-dificuldades.md`](etapa2/07-dificuldades.md)
- **RESULTS** — resultados preliminares com figuras: [`etapa2/09-resultados.md`](etapa2/09-resultados.md)
- **OPIN** (autoavaliação) — validação das escolhas da proposta: [`etapa2/08-validacao-das-escolhas.md`](etapa2/08-validacao-das-escolhas.md)
- **Caderno de laboratório** — [`etapa2/caderno.md`](etapa2/caderno.md)
- Piloto e estatística: [`etapa2/10-piloto.md`](etapa2/10-piloto.md) · Próximos passos: [`etapa2/11-proximos-passos.md`](etapa2/11-proximos-passos.md)

### Estado do código

O pipeline está sendo reconstruído em [`etapa2/src/`](etapa2/src/), uma funcionalidade por vez, cada uma com desenho revisado antes da implementação: [`etapa2/features/`](etapa2/features/README.md). O harness anterior (`scripts/`, `tests/`, smoke test, `prepare-solvers`) foi removido no commit `818cc7f` e pode ser consultado no histórico; o processo e as correções daquela fase estão em [`specs/`](specs/README.md).

O que existe hoje, na raiz do checkout (Linux x86_64 com Nix):

```sh
nix flake check                       # builds dos seis solvers, testes do pipeline e integridade das instâncias
nix build .#instances -o result-instances   # instâncias OR-Library convertidas para MPS (feature 001)
nix build .#glpk-4_60-era             # um solver; atributos em flake.nix (seis atuais e quatro com compilador da época)
cd etapa2/src && python3 -m unittest discover -s tests -v   # testes do pipeline sem Nix
```

`nix develop` abre o ambiente de análise fixado, sem solvers no `PATH`. Ainda não há comando de medição: o harness volta numa funcionalidade própria.

## Requisitos e critérios da Etapa 2

Objetivo: mostrar progresso efetivo e validar os métodos, discutindo se as
escolhas da proposta (HiGHS/CBC/GLPK × versões, Set Covering, Nix para fixar
builds e métricas) foram adequadas. A proposta inicial de Docker + Nix foi
revista; a justificativa está em [`etapa2/05-decisao-ambiente.md`](etapa2/05-decisao-ambiente.md).

| Critério | Peso | O que precisa existir neste projeto | Feito |
|----------|------|-------------------------------------|-------|
| DESC | 1.0 | Descrição do ambiente de teste: host (CPU, frequência, HT, *pinning*), Nix/`flake.lock`, revisões do `nixpkgs`, outputs e builds; explicar que não há imagem Docker no desenho revisto | [x] [`etapa2/06-ambiente.md`](etapa2/06-ambiente.md) |
| RESULTS | 2.0 | Gráficos e tabelas preliminares das métricas principais (tempo até ótimo, taxa de resolvidas, *gap*, nós, memória), com tendências e comparações entre versões | [x] [`etapa2/09-resultados.md`](etapa2/09-resultados.md) |
| DIFF | 1.0 | Lista de dificuldades encontradas e soluções adotadas | [x] [`etapa2/07-dificuldades.md`](etapa2/07-dificuldades.md) |
| REPRO | 2.0 | Scripts versionados que reconstroem o ambiente e rodam os experimentos; logs brutos imutáveis | [ ] |
| DOE | 2.0 | Código que gera o projeto experimental (fatores, níveis, repetições, ordem aleatorizada) | [ ] |
| LITERAL | 2.0 | Caderno de programação literal (Org-mode, R Markdown, Quarto ou Jupyter) com análise e interpretação | [ ] |
| BOAS | 2.0 | Controle experimental: aleatorização da ordem, ≥ 3 repetições, registro de *seeds*, *timeout*, controle de ruído | [ ] |
| DSBOX | 2.0 | Ferramentas modernas de ciência de dados (p. ex. tidyverse/ggplot2 ou pandas/polars) | [ ] |
| PRES | 2.0 | Slides da Etapa 2 | [x] [`slides/parcial-etapa2.slides.md`](slides/parcial-etapa2.slides.md) |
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

O PDF dos slides **da Etapa 1** é gerado a partir do HTML usando o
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

## Slides da Etapa 2 (Marp)

Os slides da parcial seguem o mesmo princípio da Etapa 1 — **arquivo de conteúdo
(Markdown) → HTML → PDF** —, agora com [Marp](https://marp.app/): o fonte é
`slides/parcial-etapa2.slides.md` e o Marp gera o HTML e o PDF a partir dele.

Caminho reprodutível (Marp vindo do `nixpkgs` travado, sem rede):

```bash
nix run .#slides                      # renderiza slides/parcial-etapa2.slides.md
nix run .#slides -- slides/outro.slides.md   # renderiza outro deck
```

Gera `slides/parcial-etapa2.html` e `slides/parcial-etapa2.pdf` ao lado do fonte.
As figuras vêm de `analysis/figures/final/` (produzidas por `nix run .#analysis`),
então regenere a análise antes se os números mudarem.

Alternativa local, sem Nix, via Marp CLI (`npx`):

```bash
cd slides
./build.sh                # usa marp no PATH, ou npx @marp-team/marp-cli
```

## Uso de ferramentas de IA (requisito §5.3)

Declaração transparente do uso de IA neste trabalho, cobrindo os seis itens
exigidos pelo §5.3. Atualizada a cada etapa.

1. **Agente/ferramenta.** Assistente de código baseado em modelo de linguagem
   (agente de linha de comando, com acesso a leitura/escrita de arquivos e
   execução de comandos no repositório), usado como par de programação.

2. **Condições de uso.** Interação **passo a passo**, com validação humana a cada
   passo (não autonomia plena). O autor dirige as decisões; o agente propõe,
   implementa e verifica, e o autor revisa antes de aceitar. Regras de trabalho
   do agente fixadas em `AGENTS.md` (revisão pelos princípios da disciplina a
   cada tarefa) e `.kiro/steering/code-style.md` (estilo de código).

3. **Dados fornecidos ao agente.** Apenas o conteúdo deste repositório:
   enunciado, notas de aula (`aulas/`), instâncias públicas da OR-Library,
   código do pipeline, registros de decisão/correção (`specs/`) e os dados brutos
   das execuções (`data/`). Nenhum dado sensível ou de terceiros. Buscas na web
   foram usadas pontualmente para confirmar datas de release e documentação
   upstream, com as fontes citadas nos registros.

4. **Metodologia.** Para cada mudança não trivial: desenho/decisão registrada
   antes da implementação (`specs/features`, `specs/decisions`), implementação
   com testes, e um registro de correção (`specs/fixes`) quando algo falhou. As
   decisões metodológicas (seleção de versões, parâmetros da campanha, métricas)
   são lastreadas em evidência — piloto, literatura ou os próprios dados —, não
   geradas pelo agente sem conferência.

5. **Validação humana.** O autor revisa cada diff antes de commitar; executa (ou
   acompanha a execução de) os testes e as medições no i5; confere os números
   reportados contra os dados brutos. Resultados de medição só entram no estudo
   após revisão humana. Nenhuma conclusão foi aceita só porque o agente a
   produziu.

6. **Partes produzidas com apoio de IA.** Scripts de geração do PDF dos slides da
   Etapa 1; organização da proposta em torno do barema; o pipeline em
   `etapa2/src/` e seus testes; os geradores/analisadores (`make-design`,
   `collect-results`, notebook de análise); os scripts `run-*.sh`; e os
   documentos de apoio desta etapa (DESC `etapa2/06-ambiente.md`, DIFF
   `etapa2/07-dificuldades.md`, OPIN `etapa2/08-validacao-das-escolhas.md`,
   caderno `etapa2/caderno.md`) e os registros em `specs/`. Todos revisados e
   validados pelo autor.
