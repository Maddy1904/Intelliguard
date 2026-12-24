"""Causal alert policy; persistence resets on missing telemetry gaps."""
from dataclasses import dataclass
from datetime import datetime

@dataclass
class AlertPolicy:
    persistence: int = 3
    cooldown_seconds: float = 300
    gap_seconds: float = 300
    consecutive: int = 0
    last_alert: datetime | None = None
    previous: datetime | None = None

    def update(self, timestamp, abnormal: bool) -> bool:
        if self.previous is not None and (timestamp-self.previous).total_seconds() > self.gap_seconds:
            self.consecutive = 0
        self.previous = timestamp
        self.consecutive = self.consecutive + 1 if abnormal else 0
        ready = self.last_alert is None or (timestamp-self.last_alert).total_seconds() >= self.cooldown_seconds
        if self.consecutive >= self.persistence and ready:
            self.last_alert = timestamp
            return True
        return False

def correlate(evidence: list[dict], dataset: str, quality_issue=False) -> dict:
    names = ' '.join(x['feature'].lower() for x in evidence)
    hypotheses = ['Unknown cause']
    if quality_issue:
        hypotheses.append('Sensor or communication issue: incomplete measurements observed')
    if ('current' in names) and ('pressure' in names or 'tp' in names):
        hypotheses.append('Operational change or mechanical degradation: current and pressure deviations coexist')
    if dataset == 'hai':
        hypotheses.append('Potential security-related anomaly; process deviations alone do not confirm an attack')
    return {'hypotheses': hypotheses, 'evidence': evidence,
            'uncertainty': 'Hypotheses require maintenance logs, controller audit records, and operator review. Standardized deviations are not causal feature attribution.'}

def alert_severity(consecutive: int, quality_issue: bool = False, critical_persistence: int = 30) -> str:
    """Review priority based on sustained evidence, not physical safety severity."""
    if quality_issue:
        return 'Unknown'
    return 'Critical' if consecutive >= critical_persistence else 'Warning'
