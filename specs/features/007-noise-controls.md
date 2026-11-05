# Funcionalidade 007 — controles de ruído e sistema de medição

**Data:** 2026-11-05 · **Estado:** implementado; falta o primeiro boot no i5 · **Arquivos:** `nixos/benchmark-iso.nix`, `scripts/machine_controls.py`, `scripts/smoke_test_solvers.py`, `flake.nix` (`benchmark-iso`, `nixosConfigurations.benchmark`)

## Motivação

Pela taxonomia ACM usada na disciplina ([`../../aulas/13-boas-praticas-hpc-slides.md`](../../aulas/13-boas-praticas-hpc-slides.md)), **replicabilidade** é outra equipe obter os mesmos resultados com a **mesma configuração**. Para medições de tempo, a configuração inclui o estado do hardware: o material pede fixar binding, controlar frequência/governor, considerar Turbo Boost e Hyper-Threading, e **registrar automaticamente** a plataforma em cada execução, porque "frequência/governor podem mudar durante a execução" ([`../../aulas/14-boas-praticas-hpc-capitulo.md`](../../aulas/14-boas-praticas-hpc-capitulo.md)).

No WSL2 nada disso é possível: os drivers `intel_pstate` e `cpufreq` existem no kernel (`CONFIG_X86_INTEL_PSTATE=y`), mas não ativam sob o Hyper-V. `/sys/devices/system/cpu/cpu0/cpufreq` não existe, o `cpu MHz` de `/proc/cpuinfo` é fixo (derivado do TSC) e o SMT visível é virtual. Instalar `cpupower` ou `cpufrequtils` não muda isso, porque são só interfaces para o driver ausente.

## Decisão

Medir em Linux nativo, com um **sistema operacional inteiro definido no flake**: uma imagem NixOS de USB (`nix build .#benchmark-iso`), do mesmo `nixpkgs` travado. Outra pessoa com o mesmo modelo de máquina gera a mesma imagem a partir do mesmo commit e obtém o mesmo kernel, os mesmos parâmetros e os mesmos binários. Alternativa considerada: Ubuntu live + Nix + script de ajuste. Ela evitava mexer em Secure Boot, mas não fixava o sistema e exigia compilar no pendrive. Como o Secure Boot do i5 já está desligado, a imagem NixOS não tem custo extra.

Docker não reduz ruído (mesmo kernel e mesma CPU) e foi descartado para este fim ([`../next-steps.md`](../next-steps.md#por-que-não-docker-para-reduzir-ruído)).

## Controles

| Controle | Como é aplicado | Como é verificado |
|---|---|---|
| Hyper-Threading desligado | parâmetro de kernel `nosmt` | `smt/active = 0` |
| Turbo Boost desligado | serviço `benchmark-cpu-setup` no boot: `intel_pstate/no_turbo = 1`, `hwp_dynamic_boost = 0` | `no_turbo = 1` |
| Frequência fixa | governor `performance` e `scaling_min_freq = scaling_max_freq = base_frequency` (2,4 GHz no i5-1135G7) em todas as CPUs | min = max e governor `performance` em cada CPU; `scaling_cur_freq` da CPU fixada antes e depois de cada execução |
| Núcleo dedicado | `isolcpus=3 nohz_full=3 rcu_nocbs=3`; interrupções em `irqaffinity=0-2` | CPU fixada ∈ `/sys/devices/system/cpu/isolated` |
| Binding | `taskset -c 3` em cada execução de solver | comando gravado em `combined.log` |
| Sem virtualização | Linux nativo | flag `hypervisor` ausente em `/proc/cpuinfo` |
| Carga de fundo baixa | imagem mínima, sem desktop, montagem automática, documentação nem GC; espera até `loadavg` 1 min < 0,8 (máx. 120 s) antes de cada execução | `load_1m_before` e `load_wait_seconds` por execução |
| Temperatura | não controlada | maior sensor antes e depois de cada execução |
| Sem suspensão | tampa ignorada, alvos `sleep`/`suspend` desligados | — |

Com `BENCH_REQUIRE_CONTROLS=1` (padrão na imagem), o harness **recusa medir** se qualquer verificação falhar. Fora da imagem, os mesmos campos são registrados com o motivo da ausência, e a execução vale só como desenvolvimento.

## Registro

- `manifest.json`: `controls_required`, `controls_problems`, `controls_before` e `controls_after` (estado completo: CPUs online, SMT, turbo, governor, faixa de frequência por CPU, CPUs isoladas, `nohz_full`, temperaturas, linha de comando do kernel, carga), `pinned_cpu`, `max_load` e `prebuilt_solvers`.
- `results.csv`, por execução: `pinned_cpu`, `load_wait_seconds`, `load_1m_before`, `cpu_khz_before`, `cpu_khz_after`, `max_temp_c_before`, `max_temp_c_after`.

## Identidade da imagem

A imagem contém `/etc/benchmark/solvers.json` com o commit, os SHA-256 de `flake.nix` e `flake.lock` e os caminhos do store dos seis solvers e do GNU time. O harness só usa esses caminhos se os hashes forem iguais aos do checkout; caso contrário, recusa.

## Limitações

- O CPU pode reduzir a frequência por temperatura mesmo com min = max. Isso fica visível em `cpu_khz_after` e na temperatura, não é impedido.
- Os valores padrão (`isolatedCpu = 3`, `housekeepingCpus = "0-2"`) assumem 4 núcleos físicos; outra máquina precisa ajustar `benchmark.*` em `nixos/benchmark-iso.nix`.
- `scaling_cur_freq` é uma amostra pontual, não a média durante a execução.
- A imagem ainda não foi iniciada no i5. Este documento descreve o que ela configura; a confirmação vem da saída de `machine_controls.py` no primeiro boot.

## Verificação feita

- `tests/test_machine_controls.py`: com `/sys` e `/proc` simulados, uma máquina controlada passa, e uma não controlada gera uma mensagem para cada controle; `(null)` em `nohz_full` é aceito.
- No WSL: com `BENCH_REQUIRE_CONTROLS=1`, o harness recusou (código 2) listando hypervisor, SMT, turbo e cpufreq; no modo de desenvolvimento, executou 18/18 com `taskset -c 1` no comando e os campos de controle preenchidos.
- Com `flake.nix` alterado, o modo de imagem recusou executar.
- `nix build .#benchmark-iso` gerou uma imagem de 1,5 GB com os seis solvers (GLPK 5.0 `zvy2kvax…`), o GNU time e os parâmetros `nosmt isolcpus=3 nohz_full=3 rcu_nocbs=3 irqaffinity=0-2`, kernel 6.18.60.
