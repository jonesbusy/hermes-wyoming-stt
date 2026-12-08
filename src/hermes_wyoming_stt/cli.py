"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence

from .bridge import is_available, resolve_uri, transcribe_file


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hermes-wyoming-stt")
    sub = parser.add_subparsers(dest="command", required=True)
    t = sub.add_parser("transcribe", help="transcribe an audio file")
    t.add_argument("file")
    t.add_argument("--uri")
    t.add_argument("--language")
    t.add_argument("--timeout", type=float)
    c = sub.add_parser("check", help="check that the server is reachable")
    c.add_argument("--uri")
    args = parser.parse_args(argv)

    if args.command == "transcribe":
        result = transcribe_file(args.file, uri=args.uri, language=args.language,
                                 timeout=args.timeout)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["success"] else 1
    uri = resolve_uri(args.uri)
    available = is_available(uri)
    print(json.dumps({"available": available, "uri": uri}))
    return 0 if available else 1


if __name__ == "__main__":
    raise SystemExit(main())
