"""Restore archived recipe images from GitHub and verify every SHA-256 hash."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import urllib.request

ARCHIVE_COMMIT = '7cd975ec8439f6009aefb8dfde5be638d174058a'
BASE_URL = f'https://raw.githubusercontent.com/Karoda1995/vkusno-doma/{ARCHIVE_COMMIT}/source-originals/'


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'VkusnoDoma-image-restore'})
    return urllib.request.urlopen(request, timeout=60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('filename', nargs='?', help='Restore one original filename; omit to restore all 75 images.')
    args = parser.parse_args()
    with fetch(BASE_URL + 'manifest.json') as response:
        manifest = json.load(response)
    if args.filename:
        manifest = [item for item in manifest if item['file'] == args.filename]
        if not manifest:
            parser.error('Filename is not present in the verified archive manifest.')
    destination = Path(__file__).resolve().parent.parent / 'source-originals'
    destination.mkdir(exist_ok=True)
    for item in manifest:
        name = item['file']
        if not re.fullmatch(r'exec-[a-f0-9-]+\.png', name):
            raise ValueError('Invalid archive filename')
        target = destination / name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == item['sha256']:
            print('Already verified:', name)
            continue
        with fetch(BASE_URL + name) as response:
            data = response.read()
        if len(data) != item['bytes'] or hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Archive checksum mismatch: ' + name)
        temporary = target.with_suffix('.png.part')
        temporary.write_bytes(data)
        temporary.replace(target)
        print('Restored and verified:', name)
    print('Completed:', len(manifest), 'images')


if __name__ == '__main__':
    main()
