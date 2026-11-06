# Etapa 2 — piloto de viabilidade

## Objetivo e alcance

Validar primeiro o caminho dados OR-Library → conversão para MPS → solver, e encontrar impedimentos antes da comparação solver × versão. O piloto abaixo cobre somente GLPK 5.0 em WSL2. São execuções exploratórias únicas, não uma comparação de versões nem estimativas estáveis de desempenho.

## Ambiente observado

Inventário do ambiente usado pela ferramenta de execução em 2026-11-04:

| Item | Observação |
|---|---|
| Sistema | Linux x86_64 sob WSL2; kernel `5.15.167.4-microsoft-standard-WSL2`, Ubuntu 24.04.2 |
| CPU visível | Intel Core i5-1135G7, 4 cores e 8 CPUs lógicas visíveis ao WSL |
| Nix | User reports the multi-user daemon active. Nix 2.35.4 is available in the project shell; `nix eval --extra-experimental-features 'nix-command flakes' --expr '1 + 1'` returned `2`. The systemd bus is inaccessible from this tool's restricted shell, so daemon status is based on the user's interactive confirmation. |
| Containers | Docker Desktop Engine 29.8.0 responde a `sudo docker version` no Ubuntu interativo. `/var/run/docker.sock` tem dono `root:root`, modo `660`, e não existe grupo `docker`; comandos sem `sudo` recebem `permission denied`. A integração existe, mas foi confirmada apenas com acesso root. |
| Solvers | `glpsol` versão 5.0 disponível; HiGHS e CBC não encontrados no `PATH` |
| SciPy | Não instalado |
| Rede | O download falhou inicialmente por DNS. Depois da configuração de WSL, o usuário confirmou que a resolução e HTTP 200 funcionavam no terminal Ubuntu interativo; os três dados foram baixados e verificados no projeto. |

Frequência fixa, desativação de hyper-threading e pinning não foram confirmados. O WSL2 expõe um ambiente virtualizado; não presumir controle exclusivo sobre frequência ou topologia física.

## Dados e conversão

Os arquivos originais estão em [`../data/raw/orlib/`](../data/raw/orlib/) e os SHA-256 em [`../data/raw/orlib/SHA256SUMS`](../data/raw/orlib/SHA256SUMS). As dimensões conferidas são `scp41` 200×1.000, `scpa1` 300×3.000 e `scpnre1` 500×5.000.

O script [`../scripts/orlib_scp_to_mps.py`](../scripts/orlib_scp_to_mps.py) converte o formato texto OR-Library para MPS livre. Uma verificação independente leu os incumbents de GLPK e conferiu, contra os arquivos originais, que todas as linhas estão cobertas e que o custo recalculado coincide com o objetivo reportado.

Durante a primeira execução, GLPK rejeitou o MPS por causa da formatação das linhas `COLUMNS`. O conversor foi corrigido para emitir registros MPS recuados; após isso, todos os três arquivos foram lidos e os resultados passaram na conferência de viabilidade e objetivo. Os MPS gerados ficaram em `data/processed/orlib-mps/` até o commit `a5f46bb`; desde então são construídos pelo pacote Nix `.#instances`, com os mesmos bytes ([`features/001-instances-pipeline.md`](features/001-instances-pipeline.md)).

## Resultados GLPK 5.0

Cada instância foi executada uma vez, em ordem `scp41`, `scpa1`, `scpnre1`, com limite nativo exploratório `--tmlim 60`. O limite de 60 segundos é apenas um guarda do piloto, não o protocolo final.

| Instância | Estado GLPK | Objetivo/limite | Parede | RSS máximo |
|---|---|---:|---:|---:|
| `scp41` | `INTEGER OPTIMAL` | objetivo 429 | 0,02 s | 4.936 KiB |
| `scpa1` | `INTEGER OPTIMAL` | objetivo 253 | 6,27 s | 9.972 KiB |
| `scpnre1` | `INTEGER NON-OPTIMAL`; limite de tempo | incumbent 34; limite dual 22; gap GLPK 35,3% | 61,57 s | 47.152 KiB |

