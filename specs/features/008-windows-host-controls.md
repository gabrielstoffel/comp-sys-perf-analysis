# Funcionalidade 008 — controles e leituras do Windows a partir do WSL2

**Data:** 2026-11-05 · **Estado:** implementado; conferido na máquina de desenvolvimento, falta conferir no i5 · **Arquivos:** `scripts/windows_host.py`, `scripts/windows-power-plan.sh`, `scripts/smoke_test_solvers.py`

## Motivação

O Linux do WSL2 não vê nem controla frequência, turbo ou temperatura ([`../decisions/003-metricas-indisponiveis-wsl.md`](../decisions/003-metricas-indisponiveis-wsl.md)). O Windows vê o hardware real, e o WSL pode executar programas do Windows (`powercfg.exe`, `powershell.exe`). Com isso o harness consegue aplicar o controle mais importante da disciplina para cargas limitadas por CPU, **turbo desligado com frequência no nominal**, e **registrar automaticamente** o desempenho real do processador durante cada execução ([`../../aulas/14-boas-praticas-hpc-capitulo.md`](../../aulas/14-boas-praticas-hpc-capitulo.md): "frequência/governor podem mudar durante a execução").

## Plano de energia `solver-benchmark`

[`../../scripts/windows-power-plan.sh`](../../scripts/windows-power-plan.sh) cria (de forma idempotente, com GUID fixo `7d3a1b5e-…-50b7e2c0a001`) uma cópia do plano Equilibrado com, na tomada e na bateria:

| Configuração (`powercfg` alias) | Valor | Efeito |
|---|---|---|
| Estado máximo do processador (`PROCTHROTTLEMAX`, e `PROCTHROTTLEMAX1` para núcleos de eficiência) | 99 % | desliga o Turbo Boost nos Intel |
| Estado mínimo do processador (`PROCTHROTTLEMIN`, `PROCTHROTTLEMIN1`) | 100 % | sem redução abaixo do nominal |
| Modo de aumento de desempenho (`PERFBOOSTMODE`) | 0, desabilitado | sem boost |
| Suspender após (`STANDBYIDLE`) | nunca | a campanha não é interrompida |

```sh
scripts/windows-power-plan.sh activate   # cria/atualiza, guarda o plano atual, ativa
scripts/windows-power-plan.sh status     # o que o harness vai conferir
scripts/windows-power-plan.sh restore    # volta ao plano anterior
```

Não precisa de administrador: só altera planos de energia do usuário (testado no Windows 11 Pro build 26300). Nada mais no Windows é modificado. `restore` volta ao plano salvo em `~/.local/state/solver-benchmark/previous-power-plan`.

## Comportamento do harness

- **Antes da campanha:** lê o plano ativo e os valores de `PROCTHROTTLEMAX`, `PROCTHROTTLEMIN` e `PERFBOOSTMODE` (`powercfg /qh`), mais, via WMI, desempenho atual, frequência nominal, CPU, se está na tomada (`Win32_Battery.BatteryStatus = 2`) e a versão do Windows. Tudo vai para `environment.txt` (seção `windows_host`) e `manifest.json` (`host_windows_before`, `host_windows_after`, `host_controls_problems`).
- **Verificação:** fora do plano `solver-benchmark`, com algum valor diferente do esperado ou na bateria, a execução é marcada como desenvolvimento e o log lista o motivo. Com `BENCH_REQUIRE_HOST_CONTROLS=1`, o harness **recusa** executar (código 2).
- **Durante a campanha:** um processo PowerShell grava uma amostra por segundo em `host_samples.csv`: horário (ms Unix), desempenho total, maior desempenho entre as CPUs lógicas e frequência nominal, da classe WMI `Win32_PerfFormattedData_Counters_ProcessorInformation` (`PercentProcessorPerformance`, em % do nominal; acima de 100 indica turbo). `BENCH_HOST_SAMPLER=0` desliga.
- **Por execução** (`results.csv`): `started_epoch_ms`, `ended_epoch_ms`, `load_1m_before`, e o resumo das amostras dentro da janela da execução: `host_samples`, `host_max_cpu_perf_pct_max`, `host_total_perf_pct_mean`. Com o plano ativo, uma execução com pico acima de 110 % recebe anotação ("turbo?") e falha na verificação. `summary.md` mostra a coluna "Host perf max (%)".

