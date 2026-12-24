import json
import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from src.data_ingestion.loader import load_frame, sensor_columns
from src.feature_engineering.causal import causal_features
from src.preprocessing.splits import chronological_split
from src.anomaly_detection.models import Detector
from src.event_correlation.alerts import AlertPolicy, correlate
from src.evaluation.metrics import evaluate, episodes, early_warning
from src.evaluation.reporting import pdf_report
from src.simulation.replay import Replay
from src.predictive_maintenance.condition import condition_summary, interval_labels, downtime_scenario
from src.cybersecurity.passive import classify, compare_export, configuration_digest
from src.database.store import connect, Asset, SensorReading
from sqlalchemy import select

@pytest.fixture
def frame():
    rng = np.random.default_rng(12)
    return pd.DataFrame({'timestamp': pd.date_range('2020-01-01', periods=100, freq='10s'),
                         'pressure': rng.normal(8, .2, 100), 'current': rng.normal(4, .1, 100),
                         'mode': np.zeros(100), 'label': np.zeros(100, dtype=int),
                         'attack_P1': np.zeros(100, dtype=int)})

@pytest.mark.parametrize('extension', ['csv', 'parquet'])
def test_loading(frame, tmp_path, extension):
    path = tmp_path / ('data.'+extension)
    getattr(frame, 'to_'+extension)(path, index=False)
    result, quality = load_frame(path)
    assert len(result) == 100 and quality['median_interval_seconds'] == 10
    assert 'mode' in quality['constant_features']
    assert sensor_columns(result) == ['pressure', 'current', 'mode']

@pytest.mark.parametrize('problem', ['time', 'duplicate', 'order', 'no_time'])
def test_bad_schema(frame, tmp_path, problem):
    if problem == 'time': frame['timestamp'] = 'bad'
    elif problem == 'duplicate': frame.loc[1, 'timestamp'] = frame.loc[0, 'timestamp']
    elif problem == 'order': frame = frame.iloc[::-1]
    else: frame = frame.drop(columns='timestamp')
    path = tmp_path / 'data.csv'
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError): load_frame(path)

def test_missing_and_no_outlier_removal(frame, tmp_path):
    frame.loc[0, 'pressure'] = np.nan
    frame.loc[10, 'pressure'] = 1e6
    path = tmp_path / 'data.csv'; frame.to_csv(path, index=False)
    loaded, report = load_frame(path)
    assert report['missing']['pressure'] == 1
    assert loaded.loc[10, 'pressure'] == 1e6
    features = causal_features(loaded)
    assert pd.isna(features.loc[0, 'pressure'])  # never backward-fill
    detector = Detector('zscore').fit(features.iloc[:60])
    assert np.isfinite(detector.score(features.iloc[60:])).all()

def test_future_and_labels_do_not_change_past(frame):
    original = causal_features(frame)
    changed = frame.copy()
    changed.loc[50:, 'pressure'] = 1e9
    changed.loc[50:, 'timestamp'] += pd.Timedelta(days=30)
    changed['label'] = 1
    changed['attack_P1'] = 999
    assert_frame_equal(original.iloc[:50], causal_features(changed).iloc[:50])
    assert_frame_equal(original.iloc[:50], causal_features(frame.iloc[:50]))
    assert not any('attack' in c or 'label' in c for c in original)

def test_known_rolling_values(frame):
    frame.pressure = np.arange(100, dtype=float)
    features = causal_features(frame, windows=(3,), lags=(1,))
    assert features.loc[3, 'pressure__mean_3'] == 2
    assert features.loc[3, 'pressure__lag_1'] == 2
    assert features.loc[3, 'pressure__rate'] == .1

def test_episode_safe_split():
    labels = np.zeros(100); labels[58:65] = 1
    train, validation, test = chronological_split(labels)
    assert train.stop == 65 and validation.start == 65 and validation.stop == test.start

@pytest.mark.parametrize('kind', ['threshold','zscore','ewma','isolation_forest','one_class_svm','lof','context_threshold'])
def test_model_training_prediction(frame, kind):
    features = causal_features(frame)
    detector = Detector(kind, max_fit_rows=50).fit(features.iloc[:60], np.zeros(60))
    means = detector.scaler.mean_.copy()
    detector.calibrate(features.iloc[60:80])
    scores = detector.score(features.iloc[80:])
    assert len(scores) == 20 and np.isfinite(scores).all()
    assert np.array_equal(means, detector.scaler.mean_)
    assert detector.evidence(features.iloc[[99]])

def test_alert_policy():
    policy = AlertPolicy(2, 30)
    t = pd.Timestamp('2020-01-01')
    assert not policy.update(t, True)
    assert policy.update(t+pd.Timedelta(seconds=1), True)
    assert not policy.update(t+pd.Timedelta(seconds=2), True)
    assert not policy.update(t+pd.Timedelta(seconds=500), True)
    assert policy.update(t+pd.Timedelta(seconds=501), True)

def test_metrics_distinguish_points_and_alerts():
    labels = [0,0,1,1,0]
    timestamps = pd.date_range('2020-01-01', periods=5, freq='1s')
    result = evaluate(labels, [0,.1,.9,.8,.2], [0,0,1,1,0], [0,0,0,1,0], timestamps)
    assert result['f1'] == 1 and result['mean_detection_latency_seconds'] == 1
    assert result['independent_labelled_episodes'] == 1
    assert result['false_alerts_per_normal_hour'] == 0
    assert result['normal_observed_hours'] == pytest.approx(3/3600)

