{
  description = "Pinned solver builds for the Computer Systems Performance Analysis project";

  inputs.nixpkgs.url =
    "https://releases.nixos.org/nixpkgs/nixpkgs-26.11pre1108269.13e53762c5af/nixexprs.tar.zst?narHash=sha256-ey4jOibbc003QnvG%2BD7j8S5w2m33vf0S800hWUMoDOI%3D";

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

  outputs = { nixpkgs, glpk-4_60-src, cbc-2_9_10-src, cbc-2_10_13-src
    , coinutils-2_10_15-src, osi-0_107_10-src, clp-1_16_12-src, cgl-0_59_11-src
    , highs-1_2_2-src, highs-1_15_1-src, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};

      requireVersion = name: expected: package:
        if package.version != expected then
          throw "${name}: expected ${expected}, got ${package.version}"
        else
          package;

      glpk460 = pkgs.glpk.overrideAttrs (_: {
        pname = "glpk";
        version = "4.60";
        name = "glpk-4.60";
        src = glpk-4_60-src;
        patches = [ ];
        # GCC in this nixpkgs defaults to C23, where `bool` is a keyword and
        # GLPK 4.60's `typedef int bool` (minisat.h) is an error. Compile with
        # the GNU C17 dialect; optimisation flags are unchanged (-g -O2).
        # See specs/fixes/001-glpk-4.60-c23.md.
        env.NIX_CFLAGS_COMPILE = "-std=gnu17";
      });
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
    in
    {
      packages.${system} = {
        glpk-4_60 = requireVersion "GLPK" "4.60" glpk460;
        cbc-2_10_12 = requireVersion "CBC" "2.10.12" pkgs.cbc;
        cbc-2_9_10 = requireVersion "CBC" "2.9.10" cbc2910;
        cbc-2_10_13 = requireVersion "CBC" "2.10.13" cbc21013;
        glpk-5_0 = requireVersion "GLPK" "5.0" pkgs.glpk;
        highs-1_14_0 = requireVersion "HiGHS" "1.14.0" pkgs.highs;
        highs-1_2_2 = requireVersion "HiGHS" "1.2.2" highs122;
        highs-1_15_1 = requireVersion "HiGHS" "1.15.1" highs1151;
        # Resource measurement for the harness (max RSS, user/sys CPU). Measuring
        # from Python with wait4 would include the harness's own RSS copied at
        # fork. See specs/features/001-harness-metrics.md.
        gnu-time = pkgs.time;
      };

      # Machine-independent entry points: the harness runs with Python, GNU time
      # and git from the pinned nixpkgs, not from the host. The scripts are run
      # from the checkout (not copied to the store) so outputs land in data/runs/.
      # Usage (from the project root): nix run .#smoke-test / nix run .#prepare-solvers
      apps.${system} =
        let
          mkApp = name: script: {
            type = "app";
            program = "${pkgs.writeShellApplication {
              inherit name;
              runtimeInputs = [ pkgs.python3 pkgs.time pkgs.git ];
              text = ''
                root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
                if [ ! -f "$root/flake.nix" ] || [ ! -f "$root/scripts/${script}" ]; then
                  echo "${name}: run this from inside the project checkout" >&2
                  exit 1
                fi
                cd "$root"
                exec python3 -u "scripts/${script}" "$@"
              '';
            }}/bin/${name}";
          };
        in
        {
          smoke-test = mkApp "smoke-test" "smoke_test_solvers.py";
          prepare-solvers = mkApp "prepare-solvers" "prepare_solvers.py";
        };

      devShells.${system}.default = pkgs.mkShell {
        packages = [ pkgs.cbc pkgs.glpk pkgs.highs ];
      };
    };
}
