import pytest
from fastapi.testclient import TestClient
from backend.main import create_app

@pytest.fixture
def client(tmp_path):
    with TestClient(create_app('sqlite:///'+str(tmp_path/'api.db'))) as client:
        yield client

@pytest.mark.parametrize('endpoint', ['assets','sensors','anomalies','maintenance','security-events','model-performance','reports','predictions','alerts','datasets'])
def test_list_endpoints(client, endpoint):
    response = client.get('/'+endpoint)
    assert response.status_code == 200 and 'items' in response.json()

def test_validation(client):
    assert client.get('/health').json()['status'] == 'ok'
    assert client.get('/sensors?limit=1001').status_code == 422
    assert client.get('/sensors?offset=-1').status_code == 422
    assert client.post('/simulation/start', json={'run_id':'../../secret','speed':10}).status_code == 422
    assert client.post('/simulation/start', json={'run_id':'hai-quick-0123456789','speed':3}).status_code == 422
    assert client.post('/simulation/pause').status_code == 409
    assert client.get('/simulation/readings').json()['items'] == []

def test_simulation_lifecycle(client):
    from src.settings import ROOT
    runs = sorted((ROOT/'reports/runs').glob('*quick*/summary.json'))
    if not runs: pytest.skip('Run quick experiment for integrated replay test')
    run_id = runs[0].parent.name
    assert client.post('/simulation/start', json={'run_id':run_id, 'speed':100}).status_code == 200
    assert client.get('/simulation/status').json()['historical_simulation']
    assert client.post('/simulation/pause').json()['state'] == 'paused'
    assert client.post('/simulation/resume').json()['state'] == 'running'
    assert client.post('/simulation/stop').json()['state'] == 'stopped'
    assert client.post('/simulation/reset').json()['cursor'] == 0
    assert client.get(f'/reports/{run_id}/report.pdf').content.startswith(b'%PDF')
