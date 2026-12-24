"""Official-source downloads: atomic writes, transport sizes and local checksums.

Run: python -m scripts.download_data --dataset all
HAI files are pinned to the resolved repository commit in the saved manifest.
"""
import argparse
import gzip
import hashlib
import json
import urllib.request
import zipfile
from pathlib import Path
from src.settings import ROOT

def fetch(url: str, target: Path, expected_size: int | None = None,
          git_blob: str | None = None) -> dict:
    target.parent.mkdir(parents=True, exist_ok=True)
    sidecar = target.with_suffix(target.suffix + ".integrity.json")
    if target.exists():
        if not sidecar.exists():
            raise ValueError(f"Unverified existing file: {target}; move it aside before downloading")
        previous = json.loads(sidecar.read_text())
        with target.open('rb') as stream:
            actual_digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if actual_digest != previous['sha256']:
            raise ValueError(f"Integrity mismatch: {target}")
        return previous
    partial = target.with_suffix(target.suffix + '.part')
    try:
        with urllib.request.urlopen(url, timeout=90) as response, partial.open('wb') as out:
            transport_size = response.headers.get('Content-Length')
            while block := response.read(1024 * 1024):
                out.write(block)
        size = partial.stat().st_size
        if size == 0 or (expected_size is not None and size != expected_size):
            raise ValueError(f"Unexpected size for {target.name}: {size}")
        if transport_size and size != int(transport_size):
            raise ValueError('Incomplete transport')
        if git_blob:
            digest = hashlib.sha1(f'blob {size}\0'.encode())
            with partial.open('rb') as stream:
                while block := stream.read(1024 * 1024):
                    digest.update(block)
            if digest.hexdigest() != git_blob:
                raise ValueError('Git blob integrity check failed')
        if target.name.endswith('.gz'):
            with gzip.open(partial, 'rb') as stream:
                while stream.read(1024 * 1024):
                    pass  # Fully read to verify gzip CRC.
        if target.suffix == '.zip':
            with zipfile.ZipFile(partial) as archive:
                if archive.testzip():
                    raise ValueError('ZIP CRC failure')
        with partial.open('rb') as stream:
            checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
        metadata = {'url': url, 'bytes': size, 'sha256': checksum,
                    'integrity': 'local SHA256 + archive CRC; HAI additionally Git blob SHA1'}
        partial.replace(target)
        sidecar.write_text(json.dumps(metadata, indent=2))
        return metadata
    except Exception:
        partial.unlink(missing_ok=True)
        raise

def download(dataset: str) -> None:
    raw = ROOT / 'data/raw'
    if dataset in ('hai', 'all'):
        api = 'https://api.github.com/repos/icsdataset/hai'
        existing_manifest = raw / 'hai/manifest.json'
        if existing_manifest.exists():
            commit = json.loads(existing_manifest.read_text())['commit']
        else:
            with urllib.request.urlopen(api + '/commits/master', timeout=30) as response:
                commit = json.load(response)['sha']
        with urllib.request.urlopen(api + f'/contents/hai-21.03?ref={commit}', timeout=30) as response:
            listing = json.load(response)
        manifest = {'dataset': 'HAI 21.03', 'commit': commit, 'files': []}
        for item in listing:
            if item['name'].endswith('.csv.gz'):
                url = f"https://raw.githubusercontent.com/icsdataset/hai/{commit}/hai-21.03/{item['name']}"
                print('Downloading', item['name'], flush=True)
                manifest['files'].append(fetch(url, raw / 'hai' / item['name'], item['size'], item['sha']))
        if len(manifest['files']) != 8:
            raise ValueError('Expected 3 train and 5 test files in HAI 21.03')
        (raw / 'hai/manifest.json').write_text(json.dumps(manifest, indent=2))
    if dataset in ('metro', 'all'):
        url = 'https://archive.ics.uci.edu/static/public/791/metropt%2B3%2Bdataset.zip'
        target = raw / 'metro/metropt3.zip'
        print('Downloading MetroPT-3', flush=True)
        metadata = fetch(url, target)
        with zipfile.ZipFile(target) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue
                # Flat extraction prevents archive traversal; original bytes retained.
                output = target.parent / Path(member.filename).name
                if not output.exists():
                    with archive.open(member) as source, output.open('wb') as dest:
                        import shutil
                        shutil.copyfileobj(source, dest)
        (target.parent / 'manifest.json').write_text(json.dumps(metadata, indent=2))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', choices=['hai', 'metro', 'all'], default='all')
    args = parser.parse_args()
    try:
        download(args.dataset)
    except Exception as exc:
        raise SystemExit(f'Download failed: {exc}. See docs/DATASETS.md for manual steps.')
