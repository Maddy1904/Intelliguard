"""Training-only transformations and consistently oriented anomaly scores."""
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

class Detector:
    def __init__(self, kind: str, max_fit_rows: int = 5000, seed: int = 42):
        self.kind, self.max_fit_rows, self.seed = kind, max_fit_rows, seed

    def fit(self, features, modes=None):
        self.columns = list(features.columns)
        self.imputer = SimpleImputer(strategy='median', keep_empty_features=True)
        clean = self.imputer.fit_transform(features)
        self.scaler = StandardScaler().fit(clean)
        scaled = self.scaler.transform(clean)
        self.low = np.quantile(clean, .005, axis=0)
        self.high = np.quantile(clean, .995, axis=0)
        self.width = np.maximum(self.high-self.low, 1e-6)
        self.context = {}
        if modes is not None:
            for mode in np.unique(modes):
                part = clean[np.asarray(modes) == mode]
                if len(part) >= 30:
                    self.context[float(mode)] = (part.mean(0), np.maximum(part.std(0), 1e-6))
        rng = np.random.default_rng(self.seed)
        sample = scaled[rng.choice(len(scaled), min(len(scaled), self.max_fit_rows), replace=False)]
        factories = {
            'isolation_forest': lambda: IsolationForest(n_estimators=100, random_state=self.seed, n_jobs=1),
            'one_class_svm': lambda: OneClassSVM(nu=.02, gamma='scale'),
            'lof': lambda: LocalOutlierFactor(n_neighbors=min(20, len(sample)-1), novelty=True, n_jobs=1),
        }
        self.model = factories[self.kind]().fit(sample) if self.kind in factories else None
        if self.kind not in factories and self.kind not in ('threshold', 'zscore', 'ewma', 'context_threshold'):
            raise ValueError(f'Unknown detector {self.kind}')
        return self

    def score(self, features, modes=None):
        clean = self.imputer.transform(features[self.columns])
        scaled = self.scaler.transform(clean)
        if self.model is not None:
            return -self.model.score_samples(scaled)
        if self.kind == 'threshold':
            return np.maximum((self.low-clean)/self.width, (clean-self.high)/self.width).max(axis=1)
        if self.kind == 'context_threshold' and modes is not None:
            values = np.abs(scaled)
            for mode, (mean, std) in self.context.items():
                mask = np.asarray(modes) == mode
                values[mask] = np.abs((clean[mask]-mean)/std)
            return values.max(axis=1)
        return np.abs(scaled).max(axis=1)

    def calibrate(self, validation, modes=None, quantile=.99):
        # Normal validation quantile: no test labels used for tuning.
        self.threshold = float(np.quantile(self.score(validation, modes), quantile))
        return self

    def evidence(self, row, top=5):
        clean = self.imputer.transform(row[self.columns])
        deviations = self.scaler.transform(clean)[0]
        order = np.argsort(np.abs(deviations))[-top:][::-1]
        return [{'feature': self.columns[i], 'value': float(clean[0, i]),
                 'training_mean': float(self.scaler.mean_[i]), 'standardized_deviation': float(deviations[i])} for i in order]
