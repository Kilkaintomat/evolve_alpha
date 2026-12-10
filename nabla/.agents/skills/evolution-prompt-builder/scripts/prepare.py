"""Launch evolution-prompt-builder from the paired evolution engine."""
from pathlib import Path
import zipfile
import sys

NABLA = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(NABLA / "scripts"))
from evolution_engine import invoke

if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] != ["launch"]:
        from idea_seeds import prepare_args
        try:
            if "--help" in args or "-h" in args:
                print("Idea-loop: --seeds RUN/result.json [--idea-id ID] [--idea-program ID PATH]", flush=True)
            else:
                args = prepare_args(args, NABLA)
        except (ValueError, OSError, KeyError, zipfile.BadZipFile) as exc:
            sys.exit(str(exc))
        args.insert(0, "prepare")
    raise SystemExit(invoke(NABLA, "evolution_prompt_builder.py", *args))
