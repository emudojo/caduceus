#!/usr/bin/env python3
"""Build a standalone newUiv2 EXE and a ZIP with its tester guide."""

import hashlib
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from omdem1mk2_newui_installer import BASE_RELEASE, INSTALLER_NAME, RELEASE

ROOT = Path(__file__).resolve().parents[1]
EXE = f'{INSTALLER_NAME}.exe'
ARCHIVE = f'{INSTALLER_NAME}-windows-x64.zip'


def build(output):
    if sys.platform != 'win32' or platform.machine().lower() != 'amd64' or sys.maxsize <= 2 ** 32:
        raise SystemExit('Use 64-bit Python on Windows x64 to build the EXE.')

    release = Path('releases') / 'em1mk2' / BASE_RELEASE
    resources = (
        (release / 'SHA256SUMS', release),
        (release / 'build.json', release),
        (release / 'edits.json', release),
        (release / 'card/EM1MOD/LOOKS.BIN', release / 'card/EM1MOD'),
        (Path('tools/omdem1mk2-vi.json'), Path('.')),
    )
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='package-', dir=output) as directory:
        stage = Path(directory)
        command = [
            sys.executable, '-m', 'PyInstaller', '--onefile', '--console',
            '--name', INSTALLER_NAME, '--paths', str(ROOT), '--paths', str(ROOT / 'tools'),
            '--workpath', str(stage / 'work'), '--specpath', str(stage), '--distpath', str(stage),
            '--copy-metadata', 'Pillow',
        ]
        for source, destination in resources:
            command.extend(('--add-data', f'{(ROOT / source).as_posix()}:{destination.as_posix()}'))
        subprocess.run([*command, str(ROOT / 'tools/omdem1mk2_newui_installer.py')], cwd=ROOT, check=True)

        exe = stage / EXE
        version = subprocess.check_output([str(exe), '--version'], cwd=stage, text=True).strip()
        if version != RELEASE:
            raise SystemExit(f'Expected {RELEASE} executable, got {version!r}.')
        archive = stage / ARCHIVE
        with ZipFile(archive, 'w', ZIP_DEFLATED) as bundle:
            bundle.write(exe, EXE)
            bundle.write(ROOT / 'docs/releases/em1mk2-newuiv2.md', 'HUONG-DAN.md')
            bundle.write(ROOT / 'LICENSE', 'LICENSE')
            bundle.write(ROOT / 'NOTICE', 'NOTICE')

        checksums = []
        for artifact in (exe, archive):
            digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
            checksums.append(f'{digest}  {artifact.name}\n')
            artifact.replace(output / artifact.name)
        (output / 'SHA256SUMS').write_text(''.join(checksums), encoding='ascii', newline='\n')
    print(f'Packaged {output / ARCHIVE}')


if __name__ == '__main__':
    build(ROOT / 'out' / 'newuiv2-windows')
