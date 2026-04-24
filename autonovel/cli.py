"""Package-level CLI dispatcher for autonovel."""

from __future__ import annotations

import argparse
import runpy
import sys

from autonovel.config import get_settings
from autonovel.preflight import print_preflight, run_preflight

SETTINGS = get_settings()


def _run_script(script_name: str, args: list[str]):
    script_path = SETTINGS.base_dir / script_name
    if not script_path.exists():
        raise SystemExit(f"找不到脚本: {script_path}")
    if args and args[0] == "--":
        args = args[1:]
    old_argv = sys.argv[:]
    try:
        sys.argv = [str(script_path), *args]
        runpy.run_path(str(script_path), run_name="__main__")
    finally:
        sys.argv = old_argv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Autonovel command dispatcher")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Run local preflight checks")
    check_parser.add_argument("--phase", choices=["foundation", "drafting", "revision", "export"], default=None)
    check_parser.add_argument("--strict", action="store_true", help="Treat empty structured files as failures")

    pipeline_parser = subparsers.add_parser("pipeline", help="Run run_pipeline.py")
    pipeline_parser.add_argument("args", nargs=argparse.REMAINDER)

    eval_parser = subparsers.add_parser("evaluate", help="Run evaluate.py")
    eval_parser.add_argument("args", nargs=argparse.REMAINDER)

    audio_parser = subparsers.add_parser("audio-single", help="Run gen_audio_single.py")
    audio_parser.add_argument("args", nargs=argparse.REMAINDER)

    return parser


def main():
    args = build_parser().parse_args()
    if args.command == "check":
        ok = print_preflight(run_preflight(phase=args.phase, strict=args.strict))
        raise SystemExit(0 if ok else 1)
    if args.command == "pipeline":
        _run_script("run_pipeline.py", args.args)
    elif args.command == "evaluate":
        _run_script("evaluate.py", args.args)
    elif args.command == "audio-single":
        _run_script("gen_audio_single.py", args.args)


if __name__ == "__main__":
    main()
