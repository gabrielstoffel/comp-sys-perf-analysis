# Decisão 003 — métricas de hardware indisponíveis no WSL2

**Data:** 2026-11-05 · **Estado:** adotada

## Contexto

No `environment.txt` dos smoke tests no WSL2, `cpufreq_governor` saiu vazio e `intel_no_turbo` como `(unavailable)`. A dúvida era se faltava instalar alguma ferramenta (`cpufrequtils`, `cpupower`, `lm-sensors`) ou se havia erro no harness.

## Diagnóstico

Nenhum dos dois. O kernel do WSL2 roda como convidado do Hyper-V, que não expõe ao Linux as interfaces de hardware dessas métricas. Evidência coletada em 2026-11-05 na máquina de desenvolvimento (i7-1355U, kernel `6.6.87.2-microsoft-standard-WSL2`); o `environment.txt` do i5 mostra os mesmos campos vazios.

| Métrica | Interface necessária no Linux | O que o WSL2 tem | Comando que mostra |
|---|---|---|---|
| Frequência, governor | driver `cpufreq`: `intel_pstate` (precisa de HWP) ou `acpi_cpufreq` (precisa de tabelas ACPI de P-state) | drivers compilados (`CONFIG_X86_INTEL_PSTATE=y`, `CONFIG_X86_ACPI_CPUFREQ=m`), mas a CPU virtual não anuncia `hwp` nem `est`; `cpu0/cpufreq` não existe; `cpufreq/` vazio | `zcat /proc/config.gz \| grep CPU_FREQ`; `grep -m1 flags /proc/cpuinfo`; `ls /sys/devices/system/cpu/cpu0/cpufreq` |
| Turbo | `intel_pstate/no_turbo` | diretório `intel_pstate` não existe | `ls /sys/devices/system/cpu/intel_pstate` |
| Frequência real | contadores APERF/MPERF | sem flag `aperfmperf`; `cpu MHz` = 2611,197 em todas as 12 CPUs, igual à calibração do TSC no `dmesg` | `grep "cpu MHz" /proc/cpuinfo \| sort \| uniq -c`; `dmesg \| grep tsc:` |
| Temperatura | `coretemp` (sensor da CPU + MSR) ou zonas térmicas ACPI | sem flag `dtherm`, sem `/dev/cpu/*/msr`, nenhuma `thermal_zone*` (só `cooling_device*`); hwmon só `AC1` e `BAT1` | `ls /sys/class/thermal`; `cat /sys/class/hwmon/*/name` |
| Contadores de hardware (ciclos, instruções) | PMU da CPU | sem flag `arch_perfmon`; `/sys/bus/event_source/devices/` só tem fontes de software | `ls /sys/bus/event_source/devices/` |
| SMT | topologia real | `smt/control = on`, irmãos `0-1`, mas são CPUs virtuais escaladas pelo Hyper-V | `cat /sys/devices/system/cpu/smt/control` |
| Tempo tomado pelo hospedeiro | `steal` informado pelo hipervisor | coluna `steal` de `/proc/stat` = 0 após 9 h | `head -1 /proc/stat` |

O `dmesg` confirma a causa: `Hypervisor detected: Microsoft Hyper-V`, `Booting paravirtualized kernel on Hyper-V`, relógio `hyperv_clocksource_tsc_page`.

Instalar ferramentas não resolve: `cpupower`, `cpufrequtils` e `lm-sensors` só leem o que os drivers expõem. Teste sugerido no i5 (exige `sudo`): `sudo modprobe acpi_cpufreq; sudo modprobe coretemp; sudo dmesg | tail`. Espera-se falha com "No such device"; não foi executado na máquina de desenvolvimento por falta de `sudo` sem senha.

## O que continua válido no WSL2

Tempo de parede (relógio monotônico), CPU de usuário e de sistema e pico de RSS (GNU time/`getrusage`, contabilidade do próprio kernel convidado), além de status, objetivo, limite, nós e verificação da solução. Ressalvas: o tempo de parede inclui qualquer tempo tomado pelo Windows (invisível, `steal` = 0), e a frequência em que o solver rodou não é visível do Linux.

## Decisão

- Tratar essas métricas como **indisponíveis no Linux do WSL2** e dizer isso no relatório, com esta evidência.
- Ler e controlar o que for possível **pelo Windows**, a partir do harness: plano de energia com turbo desligado e amostragem do desempenho real do processador ([`../features/008-windows-host-controls.md`](../features/008-windows-host-controls.md)).
- Continuam sem solução no WSL2: pinning em núcleo físico, controle de SMT, temperatura e tempo tomado pelo hospedeiro. A alternativa com Linux nativo está no branch `feature/benchmark-usb`, sem uso por enquanto.
