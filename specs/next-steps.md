# Próximos passos

**Atualizado em:** 2026-11-05 · Estado do processo completo em [`process.md`](process.md).

## 1. Reconferir o ambiente no WSL do i5-1135G7

```sh
git pull
nix flake check          # constrói o GLPK 5.0 sem patches, roda testes e confere versões
nix run .#smoke-test     # opcional: confere o pipeline no WSL (tempos não valem)
```

Commitar o registro `data/runs/prepare-solvers-*` dessa máquina, se o log de build deve ficar no repositório.

## 2. Medir em Linux nativo com os controles de ruído

Máquina da campanha: **i5-1135G7**, iniciada pelo pendrive NixOS de benchmark ([`native-linux-run.md`](native-linux-run.md)). A imagem é definida no flake e aplica no boot: Hyper-Threading off, Turbo Boost off, governor `performance` com frequência fixa em 2,4 GHz, CPU 3 isolada e cada solver fixado nela. O harness recusa medir sem esses controles ([`features/007-noise-controls.md`](features/007-noise-controls.md)).

Passos:

1. Commit limpo, então `nix build .#benchmark-iso` no WSL do i5.
2. Gravar no pendrive com Rufus (modo DD) e iniciar pelo menu de boot único (Secure Boot já está desligado; nada muda no BIOS).
3. `python3 scripts/machine_controls.py` deve terminar com `All controls in place`. Registrar a saída do primeiro boot.
4. Smoke test na imagem; ele também reconfere o GLPK 5.0 sem patches.
5. Salvar os resultados (git push ou segundo pendrive) antes de desligar.

O WSL continua para desenvolvimento; tempos medidos nele não entram no estudo.

## 3. Piloto de variabilidade

- 12 células de `scp41`/`scpa1` × ≥ 5 repetições, em ordem aleatória: primeiro com semente de solver fixa, depois variando a semente.
- Executar no pendrive de benchmark, com os controles ativos (afinidade, carga e frequência já registradas por execução).
- Requer extensão do harness: repetições por célula.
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

Para quem for reproduzir sem instalar Nix: `nix build .#container` gera uma imagem OCI (`dockerTools`) com os mesmos caminhos do store, para executar com `docker load` / `docker run`. Serve só para distribuição; as medições do estudo continuam nativas.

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
