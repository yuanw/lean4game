#!/usr/bin/env python3
"""Generate spoiler-free exercise files for lean4game submodules.

Usage:
  python3 scripts/gen-exercises.py numbertheorygame VerboseReintroductionToProofs
  python3 scripts/gen-exercises.py --all
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ALL_GAMES = [
    "VerboseReintroductionToProofs",
    "ReintroductionToProofs",
    "nng4",
    "stg4",
    "robo",
    "numbertheorygame",
    "lean-server-vector-calculus-game",
]

# Top-level commands that can appear after a `Statement ... := by` proof block.
POST_STATEMENT_RE = re.compile(
    r"^(Conclusion|end\b|NewTactic|NewTheorem|NewDefinition|OnlyTactic|OnlyTheorem|"
    r"DisabledTactic|DisabledTheorem|TheoremDoc|DefinitionDoc|TacticDoc|TheoremTab|"
    r"Statement\b|/--|/-!)"
)


def skip_string_literal(text: str, start: int) -> int:
    """Given index `start` at an opening `"`, return index just after closing `"`."""
    i = start + 1
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == '"':
            return i + 1
        i += 1
    return n


def strip_conclusion_blocks(text: str) -> str:
    """Remove `Conclusion "..."` blocks (single or multi-line)."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        m = re.search(r'(?m)^Conclusion\s*"', text[i:])
        if not m:
            out.append(text[i:])
            break
        out.append(text[i : i + m.start()])
        quote_pos = i + m.end() - 1
        end_pos = skip_string_literal(text, quote_pos)
        # Consume trailing newline(s) after the removed Conclusion block.
        while end_pos < n and text[end_pos] in " \t":
            end_pos += 1
        if end_pos < n and text[end_pos] == "\n":
            end_pos += 1
        i = end_pos
    return "".join(out)


def strip_statement_proofs(text: str) -> str:
    """Replace the proof body of every `Statement ... := by` block with `  sorry`."""
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        if re.match(r"^Statement\b", line):
            # Copy Statement header lines until we see `:= by` (possibly on a later line).
            found_by = False
            while i < n:
                cur = lines[i]
                by_match = re.search(r":=\s*by\b", cur)
                if by_match:
                    # Keep everything up through `:= by`, drop any inline tactic after `by`.
                    out.append(cur[: by_match.end()] + "\n")
                    out.append("  sorry\n\n")
                    i += 1
                    found_by = True
                    break
                out.append(cur)
                i += 1

            if found_by:
                # Skip proof body lines until the next top-level command or EOF.
                while i < n:
                    if POST_STATEMENT_RE.match(lines[i]):
                        break
                    i += 1
            continue

        out.append(line)
        i += 1

    return "".join(out)


def transform_level(src: str) -> str | None:
    """Return spoiler-free exercise source, or None if the file has no Statement."""
    if not re.search(r"(?m)^Statement\b", src):
        return None
    result = strip_statement_proofs(src)
    result = strip_conclusion_blocks(result)
    # Collapse excessive blank lines.
    result = re.sub(r"\n{3,}", "\n\n", result).rstrip() + "\n"
    return result


def exclude_exercises_in_git(game_dir: Path) -> None:
    """Add `Exercises/` to the submodule's local git info/exclude so git status stays clean."""
    try:
        exclude_path = subprocess.check_output(
            ["git", "-C", str(game_dir), "rev-parse", "--git-path", "info/exclude"],
            text=True,
        ).strip()
    except subprocess.CalledProcessError:
        return

    exclude_file = Path(exclude_path)
    if not exclude_file.is_absolute():
        exclude_file = game_dir / exclude_file
    exclude_file.parent.mkdir(parents=True, exist_ok=True)

    existing = exclude_file.read_text() if exclude_file.exists() else ""
    if "Exercises/" not in existing.splitlines():
        with exclude_file.open("a") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write("Exercises/\n")


def generate_for_game(game_name: str, force: bool = False) -> tuple[int, int]:
    game_dir = ROOT / game_name
    levels_dir = game_dir / "Game" / "Levels"
    if not levels_dir.is_dir():
        raise FileNotFoundError(f"Levels directory not found: {levels_dir}")

    exercises_dir = game_dir / "Exercises"
    created = 0
    skipped = 0

    for level_file in sorted(levels_dir.rglob("*.lean")):
        rel = level_file.relative_to(levels_dir)
        # Skip top-level world aggregator / helper files outside world subdirectories.
        if len(rel.parts) < 2:
            continue

        transformed = transform_level(level_file.read_text())
        if transformed is None:
            continue

        dest = exercises_dir / rel
        if dest.exists() and not force:
            skipped += 1
            continue

        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(transformed)
        created += 1

    exclude_exercises_in_git(game_dir)
    return created, skipped


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate spoiler-free Lean exercises from lean4game level files."
    )
    parser.add_argument("games", nargs="*", help="Game directory names (e.g. numbertheorygame)")
    parser.add_argument("--all", action="store_true", help="Generate for all included games")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing exercise files (default preserves your work)",
    )
    args = parser.parse_args()

    targets = ALL_GAMES if args.all else args.games
    if not targets:
        parser.print_help()
        return 1

    for game in targets:
        created, skipped = generate_for_game(game, force=args.force)
        print(f"{game}: generated {created} exercises (skipped {skipped} existing) -> {game}/Exercises/")

    return 0


if __name__ == "__main__":
    sys.exit(main())
