"""Reproducible independent experiments. Quick mode uses labelled synthetic fixtures."""
import argparse
import hashlib
import json
import platform
import time
import uuid
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import psutil
from src.settings import ROOT, config
from src.data_ingestion.loader import load_frame, sensor_columns
from src.feature_engineering.causal import causal_features
from src.preprocessing.splits import chronological_split
from src.preprocessing.drift import drift_report
from src.anomaly_detection.models import Detector
from src.event_correlation.alerts import AlertPolicy, correlate, alert_severity
from src.evaluation.metrics import evaluate, early_warning, documented_events
from src.evaluation.reporting import export_report, eda
from src.database.store import persist_run
from src.predictive_maintenance.condition import interval_labels

def load_dataset(dataset, mode):
    quality, sources = [], []
    def read(path):
        frame, report = load_frame(path)
        with Path(path).open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        quality.append({'file': str(path.relative_to(ROOT)), **report})
        sources.append({'file': str(path.relative_to(ROOT)), 'sha256': digest})
        return frame
    if mode == 'quick':
        from scripts.make_fixtures import make_fixtures
        if not (ROOT / f'data/samples/{dataset}_fixture.csv').exists():
            make_fixtures()
        frame = read(ROOT / f'data/samples/{dataset}_fixture.csv')
        a, b, c = chronological_split(frame.label)
        return [frame.iloc[a].copy()], [frame.iloc[b].copy()], [frame.iloc[c].copy()], quality, sources
    if dataset == 'hai':
        directory = ROOT / 'data/raw/hai'
        required = [directory / f'{kind}{i}.csv.gz' for kind, count in [('train', 3), ('test', 5)] for i in range(1, count+1)]
        missing = [str(p) for p in required if not p.exists()]
        if missing:
            raise FileNotFoundError('Incomplete HAI release: ' + ', '.join(missing))
        # Official file assignments interleave in absolute time. To satisfy both
        # official membership and past-only fitting, use train1 and later test4/5.
        normal = read(required[0])
        cut = int(len(normal)*.7)
        training = [normal.iloc[:cut].copy()]
        validation = [normal.iloc[cut:].copy()]
        testing = [read(p) for p in required[6:]]
        for frame in training + validation + testing:
            if 'attack' not in frame:
                raise ValueError('HAI attack label missing')
            frame['label'] = frame.attack.astype(int)
        return training, validation, testing, quality, sources
    paths = list((ROOT / 'data/raw/metro').glob('*.csv'))
    if len(paths) != 1:
        raise FileNotFoundError('Expected one official MetroPT-3 CSV; run downloader')
    frame = read(paths[0])
    required = {'TP2', 'TP3', 'Motor_current', 'Oil_temperature', 'COMP'}
    if not required <= set(frame):
        raise ValueError(f'Metro schema missing {required-set(frame)}')
    events = pd.read_csv(ROOT / 'configs/metro_failures.csv')
    frame['label'] = interval_labels(frame.timestamp, events)
    # First calendar month for fitting, March for normal calibration, April onward held out.
    train = frame[frame.timestamp < '2020-03-01'].copy()
    val = frame[(frame.timestamp >= '2020-03-01') & (frame.timestamp < '2020-04-01')].copy()
    test = frame[frame.timestamp >= '2020-04-01'].copy()
    if min(len(train), len(val), len(test)) == 0:
        raise ValueError('Expected MetroPT-3 Feb-Aug 2020 coverage')
    return [train], [val], [test], quality, sources

def feature_blocks(frame, columns, cfg, block_rows=20000):
    # Include a bounded causal warm-up prefix. EWMA uses a finite 5*window history
    # per block; the exact same function is used in fit, calibration and testing.
    history = 5*max(cfg['windows'])
    for start in range(0, len(frame), block_rows):
        prefix = max(0, start-history)
        block = frame.iloc[prefix:start+block_rows][['timestamp'] + columns].reset_index(drop=True)
        features = causal_features(block, cfg['windows'], cfg['lags'])
        yield start, features.iloc[start-prefix:].reset_index(drop=True)

