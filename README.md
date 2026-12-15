# tomlq — TOML Query & Validator CLI

Query, validate, and convert TOML configuration files from the command line.
Zero dependencies — Python 3.11+ standard library only (built on `tomllib`).

I kept reaching for a `jq`-style tool for `pyproject.toml` and other TOML
configs, so I built one: pull a single value out of a nested config in a
shell script, check a file parses before deploying it, or flatten a whole
config to see every setting at a glance.

## Usage

```bash
# Print the value at a dotted path (tables + array indexes)
python3 tomlq.py get pyproject.toml project.name
python3 tomlq.py get config.toml servers.0.host

# Keys containing dots can be quoted
python3 tomlq.py get app.toml '"a.b".c'

# List keys at the root or at a path
python3 tomlq.py keys pyproject.toml
python3 tomlq.py keys pyproject.toml project

# Validate syntax (exit code 0 = valid, clear error otherwise)
python3 tomlq.py check config.toml

# Convert to JSON
python3 tomlq.py to-json config.toml

# Flatten every leaf setting to dotted.path = value
python3 tomlq.py flatten config.toml
```

Example `flatten` output:

```
title = demo
owner.name = Ujjwal
servers.0.host = alpha
database.ports = [8000, 8001]
```

## Features

- Dotted-path lookup through nested tables and arrays of tables
- Negative array indexes (`servers.-1.host` = last server)
- Quoted keys for names that contain dots
- Helpful errors: missing paths, out-of-range indexes, and scalar parents
  each say exactly where the lookup failed
- `check` mode for CI / pre-deploy validation, with non-zero exit on failure
- TOML → JSON conversion (dates/datetimes rendered as ISO strings)

## Tests

```bash
python3 -m unittest discover -s tests
```

9 tests covering scalar/nested/array lookups, quoted keys, error paths,
rendering, flattening, and every subcommand end to end.

## Requirements

Python 3.11 or newer. No third-party packages.
