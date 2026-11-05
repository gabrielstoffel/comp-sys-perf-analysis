# Etapa 2 — decisão de ambiente: Nix sem Docker no caminho de medição

## Decisão

Usar **Nix para fixar e construir as versões dos solvers e suas dependências**, e executar os binários diretamente no sistema hospedeiro usado para as medições. Docker não fará parte do caminho de build ou execução do benchmark nesta etapa.

Docker Desktop pode permanecer instalado para outros usos. O projeto não precisa construir nem executar uma imagem de container para este estudo.

## Motivo

- O objetivo é comparar builds versionados de HiGHS, CBC e GLPK em uma única máquina. Nix já pode declarar as dependências e versões de build e registrar as revisões de `nixpkgs` em `flake.lock`.
- A imagem Docker proposta na Etapa 1 seria empacotada a partir do ambiente Nix e executada pelo Docker. Isso é tecnicamente coerente quando precisamos distribuir um runtime fechado ou executar em hosts diferentes, mas, para o piloto local, a segunda camada ainda não tem um requisito próprio identificado.
- A especificação da disciplina pede descrição do ambiente, resultados preliminares e dificuldades; ela não obriga Docker nem Nix. Docker + Nix era uma escolha da proposta inicial, que esta etapa pode rever e justificar.
- O professor questionou a necessidade de combinar as ferramentas. A decisão responde a esse feedback e mantém uma fonte declarativa para os inputs de software.

## O que será fixado e registrado

- `flake.nix` e `flake.lock` versionados, com fontes/revisões explícitas para cada solver e dependências.
- Versão do Nix, revisões `nixpkgs`, hashes/commits de fontes e opções de build.
- Caminhos/identificadores dos outputs Nix para cada solver-versão e suas versões verificadas.
- Sistema operacional, kernel, arquitetura, CPU e condições do host; Nix não fixa kernel, microcódigo, frequência nem topologia física.
- Comando executado, variáveis relevantes, afinidade, limites e logs de cada execução.

Não haverá digest de imagem de benchmark, pois o solver será executado nativamente. A identidade do ambiente de software será registrada por `flake.lock`, derivação/output Nix e informações de build.

## Limites e validação

- Esta escolha reduz camadas e facilita distinguir dependências de software do ambiente de execução, mas não torna o host físico determinístico nem elimina variabilidade.
- A viabilidade de Nix deve ser testada para cada release. Releases ausentes em uma revisão de `nixpkgs` poderão exigir derivação própria, com fonte e hash fixos; qualquer substituição deve ser registrada.
- O piloto deve confirmar que versões antigas compilam sob Nix/WSL e que executar os binários nativamente produz o mesmo status e objetivo que a verificação anterior do GLPK 5.0.
- A proposta da Etapa 1 permanece como registro do desenho originalmente submetido. A mudança será explicada na Etapa 2 como refinamento motivado pelo feedback do professor e pela avaliação do custo/benefício das camadas.

## Reprodutibilidade: o que fica garantido e como conferir

Nix ajuda a reconstruir o **ambiente de software**; não fixa o host físico nem garante medidas de desempenho idênticas. É preciso separar dois objetivos:

1. **Reconstruir os binários:** o `flake.lock` fixa a fonte Nixpkgs; cada solver adicional deve fixar também a versão/tag ou commit upstream, hash do arquivo-fonte, patches, dependências e opções de compilação. Builds não podem depender dos pacotes instalados no perfil ou de referências flutuantes.
2. **Repetir as medições:** preservar o commit do projeto, instâncias e hashes, script/harness, linha de comando, opções, seeds, threads, ordem, repetições e logs brutos. Registrar também host e condições que Nix não controla: versão do Windows/WSL, kernel, Ubuntu, CPU, memória disponível, política/frequência, afinidade e carga concorrente.

Antes da coleta comparativa, a verificação deverá incluir:

- construir todos os alvos a partir de um checkout limpo, usando apenas `flake.nix`/`flake.lock`, e confirmar as versões dos executáveis;
- quando viável, usar `nix build --rebuild` para reconstruir um output já existente e comparar o resultado binário com o output armazenado;
- executar um smoke test para todas as versões com os mesmos MPS, validar status e objetivo, e guardar logs;
- repetir execuções e aleatorizar a ordem; reportar dispersão e distinguir variação de runtime de diferenças de build.

