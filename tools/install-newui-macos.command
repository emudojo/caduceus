#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$(uname -s):$(uname -m)" != Darwin:arm64 ]]; then
    echo 'Open this installer from a native Terminal on an Apple Silicon Mac.' >&2
    exit 1
fi

runtime=$(mktemp -d "${TMPDIR:-/tmp}/caduceus-newui.XXXXXX")
trap 'rm -rf -- "$runtime"' EXIT
tar -xzf python-runtime.tar.gz -C "$runtime"
CADUCEUS_MACOS_BUNDLE=1 "$runtime/python/bin/python3.12" -I -B -u -c '
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path("vendor").resolve()))
sys.argv[0] = str(Path("tools/omdem1mk2_newui_installer.py").resolve())
runpy.run_path(sys.argv[0], run_name="__main__")
' "$@"
