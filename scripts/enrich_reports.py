"""Add retrospective drift diagnostics and exact fitted raw-sensor envelopes.

Use the original experiment environment; loads only this project's trusted models.
This does not retrain models, change scores, or recalibrate thresholds.
"""
import json
import joblib
import pandas as pd
from sqlalchemy import select
from src.settings import ROOT
from src.preprocessing.drift import drift_report
from src.database.store import connect, DatasetMetadata

def enrich():
    engine, sessions = connect()
    for path in (ROOT/'reports/runs').glob('*full*/summary.json'):
        summary = json.loads(path.read_text())
        model = joblib.load(ROOT/'models'/f'{summary["run_id"]}.joblib')['models']['threshold']
        summary['sensor_baselines'] = {c:{'low':float(model.low[i]), 'high':float(model.high[i]), 'mean':float(model.scaler.mean_[i])} for i,c in enumerate(model.columns)}
        original = pd.read_csv(ROOT/summary['sources'][0]['file'])
        original = original.rename(columns={'time':'timestamp'})
        original.timestamp = pd.to_datetime(original.timestamp)
        span = summary['split_ranges']['train'][0]
        training = original[(original.timestamp >= span['start']) & (original.timestamp <= span['end'])]
        observed = pd.read_parquet(path.parent/'predictions.parquet', columns=['sensor__'+c for c in model.columns])
        observed.columns = model.columns
        summary['distribution_drift'] = drift_report(training, observed, model.columns)
        summary['supplemental_diagnostics'] = 'Retrospective drift and original fitted sensor bounds; predictions unchanged'
        path.write_text(json.dumps(summary, indent=2, allow_nan=False))
        with sessions.begin() as session:
            metadata = session.get(DatasetMetadata, summary['run_id'])
            if metadata:
                metadata.payload = {k:v for k,v in summary.items() if k != 'models'}
        print('Enriched', summary['run_id'], flush=True)
    engine.dispose()

if __name__ == '__main__': enrich()
