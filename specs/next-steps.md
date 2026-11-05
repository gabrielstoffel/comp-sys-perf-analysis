# Próximos passos

**Atualizado em:** 2026-11-05 · Estado do processo completo em [`process.md`](process.md).

## 1. Reconferir o ambiente no i5-1135G7 (em andamento)

```sh
git pull
nix flake check          # constrói o GLPK 5.0 sem patches, roda testes e confere versões
nix run .#smoke-test     # confirma 18/18 com o GLPK 5.0 novo (zvy2kvax…)
```

Commitar o registro `data/runs/prepare-solvers-*` dessa máquina, se o log de build deve ficar no repositório.

## 2. Fixar a máquina e o protocolo de controle de ruído

Máquina da campanha: **i5-1135G7**. Ela não é híbrida (4 núcleos iguais com HT) e já tem um smoke test completo. Todas as medições do estudo rodam nela; tempos de máquinas diferentes não são comparados.

Controles, do mais simples ao mais forte. Registrar em cada execução quais foram aplicados:

| Controle | Como | Disponível no WSL2? |
|---|---|---|
| Sem carga concorrente | fechar navegador, IDE, sincronização de nuvem, antivírus em varredura; não usar a máquina durante a campanha | sim; o harness deve recusar ou anotar `loadavg` alto antes de cada execução |
| Energia estável | ligado na tomada | sim; o harness confere pelo Windows (`Win32_Battery`) |
| Turbo desligado, mínimo 100 % | plano `solver-benchmark`: `scripts/windows-power-plan.sh activate` | **sim, pelo Windows**: o harness confere o plano e amostra o desempenho real a cada 1 s ([`features/008-windows-host-controls.md`](features/008-windows-host-controls.md)) |
| Afinidade | `taskset -c <cpu>` em cada execução | parcial: fixa a vCPU, não o núcleo físico (o Hyper-V move vCPUs) |
| Ordem aleatória + repetições | já no harness; repetições definidas pelo piloto | sim |
| Linux nativo | rodar a campanha num Linux sem Windows por baixo | não é WSL; é o controle mais forte. Uma imagem USB NixOS com esses controles está pronta no branch `feature/benchmark-usb`, sem uso por enquanto |

No WSL2, os drivers `cpufreq` e `intel_pstate` não ativam sob o Hyper-V, e instalar `cpupower`/`cpufrequtils` não muda isso ([`decisions/003-metricas-indisponiveis-wsl.md`](decisions/003-metricas-indisponiveis-wsl.md)). Turbo e frequência são controlados e lidos pelo Windows; SMT, pinning em núcleo físico e temperatura continuam como limitação.

Na campanha: `scripts/windows-power-plan.sh activate` antes, `BENCH_REQUIRE_HOST_CONTROLS=1` na execução, `scripts/windows-power-plan.sh restore` depois.

Docker **não** entra no caminho de medição. Ver a seção "Por que não Docker para reduzir ruído" abaixo.

## 3. Piloto de variabilidade

- 12 células de `scp41`/`scpa1` × ≥ 5 repetições, em ordem aleatória: primeiro com semente de solver fixa, depois variando a semente.
- Com o plano `solver-benchmark` ativo; `loadavg` e o desempenho do Windows já são registrados por execução.
- Comparar com e sem o amostrador do Windows (`BENCH_HOST_SAMPLER=0`), para medir sua intrusão.
- Decidir a folga do watchdog: com o turbo desligado, o CBC estourou `-seconds 5` em até 10 s ([`features/008-windows-host-controls.md`](features/008-windows-host-controls.md#achado-o-limite-de-tempo-do-cbc-estoura-mais-com-o-turbo-desligado)).
- Requer extensão do harness: repetições por célula, e opcionalmente afinidade (`taskset`, só em vCPU).
- Decisões que saem do piloto: número de repetições (pelo coeficiente de variação), uso de pinning, limite de `scpnre1` (aumentar para por exemplo 300 s, ou manter 60 s e comparar gaps).

## 4. Script do projeto experimental (DOE)

Gera o arquivo de projeto: uma linha por execução planejada, com solver, versão, instância, repetição, semente, limite e posição na ordem aleatória. A campanha só executa esse arquivo.

## 5. Regra do gap antes da análise

CBC informa o limite da relaxação LP (21,379 em `scpnre1`), enquanto GLPK e HiGHS arredondam para cima. Fixar uma regra comum, como `ceil(limite)` quando os custos são inteiros. A comparação entre versões do mesmo solver não é afetada.

## 6. Campanha e notebook de análise

Notebook em `analysis/`, executado com `nix run .#analysis`: taxa de prova de ótimo, tempo até o ótimo com ICs, gap no limite, memória.

## 7. Entregáveis da Etapa 2

- DESC: ambiente, a partir de `environment.txt`, da tabela de builds e dos controles aplicados.
- DIFF: dificuldades e soluções, a partir de `fixes/` 001–007.
- Slides com os resultados do piloto.

## 8. Opcional para avaliação: imagem de container gerada pelo Nix

Para quem for reproduzir sem instalar Nix: `nix build .#container` geraria uma imagem OCI (`dockerTools`) com os mesmos caminhos do store, para executar com `docker load` / `docker run`. Serve só para distribuição; as medições do estudo continuam nativas.

---

## Por que não Docker para reduzir ruído

- **Docker não reduz ruído.** Um container é um processo comum no mesmo kernel e na mesma CPU, com namespaces e cgroups. Frequência, turbo, outras aplicações, o escalonador e a camada de virtualização continuam iguais. Limites de cgroup (`--cpus`, `--cpuset-cpus`) reservam CPU para o container, mas não impedem o resto da máquina de disputá-la. O mesmo efeito se obtém com `taskset` sem container.
- **No Windows ele acrescenta camadas.** O Docker Desktop roda os containers numa VM própria do WSL2, além da do Ubuntu. Isso pode acrescentar variabilidade, não remover.
- **Para reprodutibilidade de software, Nix já cobre o que a imagem cobriria:** os mesmos binários por hash em qualquer máquina, como confirmado entre o i7 e o i5. A imagem Docker da proposta seria construída a partir do Nix, então seria uma cópia empacotada do mesmo conteúdo. A decisão está em [`../etapa2/05-decisao-ambiente.md`](../etapa2/05-decisao-ambiente.md).
- **Onde Docker ajuda:** permitir que um avaliador execute sem instalar Nix (item 8).

## Dois sentidos de "reprodutível"

| Sentido | Pergunta | Como o projeto atende |
|---|---|---|
| Reprodutibilidade computacional | Outra pessoa consegue reconstruir exatamente o mesmo software e repetir a análise? | `flake.lock` + caminhos do store iguais entre máquinas, `nix flake check`, árvore limpa obrigatória, dados brutos versionados, notebook executável com ambiente fixado |
| Repetibilidade da medição | Repetir a medição dá números parecidos, e sabemos quanto variam? | Máquina fixa e registrada, controles de ruído registrados, repetições com ordem aleatória, ICs. Tempos absolutos **não** se reproduzem em outro hardware; o que deve se reproduzir são status, objetivos e, aproximadamente, a direção e o tamanho das diferenças entre versões |

Nenhuma ferramenta torna tempos idênticos entre máquinas. O que o avaliador deve conseguir é reconstruir os binários, repetir a campanha e regenerar figuras e conclusões a partir dos dados brutos.
