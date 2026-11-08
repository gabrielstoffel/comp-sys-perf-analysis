# Etapa 2 — próximos passos

**Atualizado em:** 2026-11-06 · Plano detalhado e critérios: [`09-plano-detalhado.md`](09-plano-detalhado.md) · Piloto e estatística: [`10-piloto.md`](10-piloto.md)

> **Nota (2026-11-08):** a **2ª campanha é a final**. A 1ª campanha rodou e foi
> analisada ([`09-resultados.md`](09-resultados.md)); achou evolução só no GLPK. A
> **2ª campanha** (12 versões, instância scpd1 mais difícil) rodou, foi analisada
> ([`13-resultados-finais.md`](13-resultados-finais.md)) e **revela a evolução que
> a 1ª não via** (GLPK forte, CBC real no início da linha, HiGHS plano com IC
> estreito). O **piloto 3** (scpe1/scpnrf1) fechou a árvore de decisão
> pré-registrada pelo ramo "só instâncias de gap → limitação": **não há 3ª
> campanha**, e o teste de evolução de tempo de CBC/HiGHS fica para a Etapa 3 — ver
> [`12-iteracao-campanha-2.md`](12-iteracao-campanha-2.md). As seções 1–5 abaixo
> descrevem a 1ª campanha e continuam válidas como histórico.

Estado: o **instrumento** (instâncias, solvers, harness, gerador de projeto,
parser de resultados) está pronto e validado; o **piloto** rodou no i5 e a análise
fechou os parâmetros da campanha (D1–D4, D6). Falta registrar as decisões, rodar a
campanha e escrever os entregáveis.

Quem faz o quê: as medições rodam no **i5**; código, testes e documentos na
máquina de desenvolvimento. Nenhum resultado entra no estudo sem revisão humana
(§5.3).

## Feito

- Instâncias OR-Library → MPS reprodutível; 9 solvers construídos, conferidos
  (probe-solve + compilador) nas duas máquinas.
- Harness: executa um projeto (`--design`), watchdog externo + GNU time, retomada,
  registro bruto imutável, eventos estruturados.
- Gerador de projeto (`.#make-design`), parser de resultados (`.#collect-results`),
  ambiente de análise fixado (`.#analysis`).
- Smoke test e **piloto** (3 campanhas, 207 execuções) no i5; notebook de análise
  executado e revisado.

## A fazer, em ordem

### 1. Registrar as decisões do piloto (D1–D4, D6) — FEITO

[`../specs/decisions/009-parametros-da-campanha.md`](../specs/decisions/009-parametros-da-campanha.md):
r = 20, sementes variando, scpnre1 a 60 s comparado por gap, folga de watchdog
10 s, scp41 só para correção. Cada uma com o número do piloto que a sustenta.

### 2. Decidir o conjunto de instâncias da campanha — FEITO

O piloto mostrou: scp41 rápido demais para tempo (só correção, D6); scpa1 era a
única instância limpa para tempo; scpnre1 domina o custo e é comparada por gap.
**Decisão (D5):** conjunto = **{scp41, scpa1, scpc1, scpnre1}** — acrescentada
scpc1 (400×4000, densidade 2 %, mesma de scpa1) como segundo ponto de tempo limpo,
para que o tempo-até-ótimo por versão não dependa só de scpa1. Preferida a scpb1
(mais densa, risco de ficar na fronteira dos 60 s). Justificativa em
[`../specs/decisions/009-parametros-da-campanha.md`](../specs/decisions/009-parametros-da-campanha.md) §D5.

### 3. Gerar o projeto da campanha — automatizado em `scripts/run-campaign.sh`

```
nix run .#make-design -- --name campaign --targets current \
  --instances scp41,scpa1,scpc1,scpnre1 --repetitions 20 --seed-mode varying \
  --master-seed <s> --order-seed <s> --time-limit 60
```
`scripts/run-campaign.sh` faz isso e dispara o harness. Revisar e commitar
`designs/campaign.csv` + `.json` **antes** de medir (a gerar o projeto não exige
energia controlada; medir exige — §4).

### 4. Rodar a campanha no i5

Controles de energia aplicados (turbo off — [`10-piloto.md`](10-piloto.md) §7),
árvore limpa, máquina sem uso. `nix run .#harness -- --design designs/campaign.csv
--watchdog-grace 10`. Commitar os registros brutos sem edição; se o tempo apertar,
reduzir repetições de scpnre1 primeiro.

### 5. Analisar a campanha

`nix run .#collect-results` → `data/processed/campaign/results.csv`; estender o
notebook (`analysis/`) com as figuras T1/F1–F7 do plano: taxa de prova de ótimo,
tempo até ótimo com IC por bootstrap, razão nova/antiga, gap no limite, RSS.
`nix run .#analysis` regenera o HTML.

## Entregáveis da Etapa 2 (podem começar em paralelo)

- **DESC** — `etapa2/06-ambiente.md`: i5, WSL, Nix, os 9 builds, controles e
  limitações (consolidar o que já está em `specs/`).
- **DIFF** — `etapa2/07-dificuldades.md`: correções 001–008 em tabela curta.
- **OPIN** — `etapa2/08-validacao-das-escolhas.md`: escolhas da Etapa 1 mantidas /
  ajustadas / trocadas (Docker→Nix; status do log→arquivo de solução; meta de 5%→
  reportar IC; papel das instâncias).
- **Caderno de laboratório** — `etapa2/caderno.md`: entradas datadas.
- **Declaração de uso de IA** — README, os seis itens do §5.3.
- **Slides** (F6) e empacotamento `.tgz` (F7).

## Ordem mínima se faltar tempo

1 (feito) → 2 (feito) → 3 → 4 (se apertar, só scpa1 + scpnre1) → 5 com T1/F1/F2 →
DIFF/OPIN → slides.
O DOE completo e a campanha de 15 versões podem ficar para a Etapa 3, desde que o
projeto esteja gerado e documentado.
