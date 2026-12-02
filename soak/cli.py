import argparse
import json
import sys
from pathlib import Path
from .runner import run
from .verify import verify
from .preflight import preflight


def main():
    parser = argparse.ArgumentParser(description="Run a bounded soak test")
    parser.add_argument("config", help="JSON run configuration or 'verify'")
    parser.add_argument("output_dir", nargs="?", help="Run directory when verifying")
    parser.add_argument("--output", help="New output directory")
    parser.add_argument("--require-authenticity", action="store_true",
                        help="Require an external-key-authenticated run when verifying")
    args = parser.parse_args()
    try:
        if args.require_authenticity and args.config != "verify":
            raise ValueError("--require-authenticity is valid only with verify")
        if args.config == "preflight":
            if not args.output_dir or args.output:
                raise ValueError("usage: soak.cli preflight CONFIG.json")
            result = preflight(args.output_dir)
            print(json.dumps(result))
            return 0 if result["ready"] else 2
        if args.config == "verify":
            if not args.output_dir or args.output:
                raise ValueError("usage: soak.cli verify RUN_DIR")
            result = verify(args.output_dir, require_authenticity=args.require_authenticity)
            print(json.dumps(result))
            return 0
        if not args.output or args.output_dir:
            raise ValueError("run requires --output NEW_DIR")
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
        summary = run(config, args.output)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"soak: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary))
    return 0 if summary["outcome"] == "pass" else 1

if __name__ == "__main__":
    sys.exit(main())
