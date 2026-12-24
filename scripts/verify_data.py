"""Read and validate every official dataset file without altering raw data."""
import json
from src.settings import ROOT
from src.data_ingestion.loader import load_frame

def verify():
    required = [ROOT/'data/raw/hai'/f'{kind}{i}.csv.gz' for kind,n in [('train',3),('test',5)] for i in range(1,n+1)]
    metro = list((ROOT/'data/raw/metro').glob('*.csv'))
    if len(metro) != 1:
        raise FileNotFoundError('Expected exactly one MetroPT-3 CSV')
    results = []
    for path in required + metro:
        frame, quality = load_frame(path)
        if path.parent.name == 'hai' and 'attack' not in frame:
            raise ValueError(f'Missing HAI label: {path}')
        results.append({'file': path.name, **quality})
        print(path.name, quality['rows'], 'rows; median step', quality['median_interval_seconds'], flush=True)
        del frame
    (ROOT/'reports/dataset_verification.json').write_text(json.dumps(results, indent=2))

if __name__ == '__main__': verify()