def sampled_features(frames, columns, cfg):
    outputs, modes = [], []
    for frame in frames:
        step = max(1, len(frame)//cfg['max_fit_rows'])
        mode_column = next((c for c in ['COMP', 'mode'] if c in frame), None)
        for start, features in feature_blocks(frame, columns, cfg):
            indices = np.arange(start, start+len(features))
            selected = (indices % step == 0) & (frame.label.iloc[indices].to_numpy() == 0)
            outputs.append(features.loc[selected])
            modes.extend(frame[mode_column].iloc[indices[selected]].tolist() if mode_column else [0] * int(selected.sum()))
    return pd.concat(outputs, ignore_index=True), np.asarray(modes)

def model_columns(features, name, raw_columns):
    if name in ('threshold', 'zscore', 'context_threshold'):
        return raw_columns
    if name == 'ewma':
        return [c for c in features if c.endswith('__ewma')]
    return list(features.columns)

def run(dataset='hai', mode='quick', persist=True):
    cfg = config()
    started = time.perf_counter()
    process = psutil.Process()
    cpu_start = sum(process.cpu_times()[:2])
    train, validation, test, quality, sources = load_dataset(dataset, mode)
    # Explicit resource budget: configured HAI sensors, all Metro sensors.
    # Sensor selection is schema-based, never based on final-test scores.
    columns = sensor_columns(train[0])
    if dataset == 'hai' and mode == 'full':
        columns = cfg['hai_sensors']
    train_x, train_modes = sampled_features(train, columns, cfg)
    val_x, val_modes = sampled_features(validation, columns, cfg)
    if len(train_x) < 30 or len(val_x) < 30:
        raise ValueError('Insufficient normal training/calibration observations')
    if max(x.timestamp.max() for x in train) >= min(x.timestamp.min() for x in validation):
        raise ValueError('Training and validation chronology overlap')
    if max(x.timestamp.max() for x in validation) >= min(x.timestamp.min() for x in test):
        raise ValueError('Validation and final test chronology overlap')
    run_id = f'{dataset}-{mode}-{uuid.uuid4().hex[:10]}'
    directory = ROOT / 'reports/runs' / run_id
    directory.mkdir(parents=True)
    summary = {'run_id': run_id, 'dataset': dataset, 'mode': mode,
               'provenance': 'SYNTHETIC SOFTWARE TEST ONLY' if mode == 'quick' else 'Official data; restricted sensor study, not deployment validation',
               'sources': sources, 'config': cfg, 'python': platform.python_version(),
               'selected_sensors': columns, 'quality': quality,
               'training_rows_sampled': len(train_x), 'calibration_rows_sampled': len(val_x),
               'split_ranges': {name: [{'start': str(f.timestamp.min()), 'end': str(f.timestamp.max()), 'rows': len(f)} for f in frames]
                                for name, frames in [('train', train), ('validation', validation), ('test', test)]},
               'database_retention': 'Last 2000 prediction/readings rows per run; full history in Parquet',
               'models': {}, 'limitations': ['No calibrated failure probabilities or RUL', 'No verified root causes',
                   'Four Metro reported intervals do not establish population-level generalization',
                   'HAI uses 12 configured sensors, train1 chronological 70/30 split and later test4/test5; not the complete official benchmark',
                   'No cross-dataset cyber-versus-failure classifier', 'No point adjustment; metrics are not eTaPR']}
    base = pd.concat([f[['timestamp', 'label'] + columns].assign(segment=i) for i, f in enumerate(test)], ignore_index=True)
    summary['distribution_drift'] = drift_report(train[0], base, columns)
    output = base[['timestamp', 'label', 'segment']].copy()
    for c in columns:
        output[f'sensor__{c}'] = base[c].to_numpy()
    alerts_out = []
    models = {}
    for name in cfg['models']:
        begin = time.perf_counter()
        selected = model_columns(train_x, name, columns)
        detector = Detector(name, cfg['max_fit_rows'], cfg['seed']).fit(train_x[selected], train_modes)
        detector.calibrate(val_x[selected], val_modes, cfg['validation_quantile'])
        training_seconds = time.perf_counter()-begin
        models[name] = detector
        if name == 'threshold':
            summary['sensor_baselines'] = {c: {'low': float(detector.low[i]), 'high': float(detector.high[i]),
                                              'mean': float(detector.scaler.mean_[i])} for i, c in enumerate(selected)}
        scores, emitted, predictions = [], [], []
        begin = time.perf_counter()
        for frame in test:
            policy = AlertPolicy(cfg['alert_persistence'], cfg['cooldown_seconds'])
            mode_column = next((c for c in ['COMP', 'mode'] if c in frame), None)
            for start, features in feature_blocks(frame, columns, cfg):
                observations = frame.iloc[start:start+len(features)]
                modes = observations[mode_column].to_numpy() if mode_column else None
                batch_scores = detector.score(features[selected], modes)
                for j, (timestamp, score) in enumerate(zip(observations.timestamp, batch_scores)):
                    abnormal = bool(score > detector.threshold)
                    emit = policy.update(timestamp, abnormal)
                    scores.append(float(score)); predictions.append(abnormal); emitted.append(emit)
                    if emit:
                        evidence = detector.evidence(features.iloc[[j]][selected])
                        alerts_out.append({'timestamp': timestamp.isoformat(), 'model': name,
                            'score': float(score), 'threshold': detector.threshold,
                            'severity': alert_severity(policy.consecutive, bool(observations.iloc[j][columns].isna().any()), cfg['critical_persistence']), 'dataset': dataset,
                            'classification': 'Observed operational anomaly; potential security relevance' if dataset == 'hai' else 'Condition deviation; inspection recommended',
                            **correlate(evidence, dataset, observations.iloc[j][columns].isna().any())})
        elapsed = time.perf_counter()-begin
        output[f'{name}__score'] = scores
        output[f'{name}__prediction'] = predictions
        output[f'{name}__alert'] = emitted
        metrics = evaluate(output.label, scores, predictions, emitted, output.timestamp)
        metrics.update(training_seconds=training_seconds, inference_pipeline_seconds=elapsed,
                       threshold=detector.threshold, rows=len(output))
        if dataset == 'metro' and mode == 'full':
            events = pd.read_csv(ROOT / 'configs/metro_failures.csv')
            metrics['early_warning'] = {str(h): early_warning(emitted, output.timestamp, events, h) for h in [1800, 3600, 21600, 86400]}
            metrics['documented_failures'] = documented_events(emitted, output.timestamp, events)
        summary['models'][name] = metrics
        print(f'{run_id} {name}: F1={metrics["f1"]:.4f}, event recall={metrics["event_detection_rate"]}', flush=True)
    summary['elapsed_seconds'] = time.perf_counter()-started
    summary['cpu_seconds'] = sum(process.cpu_times()[:2])-cpu_start
    summary['rss_megabytes_at_completion'] = process.memory_info().rss / 1024**2
    summary['cpu_utilization_one_core_percent'] = 100*summary['cpu_seconds']/summary['elapsed_seconds']
    # Missing raw readings remain unavailable in sensor exports, never filled with fake values.
    output.to_parquet(directory / 'predictions.parquet', index=False)
    output.to_csv(directory / 'predictions.csv', index=False)
    (directory / 'alerts.json').write_text(json.dumps(alerts_out, indent=2))
    export_report(summary, directory)
    eda(test[0][['timestamp'] + columns], directory / 'eda')
    (ROOT / 'models').mkdir(exist_ok=True)
    joblib.dump({'models': models, 'columns': columns, 'config': cfg}, ROOT / 'models' / f'{run_id}.joblib')
    if persist:
        # SQL JSON cannot represent NaN. Sensor nulls are retained as null.
        clean = output.astype(object).where(pd.notna(output), None)
        persist_run(summary, clean, alerts_out)
    print('Artifacts:', directory, flush=True)
    return directory

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', choices=['hai', 'metro', 'all'], default='all')
    parser.add_argument('--mode', choices=['quick', 'full'], default='quick')
    args = parser.parse_args()
    for dataset in ['hai', 'metro'] if args.dataset == 'all' else [args.dataset]:
        run(dataset, args.mode)
