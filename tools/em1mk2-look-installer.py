#!/usr/bin/env python3
"""Copy a local look pack to the SD card of an E-M1 II running Caduceus C17."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import caduceus

PACK_NAME = 'LOOKS.BIN'
PACK_LIMIT = 64 + 32 * 64


def read_pack(path):
    with path.open('rb') as source:
        data = source.read(PACK_LIMIT + 1)
    if not caduceus.em1mk2_looks_ok(data):
        raise caduceus.Refuse(f'{path} has an invalid LOOKS.BIN size, v3 header or CRC.')
    return data


def install_pack(data, card):
    mod = card / 'EM1MOD'
    destination = mod / PACK_NAME
    if mod.resolve() != mod or destination.is_symlink():
        raise caduceus.Refuse(f'{destination} must be a regular path on the selected card.')
    mod.mkdir(exist_ok=True)
    previous = destination.read_bytes() if destination.exists() else None
    if previous == data:
        print(f'{destination} already matches the selected pack.')
        return

    with TemporaryDirectory(prefix='.caduceus-looks-', dir=mod) as temporary:
        staging = Path(temporary)
        pending = staging / PACK_NAME
        pending.write_bytes(data)
        if previous is not None:
            backup = mod / f'LOOKS-{caduceus.sha(previous)}.BIN.bak'
            if backup.is_symlink():
                raise caduceus.Refuse(f'{backup} must be a regular backup file on the selected card.')
            if backup.exists():
                if backup.read_bytes() != previous:
                    raise caduceus.Refuse(f'Existing backup {backup} does not match the current pack.')
            else:
                saved = staging / backup.name
                saved.write_bytes(previous)
                caduceus.copy_synced(saved, backup)
            print(f'Previous pack saved to {backup}')
        current = destination.read_bytes() if destination.exists() else None
        if current != previous:
            raise caduceus.Refuse(f'{destination} changed during the copy. Run the installer again.')
        caduceus.copy_synced(pending, destination)
    print(f'Copied and checked {destination}')


def prompt_path(prompt):
    if sys.stdin and sys.stdin.isatty():
        try:
            return input(prompt).strip().strip('"')
        except EOFError:
            pass
    return ''


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog='caduceus-em1ii-look-installer.exe' if caduceus.FROZEN else Path(__file__).name,
        description='Copy a local LOOKS.BIN to an E-M1 II SD card for Caduceus C17 or C17 + New UI.',
    )
    parser.add_argument('looks', type=Path, nargs='?', help='source LOOKS.BIN (default: beside the executable)')
    parser.add_argument('--sd', help='SD card root, for example E:')
    parser.add_argument('--yes', action='store_true', help='copy without a prompt to the explicitly selected --sd')
    args = sys.argv[1:] if argv is None else argv
    options = parser.parse_args(args)
    if options.yes and not options.sd:
        parser.error('--yes requires an explicit --sd card root')
    try:
        source = options.looks
        if source is None:
            beside_exe = caduceus.APP_ROOT / PACK_NAME
            if beside_exe.is_file():
                source = beside_exe
            else:
                chosen = prompt_path('Path to your LOOKS.BIN: ')
                if not chosen:
                    raise caduceus.Refuse('Supply a LOOKS.BIN path or place the file beside the executable.')
                source = Path(chosen)
        source = source.resolve()
        data = read_pack(source)
        print(f'Selected {source} ({len(data) // 64 - 1} looks, SHA-256 {caduceus.sha(data)})')

        if options.sd:
            card = caduceus.card_path(options.sd)
        else:
            print('Looking for a camera SD card ...')
            card = caduceus.select_card()
            if card is None:
                chosen = prompt_path('SD card root (Enter to cancel): ')
                if not chosen:
                    return 0
                card = Path(chosen)
            card = caduceus.card_path(str(card))
        if options.yes or caduceus.ask(f'Copy the look pack to {card / "EM1MOD" / PACK_NAME}?', default=False):
            install_pack(data, card)
        return 0
    except (caduceus.Refuse, OSError) as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Interrupted.', file=sys.stderr)
        return 130
    finally:
        if not args:
            caduceus.pause()


if __name__ == '__main__':
    sys.exit(main())
