"""Relational result store. JSON payloads hold dataset-specific sensor schemas."""
import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, ForeignKey, DateTime, select, event
from sqlalchemy.orm import declarative_base, sessionmaker
from src.settings import ROOT

Base = declarative_base()

class Asset(Base):
    __tablename__ = 'assets'
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    dataset = Column(String, nullable=False)

class DatasetMetadata(Base):
    __tablename__ = 'dataset_metadata'
    id = Column(String, primary_key=True)
    asset_id = Column(String, ForeignKey('assets.id'), nullable=False)
    payload = Column(JSON, nullable=False)

class SensorReading(Base):
    __tablename__ = 'sensor_readings'
    id = Column(Integer, primary_key=True)
    asset_id = Column(String, ForeignKey('assets.id'), index=True, nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    payload = Column(JSON, nullable=False)

def event_model(name, table):
    return type(name, (Base,), {'__tablename__': table,
        'id': Column(Integer, primary_key=True),
        'asset_id': Column(String, ForeignKey('assets.id'), index=True, nullable=False),
        'timestamp': Column(DateTime, index=True, nullable=False),
        'payload': Column(JSON, nullable=False)})

AnomalyEvent = event_model('AnomalyEvent', 'anomaly_events')
MaintenanceEvent = event_model('MaintenanceEvent', 'maintenance_events')
SecurityEvent = event_model('SecurityEvent', 'security_events')
ModelPrediction = event_model('ModelPrediction', 'model_predictions')
AlertHistory = event_model('AlertHistory', 'alert_history')
ModelPerformance = event_model('ModelPerformance', 'model_performance')

TABLES = {'assets': Asset, 'sensors': SensorReading, 'anomalies': AnomalyEvent,
          'maintenance': MaintenanceEvent, 'security-events': SecurityEvent,
          'predictions': ModelPrediction, 'alerts': AlertHistory,
          'model-performance': ModelPerformance, 'datasets': DatasetMetadata}

def connect(url=None):
    (ROOT / 'data').mkdir(exist_ok=True)
    url = url or os.getenv('DATABASE_URL', 'sqlite:///' + (ROOT / 'data/intelliguard.db').as_posix())
    engine = create_engine(url, connect_args={'check_same_thread': False} if url.startswith('sqlite') else {})
    if url.startswith('sqlite'):
        @event.listens_for(engine, 'connect')
        def foreign_keys(connection, _):
            connection.execute('PRAGMA foreign_keys=ON')
    Base.metadata.create_all(engine)
    return engine, sessionmaker(engine, expire_on_commit=False)

def serialize(row):
    return {c.name: (getattr(row, c.name).isoformat() if isinstance(getattr(row, c.name), datetime) else getattr(row, c.name)) for c in row.__table__.columns}

def persist_run(summary, predictions, alerts, url=None):
    engine, sessions = connect(url)
    asset_id = summary['run_id']
    with sessions.begin() as session:
        session.add(Asset(id=asset_id, name=summary['dataset'], dataset=summary['dataset']))
        session.flush()
        session.add(DatasetMetadata(id=asset_id, asset_id=asset_id, payload={k: v for k, v in summary.items() if k != 'models'}))
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for model, metrics in summary['models'].items():
            session.add(ModelPerformance(asset_id=asset_id, timestamp=now, payload={'model': model, **metrics}))
        # Bound DB size; complete prediction history is retained in Parquet artifacts.
        for row in predictions.tail(2000).to_dict('records'):
            timestamp = row.pop('timestamp').to_pydatetime()
            session.add(SensorReading(asset_id=asset_id, timestamp=timestamp,
                        payload={k: v for k, v in row.items() if k.startswith('sensor__')}))
            session.add(ModelPrediction(asset_id=asset_id, timestamp=timestamp, payload=row))
        for row in alerts:
            timestamp = datetime.fromisoformat(row['timestamp'])
            for cls in (AnomalyEvent, AlertHistory):
                session.add(cls(asset_id=asset_id, timestamp=timestamp, payload=row))
            if summary['dataset'] == 'hai':
                session.add(SecurityEvent(asset_id=asset_id, timestamp=timestamp, payload=row))
            else:
                session.add(MaintenanceEvent(asset_id=asset_id, timestamp=timestamp,
                            payload={'type': 'recommendation, not performed maintenance', **row}))
    engine.dispose()
