"""Local-only FastAPI service. Run one worker: simulation state is in-process."""
from contextlib import asynccontextmanager
from datetime import datetime
import json
import logging
import time
from pathlib import Path
from threading import RLock
from typing import Literal
import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from src.settings import ROOT
from src.database.store import connect, TABLES, serialize
from src.simulation.replay import Replay

logger = logging.getLogger('intelliguard.api')
logging.basicConfig(level=logging.INFO, format='%(message)s')

class StartRequest(BaseModel):
    run_id: str = Field(pattern=r'^(hai|metro)-(quick|full)-[a-f0-9]{10}$')
    speed: Literal[1, 10, 50, 100] = 1
    timestamp: datetime | None = None

def create_app(database_url=None):
    @asynccontextmanager
    async def lifespan(app):
        yield
        app.state.engine.dispose()
    app = FastAPI(title='IntelliGuard', version='1.0.0', lifespan=lifespan,
                  description='Read-only historical analytics. No controller communication or command endpoints.')
    app.state.engine, app.state.sessions = connect(database_url)
    app.state.replay = None
    app.state.run_id = None
    app.state.replay_lock = RLock()

    @app.middleware('http')
    async def log_requests(request: Request, call_next):
        begin = time.perf_counter()
        response = await call_next(request)
        logger.info(json.dumps({'event': 'request', 'method': request.method, 'path': request.url.path,
                                'status': response.status_code, 'seconds': time.perf_counter()-begin}))
        return response

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        logger.exception('Unhandled request failure')
        return JSONResponse(status_code=500, content={'detail': 'Internal error; inspect server logs'})

    @app.get('/health')
    def health():
        with app.state.sessions() as session:
            session.execute(select(1))
        return {'status': 'ok', 'read_only_industrial_access': True, 'simulation': 'historical'}

    def endpoint(table):
        def listing(asset_id: str | None = None, offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000)):
            model = TABLES[table]
            query = select(model)
            if asset_id is not None:
                query = query.where((model.id if table == 'assets' else model.asset_id) == asset_id)
            with app.state.sessions() as session:
                total = session.scalar(select(func.count()).select_from(query.subquery()))
                rows = session.scalars(query.order_by(model.id).offset(offset).limit(limit)).all()
            return {'items': [serialize(row) for row in rows], 'total': total, 'offset': offset, 'limit': limit}
        return listing
    for table in TABLES:
        app.add_api_route('/'+table, endpoint(table), methods=['GET'], name=f'list_{table}')

    @app.get('/reports')
    def reports():
        return {'items': [json.loads(p.read_text()) for p in sorted((ROOT / 'reports/runs').glob('*/summary.json'))]}

    @app.get('/reports/{run_id}/{filename}')
    def report_file(run_id: str, filename: Literal['summary.json', 'report.pdf', 'comparison.csv', 'predictions.csv', 'comparison.png']):
        import re
        if not re.fullmatch(r'(hai|metro)-(quick|full)-[a-f0-9]{10}', run_id):
            raise HTTPException(422, 'Invalid run ID')
        path = ROOT / 'reports/runs' / run_id / filename
        if not path.is_file():
            raise HTTPException(404, 'Report not found')
        return FileResponse(path, filename=filename)

    @app.post('/simulation/start')
    def start(body: StartRequest):
        with app.state.replay_lock:
            if app.state.run_id != body.run_id:
                path = ROOT / 'reports/runs' / body.run_id / 'predictions.parquet'
                if not path.exists():
                    raise HTTPException(404, 'Run not found; execute an experiment first')
                app.state.replay = Replay(pd.read_parquet(path))
                app.state.run_id = body.run_id
            try:
                app.state.replay.start(body.speed, body.timestamp)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            return app.state.replay.status()

    def control(action):
        with app.state.replay_lock:
            if app.state.replay is None:
                raise HTTPException(409, 'Select and start a run first')
            getattr(app.state.replay, action)()
            return app.state.replay.status()

    @app.post('/simulation/pause')
    def pause(): return control('pause')

    @app.post('/simulation/reset')
    def reset(): return control('reset')

    @app.post('/simulation/stop')
    def stop(): return control('stop')

    @app.post('/simulation/resume')
    def resume():
        with app.state.replay_lock:
            if app.state.replay is None:
                raise HTTPException(409, 'Start a run first')
            app.state.replay.start(app.state.replay.speed)
            return app.state.replay.status()

    @app.get('/simulation/status')
    def status():
        with app.state.replay_lock:
            return {**app.state.replay.status(), 'run_id': app.state.run_id} if app.state.replay else {'state': 'uninitialized', 'historical_simulation': True}

    @app.get('/simulation/readings')
    def readings(limit: int = Query(500, ge=1, le=3000)):
        with app.state.replay_lock:
            if app.state.replay is None:
                return {'items': []}
            frame = app.state.replay.tick().tail(limit)
            return {'items': json.loads(frame.to_json(orient='records', date_format='iso'))}
    return app

app = create_app()
