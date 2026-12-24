"""Recompute metrics from saved predictions, without retraining or retuning models.

Used to correct timestamp-unit normalization and distinguish reported failures
from telemetry-fragment episodes. Scores and alert policies are unchanged.
"""
import json
import pandas as pd
from sqlalchemy import select
from src.settings import ROOT
from src.evaluation.metrics import evaluate, early_warning, documented_events
from src.evaluation.reporting import export_report
from src.database.store import connect, ModelPerformance

def refresh():
    engine, sessions = connect()
    for path in (ROOT/'reports/runs').glob('*/summary.json'):
        summary = json.loads(path.read_text())
        data = pd.read_parquet(path.parent/'predictions.parquet')
        for model, old in summary['models'].items():
            updated = evaluate(data.label, data[f'{model}__score'], data[f'{model}__prediction'], data[f'{model}__alert'], data.timestamp)
            old.update(updated)
            if summary['dataset'] == 'metro' and summary['mode'] == 'full':
                events = pd.read_csv(ROOT/'configs/metro_failures.csv')
                old['early_warning'] = {str(h): early_warning(data[f'{model}__alert'], data.timestamp, events, h) for h in [1800,3600,21600,86400]}
                old['documented_failures'] = documented_events(data[f'{model}__alert'], data.timestamp, events)
        summary['metric_revision'] = 'Timestamp units normalized to nanoseconds; reported failure count distinct from telemetry fragments'
        export_report(summary, path.parent)
        with sessions.begin() as session:
            rows = session.scalars(select(ModelPerformance).where(ModelPerformance.asset_id == summary['run_id'])).all()
            for row in rows:
                model = row.payload['model']
                row.payload = {'model': model, **summary['models'][model]}
        print('Recomputed metrics:', summary['run_id'], flush=True)
    engine.dispose()

if __name__ == '__main__': refresh()
