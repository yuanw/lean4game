# Local lean4game + v4.36.0 Games (via lean-flakes)

Run the Lean Game Server ([adam.math.hhu.de](https://adam.math.hhu.de/) / [leanprover-community/lean4game](https://github.com/leanprover-community/lean4game)) and all Lean `v4.36.0` games from `adam.math.hhu.de` locally using [yuanw/lean-flakes](https://github.com/yuanw/lean-flakes).

All Lean dependencies (`mathlib`, `i18n`, `GameServer`, and `verbose`) are provided from the Nix store—no `elan`, no `lake exe cache get`, and no compiling Mathlib.

## Included Games (Lean `v4.36.0`)

- `VerboseReintroductionToProofs` — [emilyriehl/VerboseReintroductionToProofs](https://github.com/emilyriehl/VerboseReintroductionToProofs)
- `ReintroductionToProofs` — [emilyriehl/ReintroductionToProofs](https://github.com/emilyriehl/ReintroductionToProofs)
- `nng4` — [leanprover-community/nng4](https://github.com/leanprover-community/nng4) (Natural Number Game)
- `stg4` — [djvelleman/stg4](https://github.com/djvelleman/stg4) (Set Theory Game)
- `robo` — [hhu-adam/robo](https://github.com/hhu-adam/robo) (Robo / Scribble)
- `numbertheorygame` — [k88-b/numbertheorygame](https://github.com/k88-b/numbertheorygame) (Number Theory Game)
- `lean-server-vector-calculus-game` — [andrewpringle/lean-server-vector-calculus-game](https://github.com/andrewpringle/lean-server-vector-calculus-game) (Vector Calculus in Lean)

## Quick Start

1. Clone with submodules (if cloning fresh):

   ```sh
   git clone --recurse-submodules <repo-url>
   cd lean4game
   ```

2. Enter the Nix dev shell (or allow direnv):

   ```sh
   direnv allow   # or: nix develop
   ```

3. Build all games (generates `<game>/.lake/gamedata/game.json` using prebuilt Nix store deps):

   ```sh
   npm run build:games
   ```

4. Install `leangame` Node dependencies and start the server:

   ```sh
   npm run install:server
   npm start
   ```

5. Open http://localhost:3000/ in your browser—all built local games appear on the landing page (or visit e.g. http://localhost:3000/g/local/VerboseReintroductionToProofs directly).

## Spoiler-Free Exercises (Emacs / CLI)

You can generate spoiler-free `.lean` exercise files under `<game>/Exercises/` (with proof bodies replaced by `sorry` and `Hint`/`Conclusion` blocks stripped) to solve levels directly in Emacs (`lean4-mode`) or from the CLI:

```sh
# Generate for specific games
npm run gen:exercises -- nng4 stg4

# Or generate for all 7 included games
npm run gen:exercises -- --all

# Overwrite existing exercise files (default preserves your work)
npm run gen:exercises -- --force nng4
```

Then check an exercise from the CLI (inside `direnv allow` or `nix develop`):

```sh
(cd numbertheorygame && lake env lean Exercises/Divisibility/L01_first_proof.lean)
```

Or open any file under `<game>/Exercises/` in Emacs with `envrc` / `direnv` active so `lean4-mode` picks up the Nix-wrapped `lake`.

## How it works

- `leangame/` (`leanprover-community/lean4game`) and the game repos sit side by side as git submodules. In dev mode (`npm start`), `leangame` automatically discovers sibling game folders that have `.lake/gamedata/game.json`.
- `flake.nix` imports `yuanw/lean-flakes`'s `flakeModule` and follows its pinned `nixpkgs` so Mathlib substitutes prebuilt from `cache.nixos.org` and `lean4math.cachix.org`.
- `i18n`, `GameServer`, and `verbose` are built with `pkgs.leanPackages.buildLakePackage` and passed via `leanDeps`.
- `leangame`'s server sanitizes child process environment variables (`server/src/utils/childEnv.ts`), stripping `LAKE_OVERRIDES` and `LEAN_PATH` while keeping `PATH`. The `lake` wrapper in `devShells.default` bakes in the Nix store `lake-overrides.json` path as a fallback so `lake serve --` spawned by `leangame` resolves all Lean packages from the store without modifying `leangame`.
