# Registros de execução

Cada subdiretório é o registro bruto de uma execução, gravado pelo próprio script que a fez. Regras:

- **Nunca editar nem apagar** um registro. Correções de dados são feitas por script em outra camada, com o registro original preservado.
- Registros que deixaram de valer para algum fim são **marcados aqui como substituídos**, com o motivo. Eles continuam sendo evidência do histórico (correções em [`../../specs/fixes/`](../../specs/fixes/), critério DIFF).
- Execuções descartáveis (testes do instrumento com saída em `/tmp`) não entram aqui.

Para que cada execução **serve** e **não serve**:

| Registro | Data | Máquina | Commit | Resultado | Serve para | Não serve para |
|---|---|---|---|---|---|---|
| [`pilot-glpk-5.0/`](pilot-glpk-5.0/README.md) | 2026-11-04 | i5-1135G7, WSL2 | antes do harness | GLPK 5.0 do perfil Nix, 3 instâncias, uma vez cada | primeiro teste do caminho OR-Library → MPS → solver; conferência manual de soluções | comparações; o GLPK não era o do flake |
| [`smoke-20261105T011440-0300/`](smoke-20261105T011440-0300/) | 2026-11-05 01:14 | i5-1135G7, WSL2 | — | parou na criação do `flake.lock` (só o log do lock) | registro da primeira geração do lock | nada mais |
| [`smoke-20261105T012213-0300/`](smoke-20261105T012213-0300/summary.md) e [`smoke-launch-20261105T012213.log`](smoke-launch-20261105T012213.log) | 2026-11-05 01:22 | i5-1135G7, WSL2 | `9a73bd7` | 9/18: três builds falharam e HiGHS 1.15.1 foi mal classificado | evidência das correções 001–005; origem das fixtures em `tests/fixtures/` | **substituído**: tempos e status de HiGHS 1.15.1 errados; harness antigo |
| [`prepare-solvers-20261105T105146-0300/`](prepare-solvers-20261105T105146-0300/manifest.json) | 2026-11-05 10:51 | i5-1135G7, WSL2 | `88a691b` | seis builds prontos, versões conferidas | prova de que os caminhos do store são os mesmos em outra máquina | GLPK 5.0 ainda com patches (`58bsn553…`) |
| [`smoke-20261105T110058-0300/`](smoke-20261105T110058-0300/summary.md) | 2026-11-05 11:00 | i5-1135G7, WSL2 | `88a691b` | 18/18 | primeiro smoke completo; mesmos binários construídos em outra máquina | **substituído** para GLPK 5.0 (build com patches, antes da correção 007); sem controles de ruído; carga 2,60 no início |
| [`smoke-20261105T135802-0300/`](smoke-20261105T135802-0300/summary.md) | 2026-11-05 13:58 | i5-1135G7, WSL2 | `1686b13` | 18/18, árvore limpa | conferência do pipeline com os seis builds finais (GLPK 5.0 `zvy2kvax…`) | tempos: sem plano de energia nem leituras do Windows (turbo provavelmente ligado) |

Próxima execução esperada: smoke test no i5 com o plano `solver-benchmark` ativo e `BENCH_REQUIRE_HOST_CONTROLS=1` ([`../../specs/next-steps.md`](../../specs/next-steps.md)). Será a primeira com controles de ruído registrados.

Ao acrescentar um registro, acrescente uma linha a esta tabela no mesmo commit.
