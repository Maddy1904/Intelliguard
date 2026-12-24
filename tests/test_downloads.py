import gzip
import hashlib
import json
import pytest
from scripts.download_data import fetch

def test_download_integrity_and_reuse(tmp_path):
    source = tmp_path/'source.gz'
    with gzip.open(source, 'wb') as file: file.write(b'timestamp,sensor\n2020-01-01,1\n')
    data = source.read_bytes()
    blob = hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
    target = tmp_path/'destination'/'data.gz'
    metadata = fetch(source.as_uri(), target, len(data), blob)
    assert metadata['sha256'] == hashlib.sha256(data).hexdigest()
    assert fetch(source.as_uri(), target) == metadata
    target.write_bytes(b'changed')
    with pytest.raises(ValueError, match='Integrity'): fetch(source.as_uri(), target)

def test_incomplete_download_does_not_commit(tmp_path):
    source = tmp_path/'source'; source.write_bytes(b'abc')
    target = tmp_path/'target'
    with pytest.raises(ValueError): fetch(source.as_uri(), target, expected_size=99)
    assert not target.exists() and not target.with_suffix('.part').exists()

def test_unverified_existing_file_is_preserved(tmp_path):
    source = tmp_path/'source'; source.write_bytes(b'abc')
    with pytest.raises(ValueError, match='Unverified'): fetch(source.as_uri(), source)
    assert source.read_bytes() == b'abc'
