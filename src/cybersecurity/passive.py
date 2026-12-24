"""Passive evidence classification and approved local-export integrity checks."""
import hashlib
from pathlib import Path

def classify(abnormal: bool, historical_label: int | None = None) -> str:
    if historical_label == 1:
        return 'Confirmed labelled security event (historical ground truth)'
    if abnormal:
        return 'Potential security-related anomaly; observed operational deviation'
    return 'Insufficient evidence of a security event'

def configuration_digest(path: str | Path) -> str:
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def compare_export(path, approved_digest: str) -> dict:
    current = configuration_digest(path)
    return {'sha256': current, 'changed': current != approved_digest,
            'interpretation': 'A change is not proof of compromise; verify approved change records.'}
