# Architecture

```mermaid
flowchart LR
    A[Official HAI archives] --> R[Immutable raw store]
    B[Official UCI MetroPT ZIP] --> R
    R --> Q[Schema and quality checks]
    Q --> F[Causal features per dataset]
    F --> T[Training-only transformations]
    T --> M[Independent baseline and ML models]
    M --> C[Normal validation calibration]
    C --> E[Final chronological evaluation]
    E --> P[Parquet predictions and reports]
    E --> D[(SQLite or PostgreSQL)]
    P --> H[Timestamp-paced historical replay]
    D --> API[FastAPI localhost]
    H --> API
    API --> UI[Streamlit seven-page dashboard]
    P --> UI
```

The dashboard reads completed artifacts for research views and the API for replay.
Replay exposes only the elapsed portion of precomputed held-out predictions. The
predictions were generated from causal features by models fitted on earlier data;
this is a replay of inference results, not a deployed live model service. Historical
performance pages intentionally show the entire held-out evaluation.

```mermaid
flowchart TD
    Timestamp[Observation timestamp] --> Validate[Validate order, type and gaps]
    Validate --> History[Bounded past feature history]
    History --> Transform[Training median and scale]
    Transform --> Score[Anomaly score]
    Score --> Threshold[Fixed validation-calibrated threshold]
    Threshold --> Persist[Persistence and cooldown]
    Persist --> Evidence[Rank sensor deviations and uncertain hypotheses]
    Evidence --> Store[Store alerts and recommendations]
    Labels[Ground-truth event intervals] --> Metrics[Evaluation only]
    Store --> Metrics
```

```mermaid
erDiagram
    ASSETS ||--o{ SENSOR_READINGS : has
    ASSETS ||--o{ ANOMALY_EVENTS : has
    ASSETS ||--o{ MAINTENANCE_EVENTS : has
    ASSETS ||--o{ SECURITY_EVENTS : has
    ASSETS ||--o{ MODEL_PREDICTIONS : has
    ASSETS ||--o{ ALERT_HISTORY : has
    ASSETS ||--o{ MODEL_PERFORMANCE : has
    ASSETS ||--|| DATASET_METADATA : describes
    ASSETS {
        string id PK
        string name
        string dataset
    }
    SENSOR_READINGS {
        int id PK
        string asset_id FK
        datetime timestamp
        json payload
    }
    MODEL_PREDICTIONS {
        int id PK
        string asset_id FK
        datetime timestamp
        json payload
    }
```

Each experiment has a separate asset identity. Event tables share timestamp,
foreign-key asset ID and JSON payload columns. This hybrid relational design
supports varying sensor schemas without pretending both datasets share hardware.
Only the last 2,000 readings/predictions per run are copied to SQL; complete
prediction series stay in Parquet. Recommendations are explicitly distinct from
performed maintenance. Use SQL queries via the ORM or the read endpoints; for
example `SELECT asset_id, COUNT(*) FROM anomaly_events GROUP BY asset_id;`.

The API runs one worker because replay state is in process. A process restart loses
the replay cursor, but stored experiments remain intact. Production operation would
require authentication, durable replay/session state, migrations, telemetry
retention policies, a time-series storage strategy, and deployment review.
