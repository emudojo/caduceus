#!/usr/bin/env python3
"""Assemble the Apple Silicon installer using pinned prebuilt runtime files."""

import hashlib
from pathlib import Path, PurePosixPath
import stat
import tarfile
import tempfile
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from omdem1mk2_newui_installer import BASE_RELEASE, INSTALLER_NAME, RELEASE

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = f'Caduceus E-M1 II {RELEASE}'
ARCHIVE = f'{INSTALLER_NAME}-macos-arm64.zip'
ARM64_MACHO = bytes.fromhex('cffaedfe0c000001')

PYTHON = (
    'https://github.com/astral-sh/python-build-standalone/releases/download/20261124/'
    'cpython-3.12.16%2B20261124-aarch64-apple-darwin-install_only_stripped.tar.gz',
    '9d6d9d0d85feda3f9cb4eb3e048f0fed21ed280feda087927eaa4fbc7124826f',
)
PILLOW = (
    'https://files.pythonhosted.org/packages/39/4b/f2ed53d83aa44ac19599ac0a54897f867fafb95f406980d1e24083f8cbe3/'
    'pillow-13.0.0-cp312-cp312-macosx_11_0_arm64.whl',
    'fc481f742ccda20e9ed760b8f978dff50f2a4e9bc253ac167fb0a05b0783ef52',
)
CERTIFI = (
    'https://files.pythonhosted.org/packages/6d/39/5eec3296860b94ac20bb8ed807725b88f6adfab3f343df592afd975f5f86/'
    'certifi-2026.11.20-py3-none-any.whl',
    '7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f',
)


def fetch(asset, directory):
    url, expected = asset
    destination = directory / unquote(PurePosixPath(urlsplit(url).path).name)
    if destination.is_file() and hashlib.sha256(destination.read_bytes()).hexdigest() == expected:
        return destination
    print(f'Downloading {destination.name} ...', flush=True)
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f'{destination.name} does not match its pinned SHA-256')
    destination.write_bytes(data)
    return destination


def add_wheel(archive, wheel_path):
    with ZipFile(wheel_path) as wheel:
        for entry in wheel.infolist():
            path = PurePosixPath(entry.filename)
            if (path.is_absolute() or '..' in path.parts or '\\' in entry.filename
                    or path.parts[0].endswith('.data')):
                raise ValueError(f'Unexpected wheel path: {entry.filename}')
            # These pinned wheels install their packages and license metadata at the wheel root.
            if not entry.is_dir():
                archive.writestr(f'{BUNDLE}/vendor/{path}', wheel.read(entry))


def build(output):
    downloads = output / 'downloads'
    downloads.mkdir(parents=True, exist_ok=True)
    runtime = fetch(PYTHON, downloads)
    pillow = fetch(PILLOW, downloads)
    certifi = fetch(CERTIFI, downloads)

    with tarfile.open(runtime, 'r:gz') as python:
        interpreter = python.getmember('python/bin/python3.12')
        if not interpreter.isfile() or not interpreter.mode & stat.S_IXUSR:
            raise ValueError('The bundled Python interpreter must be an executable file')
        with python.extractfile(interpreter) as executable:
            if executable.read(len(ARM64_MACHO)) != ARM64_MACHO:
                raise ValueError('The bundled Python interpreter is not a macOS arm64 executable')
    with ZipFile(pillow) as wheel, wheel.open('PIL/_imaging.cpython-312-darwin.so') as extension:
        if extension.read(len(ARM64_MACHO)) != ARM64_MACHO:
            raise ValueError('Pillow imaging extension is not a macOS arm64 binary')

    release = f'releases/em1mk2/{BASE_RELEASE}'
    sources = (
        'LICENSE', 'NOTICE', 'caduceus.py',
        'tools/omdem1mk2_newui_installer.py', 'tools/omdem1mk2_new_ui.py',
        'tools/omdem1mk2_menu_help.py', 'tools/omdem1mk2_vietnamese.py',
        'tools/omdem1mk2-vi.json', 'tools/osd_extract.py',
        f'{release}/SHA256SUMS', f'{release}/build.json', f'{release}/edits.json',
        f'{release}/card/EM1MOD/LOOKS.BIN',
    )
    with tempfile.TemporaryDirectory(prefix='package-', dir=output) as directory:
        staged = Path(directory) / ARCHIVE
        with ZipFile(staged, 'w', ZIP_DEFLATED) as archive:
            for source in sources:
                archive.write(ROOT / source, f'{BUNDLE}/{source}')
            archive.write(ROOT / 'docs/releases/em1mk2-newuiv2.md', f'{BUNDLE}/HUONG-DAN.md')
            launcher = ZipInfo(f'{BUNDLE}/Install Caduceus {RELEASE}.command')
            launcher.create_system = 3
            launcher.external_attr = (stat.S_IFREG | 0o755) << 16
            script = (ROOT / 'tools/install-newui-macos.command').read_text(encoding='utf-8')
            archive.writestr(launcher, script)
            archive.write(runtime, f'{BUNDLE}/python-runtime.tar.gz', compress_type=ZIP_STORED)
            add_wheel(archive, pillow)
            add_wheel(archive, certifi)

        digest = hashlib.sha256(staged.read_bytes()).hexdigest()
        staged.replace(output / ARCHIVE)
        (output / 'SHA256SUMS').write_text(f'{digest}  {ARCHIVE}\n', encoding='ascii', newline='\n')
    print(f'{digest}  {output / ARCHIVE}')


if __name__ == '__main__':
    build(ROOT / 'out' / 'newuiv2-macos')
