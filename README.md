# SEED QoS Data Collector

This service collects host telemetry and reports a heartbeat for the SEED Main3 runtime.

## Configuration

Set these environment variables through the host's secure secret/configuration mechanism:

- `SEED_NODE_TOKEN`: required node authentication token.
- `SEED_NODE_SYNC_URL`: required HTTPS heartbeat endpoint. There is deliberately no baked-in Supabase project URL; configure the intended control-plane endpoint explicitly.
- `SEED_RUNTIME_VERSION`: optional runtime version override (defaults to `6.0.0`).
- `SEED_LOCAL_MODEL`: optional local model identifier (defaults to `unknown`).
- `SEED_SERVER_CONTROL_PLANE`: set to `1` only when a server control plane has actually been provisioned and verified. Defaults to `0`.

The heartbeat uses the existing `X-SEED-Node-Token` shared-secret header. This is token authentication, not a cryptographic request signature. Protect the token and rotate it if exposed.

## Reliability and storage

- A failed heartbeat is retried on the next collector cycle; the heartbeat interval advances only after a successful response.
- Metric files are stored under `storage/logs` beside the collector source.
- Each metric file is size-rotated with a bounded number of backups (5 MiB per file and five backups by default).
- The collector's local process check only detects whether a Main3 process appears to exist. It does not prove QbitDialer, model inference, queue health, or end-to-end runtime readiness.

## Validation

Install dependencies with `pip install -r requirements.txt`, then run `pytest`. GitHub Actions also runs lint and tests for pushes and pull requests targeting `main`.


## QoS model limitations

The model modules require the dependencies listed in `requirements.txt`. The current trainer derives its binary labels from the observed metric mean; these are heuristic labels, not independently verified incident outcomes. Treat predictions as experimental signals until trained and evaluated against reviewed incident labels. The predictor rejects unseen event types rather than passing an out-of-range label encoding into the model.
