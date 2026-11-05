# Benchmark live system for the measurement campaign.
#
# Boots from USB, never touches the internal disk, and applies the experimental
# controls from the course material (aulas/13-14) at boot: SMT off, Turbo Boost
# off, `performance` governor with the frequency fixed at the base clock, one
# core isolated from the scheduler, timer ticks and interrupts. The six solvers
# and the harness tools are already in the image, so nothing is compiled or
# downloaded on the stick. See specs/native-linux-run.md and
# specs/features/007-noise-controls.md.
#
# The defaults target the i5-1135G7 (4 cores, 8 threads): after `nosmt`,
# CPUs 0-3 are online and CPU 3 is reserved for the solver.
{ config, lib, pkgs, solvers, gnuTime, buildInfo, ... }:

let
  cfg = config.benchmark;
  isolated = toString cfg.isolatedCpu;
  housekeeping = cfg.housekeepingCpus;

  # Store paths of everything the harness runs, plus the identity of the flake
  # they were built from. The harness refuses to use this file if the checkout's
  # flake.nix / flake.lock differ from the ones the image was built with.
  solversJson = builtins.toJSON {
    inherit (buildInfo) flake_rev flake_nix_sha256 flake_lock_sha256;
    gnu_time = "${gnuTime}";
    targets = lib.mapAttrs (_: drv: "${drv}") solvers;
    isolated_cpu = cfg.isolatedCpu;
  };

  cpuSetup = pkgs.writeShellScript "benchmark-cpu-setup" ''
    set -u
    cpu=/sys/devices/system/cpu
    log() { echo "benchmark-cpu-setup: $*"; }
    if [ -w "$cpu/intel_pstate/no_turbo" ]; then
      echo 1 > "$cpu/intel_pstate/no_turbo" && log "turbo off"
    else
      log "WARNING: intel_pstate/no_turbo not available"
    fi
    if [ -w "$cpu/intel_pstate/hwp_dynamic_boost" ]; then
      echo 0 > "$cpu/intel_pstate/hwp_dynamic_boost"
    fi
    for policy in "$cpu"/cpu[0-9]*/cpufreq; do
      [ -d "$policy" ] || continue
      echo performance > "$policy/scaling_governor"
      if [ -r "$policy/base_frequency" ]; then base=$(cat "$policy/base_frequency")
      else base=$(cat "$policy/cpuinfo_max_freq"); fi
      # min = max = base clock: no turbo, no down-clocking.
      echo "$base" > "$policy/scaling_max_freq"
      echo "$base" > "$policy/scaling_min_freq"
      log "$(basename "$(dirname "$policy")"): governor $(cat "$policy/scaling_governor"), $(cat "$policy/scaling_min_freq")-$(cat "$policy/scaling_max_freq") kHz"
    done
    log "smt $(cat "$cpu/smt/control" 2>/dev/null), isolated $(cat "$cpu/isolated" 2>/dev/null)"
  '';
in
{
  options.benchmark = {
    isolatedCpu = lib.mkOption {
      type = lib.types.int;
      default = 3;
      description = "Logical CPU reserved for solver runs (isolcpus, nohz_full, rcu_nocbs).";
    };
    housekeepingCpus = lib.mkOption {
      type = lib.types.str;
      default = "0-2";
      description = "CPUs that receive interrupts and all other work.";
    };
  };

  config = {
    image.baseName = lib.mkForce "solver-benchmark-${buildInfo.short_rev}";
    isoImage.volumeID = lib.mkForce "SOLVERBENCH";
    isoImage.appendToMenuLabel = " solver benchmark";

    boot.kernelParams = [
      "nosmt"                       # Hyper-Threading off from boot
      "isolcpus=${isolated}"        # no ordinary tasks on the solver core
      "nohz_full=${isolated}"       # no periodic tick while one task runs there
      "rcu_nocbs=${isolated}"       # RCU callbacks handled elsewhere
      "irqaffinity=${housekeeping}" # interrupts on the other cores
    ];

    # Applied once at boot; settings reset at reboot.
    systemd.services.benchmark-cpu-setup = {
      description = "Fix CPU frequency, turn off turbo for benchmarking";
      wantedBy = [ "multi-user.target" ];
      after = [ "systemd-modules-load.service" ];
      serviceConfig = { Type = "oneshot"; RemainAfterExit = true; ExecStart = cpuSetup; };
    };
    powerManagement.cpuFreqGovernor = "performance";

    # Nothing running in the background that does not need to.
    services.udisks2.enable = lib.mkForce false;    # no automatic mounting of disks
    documentation.enable = lib.mkForce false;
    documentation.man.enable = lib.mkForce false;
    documentation.doc.enable = lib.mkForce false;
    nix.gc.automatic = false;
    services.journald.settings.Journal.Storage = "volatile";

    environment.etc."benchmark/solvers.json".text = solversJson;
    environment.variables = {
      BENCH_SOLVERS_FILE = "/etc/benchmark/solvers.json";
      BENCH_REQUIRE_CONTROLS = "1";
      BENCH_CPU = isolated;
      BENCH_MAX_LOAD = "0.8";
    };
    environment.systemPackages = [ pkgs.python3 pkgs.git gnuTime pkgs.util-linux pkgs.lm_sensors ];
    nix.settings.experimental-features = [ "nix-command" "flakes" ];

    # Keep the machine awake and the lid from suspending it during a campaign.
    services.logind.settings.Login = {
      HandleLidSwitch = "ignore";
      HandleLidSwitchExternalPower = "ignore";
    };
    systemd.targets.sleep.enable = false;
    systemd.targets.suspend.enable = false;
    systemd.targets.hibernate.enable = false;

    users.motd = ''
      Solver benchmark live system (${buildInfo.flake_rev}).
      Internal disks are NOT mounted. Wi-Fi: nmtui. Check controls:
        python3 scripts/machine_controls.py   (inside the project checkout)
      Guide: specs/native-linux-run.md
    '';
  };
}
