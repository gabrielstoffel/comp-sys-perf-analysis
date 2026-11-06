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
  # GLPK 4.65 (2018-02-16): last of the 4.x series; interior point of the
  # Etapa 2 subset (specs/decisions/008-version-selection.md).
  inputs.glpk-4_65-src = {
    url = "https://ftp.gnu.org/gnu/glpk/glpk-4.65.tar.gz";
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
  # CBC 2.10.8 (2022-05-05): interior point of the Etapa 2 subset
  # (specs/decisions/008-version-selection.md). Built like 2.10.13, against the
  # current nixpkgs COIN-OR stack (only 2.9.10 needs the bundled 2019 libraries).
  inputs.cbc-2_10_8-src = {
    url = "https://github.com/coin-or/Cbc/archive/refs/tags/releases/2.10.8.tar.gz";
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
  # HiGHS 1.9.0 (2024-12-21): interior point of the Etapa 2 subset
  # (specs/decisions/008-version-selection.md). Built like 1.15.1.
  inputs.highs-1_9_0-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.9.0.tar.gz";
    flake = false;
  };
  inputs.highs-1_15_1-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.15.1.tar.gz";
    flake = false;
  };

  # Era toolchains (specs/decisions/004-toolchain.md): for each old release, the
  # stable NixOS release that was current on the solver's release date, i.e.
  # the compiler and libraries a user had when that version came out. Pinned at
  # that release's last channel build (releases.nixos.org/nixos/<release>/
  # <last build>/git-revision); stable branches keep their compiler version, so
  # a commit later than the solver release still has the era compiler.
  # Imported as plain source (flake = false): these releases predate flakes.
  inputs.nixpkgs-16_03 = {  # GLPK 4.60 (2016-04-01): GCC 5.3.0
    url = "github:NixOS/nixpkgs/dda40aa8d18c836cecf64742ace96e14662afdc6";
    flake = false;
  };
  inputs.nixpkgs-18_09 = {  # CBC 2.9.10 (2019-02-23): GCC 7.3.0
    url = "github:NixOS/nixpkgs/a7e559a5504572008567383c3dc8e142fa7a8633";
    flake = false;
  };
  inputs.nixpkgs-20_09 = {  # GLPK 5.0 (2020-12-16): GCC 9.3.0
    url = "github:NixOS/nixpkgs/1c1f5649bb9c1b0d98637c8c365228f57126f361";
    flake = false;
  };
  inputs.nixpkgs-21_11 = {  # HiGHS 1.2.2 (2022-04-08): GCC 10.3.0
    url = "github:NixOS/nixpkgs/eabc38219184cc3e04a974fe31857d8e0eac098d";
    flake = false;
  };

  outputs = { self, nixpkgs, glpk-4_60-src, glpk-4_65-src, cbc-2_9_10-src
    , cbc-2_10_13-src, cbc-2_10_8-src
    , coinutils-2_10_15-src, osi-0_107_10-src, clp-1_16_12-src, cgl-0_59_11-src
    , highs-1_2_2-src, highs-1_9_0-src, highs-1_15_1-src
    , nixpkgs-16_03, nixpkgs-18_09, nixpkgs-20_09, nixpkgs-21_11, ... }:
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
      glpk465 = glpkUpstream "4.65" glpk-4_65-src;
      glpk50 = glpkUpstream "5.0" pkgs.glpk.src;
      # Cbc 2.9.10 does not compile against the CoinUtils 2.11 / Osi 0.108 /
      # Clp 1.17 / Cgl 0.60 libraries in current nixpkgs. Build it like the
      # upstream Cbc-2.9.10.tgz: one source tree with the matching COIN-OR
      # projects as subdirectories and the top-level meta-configure.
      # See specs/fixes/002-cbc-2.9.10-coin-stack.md.
      cbc2910Unpack = ''
          chmod -R u+w "$sourceRoot"
          cp -r ${coinutils-2_10_15-src}/CoinUtils "$sourceRoot/CoinUtils"
          cp -r ${osi-0_107_10-src}/Osi "$sourceRoot/Osi"
          cp -r ${clp-1_16_12-src}/Clp "$sourceRoot/Clp"
          cp -r ${cgl-0_59_11-src}/Cgl "$sourceRoot/Cgl"
          chmod -R u+w "$sourceRoot"
        '';
      cbc2910 = pkgs.stdenv.mkDerivation {
        pname = "cbc";
        version = "2.9.10";
        src = cbc-2_9_10-src;
        postUnpack = cbc2910Unpack;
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
      cbc2108 = pkgs.cbc.overrideAttrs (_: {
        pname = "cbc";
        version = "2.10.8";
        name = "cbc-2.10.8";
        src = cbc-2_10_8-src;
      });
      highs122 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.2.2";
        name = "highs-1.2.2";
        src = highs-1_2_2-src;
        # nixpkgs' versionCheckHook runs `highs --version`, an option HiGHS
        # 1.2.2 does not have; the compile itself succeeds. The version is
        # checked from the solver's run banner instead.
        # See specs/fixes/003-highs-1.2.2-version-check.md.
        doInstallCheck = false;
      });
      highs1151 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.15.1";
        name = "highs-1.15.1";
        src = highs-1_15_1-src;
      });
      highs190 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.9.0";
        name = "highs-1.9.0";
        src = highs-1_9_0-src;
      });

      # Era builds (specs/decisions/004-toolchain.md). Same upstream sources and
      # the same build options as the current builds above, with the stdenv
      # (compiler, glibc, binutils, hardening defaults) and libraries of the
      # era nixpkgs. No -std flags: each era compiler's default dialect is the
      # one the code was written for. Old mkDerivation has no pname, so `name`
      # and `version` are given explicitly.
      eraPkgs = src: import src { inherit system; config = { }; };
      p1603 = eraPkgs nixpkgs-16_03;
      p1809 = eraPkgs nixpkgs-18_09;
      p2009 = eraPkgs nixpkgs-20_09;
      p2111 = eraPkgs nixpkgs-21_11;
      # Current GLPK builds use the nixpkgs recipe: --with-gmp, make check.
      glpkEra = p: version: src: p.stdenv.mkDerivation {
        name = "glpk-${version}";
        inherit version src;
        buildInputs = [ p.gmp ];
        configureFlags = [ "--with-gmp" ];
        doCheck = true;
      };
      # Current CBC 2.9.10 build minus the -std flags (GCC 7 defaults: gnu++14, gnu11).
      cbcEra = p: p.stdenv.mkDerivation {
        name = "cbc-2.9.10";
        version = "2.9.10";
        src = cbc-2_9_10-src;
        postUnpack = cbc2910Unpack;
        nativeBuildInputs = [ p.pkgconfig ];
        buildInputs = [ p.zlib p.bzip2 ];
        configureFlags = [ "--disable-dependency-tracking" ];
        hardeningDisable = [ "format" ];
        enableParallelBuilding = true;
      };
      # Current HiGHS builds: CMake, Release build type (default of the nixpkgs
      # CMake hook in both eras), no extra flags.
      highsEra = p: version: src: p.stdenv.mkDerivation {
        name = "highs-${version}";
        inherit version src;
        nativeBuildInputs = [ p.cmake ];
        cmakeFlags = [ "-DBUILD_TESTING=OFF" ];  # as the current nixpkgs CMake hook sets
        enableParallelBuilding = true;
      };
      eraSolvers = {
        glpk-4_60-era = requireVersion "GLPK" "4.60" (glpkEra p1603 "4.60" glpk-4_60-src);
        glpk-5_0-era = requireVersion "GLPK" "5.0" (glpkEra p2009 "5.0" pkgs.glpk.src);
        cbc-2_9_10-era = requireVersion "CBC" "2.9.10" (cbcEra p1809);
        highs-1_2_2-era = requireVersion "HiGHS" "1.2.2" (highsEra p2111 "1.2.2" highs-1_2_2-src);
      };

      solvers = {
        glpk-4_60 = requireVersion "GLPK" "4.60" glpk460;
        glpk-4_65 = requireVersion "GLPK" "4.65" glpk465;
        glpk-5_0 = requireVersion "GLPK" "5.0" glpk50;
        cbc-2_9_10 = requireVersion "CBC" "2.9.10" cbc2910;
        cbc-2_10_8 = requireVersion "CBC" "2.10.8" cbc2108;
        cbc-2_10_13 = requireVersion "CBC" "2.10.13" cbc21013;
        highs-1_2_2 = requireVersion "HiGHS" "1.2.2" highs122;
        highs-1_9_0 = requireVersion "HiGHS" "1.9.0" highs190;
        highs-1_15_1 = requireVersion "HiGHS" "1.15.1" highs1151;
      };

      # Instance set (etapa2/features/001-instances-pipeline.md, sections 7.3-7.5).
      # OR-Library files converted to MPS inside a Nix build. The only inputs are
      # the converter and its logger, the raw files with their SHA256SUMS, and
      # Python from the pinned nixpkgs, so the output and its store path change
      # only when one of those changes. The build fails if a raw file differs
      # from SHA256SUMS. Output: <name>.mps, SHA256SUMS, instances.json; the build
      # events (with timestamps) stay in the build log, not in the output.
      instanceInputs = lib.fileset.toSource {
        root = ./.;
        fileset = lib.fileset.unions [
          ./etapa2/src/pipeline/__init__.py
          ./etapa2/src/pipeline/event_log.py
          ./etapa2/src/pipeline/orlib_scp_to_mps.py
          (lib.fileset.fileFilter (file: file.hasExt "txt" || file.name == "SHA256SUMS") ./data/raw/orlib)
        ];
      };
      instances = pkgs.runCommand "orlib-scp-instances" {
        nativeBuildInputs = [ pkgs.python3 ];
        PYTHONDONTWRITEBYTECODE = "1";
      } ''
        cd ${instanceInputs}/etapa2/src
        python3 -m pipeline.orlib_scp_to_mps build \
          --raw-dir ${instanceInputs}/data/raw/orlib --out "$out"
      '';

      # Expected SHA-256 of every built model, committed (design section 7.4).
      expectedMps = ./data/expected/orlib-mps.sha256;

      # Pipeline code, its tests and the data the tests read.
      pipelineTestInputs = lib.fileset.toSource {
        root = ./.;
        fileset = lib.fileset.unions [ ./etapa2/src ./data/raw/orlib ./data/expected ];
      };

      # Pinned analysis environment (specs/features/006-analysis-env.md).
      analysisPython = pkgs.python3.withPackages (ps: [
        ps.pandas ps.polars ps.matplotlib ps.jupyterlab ps.nbconvert ps.ipykernel
      ]);

      # Revision of the flake source being run. `self.rev` exists only for a clean
      # git tree; `dirtyRev` is "<rev>-dirty".
      flakeRev = self.rev or self.dirtyRev or "unknown";

      # Machine-independent entry points: tools from the pinned nixpkgs, run from
      # the checkout.
      mkApp = name: runtimeInputs: command: {
        type = "app";
        program = "${pkgs.writeShellApplication {
          inherit name runtimeInputs;
          text = ''
            root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
            if [ ! -f "$root/flake.nix" ]; then
              echo "${name}: run this from inside the project checkout" >&2
              exit 1
            fi
            cd "$root"
            export PROJECT_FLAKE_REV="${flakeRev}"
            ${command}
          '';
        }}/bin/${name}";
      };
      devTools = [ pkgs.python3 pkgs.time pkgs.git ];
    in
    {
      # Era builds are packages but not part of `nix flake check` yet: building
      # them needs the old toolchains from cache.nixos.org, which not every
      # machine reaches (specs/decisions/004-toolchain.md).
      packages.${system} = solvers // eraSolvers // {
        inherit instances;
        # Resource measurement for the harness (max RSS, user/sys CPU). Measuring
        # from Python with wait4 would include the harness's own RSS copied at
        # fork. See specs/features/001-harness-metrics.md.
        gnu-time = pkgs.time;
        # Unmodified nixpkgs baselines from the earlier profile inventory
        # (etapa2/05-decisao-ambiente.md). Not study targets.
        cbc-2_10_12 = requireVersion "CBC" "2.10.12" pkgs.cbc;
        highs-1_14_0 = requireVersion "HiGHS" "1.14.0" pkgs.highs;
      };

      apps.${system} = {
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

      # `nix flake check`: the six current solver builds and the pipeline checks.
      checks.${system} = solvers // {
        # Unit tests of etapa2/src (etapa2/features/).
        pipeline-tests = pkgs.runCommand "pipeline-tests" {
          nativeBuildInputs = [ pkgs.python3 ];
          PYTHONDONTWRITEBYTECODE = "1";
        } ''
          cd ${pipelineTestInputs}/etapa2/src
          python3 -m unittest discover -s tests -v
          touch "$out"
        '';
        # The built models are byte-identical to the committed expected hashes;
        # cmp also catches an instance added to or missing from the build.
        instance-data = pkgs.runCommand "instance-data" { } ''
          cd ${instances}
          sha256sum -c ${expectedMps}
          cmp ${expectedMps} SHA256SUMS
          touch "$out"
        '';
      };

      # Development shell: pipeline and analysis tools only. The solvers are not on
      # PATH on purpose; the study binaries are reached through their store paths.
      devShells.${system}.default = pkgs.mkShell {
        packages = devTools ++ [ analysisPython ];
        shellHook = ''
          export PROJECT_FLAKE_REV="${flakeRev}"
        '';
      };
    };
}