def test_no_positive_labels_have_no_pr_auc():
    result = evaluate([0,0], [0.,1.], [False,True], [False,True], pd.date_range('2020', periods=2, freq='1s'))
    assert result['pr_auc_average_precision'] is None
    assert result['event_detection_rate'] is None

def test_replay_clock_and_pause(frame):
    now = [0.]
    replay = Replay(frame, clock=lambda: now[0])
    replay.start(10)
    now[0] = 2
    assert len(replay.tick()) == 3
    replay.pause(); now[0] = 100
    assert len(replay.tick()) == 3
    replay.start(1); now[0] = 110
    assert len(replay.tick()) == 4
    replay.stop(); now[0] = 500
    assert len(replay.tick()) == 4
    replay.reset(); assert replay.cursor == 0
    with pytest.raises(ValueError): replay.start(3)
    with pytest.raises(ValueError): replay.start(10, '1999-01-01')

def test_database(tmp_path):
    engine, sessions = connect('sqlite:///'+str(tmp_path / 'test.db'))
    with sessions.begin() as session:
        session.add(Asset(id='fixture', name='fixture', dataset='hai'))
        session.flush()
        session.add(SensorReading(asset_id='fixture', timestamp=pd.Timestamp('2020-01-01'), payload={'pressure': 8}))
    with sessions() as session:
        assert session.scalar(select(SensorReading)).payload['pressure'] == 8
    engine.dispose()

def test_pdf_generation(tmp_path):
    path = tmp_path/'report.pdf'
    pdf_report({'provenance':'TEST ONLY', 'models': {'baseline': {'precision':.5,'recall':.5,'f1':.5,'event_detection_rate':None}}}, path)
    assert path.read_bytes().startswith(b'%PDF')

def test_passive_security_and_financial_assumptions(tmp_path):
    path = tmp_path/'approved.txt'; path.write_text('approved export')
    digest = configuration_digest(path)
    assert not compare_export(path, digest)['changed']
    path.write_text('changed export')
    assert compare_export(path, digest)['changed']
    assert 'Confirmed' in classify(False, 1)
    assert 'Potential' in classify(True)
    assert downtime_scenario(2, 100) == 200
    with pytest.raises(ValueError): downtime_scenario(-1, 100)

def test_condition_is_not_probability():
    result = condition_summary([1,2,3], 1.5)
    assert result['status'] == 'Critical'
    assert 'probability' in result['meaning']
    assert condition_summary([], 1)['status'] == 'Unknown'

def test_early_warning():
    timestamps = pd.date_range('2020-01-01', periods=13, freq='5min')
    events = pd.DataFrame([{'start':'2020-01-01 01:00', 'end':'2020-01-01 02:00'}])
    alerts = np.zeros(13, dtype=bool); alerts[8] = True
    result = early_warning(alerts, timestamps, events, 1800)
    assert result[0]['lead_seconds'] == 1200

def test_correlation_reports_uncertainty():
    result = correlate([{'feature':'Motor_current'}, {'feature':'TP3'}], 'metro')
    assert len(result['hypotheses']) == 2 and 'require' in result['uncertainty']

def test_reported_failures_are_not_telemetry_fragments():
    from src.evaluation.metrics import documented_events
    timestamps = pd.to_datetime(['2020-01-01 00:00', '2020-01-01 00:01', '2020-01-01 01:00'])
    events = pd.DataFrame([{'start':'2020-01-01 00:00', 'end':'2020-01-01 02:00'}])
    assert len(episodes([1,1,1], timestamps)) == 2
    result = documented_events([False,False,True], timestamps, events)
    assert result['reported_failure_count'] == 1 and result['detected_failures'] == 1

def test_drift_is_diagnostic(frame):
    from src.preprocessing.drift import drift_report
    shifted = frame.copy(); shifted.pressure += 10
    report = drift_report(frame, shifted, ['pressure'])
    assert report[0]['ks_distance'] == 1 and report[0]['status'] == 'review'

def test_imputer_is_training_only(frame):
    features = frame[['pressure']].copy()
    features.iloc[0] = np.nan
    detector = Detector('zscore').fit(features.iloc[:60])
    median = np.nanmedian(features.iloc[:60])
    future = features.iloc[60:].copy(); future.iloc[:] = 1e9
    detector.score(future)
    assert detector.imputer.statistics_[0] == median

def test_long_gap_resets_feature_history(frame):
    frame.loc[50:, 'timestamp'] += pd.Timedelta(days=1)
    features = causal_features(frame)
    assert pd.isna(features.loc[50, 'pressure__lag_1'])

def test_microsecond_input_metrics_are_correct():
    timestamps = pd.date_range('2020-01-01', periods=3, freq='10s').as_unit('us')
    result = evaluate([0,0,0], [0,1,0], [False,True,False], [False,True,False], timestamps)
    assert result['normal_observed_hours'] == pytest.approx(30/3600)
    assert result['false_alerts_per_normal_hour'] == pytest.approx(120)

def test_severity_requires_sustained_evidence():
    from src.event_correlation.alerts import alert_severity
    assert alert_severity(3) == 'Warning'
    assert alert_severity(30) == 'Critical'
    assert alert_severity(100, quality_issue=True) == 'Unknown'
