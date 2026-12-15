#!/usr/bin/env python3
"""tomlq — query, validate, and convert TOML files from the command line.

Zero dependencies (Python 3.11+ standard library only, via tomllib).

Usage:
    tomlq get <file.toml> <dotted.path>     Print the value at a dotted path
    tomlq keys <file.toml> [dotted.path]    List keys at a path (default: root)
    tomlq check <file.toml>                 Validate TOML syntax
    tomlq to-json <file.toml>               Convert TOML to JSON
    tomlq flatten <file.toml>               Print every leaf as dotted.path = value

Dotted paths support table keys and array indexes, e.g.
    tomlq get pyproject.toml project.dependencies
    tomlq get config.toml servers.0.host
Keys containing dots can be quoted:  tomlq get app.toml '"a.b".c'
"""

import argparse
import json
import sys
import tomllib
from datetime import date, datetime, time


def load(path):
    """Load and parse a TOML file, exiting with a clear error on failure."""
    try:
        with open(path, "rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError:
        sys.exit(f"tomlq: no such file: {path}")
    except tomllib.TOMLDecodeError as exc:
        sys.exit(f"tomlq: invalid TOML in {path}: {exc}")


def split_path(path):
    """Split a dotted path into segments, honouring double-quoted keys."""
    segments, buf, in_quotes = [], [], False
    for ch in path:
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == "." and not in_quotes:
            segments.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    segments.append("".join(buf))
    return [s for s in segments if s != ""]


def resolve(data, path):
    """Walk `data` along a dotted path; raise KeyError with context if missing."""
    node = data
    walked = []
    for seg in split_path(path):
        walked.append(seg)
        if isinstance(node, dict):
            if seg not in node:
                raise KeyError(".".join(walked))
            node = node[seg]
        elif isinstance(node, list):
            if not seg.lstrip("-").isdigit():
                raise KeyError(f"{'.'.join(walked)} (not an array index)")
            idx = int(seg)
            if not -len(node) <= idx < len(node):
                raise KeyError(f"{'.'.join(walked)} (index out of range, len={len(node)})")
            node = node[idx]
        else:
            raise KeyError(f"{'.'.join(walked)} (parent is a {type(node).__name__}, not a table/array)")
    return node


def render(value):
    """Render a TOML value for terminal output."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, (dict, list)):
        return json.dumps(value, indent=2, default=str)
    return str(value)


def flatten(node, prefix=""):
    """Yield (dotted_path, leaf_value) for every leaf in a TOML structure."""
    if isinstance(node, dict):
        for key, val in node.items():
            yield from flatten(val, f"{prefix}.{key}" if prefix else key)
    elif isinstance(node, list) and node and all(isinstance(v, (dict, list)) for v in node):
        for i, val in enumerate(node):
            yield from flatten(val, f"{prefix}.{i}")
    else:
        yield prefix, node


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tomlq", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p_get = sub.add_parser("get", help="print the value at a dotted path")
    p_get.add_argument("file")
    p_get.add_argument("path")

    p_keys = sub.add_parser("keys", help="list keys at a path (default: root)")
    p_keys.add_argument("file")
    p_keys.add_argument("path", nargs="?", default="")

    p_check = sub.add_parser("check", help="validate TOML syntax")
    p_check.add_argument("file")

    p_json = sub.add_parser("to-json", help="convert TOML to JSON")
    p_json.add_argument("file")

    p_flat = sub.add_parser("flatten", help="print every leaf as dotted.path = value")
    p_flat.add_argument("file")

    args = parser.parse_args(argv)
    data = load(args.file)

    if args.command == "check":
        print(f"{args.file}: valid TOML ({len(data)} top-level keys)")
        return 0

    if args.command == "to-json":
        print(json.dumps(data, indent=2, default=str))
        return 0

    if args.command == "flatten":
        for path, value in flatten(data):
            print(f"{path} = {render(value)}")
        return 0

    # get / keys need path resolution
    try:
        node = resolve(data, args.path) if args.path else data
    except KeyError as exc:
        print(f"tomlq: path not found: {exc.args[0]}", file=sys.stderr)
        return 1

    if args.command == "get":
        print(render(node))
        return 0

    if args.command == "keys":
        if isinstance(node, dict):
            for key in node:
                print(key)
        elif isinstance(node, list):
            for i in range(len(node)):
                print(i)
        else:
            print(f"tomlq: {args.path or '<root>'} is a {type(node).__name__}, it has no keys",
                  file=sys.stderr)
            return 1
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
