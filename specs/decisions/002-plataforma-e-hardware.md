# Decisão 002 — plataforma e hardware fora do controle do Nix

**Data:** 2026-11-05 · **Estado:** adotada

- **Plataforma:** o flake declara só `x86_64-linux`. Não se tentou macOS nem ARM, onde os releases antigos provavelmente não compilam sem patches, o que violaria a regra de build ([`../fixes/007-patch-rule.md`](../fixes/007-patch-rule.md)). Como o estudo mede numa única máquina, isso não limita a pergunta. Fica registrado no guia de execução e nas limitações do relatório.
- **Hardware e sistema:** Nix fixa o software, não CPU, frequência, turbo, escalonador, kernel ou a camada WSL. Esses fatores são **registrados** (e, no WSL, turbo e frequência mínima são controlados pelo Windows: [`../features/008-windows-host-controls.md`](../features/008-windows-host-controls.md)) (`environment.txt` e `manifest.json` de cada execução), não controlados. Duas ações pendentes: fixar uma única máquina para a campanha e medir seu ruído no piloto de variabilidade, incluindo o efeito de pinning na CPU híbrida ([`../process.md`](../process.md#4-piloto-de-variabilidade)). Tempos de máquinas diferentes não serão comparados entre si.
