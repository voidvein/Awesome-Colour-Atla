"""Stamp final data and script bytes into the URLs used by returning visitors."""
import argparse
import hashlib
import re
from pathlib import Path

DIST = Path(__file__).resolve().parents[1] / 'dist'
DATA = ('palettes.json', 'content-en.json', 'content-zh.json')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(payload, filename, version):
    pattern = rb'(' + re.escape(filename.encode('ascii')) + rb'\?v=)[A-Za-z0-9._-]+(?=[\x27"])'
    result, count = re.subn(pattern, lambda m: m[1] + version.encode('ascii'), payload)
    if count != 1:
        raise ValueError(f'Expected exactly one versioned URL for {filename}, got {count}')
    return result


def stamp(check=False):
    data_version = digest(''.join(digest((DIST / name).read_bytes()) for name in DATA).encode('ascii'))[:16]
    app_path, index_path = DIST / 'app.js', DIST / 'index.html'
    old_app, old_index = app_path.read_bytes(), index_path.read_bytes()
    app = old_app
    for name in DATA:
        app = replace_once(app, name, data_version)
    script_version = digest(app)[:16]
    index = replace_once(old_index, 'app.js', script_version)
    if check:
        if (app, index) != (old_app, old_index):
            raise ValueError('Stale visitor URLs: run stamp_asset_versions.py after finalizing the JSON files')
    else:
        if app != old_app:
            app_path.write_bytes(app)
        if index != old_index:
            index_path.write_bytes(index)
    print(f'PASS: visitor data version {data_version}, app version {script_version}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    stamp(parser.parse_args().check)
