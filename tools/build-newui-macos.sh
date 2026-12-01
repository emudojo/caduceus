#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."
if [[ "$(uname -s):$(uname -m)" != Darwin:arm64 ]]; then
    echo 'Build on macOS with a native Apple Silicon shell and Python.' >&2
    exit 1
fi

output_dir=out/newui-macos
mkdir -p "$output_dir"
stage=$(mktemp -d "$output_dir/package.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
bundle="$stage/Caduceus E-M1 II New UI"
name=caduceus-em1ii-newui
base_release=$(PYTHONPATH=tools python3 -c 'from omdem1mk2_new_ui import BASE_RELEASE; print(BASE_RELEASE)')
release_dir="releases/em1mk2/$base_release"

python3 -m PyInstaller --onefile --console --target-arch arm64 --name "$name" \
    --paths . --paths tools --specpath "$stage" --workpath "$stage/work" --distpath "$bundle" \
    --add-data "$release_dir/SHA256SUMS:$release_dir" \
    --add-data "$release_dir/build.json:$release_dir" \
    --add-data "$release_dir/edits.json:$release_dir" \
    --add-data "$release_dir/card/EM1MOD/LOOKS.BIN:$release_dir/card/EM1MOD" \
    --add-data "tools/omdem1mk2-vi.json:." \
    --copy-metadata Pillow --copy-metadata certifi tools/omdem1mk2_newui_installer.py

lipo -verify_arch arm64 "$bundle/$name"
codesign --verify --strict "$bundle/$name"
install -m 0755 tools/install-newui-macos.command "$bundle/Install Caduceus New UI.command"
cp LICENSE NOTICE "$bundle/"

archive="$name-macos-arm64.zip"
ditto -c -k --keepParent "$bundle" "$stage/$archive"
(cd "$stage" && shasum -a 256 "$archive" > SHA256SUMS)
mv -f "$stage/$archive" "$stage/SHA256SUMS" "$output_dir/"
