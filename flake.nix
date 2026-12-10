{
  description = "Pinned solver builds for the Computer Systems Performance Analysis project";

  # nixpkgs revision 13e53762c5af (26.11pre1108269, 2026-11-04). Until
  # 2026-11-05 this was pinned through the equivalent channel tarball on
  # releases.nixos.org; switching to the GitHub form left every package and
  # check derivation unchanged.
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/13e53762c5afaf384d4614e94527a9ccfafe41d0";

  inputs.glpk-4_60-src = {
    url = "https://ftp.gnu.org/gnu/glpk/glpk-4.60.tar.gz";
    flake = false;
  };
  # GLPK 4.65 (2018-02-16): last of the 4.x series; interior point of the
  # studied subset.
  inputs.glpk-4_65-src = {
    url = "https://ftp.gnu.org/gnu/glpk/glpk-4.65.tar.gz";
    flake = false;
  };
  # GLPK 4.64 (2017-12-02): last release of 2017; added so GLPK has 4 versions
  # (its full in-scope history: 4.60/4.64/4.65/5.0), symmetric with the other
  # solvers and resolving where in the 4.x line the speedup happened.
  inputs.glpk-4_64-src = {
    url = "https://ftp.gnu.org/gnu/glpk/glpk-4.64.tar.gz";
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
  # CBC 2.10.8 (2022-05-05): interior point of the studied subset.
  # Built like 2.10.13, against the
  # current nixpkgs COIN-OR stack (only 2.9.10 needs the bundled 2019 libraries).
  inputs.cbc-2_10_8-src = {
    url = "https://github.com/coin-or/Cbc/archive/refs/tags/releases/2.10.8.tar.gz";
    flake = false;
  };
  # CBC 2.8.13 (2015-01-18): last of the 2.8 line, added to lengthen the CBC
  # evolution timeline (the 2.9/2.10 subset spanned only the minor-release line
  # and showed no evolution).
  # Like 2.9.10 it needs the COIN-OR stack of its own era, pinned below.
  inputs.cbc-2_8_13-src = {
    url = "https://github.com/coin-or/Cbc/archive/refs/tags/releases/2.8.13.tar.gz";
    flake = false;
  };
  # COIN-OR libraries released together with Cbc 2.9.10 (2019-02-22/23); the
  # stable branches match Cbc 2.9.10's own `Dependencies` file.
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
  # COIN-OR libraries released together with Cbc 2.8.13 (2015-01-18); the stable
  # branches match Cbc 2.8.13's own `Dependencies` file (CoinUtils 2.9 / Osi
  # 0.106 / Clp 1.15 / Cgl 0.58).
  inputs.coinutils-2_9_19-src = {
    url = "https://github.com/coin-or/CoinUtils/archive/refs/tags/releases/2.9.19.tar.gz";
    flake = false;
  };
  inputs.osi-0_106_10-src = {
    url = "https://github.com/coin-or/Osi/archive/refs/tags/releases/0.106.10.tar.gz";
    flake = false;
  };
  inputs.clp-1_15_12-src = {
    url = "https://github.com/coin-or/Clp/archive/refs/tags/releases/1.15.12.tar.gz";
    flake = false;
  };
  inputs.cgl-0_58_11-src = {
    url = "https://github.com/coin-or/Cgl/archive/refs/tags/releases/0.58.11.tar.gz";
    flake = false;
  };
  inputs.highs-1_2_2-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.2.2.tar.gz";
    flake = false;
  };
  # HiGHS 1.9.0 (2024-12-21): interior point of the studied subset. Built like 1.15.1.
  inputs.highs-1_9_0-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.9.0.tar.gz";
    flake = false;
  };
  # HiGHS 1.6.0 (2023-09-28): last release of 2023; added so HiGHS has 4 versions
  # evenly spread over its active years (2022/2023/2024/2026), to resolve the
  # evolution the 3-point set could not.
  inputs.highs-1_6_0-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.6.0.tar.gz";
    flake = false;
  };
  inputs.highs-1_15_1-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.15.1.tar.gz";
    flake = false;
  };

  # Campaign 3 additions: more versions per solver, so the timeline of each
  # solver has 6 (GLPK), 6 (CBC) and 8 (HiGHS) points spread over its history.
  # Built with the same rule as the versions already in the study.
  # GLPK 4.57 (2015-11-08) and 4.62 (2017-06-14).
  inputs.glpk-4_57-src = {
    url = "https://ftp.gnu.org/gnu/glpk/glpk-4.57.tar.gz";
    flake = false;
  };
  inputs.glpk-4_62-src = {
    url = "https://ftp.gnu.org/gnu/glpk/glpk-4.62.tar.gz";
    flake = false;
  };
  # CBC 2.10.5 (2020-03-08) and 2.10.12 (2024-08-20); both build against the
  # current nixpkgs COIN-OR stack, like 2.10.8 and 2.10.13.
  inputs.cbc-2_10_5-src = {
    url = "https://github.com/coin-or/Cbc/archive/refs/tags/releases/2.10.5.tar.gz";
    flake = false;
  };
  inputs.cbc-2_10_12-src = {
    url = "https://github.com/coin-or/Cbc/archive/refs/tags/releases/2.10.12.tar.gz";
    flake = false;
  };
  # HiGHS 1.4.2 (2023-02-01), 1.7.2 (2024-07-01), 1.11.0 (2025-06-06),
  # 1.13.1 (2026-02-11).
  inputs.highs-1_4_2-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.4.2.tar.gz";
    flake = false;
  };
  inputs.highs-1_7_2-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.7.2.tar.gz";
    flake = false;
  };
  inputs.highs-1_11_0-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.11.0.tar.gz";
    flake = false;
  };
  inputs.highs-1_13_1-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.13.1.tar.gz";
    flake = false;
  };

  # Era toolchains: for each old release, the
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

  outputs = { self, nixpkgs, glpk-4_60-src, glpk-4_65-src, glpk-4_64-src, cbc-2_9_10-src
    , cbc-2_10_13-src, cbc-2_10_8-src, cbc-2_8_13-src
    , coinutils-2_10_15-src, osi-0_107_10-src, clp-1_16_12-src, cgl-0_59_11-src
    , coinutils-2_9_19-src, osi-0_106_10-src, clp-1_15_12-src, cgl-0_58_11-src
    , highs-1_2_2-src, highs-1_9_0-src, highs-1_15_1-src, highs-1_6_0-src
    , glpk-4_57-src, glpk-4_62-src, cbc-2_10_5-src, cbc-2_10_12-src
    , highs-1_4_2-src, highs-1_7_2-src, highs-1_11_0-src, highs-1_13_1-src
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

      # Build rule for every solver: upstream
      # source with no source patches, built by the nixpkgs recipe; only
      # compiler options needed by this toolchain are added.
      #
      # GLPK: both versions are built the same way. GCC 16 defaults to C23, where
      # `bool` is a keyword, and GLPK's MiniSat (`typedef int bool`) does not
      # compile; upstream recommends an older C standard, so both use -std=gnu17
      # (optimisation flags stay -g -O2). nixpkgs' GLPK 5.0 patches are removed:
      # Sage's error_recovery.patch changes behaviour on fatal errors, and
      # Debian's gcc-15.patch fixes the same `bool` problem in the source (its
      # Debian URL is also no longer served).
      glpkUpstream = version: src: pkgs.glpk.overrideAttrs (_: {
        pname = "glpk";
        inherit version src;
        name = "glpk-${version}";
        patches = [ ];
        env.NIX_CFLAGS_COMPILE = "-std=gnu17";
      });
      glpk460 = glpkUpstream "4.60" glpk-4_60-src;
      glpk457 = glpkUpstream "4.57" glpk-4_57-src;
      glpk462 = glpkUpstream "4.62" glpk-4_62-src;
      glpk464 = glpkUpstream "4.64" glpk-4_64-src;
      glpk465 = glpkUpstream "4.65" glpk-4_65-src;
      glpk50 = glpkUpstream "5.0" pkgs.glpk.src;
      # Cbc 2.9.10 does not compile against the CoinUtils 2.11 / Osi 0.108 /
      # Clp 1.17 / Cgl 0.60 libraries in current nixpkgs. Build it like the
      # upstream Cbc-2.9.10.tgz: one source tree with the matching COIN-OR
      # projects as subdirectories and the top-level meta-configure.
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
      # Cbc 2.8.13 (2015): same approach as 2.9.10 but with the 2015 COIN-OR
      # stack its own `Dependencies` pins (CoinUtils 2.9.19 / Osi 0.106.10 /
      # Clp 1.15.12 / Cgl 0.58.11). The 2.9.x CoinUtils headers use the
      # `register` keyword, which C++17 removed, so -std=gnu++11 is REQUIRED
      # here (not merely era-appropriate).
      cbc2813Unpack = ''
          chmod -R u+w "$sourceRoot"
          cp -r ${coinutils-2_9_19-src}/CoinUtils "$sourceRoot/CoinUtils"
          cp -r ${osi-0_106_10-src}/Osi "$sourceRoot/Osi"
          cp -r ${clp-1_15_12-src}/Clp "$sourceRoot/Clp"
          cp -r ${cgl-0_58_11-src}/Cgl "$sourceRoot/Cgl"
          chmod -R u+w "$sourceRoot"
        '';
      cbc2813 = pkgs.stdenv.mkDerivation {
        pname = "cbc";
        version = "2.8.13";
        src = cbc-2_8_13-src;
        postUnpack = cbc2813Unpack;
        nativeBuildInputs = [ pkgs.pkg-config ];
        buildInputs = [ pkgs.zlib pkgs.bzip2 ];
        # Modern libstdc++ no longer pulls these in transitively, and the 2015
        # configure probes fail to set some HAVE_* macros, so several headers go
        # missing. All injected via the Nix gcc wrapper (NIX_CFLAGS_COMPILE),
        # which appends to every real compile and so cannot be discarded by
        # COIN-OR's configure flag-probe (which here falls back to bare -O).
        # Using C header names (float.h/stdint.h), valid in C and C++, keeps the
        # stack's .c files safe. No source is patched (rule 007). See fixes/009.
        #   -include float.h / stdint.h : DBL_MAX, int types (CoinUtils 2.9.19).
        #   -DHAVE_CMATH=1 : Clp's ClpHelperFunctions.hpp #errors unless one of
        #     HAVE_CMATH / HAVE_MATH_H is set; Clp's configure set neither. This
        #     routes it to <cmath> (a define, harmless to any .c files, which do
        #     not include that C++-only header).
        #   -DCOIN_HAS_CLP / -DCOIN_HAS_OSICLP : Cbc's sources guard the whole
        #     CbcSubProblem class and the clpSolver code behind COIN_HAS_CLP;
        #     Cbc's configure failed to define it, so those classes vanished
        #     ("incomplete type CbcSubProblem"). Cbc 2.8.13 DOES have Clp and
        #     OsiClp in this bundled stack, so defining them is correct, not a
        #     hack. OSICLP added together because the OsiClp glue uses the same
        #     guard and would fail next otherwise.
        env.NIX_CFLAGS_COMPILE =
          "-include float.h -include stdint.h -DHAVE_CMATH=1"
          + " -DCOIN_HAS_CLP=1 -DCOIN_HAS_OSICLP=1";
        configureFlags = [ "--disable-dependency-tracking" ];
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
      cbc2105 = pkgs.cbc.overrideAttrs (_: {
        pname = "cbc";
        version = "2.10.5";
        name = "cbc-2.10.5";
        src = cbc-2_10_5-src;
      });
      cbc21012 = pkgs.cbc.overrideAttrs (_: {
        pname = "cbc";
        version = "2.10.12";
        name = "cbc-2.10.12";
        src = cbc-2_10_12-src;
      });
      highs142 = pkgs.highs.overrideAttrs (old: {
        pname = "highs";
        version = "1.4.2";
        name = "highs-1.4.2";
        src = highs-1_4_2-src;
        # Like 1.2.2: an old release may not know `highs --version`, which
        # nixpkgs' versionCheckHook runs; the version is checked from the
        # solver's run banner instead.
        doInstallCheck = false;
        # HiGHS 1.4.2 writes highs.pc with "${prefix}//nix/store/..." (a doubled
        # slash), and the nixpkgs fixup check rejects that (nixpkgs issue 144170).
        # Repair only that packaging file; the solver sources and binary are
        # untouched. HiGHS 1.6.0 and later generate it correctly.
        postInstall = (old.postInstall or "") + ''
          sed -i 's|''${prefix}//|/|' $out/lib/pkgconfig/highs.pc
        '';
      });
      highs172 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.7.2";
        name = "highs-1.7.2";
        src = highs-1_7_2-src;
      });
      highs1110 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.11.0";
        name = "highs-1.11.0";
        src = highs-1_11_0-src;
      });
      highs1131 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.13.1";
        name = "highs-1.13.1";
        src = highs-1_13_1-src;
      });
      highs122 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.2.2";
        name = "highs-1.2.2";
        src = highs-1_2_2-src;
        # nixpkgs' versionCheckHook runs `highs --version`, an option HiGHS
        # 1.2.2 does not have; the compile itself succeeds. The version is
        # checked from the solver's run banner instead.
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
      highs160 = pkgs.highs.overrideAttrs (_: {
        pname = "highs";
        version = "1.6.0";
        name = "highs-1.6.0";
        src = highs-1_6_0-src;
      });

      # Era builds. Same upstream sources and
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
        glpk-4_57 = requireVersion "GLPK" "4.57" glpk457;
        glpk-4_60 = requireVersion "GLPK" "4.60" glpk460;
        glpk-4_62 = requireVersion "GLPK" "4.62" glpk462;
        glpk-4_64 = requireVersion "GLPK" "4.64" glpk464;
        glpk-4_65 = requireVersion "GLPK" "4.65" glpk465;
        glpk-5_0 = requireVersion "GLPK" "5.0" glpk50;
        cbc-2_8_13 = requireVersion "CBC" "2.8.13" cbc2813;
        cbc-2_9_10 = requireVersion "CBC" "2.9.10" cbc2910;
        cbc-2_10_5 = requireVersion "CBC" "2.10.5" cbc2105;
        cbc-2_10_8 = requireVersion "CBC" "2.10.8" cbc2108;
        cbc-2_10_12 = requireVersion "CBC" "2.10.12" cbc21012;
        cbc-2_10_13 = requireVersion "CBC" "2.10.13" cbc21013;
        highs-1_2_2 = requireVersion "HiGHS" "1.2.2" highs122;
        highs-1_4_2 = requireVersion "HiGHS" "1.4.2" highs142;
        highs-1_6_0 = requireVersion "HiGHS" "1.6.0" highs160;
        highs-1_7_2 = requireVersion "HiGHS" "1.7.2" highs172;
        highs-1_9_0 = requireVersion "HiGHS" "1.9.0" highs190;
        highs-1_11_0 = requireVersion "HiGHS" "1.11.0" highs1110;
        highs-1_13_1 = requireVersion "HiGHS" "1.13.1" highs1131;
        highs-1_15_1 = requireVersion "HiGHS" "1.15.1" highs1151;
      };

      # Solver catalogue: the single
      # source of every target's attributes, read by the Python pipeline with
      # `nix eval --json .#solverTargets`. The Python side keeps no list of its
      # own, so Nix and Python cannot drift apart. `compiler` and `out_path` are
      # EVALUATED from the toolchain that builds each target (not hand-written):
      # moving nixpkgs updates them automatically, so the verification always
      # checks the binary against the compiler that actually built it.
      #
      # `compiler` = stdenv.cc.cc.version of the toolchain used by the target:
      #   current builds -> pkgs (GCC 16.2.0 at the pinned nixpkgs)
      #   era builds     -> the era nixpkgs (GCC 5.3.0 / 7.3.0 / 9.3.0 / 10.3.0,
      #                     verified 2026-11-06)
      # `reported_version` = the banner string; equal to `version` except
      #   HiGHS 1.2.2, whose binary prints 1.2.1.
      executableOf = solver:
        if solver == "GLPK" then "glpsol"
        else if solver == "CBC" then "cbc"
        else "highs";
      mkTarget = { solver, version, attr, toolchain, nixpkgsRev, compiler, package
                 , releaseDate, reportedVersion ? version }: {
        inherit solver version attr toolchain compiler;
        nixpkgs = nixpkgsRev;
        release_date = releaseDate;
        reported_version = reportedVersion;
        executable = executableOf solver;
        out_path = package.outPath;
      };
      currentGcc = pkgs.stdenv.cc.cc.version;       # 16.2.0 at the pinned nixpkgs
      solverTargets = {
        # Current toolchain (GCC 16.2.0). release_date sources: GNU tarball
        # Last-Modified (GLPK), GitHub tag commit date (CBC, HiGHS).
        glpk-4_60 = mkTarget { solver = "GLPK"; version = "4.60"; attr = "glpk-4_60";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.glpk-4_60; releaseDate = "2016-04-01"; };
        glpk-4_57 = mkTarget { solver = "GLPK"; version = "4.57"; attr = "glpk-4_57";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.glpk-4_57; releaseDate = "2015-11-08"; };
        glpk-4_62 = mkTarget { solver = "GLPK"; version = "4.62"; attr = "glpk-4_62";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.glpk-4_62; releaseDate = "2017-06-14"; };
        glpk-4_64 = mkTarget { solver = "GLPK"; version = "4.64"; attr = "glpk-4_64";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.glpk-4_64; releaseDate = "2017-12-02"; };
        glpk-4_65 = mkTarget { solver = "GLPK"; version = "4.65"; attr = "glpk-4_65";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.glpk-4_65; releaseDate = "2018-02-16"; };
        glpk-5_0 = mkTarget { solver = "GLPK"; version = "5.0"; attr = "glpk-5_0";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.glpk-5_0; releaseDate = "2020-12-16"; };
        cbc-2_8_13 = mkTarget { solver = "CBC"; version = "2.8.13"; attr = "cbc-2_8_13";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.cbc-2_8_13; releaseDate = "2015-01-18"; };
        cbc-2_9_10 = mkTarget { solver = "CBC"; version = "2.9.10"; attr = "cbc-2_9_10";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.cbc-2_9_10; releaseDate = "2019-02-23"; };
        cbc-2_10_5 = mkTarget { solver = "CBC"; version = "2.10.5"; attr = "cbc-2_10_5";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.cbc-2_10_5; releaseDate = "2020-03-08"; };
        cbc-2_10_8 = mkTarget { solver = "CBC"; version = "2.10.8"; attr = "cbc-2_10_8";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.cbc-2_10_8; releaseDate = "2022-05-05"; };
        cbc-2_10_12 = mkTarget { solver = "CBC"; version = "2.10.12"; attr = "cbc-2_10_12";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.cbc-2_10_12; releaseDate = "2024-08-20"; };
        cbc-2_10_13 = mkTarget { solver = "CBC"; version = "2.10.13"; attr = "cbc-2_10_13";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.cbc-2_10_13; releaseDate = "2026-03-11"; };
        highs-1_2_2 = mkTarget { solver = "HiGHS"; version = "1.2.2"; attr = "highs-1_2_2";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_2_2; releaseDate = "2022-04-08"; reportedVersion = "1.2.1"; };
        highs-1_4_2 = mkTarget { solver = "HiGHS"; version = "1.4.2"; attr = "highs-1_4_2";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_4_2; releaseDate = "2023-02-01"; };
        highs-1_6_0 = mkTarget { solver = "HiGHS"; version = "1.6.0"; attr = "highs-1_6_0";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_6_0; releaseDate = "2023-09-28"; };
        highs-1_7_2 = mkTarget { solver = "HiGHS"; version = "1.7.2"; attr = "highs-1_7_2";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_7_2; releaseDate = "2024-07-01"; };
        highs-1_9_0 = mkTarget { solver = "HiGHS"; version = "1.9.0"; attr = "highs-1_9_0";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_9_0; releaseDate = "2024-12-21"; };
        highs-1_11_0 = mkTarget { solver = "HiGHS"; version = "1.11.0"; attr = "highs-1_11_0";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_11_0; releaseDate = "2025-06-06"; };
        highs-1_13_1 = mkTarget { solver = "HiGHS"; version = "1.13.1"; attr = "highs-1_13_1";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_13_1; releaseDate = "2026-02-11"; };
        highs-1_15_1 = mkTarget { solver = "HiGHS"; version = "1.15.1"; attr = "highs-1_15_1";
          toolchain = "current"; nixpkgsRev = "13e53762c5af"; compiler = currentGcc;
          package = solvers.highs-1_15_1; releaseDate = "2026-07-02"; };
        # Era toolchains: compiler evaluated
        # from each era nixpkgs, so it tracks the pinned old toolchain exactly.
        glpk-4_60-era = mkTarget { solver = "GLPK"; version = "4.60"; attr = "glpk-4_60-era";
          toolchain = "nixos-16.03"; nixpkgsRev = "dda40aa8d18c"; compiler = p1603.stdenv.cc.cc.version;
          package = eraSolvers.glpk-4_60-era; releaseDate = "2016-04-01"; };
        glpk-5_0-era = mkTarget { solver = "GLPK"; version = "5.0"; attr = "glpk-5_0-era";
          toolchain = "nixos-20.09"; nixpkgsRev = "1c1f5649bb9c"; compiler = p2009.stdenv.cc.cc.version;
          package = eraSolvers.glpk-5_0-era; releaseDate = "2020-12-16"; };
        cbc-2_9_10-era = mkTarget { solver = "CBC"; version = "2.9.10"; attr = "cbc-2_9_10-era";
          toolchain = "nixos-18.09"; nixpkgsRev = "a7e559a55045"; compiler = p1809.stdenv.cc.cc.version;
          package = eraSolvers.cbc-2_9_10-era; releaseDate = "2019-02-23"; };
        highs-1_2_2-era = mkTarget { solver = "HiGHS"; version = "1.2.2"; attr = "highs-1_2_2-era";
          toolchain = "nixos-21.11"; nixpkgsRev = "eabc38219184"; compiler = p2111.stdenv.cc.cc.version;
          package = eraSolvers.highs-1_2_2-era; releaseDate = "2022-04-08"; reportedVersion = "1.2.1"; };
      };

      # Instance set.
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
          ./etapa2/src/pipeline/logger.py
          ./etapa2/src/pipeline/instances/__init__.py
          ./etapa2/src/pipeline/instances/orlib_scp_to_mps.py
          (lib.fileset.fileFilter (file: file.hasExt "txt" || file.name == "SHA256SUMS") ./data/raw/orlib)
        ];
      };
      instances = pkgs.runCommand "orlib-scp-instances" {
        nativeBuildInputs = [ pkgs.python3 ];
        PYTHONDONTWRITEBYTECODE = "1";
      } ''
        cd ${instanceInputs}/etapa2/src
        python3 -m pipeline.instances.orlib_scp_to_mps build \
          --raw-dir ${instanceInputs}/data/raw/orlib --out "$out"
      '';

      # Expected SHA-256 of every built model, committed (design section 7.4).
      expectedMps = ./data/expected/orlib-mps.sha256;

      # Pipeline code, its tests and the data the tests read.
      pipelineTestInputs = lib.fileset.toSource {
        root = ./.;
        fileset = lib.fileset.unions [ ./etapa2/src ./data/raw/orlib ./data/expected ];
      };

      # Pinned analysis environment.
      analysisPython = pkgs.python3.withPackages (ps: [
        ps.pandas ps.polars ps.matplotlib ps.jupyterlab ps.nbconvert ps.ipykernel
        ps.numpy ps.scipy ps.statsmodels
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
      # Solver catalogue as a flake output, read by the Python pipeline with
      # `nix eval --json .#solverTargets`.
      # Evaluating this needs only the nixpkgs sources (no build), so it works
      # without the binary cache.
      solverTargets = solverTargets;

      # Era builds are packages but not part of `nix flake check` yet: building
      # them needs the old toolchains from cache.nixos.org, which not every
      # machine reaches.
      packages.${system} = solvers // eraSolvers // {
        inherit instances;
        # Resource measurement for the harness (max RSS, user/sys CPU). Measuring
        # from Python with wait4 would include the harness's own RSS copied at
        # fork.
        gnu-time = pkgs.time;
        # Unmodified nixpkgs baselines from the earlier profile inventory
        # Not study targets.
        # (cbc-2_10_12 was a baseline here; it is now a study target in `solvers`.)
        highs-1_14_0 = requireVersion "HiGHS" "1.14.0" pkgs.highs;
      };

      apps.${system} = {
        # Build and verify solver binaries: probe-solves + ELF compiler check,
        # per-target manifest.
        prepare-solvers = mkApp "prepare-solvers" [ pkgs.python3 pkgs.git pkgs.nix ] ''
          export PYTHONPATH="$root/etapa2/src''${PYTHONPATH:+:$PYTHONPATH}"
          exec python3 -m pipeline.solvers.prepare_solvers "$@"
        '';
        # Generate an experimental design (DOE) the harness runs: full factorial
        # of solver versions x instances, replicated and randomised with recorded
        # seeds. `nix` is a runtime input
        # because it reads the solver catalogue through `nix eval`.
        make-design = mkApp "make-design" [ pkgs.python3 pkgs.git pkgs.nix ] ''
          export PYTHONPATH="$root/etapa2/src''${PYTHONPATH:+:$PYTHONPATH}"
          exec python3 -m pipeline.design.make_design "$@"
        '';
        # Read each run's raw solver output into one tidy table (status, objective,
        # gap) for analysis. Reads only
        # local files, so it needs no `nix`.
        collect-results = mkApp "collect-results" [ pkgs.python3 pkgs.git ] ''
          export PYTHONPATH="$root/etapa2/src''${PYTHONPATH:+:$PYTHONPATH}"
          exec python3 -m pipeline.analysis.results "$@"
        '';
        # Run an experimental design and keep the raw output we analyse.
        # `nix` is a runtime input because the
        # runner builds .#gnu-time, .#instances and each solver through Nix as it
        # measures; GNU time is reached by its store path, not from PATH.
        harness = mkApp "harness" [ pkgs.python3 pkgs.git pkgs.nix ] ''
          export PYTHONPATH="$root/etapa2/src''${PYTHONPATH:+:$PYTHONPATH}"
          exec python3 -m pipeline.harness.run_harness "$@"
        '';
        # Execute every notebook under analysis/<run>/ and write HTML next to it.
        analysis = mkApp "analysis" [ analysisPython pkgs.git ] ''
          shopt -s nullglob
          notebooks=(analysis/*/analysis.ipynb)
          if [ ''${#notebooks[@]} -eq 0 ]; then
            echo "analysis: no notebooks under analysis/*/ yet" >&2
            exit 1
          fi
          exec jupyter nbconvert --execute --to html "''${notebooks[@]}" "$@"
        '';
        # Render the HTML slide deck to PDF via slides/build-pdf.sh (Gotenberg /
        # Chromium), the same tool and model as the Etapa 1 deck: a
        # self-contained HTML file using the shared template/CSS
        # (@page { size: 1280px 720px }, honored by Gotenberg's
        # preferCssPageSize). Chain: content(HTML) -> PDF. Default source is the
        # Etapa 2 deck; pass a path to render another. Needs Docker for the
        # ephemeral Gotenberg, or a Gotenberg already at $GOTENBERG_URL.
        slides = mkApp "slides" [ pkgs.bash pkgs.curl pkgs.git ] ''
          source="''${1:-slides/parcial-etapa2.html}"
          if [ ! -f "$source" ]; then
            echo "slides: deck '$source' not found" >&2
            exit 1
          fi
          # build-pdf.sh cd's into slides/ and resolves its argument from there,
          # so pass the path relative to slides/ (strip a leading "slides/").
          relative="''${source#slides/}"
          exec bash slides/build-pdf.sh "$relative"
        '';
      };

      # `nix flake check`: the six current solver builds and the pipeline checks.
      checks.${system} = solvers // {
        # Unit tests of etapa2/src.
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
        # Catalogue integrity: every
        # current-toolchain catalogue entry has a matching package with the same
        # version and store path, and vice versa. Evaluation only; no solver is
        # built. Era entries are excluded here because their packages are not in
        # `nix flake check` (they need cache.nixos.org, decision 004).
        solver-catalog =
          let
            currentCatalog = lib.filterAttrs (_: t: t.toolchain == "current") solverTargets;
            catalogJson = pkgs.writeText "catalog.json" (builtins.toJSON currentCatalog);
            # name -> {version, out_path} straight from the packages under study.
            packageMeta = lib.mapAttrs (_: p: { version = p.version; out_path = p.outPath; }) solvers;
            packageJson = pkgs.writeText "packages.json" (builtins.toJSON packageMeta);
          in
          pkgs.runCommand "solver-catalog" { nativeBuildInputs = [ pkgs.python3 ]; } ''
            python3 - "${catalogJson}" "${packageJson}" <<'PY'
            import json, sys
            catalog = json.load(open(sys.argv[1]))
            packages = json.load(open(sys.argv[2]))
            errors = []
            cat_attrs, pkg_attrs = set(catalog), set(packages)
            for missing in sorted(cat_attrs - pkg_attrs):
                errors.append(f"catalogue entry {missing!r} has no package")
            for missing in sorted(pkg_attrs - cat_attrs):
                errors.append(f"package {missing!r} is not in the catalogue")
            for attr in sorted(cat_attrs & pkg_attrs):
                c, p = catalog[attr], packages[attr]
                if c["version"] != p["version"]:
                    errors.append(f"{attr}: catalogue version {c['version']} != package {p['version']}")
                if c["out_path"] != p["out_path"]:
                    errors.append(f"{attr}: catalogue out_path != package out_path")
            if errors:
                print("\n".join(errors), file=sys.stderr)
                sys.exit(1)
            print(f"catalogue and {len(pkg_attrs)} packages agree")
            PY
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
