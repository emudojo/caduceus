#!/usr/bin/env python3
"""One-press installer for the optional E-M1 II build: Caduceus v0.4c17 + db firmware New UI, in Vietnamese.

This program carries no db firmware code. It reads the New UI patch from the user's own copy of
db.firmware.0.4.7.exe (downloaded from the db firmware GitHub release, SHA-256 pinned), applies it with
Caduceus v0.4c17 and the Vietnamese UI to OM's stock 3.7 firmware on this computer, and writes the card files
only when the result matches the package checksum verified in OM-Emu.
"""

import argparse
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import caduceus
from omdem1mk2_new_ui import BASE_RELEASE, DB_SHA256, build_manifests

RELEASE = 'newUiv2'
INSTALLER_NAME = f'caduceus-em1ii-{RELEASE}'
# DCOLYMP/E1259999.BIN as built from stock 3.7 and checked in OM-Emu (LCD and EVF tabs, pages, language picker,
# INFO help on every New UI item, stock SCP layout and colours, Vietnamese glyphs drawn from the stock font).
PACKAGE_SHA256 = '051750d2cb145929888dac7fd20905a2150d05cd5d024afbf2daddb7458c6236'
DB_NAME = 'db.firmware.0.4.7.exe'
DB_URL = f'https://github.com/azqeurio/om-c-firmware/releases/download/dbv0.4.7/{DB_NAME}'
DB_PAGE = 'https://github.com/azqeurio/om-c-firmware/releases/tag/dbv0.4.7'


def matches_db(path: Path) -> bool:
    try:
        return path.is_file() and caduceus.sha(path.read_bytes()) == DB_SHA256
    except OSError:
        return False


def find_db():
    """Find a local copy of the pinned db firmware Windows release."""
    folders = [caduceus.APP_ROOT, caduceus.APP_ROOT / 'cache' / DB_SHA256, Path.cwd(), Path.home() / 'Downloads']
    return next((folder / DB_NAME for folder in folders if matches_db(folder / DB_NAME)), None)


def fetch_db() -> Path:
    """Download the db firmware release from its own GitHub page after the user agrees."""
    print(f'{DB_NAME} was not found next to this program or in Downloads.\n'
          f'The New UI comes from db firmware v0.4.7 by azqeurio: {DB_PAGE}\n'
          'This program reads its New UI data and does not run it.')
    if not caduceus.ask(f'Download {DB_NAME} (about 264 MB) from GitHub now?', default=False):
        raise caduceus.Refuse(f'download {DB_NAME} from {DB_PAGE} and put it next to this program, then run it again.')
    target = caduceus.APP_ROOT / 'cache' / DB_SHA256 / DB_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temporary:
        pending = Path(temporary) / DB_NAME
        request = urllib.request.Request(DB_URL, headers={'User-Agent': 'caduceus-build'})
        with urllib.request.urlopen(request, timeout=60) as response, pending.open('wb') as file:
            total = int(response.headers.get('Content-Length') or 0)
            done = 0
            while chunk := response.read(1 << 20):
                file.write(chunk)
                done += len(chunk)
                if total:
                    print(f'\r  {done * 100 // total}%', end='', flush=True)
        print()
        if not matches_db(pending):
            raise caduceus.Refuse(f'the downloaded {DB_NAME} does not match its pinned SHA-256. Nothing written.')
        os.replace(pending, target)
    return target


def cmd_install(a):
    _, base_sums, card, cam = caduceus.load_release(BASE_RELEASE, caduceus.INSTALL_CAMERA)
    print(f'Caduceus [{cam.name}] optional build: {RELEASE} (Caduceus {BASE_RELEASE} + db firmware New UI, '
          'Vietnamese)\n')
    out = caduceus.APP_ROOT / 'out' / f'{cam.id}-{RELEASE}'
    expected = {cam.update_path: PACKAGE_SHA256, cam.restore_path: cam.stock_sha,
                **{name[len('card/'):]: digest for name, digest in base_sums.items() if name.startswith('card/')}}
    if all((out / name).is_file() and caduceus.sha((out / name).read_bytes()) == digest
           for name, digest in expected.items()):
        print(f'Using verified build at {out}')
    else:
        db = Path(a.db) if a.db else find_db() or fetch_db()
        if not matches_db(db):
            raise caduceus.Refuse(f'{db} is not the published {DB_NAME} (SHA-256 {DB_SHA256}).')
        stock = Path(a.stock) if a.stock else caduceus.obtain_stock(cam, a.accept_license)
        stock_bytes = stock.read_bytes()
        print(f'Reading the New UI from {db} ...')
        _, candidate, cam = build_manifests(db, stock_bytes, vietnamese=True)
        print(f'Applying {len(candidate["edits"])} edits to stock {cam.version} ...')
        patched, restore = caduceus.apply_edits(candidate, stock_bytes, camera=cam)
        files = {cam.update_path: patched, cam.restore_path: restore, **card}
        for name, digest in expected.items():
            if caduceus.sha(files[name]) != digest:
                raise caduceus.Refuse(f'{name}: built hash {caduceus.sha(files[name])} != expected {digest}. '
                                      'Nothing written.')
        caduceus.write_build(out, files, RELEASE, cam)
    caduceus.offer_card_copy(out, cam, caduceus.card_path(a.sd) if a.sd else None)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog=Path(sys.executable if caduceus.FROZEN else __file__).name,
                                     description=__doc__.splitlines()[0])
    parser.add_argument('--version', action='version', version=RELEASE)
    parser.add_argument('--db', help=f'path to {DB_NAME} (default: next to this program, cache or Downloads)')
    parser.add_argument('--stock', help='path to the original E-M1 II firmware 3.7 (default: find or download it)')
    parser.add_argument('--sd', help='SD card root to copy to after confirmation, for example E: or /Volumes/CAMERA')
    parser.add_argument('--accept-license', action='store_true',
                        help='confirm acceptance of the OM firmware license for unattended downloads')
    a = parser.parse_args(argv)
    try:
        if sys.platform == 'darwin' and (caduceus.FROZEN or os.environ.get('CADUCEUS_MACOS_BUNDLE') == '1'):
            # Portable Python may have no certificate store on the user's Mac.
            import ssl

            import certifi

            context = ssl.create_default_context()
            context.load_verify_locations(cafile=certifi.where())
            urllib.request.install_opener(urllib.request.build_opener(urllib.request.HTTPSHandler(context=context)))
        return cmd_install(a)
    except (caduceus.Refuse, ValueError, OSError) as e:
        print(f'refused: {e}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('interrupted.', file=sys.stderr)
        return 130
    finally:
        caduceus.pause()


if __name__ == '__main__':
    sys.exit(main())
