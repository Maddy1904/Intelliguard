# Industrial use and deployment boundary

PLCs already protect machinery with deterministic interlocks and diagnostics.
IntelliGuard adds retrospective multivariate comparisons, gradual trend analysis,
and reproducible alert evaluation. It does not replace safety functions. A PLC
program remains unchanged because this application only reads historical files.
SCADA may already offer advanced analytics: the distinction here is an independent,
auditable research pipeline, not a claim that SCADA cannot do anomaly detection.

Anomaly detection and condition monitoring share statistical tools, but answer
different questions. An anomaly is unusual relative to a reference distribution;
maintenance usefulness requires actionable lead time, false alarm tolerance, and
failure evidence. Combining them is a hypothesis tested on compatible data, not
permission to call every anomaly a future failure or cyberattack.

No OPC UA/Modbus library, controller command path, active scanner, or PLC write
operation is implemented. `ReadOnlySource` defines a future source boundary. Local
OpenPLC, OPC UA subscriptions, and Modbus read functions are future integrations,
not working adapters in this deliverable. Hardware is not required for the demo.

An authorized industrial deployment needs an approved tag list and engineering
units; clock synchronization; historian exports or a read-only gateway account;
asset configuration and mode definitions; engineering alarm limits; maintenance
and operator logs; sufficient independent failures; data ownership and retention
agreements; a monitored analytics network zone; and a rollback/disable process.
Read-only access must be enforced by gateway permissions and network architecture,
not merely promised by application code. Prefer historian replication to direct
PLC connections. Any future adapter must be reviewed for polling load and fail
without affecting control. Human operators decide maintenance actions.

For configuration integrity monitoring, compare only approved local exports with
an approved SHA-256 baseline through `compare_export`. A hash difference indicates
changed bytes; it does not establish malicious intent. Protect the approved
baseline and retain change-management context.

Default services bind localhost and require no cloud. Do not expose this local
demonstration to a plant network without authentication, TLS, role separation,
input/resource limits, audited access and engineering approval. PostgreSQL support
uses SQLAlchemy and psycopg; live PostgreSQL and Docker must be tested separately.
The application has no mail/SMS delivery; alerts are persisted and shown locally.