Os objetivos 429 e 253 coincidem com valores ótimos publicados para `scp41` e `scpa1`. Para `scpnre1`, o objetivo 34 é uma solução viável, não uma prova de ótimo; a referência da OR-Library para esta família é heurística.

Logs, soluções, tempos, RSS, códigos de saída e versão estão preservados em `data/runs/pilot-glpk-5.0/` (removido; ver commit `017717e`). GLPK retornou código de processo zero mesmo no caso não ótimo, então a classificação deve analisar também status e log, não só o exit code.

### Implicação para limites de tempo

O comando GLPK `--tmlim 60` terminou com 61,57 segundos medidos pelo processo externo (GLPK informou 61,4 s). Portanto, o limite nativo não é um limite rígido de parede. O harness comparativo deverá impor watchdog externo comum a todos os solvers e guardar separadamente o tempo medido, código de saída, razão de término e qualquer incumbent/limite disponível.

## Conclusão provisória

- O parser/conversor permite que GLPK 5.0 leia as três instâncias; duas terminaram com valores ótimos publicados corretos.
- `scpnre1` é significativamente mais difícil para este build de GLPK dentro do orçamento exploratório: houve incumbent e limite, sem prova de ótimo. Isso justifica mantê-lo como caso de maior escala no piloto, mas não prova uma ordem geral de dificuldade.
- Não há ainda base para fixar o timeout final, número de repetições, política de seeds ou agregação de resultados.
- HiGHS, CBC e as outras versões candidatas ainda precisam ser disponibilizados e verificados. O usuário confirmou que Docker Desktop Engine 29.8.0 responde a `sudo docker version`, mas o socket root-only torna comandos Docker dependentes de `sudo`. O desenho revisado não usará Docker no caminho de medição; a escolha está explicada em [`05-decisao-ambiente.md`](05-decisao-ambiente.md).
- Nix está ativo no terminal interativo do usuário. O inventário posterior do perfil mostrou GLPK 5.0, CBC 2.10.12 e HiGHS 1.14.0; o estado do `PATH` nesta tabela descreve o inventário anterior de 2026-11-04, não o estado atual.
- A primeira execução da matriz de versões marcou todos os casos como indisponíveis. Ela não habilitava `nix-command` no próprio script, embora o teste manual do usuário usasse essa feature; o resultado não é evidência de ausência dos pacotes. O script agora habilita a feature e exibe erros detalhados; a consulta precisa ser repetida.
- A consulta alternativa via `nixpkgs-multiverse` foi abandonada depois que a construção da base local terminou com código 137 (processo morto por pressão de recursos). Não produziu resultado sobre as versões dos solvers; o ocorrido e a rota de substituição estão registrados em [`05-decisao-ambiente.md`](05-decisao-ambiente.md).
- Os binários atuais do perfil não completam os seis alvos do escopo: GLPK 5.0 corresponde ao endpoint recente, CBC 2.10.12 difere do alvo 2.10.13 e HiGHS 1.14.0 difere do alvo 1.15.1. Os endpoints antigos ainda precisam de builds dedicados.

## Atualização de 2026-11-05

As ações 1–3 abaixo foram concluídas: os seis builds existem após as correções registradas em [`../specs/README.md`](../specs/README.md). A ação 4 (smoke test) tem o harness corrigido e comandos em [`../specs/run-smoke-test.md`](../specs/run-smoke-test.md); falta executá-la na máquina da campanha. As correções foram feitas em outra máquina (i7-1355U), não no i5-1135G7 descrito na tabela de ambiente acima ([`../specs/fixes/006-nix-sem-root.md`](../specs/fixes/006-nix-sem-root.md)).

## Próximas ações (registro original)

1. Registrar as referências travadas dos três itens do perfil: `nix --extra-experimental-features 'nix-command flakes' profile list`.
2. Obter os releases ausentes em derivações Nix específicas, com fontes e hashes fixos, e criar o `flake.lock` do projeto.
3. Disponibilizar builds rastreáveis dos seis alvos e registrar versões verificadas, fontes, revisões e dependências.
4. Rodar uma primeira instância em cada versão, validar estados, objetivos, logs e métricas antes de planejar repetições.
5. Após observar custo e variabilidade nas versões, definir o watchdog, número de repetições e demais limites antes da comparação final.
