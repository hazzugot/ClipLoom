#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
if ! test -x .venv/bin/python; then
  if command -v python3.13 >/dev/null 2>&1 || test -n "${PYTHON:-}"; then
    "${PYTHON:-python3.13}" -m venv .venv
  else
    echo "Setting up local Python 3.13 for Linux x86-64…"
    python3 bootstrap.py
    .runtime/uv --no-config venv --python 3.13 --managed-python --seed .venv
  fi
fi
if ! test -e .venv/cliploom-2-installed; then
  .venv/bin/python -m pip install -r requirements.txt
  touch .venv/cliploom-2-installed
fi
.venv/bin/python -m studio check
case "${1:-desk}" in
  buffer|check|voice-setup|batch|weekly|sample|sync) exec .venv/bin/python -m studio "$@" ;;
  *) exec .venv/bin/python -m studio desk "$@" ;;
esac
