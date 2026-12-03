{
  description = "Run lean4game (adam.math.hhu.de) and VerboseReintroductionToProofs locally with yuanw/lean-flakes";

  inputs = {
    lean-flakes.url = "github:yuanw/lean-flakes";
    nixpkgs.follows = "lean-flakes/nixpkgs";
    flake-parts.follows = "lean-flakes/flake-parts";

    lean-i18n = {
      url = "github:hhu-adam/lean-i18n/v4.36.0";
      flake = false;
    };
    game-server = {
      url = "github:hhu-adam/GameServer/v4.36.0";
      flake = false;
    };
    verbose-lean4 = {
      url = "github:emilyriehl/verbose-lean4/lean4game-v4.36";
      flake = false;
    };
    verbose-reintro = {
      url = "github:emilyriehl/VerboseReintroductionToProofs";
      flake = false;
    };
  };

  outputs = inputs @ { flake-parts, ... }:
    flake-parts.lib.mkFlake { inherit inputs; } {
      systems = [ "aarch64-darwin" "aarch64-linux" "x86_64-darwin" "x86_64-linux" ];
      imports = [ inputs.lean-flakes.flakeModule ];

      perSystem = { config, pkgs, lib, ... }:
        let
          lp = pkgs.leanPackages;
          toolchain = lp.lean4;

          i18n = lp.buildLakePackage {
            pname = "i18n";
            version = toolchain.version;
            src = inputs.lean-i18n;
            lean4 = toolchain;
            leanPackageName = "i18n";
            leanDeps = [ lp.Cli lp.batteries ];
          };

          gameServer = lp.buildLakePackage {
            pname = "GameServer";
            version = toolchain.version;
            src = inputs.game-server;
            lean4 = toolchain;
            leanPackageName = "GameServer";
            leanDeps = [ lp.batteries i18n lp.importGraph ];
          };

          verbose = lp.buildLakePackage {
            pname = "verbose";
            version = toolchain.version;
            src = inputs.verbose-lean4;
            lean4 = toolchain;
            leanPackageName = "verbose";
            leanDeps = [ lp.mathlib ];
          };

          deps = config.packages.default.passthru.allLeanDeps;

          lakeOverrides = pkgs.writeText "lake-overrides.json" (builtins.toJSON {
            schemaVersion = "1.2.0";
            packages = map (dep: {
              type = "path";
              name = dep.passthru.lakePackageName or dep.pname;
              inherited = false;
              dir = dep.outPath;
            }) deps;
          });

          # lean4game's server/src/utils/childEnv.ts strips LAKE_OVERRIDES and
          # LEAN_PATH when spawning `lake serve --`, keeping only PATH. Baking
          # the store overrides path in as a fallback lets lean4game spawn
          # `lake serve` with all prebuilt Nix store deps intact.
          #
          # Also, `lake serve` normally sets LAKE=<real lake> before exec'ing
          # `lean --server`, which causes `lean --server` to invoke the unwrapped
          # `lake setup-file` without `--packages`. For `serve`, run `lean --server`
          # inside `lake env` with `LAKE=$0` so `setup-file` goes through this wrapper.
          lake = pkgs.writeShellScriptBin "lake" ''
            real="${toolchain}/bin/lake"
            overrides="''${LAKE_OVERRIDES:-${lakeOverrides}}"
            case "''${1-}" in
              serve)
                shift
                if [[ "''${1-}" == "--" ]]; then shift; fi
                if [[ -n "$overrides" ]]; then
                  exec "$real" --packages="$overrides" env "${pkgs.coreutils}/bin/env" LAKE="$0" "${toolchain}/bin/lean" --server "$@"
                fi
                exec "$real" serve -- "$@"
                ;;
              build | query | setup-file | lean | env | exe | check-build)
                if [[ -n "$overrides" && " $* " != *--packages* ]]; then
                  exec "$real" --packages="$overrides" "$@"
                fi
                ;;
            esac
            exec "$real" "$@"
          '';
        in
        {
          lean = {
            src = inputs.verbose-reintro;
            packageName = "Game";
            mathlib = true;
            leanDeps = [ i18n gameServer verbose ];
          };

          packages = {
            inherit i18n gameServer verbose;
          };

          devShells.default = lib.mkForce (pkgs.mkShell {
            packages = [
              lake
              toolchain
              pkgs.nodejs_26
            ];

            LEAN_PATH = lib.concatStringsSep ":"
              (map (dep: "${dep}/.lake/build/lib/lean") deps);
            LAKE_OVERRIDES = lakeOverrides;
            MATHLIB_NO_CACHE_ON_UPDATE = "1";
          });
        };
    };

  nixConfig = {
    extra-substituters = [ "https://lean4math.cachix.org" ];
    extra-trusted-public-keys = [ "lean4math.cachix.org-1:lo4ur+c1M7f5i9VqM0YzEdZ1KpzXdlVqmFfrqfxmY5g=" ];
  };
}
