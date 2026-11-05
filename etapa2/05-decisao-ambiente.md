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

## Descoberta de versões e revisões Nixpkgs

Em 2026-11-05, o usuário verificou os executáveis já disponíveis no perfil:

| Solver | Versão já no perfil | Ano de lançamento | Alvo recente escolhido | Ano | Estado |
|---|---:|---:|---:|---:|---|
| GLPK | 5.0 | 2020 | 5.0 | 2020 | corresponde; ainda falta 4.60 (2016) |
| CBC | 2.10.12 | 2024 | 2.10.13 | 2026 | baseline próximo, mas não é o alvo; ainda falta 2.9.10 (2019) |
| HiGHS | 1.14.0 | 2026 | 1.15.1 | 2026 | baseline próximo, mas não é o alvo; ainda falta 1.2.2 (2022) |

Fontes primárias para datas/versões: [arquivo GNU GLPK](https://ftp.gnu.org/gnu/glpk/), [release CBC 2.10.12 no Zenodo](https://doi.org/10.5281/zenodo.13347261), [release CBC 2.10.13 no GitHub](https://github.com/coin-or/Cbc/releases), [releases HiGHS](https://github.com/ERGO-Code/HiGHS/releases) e [anúncio upstream dos binários HiGHS 1.2.2](https://github.com/ERGO-Code/HiGHS/issues/746).

**Por que os seis alvos:** dois releases por solver dão uma comparação histórica entre um ponto antigo e um recente sem tornar a Etapa 2 uma varredura de todo o histórico. Os anos mostram a janela de cada par (HiGHS 2022–2026, CBC 2019–2026, GLPK 2016–2020). Como as janelas diferem e os solvers são projetos distintos, a análise de evolução será principalmente dentro de cada solver; não inferir tendência contínua a partir de apenas dois pontos. As versões encontradas no perfil são um baseline de instalação, não substitutos silenciosos dos alvos definidos em [`01-escopo.md`](01-escopo.md).

`nix profile list` foi chamado sem habilitar `nix-command`, então não informou a origem/lock dos itens. A checagem correta é `nix --extra-experimental-features 'nix-command flakes' profile list`.

O inventário atual comprova as versões dos executáveis, mas não identifica por si só a origem travada no perfil nem fornece os três endpoints antigos. A consulta via `nixpkgs-multiverse` foi abandonada após a construção da base local terminar com código 137; não será repetida.

Próximo método: registrar a referência travada dos pacotes atuais com `nix profile list`; usar receitas Nixpkgs específicas ou derivação Nix com origem upstream e hash fixos para obter os endpoints que faltam; verificar a versão produzida e salvar configuração/lock do projeto. A mera disponibilidade de um pacote ou fonte não prova que o build funcionou.

## Próximas ações

1. [x] Instalar Nix multiusuário e confirmar Nix 2.35.4, daemon ativo segundo o usuário e avaliação básica de expressão.
2. [ ] Registrar `nix profile list` com as referências travadas e o estado atual dos três binários.
3. [ ] Obter as outras cinco versões-alvo via receitas/revisões Nixpkgs ou derivations próprias com fontes e hashes fixos.
4. [ ] Registrar um `flake.nix`/`flake.lock` do projeto e conferir as seis versões construídas com os respectivos comandos `--version`.
5. [ ] Smoke-testar as seis combinações com a mesma instância; só então iniciar o piloto comparativo.
6. [ ] Atualizar esta decisão se alguma versão exigir método alternativo de build.