O preparo do ambiente fica separado dos testes. Execute [`../scripts/prepare_solvers.py`](../scripts/prepare_solvers.py) para construir e verificar as seis versões selecionadas. O comando usa os atributos versionados do flake e o lock existente sem atualizá-lo; Nix reutiliza outputs em cache, e links ignorados em `.nix-roots/` mantêm os binários como raízes contra coleta de lixo. O manifesto e os logs por alvo ficam em `data/runs/prepare-solvers-*`. Para preparar uma segunda máquina, clone/atualize o mesmo commit (incluindo `flake.lock`) e rode o mesmo comando; o primeiro preparo pode baixar fontes e dependências e compilar os outputs naquela máquina. `--offline` pode ser usado depois que todos os inputs e dependências estejam disponíveis localmente. `--rebuild` solicita reconstrução explícita e deve ser usado apenas para uma verificação de build, não para cada bateria de desempenho.

> Atualização de 2026-11-05: o harness foi revisto (status e objetivo lidos dos arquivos de solução, verificação da solução, GNU time para RSS/CPU, limite dual, gap, nós, seeds e `Highs.log` por execução). A descrição atual e as variáveis de ambiente estão em [`../specs/features/001-harness-metrics.md`](../specs/features/001-harness-metrics.md) e no cabeçalho de [`../scripts/smoke_test_solvers.py`](../scripts/smoke_test_solvers.py). Os comandos atuais (`nix run .#prepare-solvers`, `nix run .#smoke-test`) estão em [`../specs/run-smoke-test.md`](../specs/run-smoke-test.md); os comandos `python3 scripts/...` abaixo usam o Python do sistema e continuam funcionando, mas não fixam o interpretador.

O ponto de entrada exploratório é [`../scripts/smoke_test_solvers.py`](../scripts/smoke_test_solvers.py): ele executa uma vez cada combinação versão × instância em ordem aleatória reproduzível e salva `manifest.json`, `results.csv`, resumo e logs brutos em um novo diretório `data/runs/smoke-*`. Ao pedir os mesmos atributos Nix, builds já preparados são reutilizados do store; não há recompilação em cada repetição de solver. Mostra progresso com timestamps e registra logs por etapa. Exemplo: `python3 -u scripts/smoke_test_solvers.py`. `SMOKE_TIME_LIMIT_SECONDS` e `SMOKE_SEED` permitem configurar o limite exploratório e a semente. `SMOKE_OFFLINE=1` pede ao Nix para não usar rede nem substituters, então só funciona se fontes e dependências necessárias já estiverem disponíveis localmente. Este resultado serve para viabilidade e leitura de dados; não é protocolo comparativo final.

Para deixar rodando após fechar o terminal, usar `nohup` com stdout/stderr redirecionados para um log persistente. Fechar o terminal não mantém o WSL ativo se ele for explicitamente encerrado; suspensão do Windows pausa a execução, e `wsl --shutdown` a encerra.

```sh
run_log="data/runs/smoke-launch-$(date +%Y%m%dT%H%M%S).log"
nohup env XDG_CACHE_HOME="$HOME/.cache/nix-codex" python3 -u scripts/smoke_test_solvers.py >"$run_log" 2>&1 </dev/null &
echo $! > /tmp/solver-smoke.pid
echo "$run_log" > /tmp/solver-smoke.log-path
```

Verificar com `ps -p "$(cat /tmp/solver-smoke.pid)" -o pid,etime,cmd` e acompanhar com `tail -f "$(cat /tmp/solver-smoke.log-path)"`. O log principal informa etapa e heartbeat; os logs `build/*.log` no diretório `smoke-*` guardam a saída detalhada do Nix.

Isso dá evidência de reconstrução e repetição no mesmo ambiente. Reexecutar em outro computador é uma replicação com configuração e hardware diferentes; deve-se registrar essas diferenças e não exigir tempos idênticos. Até os cinco releases restantes terem derivations fixas e passarem por essas verificações, a reprodutibilidade da matriz completa ainda não está demonstrada.

