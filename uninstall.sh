#!/bin/sh
cd "$(dirname -- "$0")" && exec ./.venv/bin/python scripts/setup.py --uninstall "$@"
