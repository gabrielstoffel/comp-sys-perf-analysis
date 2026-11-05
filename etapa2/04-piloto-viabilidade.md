# Etapa 2 — piloto de viabilidade (primeira verificação)

## Objetivo e limite desta verificação

Fiz uma verificação inicial para saber se o ambiente atual permite começar o piloto comparativo e se ao menos um solver consegue ler e resolver um MPS binário mínimo. Isto é apenas um **smoke test do ambiente**, não um resultado comparativo e não valida ainda as instâncias OR-Library, os seis builds planejados, os parsers finais ou a coleta de métricas.

## Ambiente observado

Verificação realizada em 2026-11-04 no ambiente de trabalho atual:

| Item | Observação |
|---|---|
| Sistema | Linux x86_64 sob WSL2; kernel reportado `5.15.167.4-microsoft-standard-WSL2` |
| CPU visível | Intel Core i5-1135G7, 4 cores e 8 CPUs lógicas visíveis ao WSL |
| Nix | Comando `nix` não encontrado |
| Container | Há CLIs Docker e Podman; não foi possível acessar um daemon Docker. O Podman falhou ao tentar ajustar permissões em `/run/user/1000/libpod`, que está somente para leitura neste ambiente |
| Solvers | `glpsol` disponível, versão 5.0. HiGHS e CBC não foram encontrados no `PATH` |
| Python | Disponível; SciPy não instalado |
| Acesso à OR-Library | Download direto via `curl` falhou por falha de resolução DNS (`Could not resolve host`) |

O inventário é deste ambiente, não necessariamente da máquina definitiva dos experimentos. Não foi confirmado controle de frequência, desativação de hyper-threading ou pinning. WSL2 também impede presumir que os recursos visíveis correspondam a controle exclusivo sobre a máquina física.

## Teste executado

Criei apenas em `/tmp` um MPS mínimo com duas variáveis binárias e uma restrição de cobertura. Executei `glpsol --freemps ... -o ...` com GLPK 5.0.

- Código de saída: `0`.
- Estado no relatório: `INTEGER OPTIMAL`.
- Objetivo: `1`, conforme esperado para o modelo mínimo.
- Artefatos temporários: `/tmp/scp-smoke.mps`, `/tmp/scp-smoke.log` e `/tmp/scp-smoke.out`.

Isso confirma somente que o GLPK 5.0 instalado aceita este MPS simples e reporta uma solução ótima. O MPS foi construído para este smoke test; não foi convertido de uma instância OR-Library.

## Resultado do piloto até aqui

O caminho end-to-end pretendido não pode ser testado neste ambiente agora: faltam HiGHS/CBC e Nix, não há runtime de container funcional e o arquivo público não pôde ser obtido por linha de comando. Assim, não há base para fixar limite de tempo, repetições, comparar métricas ou afirmar compatibilidade de MPS e semântica entre os três projetos.

## Próximas ações para destravar

1. Obter os três arquivos OR-Library por canal acessível, preservando originais, URLs e hashes; confirmar se a resolução DNS/acesso de rede estará disponível no ambiente de execução.
2. Escolher/viabilizar o ambiente de execução da pesquisa. Preferir uma máquina Linux nativa ou infraestrutura de laboratório com acesso controlável; registrar as limitações se o trabalho permanecer em WSL2. Configurar Docker/Nix apenas se forem compatíveis com o ambiente autorizado/disponível.
3. Disponibilizar builds identificáveis de todas as versões candidatas de HiGHS, CBC e GLPK, registrando origem, revisões, compiladores, dependências e opções.
4. Converter cada arquivo OR-Library para a entrada comum de forma automatizada (ou confirmar que cada CLI o aceita diretamente), e validar dimensões, cobertura, custos e valor objetivo.
5. Executar primeiro uma instância pequena em cada solver-versão; comparar status, incumbent, limite, objetivo e logs. Só depois expandir às três instâncias e medir variabilidade.

O trabalho de instalação/build pode exigir rede e tempo substanciais; ainda não foi iniciado. A próxima decisão operacional é onde os experimentos serão executados, pois isso determina se a proposta original de Docker + Nix e controle de hardware pode ser atendida.
