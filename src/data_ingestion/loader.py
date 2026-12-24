"""Strict schema loading; labels remain separate from explicitly selected sensors."""
from pathlib import Path
import numpy as np
import pandas as pd

RESERVED = {'timestamp', 'time', 'label', 'failure', 'event', 'index', 'source', 'split'}

def sensor_columns(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame if c.lower() not in RESERVED and not c.lower().startswith(('attack', 'unnamed', 'label', 'failure', 'rul', 'target'))]

def load_frame(path: str | Path, limit: int | None = None) -> tuple[pd.DataFrame, dict]:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f'Missing dataset: {path}')
    if path.suffix == '.parquet':
        frame = pd.read_parquet(path)
        if limit:
            frame = frame.head(limit)
    else:
        frame = pd.read_csv(path, nrows=limit)
    frame.columns = frame.columns.str.strip()
    time_column = next((c for c in frame if c.lower() in ('timestamp', 'time')), None)
    if time_column is None:
        raise ValueError('Required timestamp/time column missing')
    frame = frame.rename(columns={time_column: 'timestamp'})
    times = pd.to_datetime(frame.timestamp, errors='coerce')
    if times.isna().any():
        raise ValueError(f'{times.isna().sum()} invalid timestamps; repair provenance explicitly')
    frame['timestamp'] = times
    if times.duplicated().any() or not times.is_monotonic_increasing:
        raise ValueError('Duplicate or out-of-order timestamps; segment/resolve explicitly')
    report = {'rows': len(frame), 'duplicate_records': int(frame.duplicated().sum()),
              'missing': {}, 'invalid_numeric': {}, 'constant_features': [], 'redundant_pairs': []}
    columns = sensor_columns(frame)
    if not columns:
        raise ValueError('No sensor columns')
    for column in columns:
        converted = pd.to_numeric(frame[column], errors='coerce').replace([np.inf, -np.inf], np.nan)
        report['invalid_numeric'][column] = int((converted.isna() & frame[column].notna()).sum())
        report['missing'][column] = int(converted.isna().sum())
        frame[column] = converted
        if converted.nunique() <= 1:
            report['constant_features'].append(column)
    delta = times.diff().dt.total_seconds().dropna()
    median = float(delta.median()) if len(delta) else None
    report.update(median_interval_seconds=median, gaps=int((delta > 5 * median).sum()) if median else 0,
                  start=str(times.iloc[0]), end=str(times.iloc[-1]))
    corr = frame[columns].corr().abs()
    report['redundant_pairs'] = [[a, b] for i, a in enumerate(columns) for b in columns[i+1:] if corr.loc[a, b] > .9999]
    return frame, report
