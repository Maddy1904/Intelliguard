"""Deterministic timestamp-paced historical replay, driven by a monotonic clock."""
from threading import RLock
from typing import Protocol, Iterator
import time
import pandas as pd

class ReadOnlySource(Protocol):
    def observations(self) -> Iterator[dict]: ...

class Replay:
    def __init__(self, frame: pd.DataFrame, clock=time.monotonic):
        if frame.empty or not frame.timestamp.is_monotonic_increasing or frame.timestamp.duplicated().any():
            raise ValueError('Replay needs nonempty, unique chronological timestamps')
        self.frame = frame.reset_index(drop=True).copy()
        self.frame['timestamp'] = self.frame.timestamp.astype('datetime64[ns]')
        self.clock = clock
        self.lock = RLock()
        self.reset()

    def reset(self):
        with self.lock:
            self.cursor, self.state, self.speed = 0, 'stopped', 1
            self.virtual = self.frame.timestamp.iloc[0]
            self.anchor = self.clock()

    def start(self, speed=1, timestamp=None):
        with self.lock:
            if speed not in (1, 10, 50, 100):
                raise ValueError('Speed must be 1, 10, 50, or 100')
            self.tick()
            if timestamp is not None:
                target = pd.Timestamp(timestamp)
                if not self.frame.timestamp.iloc[0] <= target <= self.frame.timestamp.iloc[-1]:
                    raise ValueError('Timestamp outside replay range')
                self.cursor = int(self.frame.timestamp.searchsorted(target))
                self.virtual = target
            self.speed, self.state, self.anchor = speed, 'running', self.clock()

    def tick(self):
        with self.lock:
            if self.state == 'running':
                now = self.clock()
                self.virtual += pd.Timedelta(seconds=(now-self.anchor)*self.speed)
                self.anchor = now
                self.cursor = int(self.frame.timestamp.searchsorted(self.virtual, side='right'))
                if self.cursor >= len(self.frame):
                    self.state = 'finished'
            return self.frame.iloc[:self.cursor]

    def pause(self):
        with self.lock:
            self.tick()
            self.state = 'paused'

    def stop(self):
        with self.lock:
            self.tick()
            self.state = 'stopped'

    def status(self):
        with self.lock:
            visible = self.tick()
            return {'state': self.state, 'speed': self.speed, 'cursor': self.cursor,
                    'rows': len(self.frame), 'timestamp': str(visible.timestamp.iloc[-1]) if len(visible) else None,
                    'historical_simulation': True}
