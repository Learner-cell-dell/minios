import argparse
import sys
from pathlib import Path
from minios.shell import MiniOSError, MiniOSShell


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="minios")
    parser.add_argument("--script", default=None)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    shell = MiniOSShell(seed=args.seed)
    if args.script is not None:
        script_path = Path(args.script)
        if not script_path.is_file():
            print(str(MiniOSError("NO_SCRIPT", f"Cannot open script: {args.script}")))
            return 1
        try:
            with script_path.open("r", encoding="utf-8") as fh:
                shell.run_stream(fh, interactive=False)
        except OSError as exc:
            print(str(MiniOSError("SCRIPT_ERR", f"Failed reading script: {exc}")))
            return 1
        return 0

    shell.run_stream(sys.stdin, interactive=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())