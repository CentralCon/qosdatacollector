# SEED Compute Fabric (isolated)

Status: foundation only; not deployed and not connected to Main3.

## Purpose
Provide an isolated, server-first compute control plane using a PHP HTTPS gateway and Kubernetes workers. Keep each server's SQL store independently owned and accessed through a server-specific adapter. Main3 remains authoritative; this module must not invoke Main3 internals or bypass Qbit/QbitDialer.

## Existing SEED integration points verified in this repository
- `heartbeat.py`: SEED runtime v6.0.0 heartbeat client. It uses `SEED_NODE_SYNC_URL` and `SEED_NODE_TOKEN`, sends a heartbeat action, and reports runtime/capability/host metrics.
- `data_collector.py`: existing host metrics collection and heartbeat publication.
- `ml_trainer.py` / `ml_predictor.py`: existing QoS model training and inference. The trainer currently uses a RandomForestClassifier; it is not a CNN/dropout implementation.
- Existing contribution policy: add-only; no overwrites, deletions, deployment, service restarts, production-data changes, or infrastructure changes without separate owner approval.

## Architecture
1. PHP gateway: HTTPS-only API boundary, bearer authentication, request validation, rate limiting, audit correlation, and server capability routing. It must never expose shell execution or arbitrary SQL.
2. Server registry: explicit server IDs, allowed capabilities, API base URLs, SQL engine labels, and secret references. No credentials or connection strings are committed.
3. SQL isolation: one adapter per server/database. Postgres/Supabase and Turso/libSQL must remain separate backends; no implicit cross-database joins or shared credentials. The gateway exposes named, parameterized operations only.
4. Kubernetes: worker pods request bounded CPU/RAM, use non-root security context, read-only root filesystem where feasible, service-account least privilege, and explicit network policy. No cluster is assumed available until discovered.
5. Workers: CNN/shared-filter and dropout training are training-time experiments. Dropout is disabled for inference. Jobs are reproducible, checkpointable, bounded, and emit provenance and metrics.
6. Main3 integration: later, through an explicitly reviewed adapter that submits/receives typed work through the existing Qbit path. No direct database writes into Main3 state and no direct QbitDialer bypass.

## Current verified blockers
- Gateway registry lists `seed-wsl-compute` and `SeedAi` as ready, but read-only SSH attempts to both failed before handshake completion. Their files, Kubernetes status, and SQL services are therefore unverified.
- `seed-gateway-eu` is awaiting an SSH endpoint.
- No live SQL connection details, server API contracts, Kubernetes cluster endpoint, or model runtime metadata were verified in this build pass.
- The current GitHub repository does not contain a verified Main3/Qbit implementation. Do not invent those interfaces.

## Required next implementation gates
- Restore a working authenticated SSH/API path to each intended server.
- Inventory actual OS services, container runtime, Kubernetes availability, SQL engine/version, schema ownership, and server-side API contracts.
- Verify each server's existing database independently with a non-mutating health/read query.
- Implement and test one adapter per confirmed backend.
- Build worker images and manifests only against confirmed cluster capabilities.
- Run isolated tests and security review before any deployment.
- Integrate with Main3 only after the isolated module passes and the exact Qbit contract is inspected.

## Safety defaults
- No credentials in source, logs, manifests, or images.
- No arbitrary SQL or shell endpoints.
- No schema migrations, writes, service restarts, cluster changes, or production deployment in this foundation.
- Unknown capability means blocked, not assumed available.