Os contadores são lidos pela classe WMI, e não por `typeperf`/`Get-Counter`, porque os nomes dos contadores são traduzidos: em Windows pt-BR, `typeperf "\Processor Information(_Total)\% Processor Performance"` falha com "nenhum contador válido". Os nomes das classes WMI não são traduzidos. A saída do `powercfg` é traduzida e usa a página de código cp850; o parser usa só os campos hexadecimais (os dois últimos `0x…` são os índices AC e DC), que independem do idioma.

## Verificação na máquina de desenvolvimento (i7-1355U, 2026-11-05)

Dois smoke tests descartáveis com limite de 5 s, saída em `/tmp`, não versionados:

| | Plano Equilibrado | Plano `solver-benchmark` |
|---|---|---|
| Pico por CPU durante `scpa1`/`scpnre1` (`host_max_cpu_perf_pct_max`) | 200–285 % | 98–104 % (segunda execução: 99–102 %, nenhuma anotação de turbo) |
| Média total durante a execução | 164–213 % | 95–97 % |
| CBC 2.10.13 em `scpa1` (parede) | 0,58 s | 1,55 s |

- O plano desliga o turbo de fato: o desempenho fica no nominal (1,7 GHz no i7-1355U) em vez de 2–2,8× acima dele.
- Sem o plano, o desempenho variou de 164 % a 213 % de uma execução para outra. Essa é uma fonte de ruído que antes não aparecia em nenhum registro.
- Leituras de até 104 % com o turbo desligado são oscilação do contador; por isso o limiar de anotação é 110 %.
- Com `BENCH_REQUIRE_HOST_CONTROLS=1` e o plano Equilibrado, o harness recusou executar listando os quatro motivos.
- `tests/test_windows_host.py` usa a saída real do `powercfg` em pt-BR como fixture e também uma no layout em inglês.

## Achado: o limite de tempo do CBC estoura mais com o turbo desligado

Com `-seconds 5` e o plano `solver-benchmark`, o CBC 2.9.10 parou em 13,8 s em `scpnre1`. O CBC 2.10.13 passou de 15 s e foi morto pelo watchdog (limite + 10 s), sem gravar solução nem a saída do GNU time. Numa segunda execução com o plano, os dois CBC passaram de 15 s e foram mortos. Com turbo, o mesmo caso parou em 5,1 s. Os outros casos que falharam nessas execuções (GLPK em `scpa1` sem provar ótimo) são efeito esperado do limite de teste de 5 s com o processador no nominal, não do harness. O CBC só confere o limite entre etapas de trabalho, e etapas mais lentas atrasam a parada. Decidir no piloto, com o limite real (60 s ou mais): aumentar a folga do watchdog, ou tratar o estouro como censura. O estouro deve ser registrado, não escondido.

## Limitações

- Amostragem de 1 s: execuções mais curtas que isso (como `scp41`, ~0,02 s) normalmente ficam sem amostra.
- "Maior desempenho entre as CPUs lógicas" é do Windows inteiro, não da CPU virtual em que o solver rodou; não há como associar vCPU a núcleo físico.
- O amostrador é um processo PowerShell consultando WMI a cada segundo: carga pequena, mas não nula, no hospedeiro. O efeito sobre os tempos deve ser medido no piloto (com e sem `BENCH_HOST_SAMPLER=0`).
- Temperatura continua indisponível: `MSAcpi_ThermalZoneTemperature` responde "Sem suporte" neste notebook.
- Pinning em núcleo físico, SMT e tempo tomado pelo hospedeiro continuam fora de controle ([`../decisions/003-metricas-indisponiveis-wsl.md`](../decisions/003-metricas-indisponiveis-wsl.md)).
