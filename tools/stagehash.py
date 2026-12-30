"""The root of a game folder's stage and mission files, as a server checks it (FILESASK in host/netwire.h).

    python tools/stagehash.py <the game folder, or its Media>          the root, to give the server
    python tools/stagehash.py <folder> --list                          each file's hash too

This reads the folder as it is. For the root of a game with mods, start it with JSRF_STAGEHASH=1 and go online:
jsrf.log has it in the line "online: files: ... root".
"""
import hashlib
import os
import sys

FOLDERS = ('mission', 'stage', 'stgobj')   # FILES_FOLDERS


def key(path):
    """Lower case for A to Z only, as FileKey in host/files.cpp."""
    return ''.join(chr(ord(c) + 32) if 'A' <= c <= 'Z' else c for c in path.replace('\\', '/'))


def listed(folder, under, depth=0):
    """As ListFiles in host/files.cpp: no names that start with a dot, nine levels at most."""
    if depth > 8:
        return
    for entry in os.scandir(folder):
        if entry.name.startswith('.'):
            continue
        if entry.is_dir():
            yield from listed(entry.path, under + entry.name + '/', depth + 1)
        elif not entry.name.endswith('~'):
            yield under + entry.name, entry.path


def files(media):
    found = {}
    for top in os.scandir(media):
        if top.is_dir() and key(top.name) in FOLDERS:
            for name, path in listed(top.path, 'media/' + top.name + '/'):
                found.setdefault(key(name), path)
    return found


def file_hash(path):
    h = hashlib.blake2b(digest_size=32)
    with open(path, 'rb') as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.digest()


def root(hashes):
    """hashes: {key: 32 bytes}. As FilesRoot in host/netwire.h."""
    h = hashlib.blake2b(digest_size=32)
    h.update(b'jet2 files 1')
    for name in sorted(hashes, key=lambda n: n.encode()):
        encoded = name.encode()
        h.update(len(encoded).to_bytes(2, 'little') + encoded + hashes[name])
    return h.hexdigest()


def main():
    args = [a for a in sys.argv[1:] if a != '--list']
    if len(args) != 1:
        sys.exit(__doc__)
    media = args[0]
    for name in os.listdir(media):
        if name.lower() == 'media':
            media = os.path.join(media, name)
            break
    found = files(media)
    if not found:
        sys.exit(f'no stage or mission files in {media}')
    hashes = {name: file_hash(path) for name, path in found.items()}
    if '--list' in sys.argv:
        for name in sorted(hashes, key=lambda n: n.encode()):
            print(hashes[name].hex(), name)
    print(f'{len(hashes)} files, root {root(hashes)}')


if __name__ == '__main__':
    main()