## Descoberta de versões e revisões Nixpkgs

Em 2026-11-05, o usuário verificou os executáveis já disponíveis no perfil:

| Solver | Versão já no perfil | Ano de lançamento | Alvo recente escolhido | Ano | Estado |
|---|---:|---:|---:|---:|---|
| GLPK | 5.0 | 2020 | 5.0 | 2020 | corresponde; ainda falta 4.60 (2016) |
| CBC | 2.10.12 | 2024 | 2.10.13 | 2026 | baseline próximo, mas não é o alvo; ainda falta 2.9.10 (2019) |
| HiGHS | 1.14.0 | 2026 | 1.15.1 | 2026 | baseline próximo, mas não é o alvo; ainda falta 1.2.2 (2022) |

Fontes primárias para datas/versões: [arquivo GNU GLPK](https://ftp.gnu.org/gnu/glpk/), [release CBC 2.10.12 no Zenodo](https://doi.org/10.5281/zenodo.13347261), [release CBC 2.10.13 no GitHub](https://github.com/coin-or/Cbc/releases), [releases HiGHS](https://github.com/ERGO-Code/HiGHS/releases) e [anúncio upstream dos binários HiGHS 1.2.2](https://github.com/ERGO-Code/HiGHS/issues/746).

### Proveniência do perfil atual

O inventário de `nix profile list` feito em 2026-11-05 identificou os três pacotes no mesmo snapshot:

| Campo | Valor |
|---|---|
| Flake original | `flake:nixpkgs` |
| Flake travado | `https://releases.nixos.org/nixpkgs/nixpkgs-26.11pre1108269.13e53762c5af/nixexprs.tar.zst` |
| Revisão Nixpkgs | `13e53762c5af` (snapshot `26.11pre1108269`) |
| NAR hash | `sha256-ey4jOibbc003QnvG+D7j8S5w2m33vf0S800hWUMoDOI=` |
| Plataforma | `x86_64-linux` |

| Pacote | Atributo | Output no store |
|---|---|---|
| CBC 2.10.12 | `legacyPackages.x86_64-linux.cbc` | `/nix/store/5icddp7bi0ylhv0nd8ffxszss0szizqp-cbc-2.10.12` |
| GLPK 5.0 | `legacyPackages.x86_64-linux.glpk` | `/nix/store/58bsn553xgvqhmgvy7zhmdjk4w53sl7p-glpk-5.0` |
| HiGHS 1.14.0 | `legacyPackages.x86_64-linux.highs` | `/nix/store/b1ws5a7x8ly8br0572r7x30wcdpqlf1n-highs-1.14.0` |

O NAR hash é o valor de integridade apresentado pelo URL travado; o hash também aparece percent-encoded no URL que o perfil imprimiu. O arquivo [`../flake.lock`](../flake.lock) trava essa fonte pelo NAR hash, revisão completa `13e53762c5afaf384d4614e94527a9ccfafe41d0` e `lastModified` `1793795574`, metadados reportados pelo build no WSL. O primeiro `flake lock` havia gravado `315532800` (1980-01-01), um valor placeholder que causou incompatibilidade de metadados mesmo com o mesmo NAR hash; o lock foi corrigido com os valores de revisão e data retornados pelo próprio Nix.

**Por que os seis alvos:** dois releases por solver dão uma comparação histórica entre um ponto antigo e um recente sem tornar a Etapa 2 uma varredura de todo o histórico. Os anos mostram a janela de cada par (HiGHS 2022–2026, CBC 2019–2026, GLPK 2016–2020). Como as janelas diferem e os solvers são projetos distintos, a análise de evolução será principalmente dentro de cada solver; não inferir tendência contínua a partir de apenas dois pontos. As versões encontradas no perfil são um baseline de instalação, não substitutos silenciosos dos alvos definidos em [`01-escopo.md`](01-escopo.md).

Na primeira tentativa, `nix profile list` foi chamado sem habilitar `nix-command` e falhou. A chamada corrigida com `nix --extra-experimental-features 'nix-command flakes' profile list` revelou a proveniência acima.

O inventário atual comprova as versões dos executáveis e a origem travada no perfil, mas não fornece os cinco alvos ainda não cobertos pelo baseline. A consulta via `nixpkgs-multiverse` foi abandonada após a construção da base local terminar com código 137; não será repetida.

O baseline está declarado no `flake.nix`, travado no lock e foi construído com outputs coincidentes aos do perfil. Ainda falta obter os cinco alvos de versão não cobertos pelo baseline (`GLPK 4.60`, `CBC 2.9.10` e `2.10.13`, `HiGHS 1.2.2` e `1.15.1`) com receitas Nixpkgs ou derivations próprias e fontes/hashes fixos. A mera disponibilidade de um pacote ou fonte não prova que um build funcionou.

### Flake do projeto

> Atualização de 2026-11-05: o `devShell` descrito abaixo foi substituído por um ambiente só com ferramentas de harness e análise, sem solvers no `PATH`; o `nixpkgs` passou a ser fixado por `github:NixOS/nixpkgs/<rev>` (mesma revisão); e o GLPK 5.0 perdeu os patches do nixpkgs. Ver [`../specs/features/006-analysis-env.md`](../specs/features/006-analysis-env.md), [`../specs/decisions/001-nixpkgs-pin.md`](../specs/decisions/001-nixpkgs-pin.md) e [`../specs/fixes/007-patch-rule.md`](../specs/fixes/007-patch-rule.md).

Foi criado [`../flake.nix`](../flake.nix) com o mesmo tarball Nixpkgs e NAR hash apresentados pelo perfil. Ele expõe os pacotes já instalados como `glpk-5_0`, `cbc-2_10_12` e `highs-1_14_0`, com verificações de versão na avaliação, além de um `devShell` com esses executáveis. Também declara os cinco releases restantes usando fontes upstream versionadas como inputs não-flake; fontes e hashes ficam fixados em `flake.lock`, que o preparo e o smoke test consomem sem atualizá-lo. Os nomes dos pacotes indicam versões verificadas, não aliases dos alvos diferentes.

O lock inicial foi gerado no Ubuntu/WSL. O primeiro build revelou incompatibilidade de metadados (`lastModified`) entre o lock e os dados do tarball; o lock foi atualizado com a revisão e timestamp que o Nix reportou, preservando o mesmo NAR hash. Em seguida, o build baseline foi concluído no WSL e os três outputs coincidiram exatamente com os caminhos do perfil já registrados:

```sh
nix --extra-experimental-features 'nix-command flakes' build --no-link --print-out-paths \
  .#glpk-5_0 .#cbc-2_10_12 .#highs-1_14_0
```

Resultados verificados em 2026-11-05:

| Pacote | Output produzido | Comparação com o perfil |
|---|---|---|
| GLPK 5.0 | `/nix/store/58bsn553xgvqhmgvy7zhmdjk4w53sl7p-glpk-5.0` | Coincide |
| CBC 2.10.12 | `/nix/store/5icddp7bi0ylhv0nd8ffxszss0szizqp-cbc-2.10.12` | Coincide |
| HiGHS 1.14.0 | `/nix/store/b1ws5a7x8ly8br0572r7x30wcdpqlf1n-highs-1.14.0` | Coincide |

Em seguida, acrescentaremos os outros cinco builds-alvo usando receitas/fontes e hashes fixos, preservando um Nixpkgs base comum quando as dependências permitirem.

## Próximas ações

1. [x] Instalar Nix multiusuário e confirmar Nix 2.35.4, daemon ativo segundo o usuário e avaliação básica de expressão.
2. [x] Registrar `nix profile list` com as referências travadas e o estado atual dos três binários.
3. [x] Criar `flake.nix` para o baseline, fixado ao snapshot e ao NAR hash observados no perfil.
4. [x] Gerar `flake.lock` com o tarball e NAR hash observados e confirmar que os três outputs baseline reproduzem os store paths registrados.
5. [ ] Obter os outros cinco builds-alvo via receitas/revisões Nixpkgs ou derivations próprias com fontes e hashes fixos.
6. [ ] Conferir as seis versões construídas com os respectivos comandos `--version` e realizar smoke tests antes das medições.
7. [ ] Atualizar esta decisão se alguma versão exigir método alternativo de build.
