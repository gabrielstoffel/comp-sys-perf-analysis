# Registros de execução

Cada subdiretório é o registro bruto de uma execução, gravado pelo próprio script que a fez. Regras:

- **Nunca editar** um registro. Correções de dados são feitas por script em outra camada, com o registro original preservado.
- Apagar um registro só por decisão explícita, com `git rm` e uma linha na tabela de removidos abaixo apontando o commit onde ele ainda existe. Recuperar com `git checkout <commit> -- data/runs/<registro>`.
- Registros que deixaram de valer para algum fim são **marcados aqui como substituídos**, com o motivo. Eles continuam sendo evidência do histórico (correções em [`../../specs/fixes/`](../../specs/fixes/), critério DIFF).
- Execuções descartáveis (testes do instrumento com saída em `/tmp`) não entram aqui.

Para que cada execução **serve** e **não serve**:

| Registro | Data | Máquina | Commit | Resultado | Serve para | Não serve para |
|---|---|---|---|---|---|---|
| [`smoke-20261105T135802-0300/`](smoke-20261105T135802-0300/summary.md) | 2026-11-05 13:58 | i5-1135G7, WSL2 | `1686b13` | 18/18, árvore limpa | conferência do pipeline com os seis builds finais (GLPK 5.0 `zvy2kvax…`) | **substituído** para tempos pelo registro de 18:13: sem plano de energia nem leituras do Windows (turbo provavelmente ligado) |
| [`smoke-20261105T181337-0300/`](smoke-20261105T181337-0300/summary.md) | 2026-11-05 18:13 | i5-1135G7, WSL2 | `017717e` | 18/18, árvore limpa, plano `solver-benchmark` ativo antes e depois, sem problemas de controle | validação do instrumento com controles de ruído (F0); ambiente da campanha (DESC); desempenho máximo por núcleo 93–101 % em 311 amostras (turbo desligado) | resultados comparativos (uma execução por célula); rodou sem `BENCH_REQUIRE_HOST_CONTROLS=1`, mas `host_controls_problems` vazio |
| [`era-toolchain-20261105T210305-0300/`](era-toolchain-20261105T210305-0300/report.txt) | 2026-11-05 21:03 | i5-1135G7, WSL2 | `132c7cf` | 3/3 eras READY: GCC 5.4 (17.03), 7.4 (19.03) e 11.3 (22.05), com glibc e stdenv, baixáveis do cache.nixos.org; o dry-run só construiria a sonda | viabilidade de compilar as versões antigas com o compilador da época (decisão 004, pendente) | prova de que os solvers compilam com esses compiladores; disponibilidade futura do cache |

### Registros removidos

Removidos em 2026-11-05 por decisão do autor, para manter só o registro válido mais recente. Todos existem no commit `017717e`; os documentos em `specs/fixes/` citam esse commit onde usavam esses logs como evidência. As fixtures de `tests/fixtures/` são cópias e continuam no repositório.

| Registro | Data | Commit do harness | Resultado | Por que deixou de valer |
|---|---|---|---|---|
| `pilot-glpk-5.0/` | 2026-11-04 | antes do harness | GLPK 5.0 do perfil Nix, 3 instâncias, uma vez cada | GLPK não era o do flake; só o primeiro teste OR-Library → MPS → solver |
| `smoke-20261105T011440-0300/` | 2026-11-05 01:14 | — | parou na criação do `flake.lock` | sem execuções |
| `smoke-20261105T012213-0300/` e `smoke-launch-20261105T012213.log` | 2026-11-05 01:22 | `9a73bd7` | 9/18 | três builds falharam, HiGHS 1.15.1 mal classificado; evidência das correções 001–005 e origem das fixtures |
| `prepare-solvers-20261105T105146-0300/` | 2026-11-05 10:51 | `88a691b` | seis builds prontos | GLPK 5.0 ainda com patches (`58bsn553…`) |
| `smoke-20261105T110058-0300/` | 2026-11-05 11:00 | `88a691b` | 18/18 | GLPK 5.0 com patches (antes da correção 007); sem controles de ruído |

Próxima execução esperada: builds com compilador de época (se adotados) e o piloto de variabilidade com `BENCH_REQUIRE_HOST_CONTROLS=1` ([`../../specs/next-steps.md`](../../specs/next-steps.md)).

Ao acrescentar um registro, acrescente uma linha a esta tabela no mesmo commit.
