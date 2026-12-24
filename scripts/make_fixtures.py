"""Synthetic software-test fixtures, NEVER evidence of industrial performance."""
import numpy as np
import pandas as pd
from src.settings import ROOT

def make_fixtures(rows: int = 1200) -> None:
    output = ROOT / 'data/samples'
    output.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    for dataset in ['hai', 'metro']:
        t = np.arange(rows)
        mode = (t // 60 % 2).astype(float)
        frame = pd.DataFrame({'timestamp': pd.date_range('2020-01-01', periods=rows, freq='10s'),
            'pressure': 8 + .5 * mode + rng.normal(0, .08, rows),
            'current': 4 + 3 * mode + rng.normal(0, .15, rows),
            'temperature': 40 + 2 * mode + rng.normal(0, .2, rows),
            'mode': mode, 'label': np.zeros(rows, dtype=int)})
        for start, stop in [(760, 800), (1000, 1080)]:
            frame.loc[start:stop-1, 'pressure'] -= np.linspace(.1, 2, stop-start)
            frame.loc[start:stop-1, 'current'] += 2
            frame.loc[start:stop-1, 'label'] = 1
        frame.to_csv(output / f'{dataset}_fixture.csv', index=False)
    (output / 'README.md').write_text('SYNTHETIC TEST FIXTURES. No physical PLC, real failure, or real attack is represented.\n')

if __name__ == '__main__':
    make_fixtures()
