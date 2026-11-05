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
  inputs.highs-1_2_2-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.2.2.tar.gz";
    flake = false;
  };
  inputs.highs-1_15_1-src = {
    url = "https://github.com/ERGO-Code/HiGHS/archive/refs/tags/v1.15.1.tar.gz";
    flake = false;
  };

  outputs = { nixpkgs, glpk-4_60-src, cbc-2_9_10-src, cbc-2_10_13-src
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
      });
      cbc2910 = pkgs.cbc.overrideAttrs (_: {
        pname = "cbc";
        version = "2.9.10";
        name = "cbc-2.9.10";
        src = cbc-2_9_10-src;
      });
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
      };

      devShells.${system}.default = pkgs.mkShell {
        packages = [ pkgs.cbc pkgs.glpk pkgs.highs ];
      };
    };
}
