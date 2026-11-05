# Medição em Linux nativo: pendrive NixOS de benchmark

Guia para executar o smoke test, o piloto e a campanha no **i5-1135G7** com os controles de ruído da disciplina ([`features/007-noise-controls.md`](features/007-noise-controls.md)). O pendrive inicia um NixOS definido no próprio `flake.nix` ([`../nixos/benchmark-iso.nix`](../nixos/benchmark-iso.nix)). Os solvers já estão dentro da imagem, os controles são aplicados no boot e **o disco interno não é montado**.

## Segurança do notebook

- A imagem roda do pendrive e da RAM; não instala nada nem grava entradas de boot.
- Os ajustes de CPU (turbo, SMT, frequência) valem só até reiniciar.
- **Não altere o BIOS.** O Secure Boot já está desligado neste i5 (`Confirm-SecureBootUEFI` → `False`), então a imagem inicia sem mudanças. Use o **menu de boot único** (F12/F9/Esc, conforme a marca) ou, no Windows, Configurações → Sistema → Recuperação → Inicialização avançada → **Usar um dispositivo**.
- Por precaução, guarde a chave de recuperação do BitLocker se ele estiver ativo (`manage-bde -status C:` e `manage-bde -protectors -get C:` num PowerShell de administrador).
- Não monte o disco interno (NTFS) dentro do sistema do pendrive.

## 1. Gerar a imagem (no WSL do i5, uma vez por commit)

A imagem guarda os hashes de `flake.nix` e `flake.lock` com que foi gerada. O harness recusa usá-la com um checkout diferente. Gere a imagem a partir de um **commit limpo**, e use esse mesmo commit no pendrive.

```sh
git pull && git status          # nada pendente
nix flake check
nix build .#benchmark-iso       # ~10 min na primeira vez; ~1,5 GB
ls result/iso/                  # solver-benchmark-<commit>.iso
cp result/iso/*.iso /mnt/c/Users/<usuario>/Downloads/
```

O nome do arquivo contém o commit; `-dirty` indica imagem gerada com mudanças não commitadas e não deve ser usada na campanha.

## 2. Gravar o pendrive (no Windows)

Use **Rufus** (ou balenaEtcher). Selecione o pendrive de 15 GB **pelo nome e tamanho**: todo o conteúdo dele será apagado. Escolha o `.iso` e, quando o Rufus perguntar, use **"Gravar em modo de imagem DD"**.

## 3. Iniciar e preparar a sessão

1. Ligue o notebook **na tomada**, feche os outros programas e inicie pelo menu de boot único escolhendo o pendrive. Entre na opção "solver benchmark" do menu.
2. O sistema entra como `nixos`. Use `sudo -i` para virar root se precisar.
3. Wi‑Fi: `nmtui` → "Activate a connection".
4. Obtenha o projeto **no mesmo commit da imagem**:

   ```sh
   git clone https://github.com/gabrielstoffel/comp-sys-perf-analysis.git
   cd comp-sys-perf-analysis
   git checkout <commit da imagem>    # aparece no nome do .iso e em /etc/benchmark/solvers.json
   ```

5. Confira os controles:

   ```sh
   python3 scripts/machine_controls.py
   ```

   A última linha deve ser `All controls in place; solver CPU 3.` Se aparecer `Controls NOT in place`, não meça; anote a mensagem.

## 4. Executar

```sh
python3 scripts/smoke_test_solvers.py
```

Na imagem não é preciso `nix run`: as variáveis `BENCH_SOLVERS_FILE`, `BENCH_REQUIRE_CONTROLS=1`, `BENCH_CPU=3` e `BENCH_MAX_LOAD=0.8` já vêm definidas. O harness:

- usa os solvers da imagem, sem compilar nem baixar nada;
- recusa executar se algum controle não estiver ativo, se a imagem for de outro `flake.nix`/`flake.lock`, ou se houver código não commitado;
- fixa cada execução na CPU 3 (`taskset`) e espera a carga baixar antes de cada uma;
- registra controles, frequência, temperatura e carga no `manifest.json` e no `results.csv`.

Durante a execução, não use o notebook. A tampa pode ficar fechada: suspensão está desligada na imagem.

## 5. Salvar os resultados antes de desligar

O sistema do pendrive roda em RAM, e **tudo se perde ao desligar**. Escolha uma opção:

- **git push** (recomendado): crie no GitHub um token de acesso *fine-grained*, só para este repositório, com permissão de escrita em conteúdo e validade curta. Depois:

  ```sh
  git add data/runs/<execução>
  git -c user.name="..." -c user.email="..." commit -m "smoke test em Linux nativo"
  git push        # usuário GitHub e o token como senha
  ```

- **Segundo pendrive**: `lsblk` para identificar o dispositivo, `sudo mount /dev/sdX1 /mnt` e `cp -r data/runs/<execução> /mnt/`. Confira o dispositivo pelo tamanho e pelo nome do modelo (`lsblk -o NAME,SIZE,MODEL,TRAN`, com `TRAN = usb`); nunca monte o disco interno, que normalmente aparece como `nvme0n1`.

Depois, desligue (`poweroff`), retire o pendrive e o notebook volta ao Windows normalmente.

## Se algo der errado

| Sintoma | O que fazer |
|---|---|
| Notebook não lista o pendrive no menu de boot | Regravar com Rufus em modo DD; testar outra porta USB |
| `Turbo Boost not off` ou `no cpufreq interface` | O driver `intel_pstate` não carregou; anotar a saída de `journalctl -u benchmark-cpu-setup` e de `python3 scripts/machine_controls.py` |
| `refusing to run: the benchmark image was built from a different flake.nix` | O checkout não está no commit da imagem: `git checkout <commit>` ou regerar a imagem |
| Sem Wi‑Fi | Usar cabo de rede, ou salvar no segundo pendrive |
