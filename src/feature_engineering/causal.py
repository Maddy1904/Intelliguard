"""Past-only rolling features. No global imputation or label-derived features."""
import numpy as np
import pandas as pd
from src.data_ingestion.loader import sensor_columns

def causal_features(frame: pd.DataFrame, windows=(6, 30), lags=(1, 6), gap_seconds=300) -> pd.DataFrame:
    columns = sensor_columns(frame)
    raw = frame[columns].astype(float)
    delta = frame.timestamp.diff().dt.total_seconds()
    groups = (delta > gap_seconds).cumsum()
    pieces = []
    for _, indices in frame.groupby(groups).groups.items():
        block = raw.loc[indices].ffill(limit=max(windows))
        out = {c: block[c] for c in columns}
        seconds = frame.loc[indices, 'timestamp'].diff().dt.total_seconds().replace(0, np.nan)
        for c in columns:
            series = block[c]
            for w in windows:
                roll = series.rolling(w, min_periods=1)
                for name, values in [('mean', roll.mean()), ('std', roll.std(ddof=0)), ('min', roll.min()), ('max', roll.max())]:
                    out[f'{c}__{name}_{w}'] = values
            for lag in lags:
                out[f'{c}__lag_{lag}'] = series.shift(lag)
            out[f'{c}__rate'] = series.diff() / seconds
            out[f'{c}__ewma'] = series.ewm(span=max(windows), adjust=False).mean()
            out[f'{c}__deviation'] = series - series.shift(1).rolling(max(windows), min_periods=1).mean()
        mode = next((c for c in ['COMP', 'mode'] if c in columns), None)
        if mode:
            changed = block[mode].ne(block[mode].shift()).cumsum()
            out['mode_duration_seconds'] = frame.loc[indices, 'timestamp'].groupby(changed).transform(lambda x: (x-x.iloc[0]).dt.total_seconds())
        if {'TP3', 'Reservoirs'} <= set(columns):
            out['pressure_relationship'] = block.TP3 - block.Reservoirs
        pieces.append(pd.DataFrame(out, index=indices))
    return pd.concat(pieces).sort_index().replace([np.inf, -np.inf], np.nan)
