{
  description = "Pinned solver builds for the Computer Systems Performance Analysis project";

  # nixpkgs revision 13e53762c5af (26.11pre1108269, 2026-11-04). Until
  # 2026-11-05 this was pinned through the equivalent channel tarball on
  # releases.nixos.org; switching to the GitHub form left every package and
  # check derivation unchanged (specs/decisions/001-nixpkgs-pin.md).
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/13e53762c5afaf384d4614e94527a9ccfafe41d0";

  inputs.glpk-4_60-src = {
    url = "https://ftp.gnu.org/gnu/glpk/glpk-4.60.tar.gz";
    flake = false;
  };
  inputs.cbc-2_9_10-src = {
    url = "https://github.com/coin-or/Cbc/archive/refs/tags/releases/2.9.10.tar.gz";
    flake = false;
  };
  inputs.cbc-2_10_13-src = {
    url = "https://github.com/coin-or/Cbc/archive/refs/tags/releases/2.10.13.tar.gz";
    flake = false;
  };
  # COIN-OR libraries released together with Cbc 2.9.10 (2019-02-22/23); the
  # stable branches match Cbc 2.9.10's own `Dependencies` file. See
  # specs/fixes/002-cbc-2.9.10-coin-stack.md.
  inputs.coinutils-2_10_15-src = {
    url = "https://github.com/coin-or/CoinUtils/archive/refs/tags/releases/2.10.15.tar.gz";
    flake = false;
  };
  inputs.osi-0_107_10-src = {
    url = "https://github.com/coin-or/Osi/archive/refs/tags/releases/0.107.10.tar.gz";
    flake = false;
  };
  inputs.clp-1_16_12-src = {
    url = "https://github.com/coin-or/Clp/archive/refs/tags/releases/1.16.12.tar.gz";
    flake = false;
  };
  inputs.cgl-0_59_11-src = {
    url = "https://github.com/coin-or/Cgl/archive/refs/tags/releases/0.59.11.tar.gz";
    flake = false;
  };
  inputs.highs-1_2_2-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.2.2.tar.gz";
    flake = false;
  };
  inputs.highs-1_15_1-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.15.1.tar.gz";
    flake = false;
  };

  outputs = { self, nixpkgs, glpk-4_60-src, cbc-2_9_10-src, cbc-2_10_13-src
    , coinutils-2_10_15-src, osi-0_107_10-src, clp-1_16_12-src, cgl-0_59_11-src
    , highs-1_2_2-src, highs-1_15_1-src, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      lib = nixpkgs.lib;

      requireVersion = name: expected: package:
        if package.version != expected then
          throw "${name}: expected ${expected}, got ${package.version}"
        else
          package;

      # Build rule for every solver (specs/fixes/007-patch-rule.md): upstream
      # source with no source patches, built by the nixpkgs recipe; only
      # compiler options needed by this toolchain are added.
      #
      # GLPK: both versions are built the same way. GCC 16 defaults to C23, where
      # `bool` is a keyword, and GLPK's MiniSat (`typedef int bool`) does not
      # compile; upstream recommends an older C standard, so both use -std=gnu17
      # (optimisation flags stay -g -O2). nixpkgs' GLPK 5.0 patches are removed:
      # Sage's error_recovery.patch changes behaviour on fatal errors, and
      # Debian's gcc-15.patch fixes the same `bool` problem in the source (its
      # Debian URL is also no longer served). See specs/fixes/001 and 007.
      glpkUpstream = version: src: pkgs.glpk.overrideAttrs (_: {
        pname = "glpk";
        inherit version src;
        name = "glpk-${version}";
        patches = [ ];
        env.NIX_CFLAGS_COMPILE = "-std=gnu17";
      });
      glpk460 = glpkUpstream "4.60" glpk-4_60-src;
      glpk50 = glpkUpstream "5.0" pkgs.glpk.src;
      # Cbc 2.9.10 does not compile against the CoinUtils 2.11 / Osi 0.108 /
      # Clp 1.17 / Cgl 0.60 libraries in current nixpkgs. Build it like the
      # upstream Cbc-2.9.10.tgz: one source tree with the matching COIN-OR
      # projects as subdirectories and the top-level meta-configure.
      # See specs/fixes/002-cbc-2.9.10-coin-stack.md.
      cbc2910 = pkgs.stdenv.mkDerivation {
        pname = "cbc";
        version = "2.9.10";
        src = cbc-2_9_10-src;
        postUnpack = ''
          chmod -R u+w "$sourceRoot"
          cp -r ${coinutils-2_10_15-src}/CoinUtils "$sourceRoot/CoinUtils"
          cp -r ${osi-0_107_10-src}/Osi "$sourceRoot/Osi"
          cp -r ${clp-1_16_12-src}/Clp "$sourceRoot/Clp"
          cp -r ${cgl-0_59_11-src}/Cgl "$sourceRoot/Cgl"
          chmod -R u+w "$sourceRoot"
        '';
        nativeBuildInputs = [ pkgs.pkg-config ];
        buildInputs = [ pkgs.zlib pkgs.bzip2 ];
        # Era-appropriate C++ dialect (GCC 16 defaults to C++20); ADD_CXXFLAGS
        # appends to COIN-OR's default -O3 -DNDEBUG flags instead of replacing them.
        configureFlags = [
          "ADD_CXXFLAGS=-std=gnu++11"
          "ADD_CFLAGS=-std=gnu17"
          "--disable-dependency-tracking"
        ];
        hardeningDisable = [ "format" ];
        enableParallelBuilding = true;
        meta.mainProgram = "cbc";
      };
      cbc21013 = pkgs.cbc.overrideAttrs (_: {
        pname = "cbc";
        version = "2.10.13";
        name = "cbc-2.10.13";
        src = cbc-2_10_13-src;
      });
      highs122 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.2.2";
        name = "highs-1.2.2";
        src = highs-1_2_2-src;
        # nixpkgs' versionCheckHook runs `highs --version`, an option HiGHS
        # 1.2.2 does not have; the compile itself succeeds. The harness checks
        # the version from the run banner instead.
        # See specs/fixes/003-highs-1.2.2-version-check.md.
        doInstallCheck = false;
      });
      highs1151 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.15.1";
        name = "highs-1.15.1";
        src = highs-1_15_1-src;
      });

      solvers = {
        glpk-4_60 = requireVersion "GLPK" "4.60" glpk460;
        glpk-5_0 = requireVersion "GLPK" "5.0" glpk50;
        cbc-2_9_10 = requireVersion "CBC" "2.9.10" cbc2910;
        cbc-2_10_13 = requireVersion "CBC" "2.10.13" cbc21013;
        highs-1_2_2 = requireVersion "HiGHS" "1.2.2" highs122;
        highs-1_15_1 = requireVersion "HiGHS" "1.15.1" highs1151;
      };

      # Files the checks need. Using a file set keeps unrelated changes (data/runs,
      # docs) from invalidating the check derivations.
      harnessSrc = lib.fileset.toSource {
        root = ./.;
        fileset = lib.fileset.unions [ ./scripts ./tests ./data/raw/orlib ];
      };

      # Pinned analysis environment (specs/features/006-analysis-env.md).
      analysisPython = pkgs.python3.withPackages (ps: [
        ps.pandas ps.polars ps.matplotlib ps.jupyterlab ps.nbconvert ps.ipykernel
      ]);

      # Revision of the flake source being run. `self.rev` exists only for a clean
      # git tree; `dirtyRev` is "<rev>-dirty". The harness records it and refuses
      # dirty trees unless explicitly allowed (specs/features/005-clean-tree-guard.md).
      flakeRev = self.rev or self.dirtyRev or "unknown";

      # Machine-independent entry points: tools from the pinned nixpkgs, scripts
      # run from the checkout so outputs land in data/runs/.
      mkApp = name: runtimeInputs: command: {
        type = "app";
        program = "${pkgs.writeShellApplication {
          inherit name runtimeInputs;
          text = ''
            root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
            if [ ! -f "$root/flake.nix" ] || [ ! -d "$root/scripts" ]; then
              echo "${name}: run this from inside the project checkout" >&2
              exit 1
            fi
            cd "$root"
            export PROJECT_FLAKE_REV="${flakeRev}"
            ${command}
          '';
        }}/bin/${name}";
      };
      harnessTools = [ pkgs.python3 pkgs.time pkgs.git pkgs.util-linux ];

      # Live USB system for measurements (nixos/benchmark-iso.nix). The image
      # records which flake it was built from; the harness compares this with
      # the checkout before using the solvers in the image.
      benchmarkSystem = nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = {
          inherit solvers;
          gnuTime = pkgs.time;
          buildInfo = {
            flake_rev = flakeRev;
            short_rev = if self ? rev then builtins.substring 0 7 self.rev
              else "${builtins.substring 0 7 flakeRev}-dirty";
            flake_nix_sha256 = builtins.hashFile "sha256" ./flake.nix;
            flake_lock_sha256 = builtins.hashFile "sha256" ./flake.lock;
          };
        };
        modules = [
          "${nixpkgs}/nixos/modules/installer/cd-dvd/installation-cd-minimal.nix"
          ./nixos/benchmark-iso.nix
        ];
      };
    in
    {
      packages.${system} = solvers // {
        # Resource measurement for the harness (max RSS, user/sys CPU). Measuring
        # from Python with wait4 would include the harness's own RSS copied at
        # fork. See specs/features/001-harness-metrics.md.
        gnu-time = pkgs.time;
        # Bootable image for the measurement machine: nix build .#benchmark-iso
        benchmark-iso = benchmarkSystem.config.system.build.isoImage;
        # Unmodified nixpkgs baselines from the earlier profile inventory
        # (etapa2/05-decisao-ambiente.md). Not study targets.
        cbc-2_10_12 = requireVersion "CBC" "2.10.12" pkgs.cbc;
        highs-1_14_0 = requireVersion "HiGHS" "1.14.0" pkgs.highs;
      };

      apps.${system} = {
        prepare-solvers = mkApp "prepare-solvers" harnessTools
          ''exec python3 -u scripts/prepare_solvers.py "$@"'';
        smoke-test = mkApp "smoke-test" harnessTools
          ''exec python3 -u scripts/smoke_test_solvers.py "$@"'';
        # Execute every notebook under analysis/ and write HTML next to it.
        analysis = mkApp "analysis" [ analysisPython pkgs.git ] ''
          shopt -s nullglob
          notebooks=(analysis/*.ipynb)
          if [ ''${#notebooks[@]} -eq 0 ]; then
            echo "analysis: no notebooks in analysis/ yet" >&2
            exit 1
          fi
          exec jupyter nbconvert --execute --to html "''${notebooks[@]}" "$@"
        '';
      };

      nixosConfigurations.benchmark = benchmarkSystem;

      # `nix flake check`: everything that can be verified without measuring.
      checks.${system} = {
        # Parser, solution verification and banner tests on recorded fixtures.
        unit-tests = pkgs.runCommand "unit-tests" { nativeBuildInputs = [ pkgs.python3 pkgs.git ]; } ''
          cp -r ${harnessSrc} src && chmod -R u+w src && cd src
          python3 -m unittest discover -s tests -v
          touch $out
        '';
        # Each solver builds, solves the probe model and reports its expected version.
        solver-probes = pkgs.runCommand "solver-probes" { nativeBuildInputs = [ pkgs.python3 ]; } ''
          cp -r ${harnessSrc} src && chmod -R u+w src && cd src
          python3 scripts/probe_solvers.py ${lib.concatStringsSep " "
            (lib.mapAttrsToList (attr: drv: "${attr}=${drv}") solvers)}
          touch $out
        '';
      } // solvers;

      # Development shell: harness and analysis tools only. The solvers are not on
      # PATH on purpose; the study binaries are reached through their store paths.
      devShells.${system}.default = pkgs.mkShell {
        packages = harnessTools ++ [ analysisPython ];
        shellHook = ''
          export PROJECT_FLAKE_REV="${flakeRev}"
        '';
      };
    };
}
