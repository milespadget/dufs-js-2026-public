# Lint, format-check, typecheck, test. Silent on success, full output on failure.
check:
    #!/usr/bin/env bash
    set -uo pipefail
    run() { out=$("$@" 2>&1) || { echo "FAILED: $*"; echo "$out"; exit 1; }; }
    run uv run ruff check .
    run uv run ruff format --check .
    run uv run pyright
    run uv run pytest -q --tb=short
    # the competition runs Python 3.11; the project runs 3.12, so check submissions compile on 3.11
    run uv run -q --python 3.11 --no-project python -m py_compile trading/rounds/*/trader.py
    echo "check ok"

test:
    uv run pytest -q --tb=short

bench *args:
    @uv run python -m trading.bench {{args}}

analyse round:
    uv run python -m trading.rounds.round_{{round}}.analysis
