# SEED Read-Only PHP / SQL Query Router — Design Record

Date: 2026-12-31
Status: DESIGN READY / IMPLEMENTATION BLOCKED ON TURSO AUTH + SCHEMA PARITY + PHP HOST PROOF
Branch: feature/seed-compute-fabric-isolated
Authority: documentation-only; no production routing, SQL writes, credentials, schema changes, or deployment.

## Owner-originated requirement (verbatim)

"Redirect 402 , use Turso, with open PHP to SQL, put a long que request, that reads not store and redirect, learn and compile more efficient."

Preserve this as the spontaneous-input lane. It is a design hypothesis and priority, not proof that Turso contains a mirror of every Supabase table.

## Evidence from the connected projects

- Primary iCloud Supabase project `deowrxhwwkqgpocsqknu` is ACTIVE_HEALTHY; older iCloud project `ekpmvhdsqhwgedkqlfsr` is INACTIVE.
- Hotmail Supabase project `dqsvalidacddbrnqlxfe` is ACTIVE_HEALTHY.
- Both active organizations are Free tier. The primary project had 29 HTTP 402 responses in the previous 24-hour query, but available log records do not include the response body or exact quota/restriction code. The cause is not yet classified.
- The primary and Hotmail public schemas are not proven equivalent. A read-only column inventory returned different table families and layouts. No cross-project mirror/freshness proof exists.
- Hotmail Edge Function `seed-php-sql-bridge` version 3 is Deno/TypeScript, not PHP. It allows only `health`, `status`, `pipeline.status`, and `brain.snapshot`, requires an existing main3-authority node record, authenticates a hashed token through `seed_php_authenticate_service_credential`, and reads the snapshot through `seed_php_brain_snapshot`. It is not a general SQL gateway and must not be widened by bypassing its allowlist.
- Primary `seed-node-gateway` version 32 validates an owner-node token hash and enforces node/owner scope. Preserve that authority boundary.
- Turso account URL is known from earlier setup context, but no connected Turso tool or verified PHP host/authenticated Turso probe is available in this run. Do not report Turso connected.

## Architecture

```
main3.py (single authority; unchanged)
  -> Qbit -> QbitQueueLoop -> QbitDialer
  -> Cognition / Oracle
  -> Result -> Memory / Telemetry -> optional DEVHUD

Read-only research path (separate from command execution):
client / scheduled research request
  -> authenticated PHP Query Gateway
  -> fixed Query Registry (query_id -> reviewed SQL + parameter schema)
  -> route resolver
       1. Turso, only for an explicitly mapped and freshness-verified dataset
       2. Supabase source, only when its own read path is healthy and permitted
       3. otherwise fail closed with structured 402/503 diagnostic
  -> bounded sequential query batches
  -> in-memory normalization / comparison / deduplication / compilation
  -> response to caller; Cache-Control: no-store
  -> no DB write, no queue insert, no memory write, no telemetry write
```

PHP is the gateway/orchestrator and SQL client, not a bypass around QbitDialer. The query gateway may read only. Any command or state-changing action remains on the existing QbitDialer path.

## 402 routing policy

Do not blindly convert every HTTP 402 into a Turso request. Classify the upstream response first using status, response headers, provider error code/body when available, project/org usage telemetry, and request route.

- `402 + confirmed Supabase quota/Fair Use restriction`: eligible for Turso read fallback only if the requested logical dataset is mapped to Turso and the mirror watermark is within the caller's freshness contract.
- `402 + billing/account restriction`: fail closed unless the platform restriction explicitly permits reads and the mapped Turso data is independently authorized.
- `401/403`: never fallback around authentication or authorization; reject and audit a redacted denial.
- `429`: bounded exponential backoff with jitter and circuit breaker; use Turso only for an independently authorized, fresh mirror.
- `5xx/timeout`: bounded retry; then eligible Turso fallback only when mapping and freshness checks pass.
- Unknown status/body/cause: classify as unverified; return a structured diagnostic. Do not claim a successful redirect.

Supabase remains source of truth for its existing authoritative records until an explicit migration/reconciliation decision. Turso is the preferred destination for new, SEED-owned read-model/cache datasets only after its schema, ownership, and provenance are verified. Never treat an empty or stale Turso database as a replica.

## Long-queue read contract

Accept a bounded list of `query_id` items, never caller-supplied raw SQL. Each query ID maps to reviewed, parameterized, SELECT-only SQL. The request contract includes:

- request_id and idempotency/correlation key (for tracing only; no persistence by this read-only endpoint)
- owner scope and authenticated capability
- query_id, validated typed parameters, optional page cursor
- max_rows per query, max_queries per request, max_response_bytes
- freshness requirement and allowed source set
- deadline/timeout and cancellation
- expected schema version and optional minimum mirror watermark

Execution:
1. Authenticate caller and bind owner scope before resolving any query.
2. Validate every query ID against the fixed registry and reject unknown IDs.
3. Enforce read-only database transaction/session where supported; additionally reject SQL outside the reviewed SELECT allowlist. Never accept semicolon-separated SQL or arbitrary function calls.
4. Execute sequential bounded pages (initial ceiling: 20 queries/request, 250 rows/query, 1 MiB serialized response; tune only after measurement). Use prepared parameters and stable ordering/cursors.
5. Use one shared connection/pool per server process with bounded concurrency; do not create one connection per row or per filter.
6. Abort on deadline, byte limit, cancellation, or circuit-breaker open state. Do not silently truncate: return continuation cursor and explicit partial status.
7. Normalize and compile in memory. Return source, source watermark, observed_at, freshness, row count, page cursor, latency, and per-query outcome. Redact secrets and private payloads.
8. Set `Cache-Control: no-store`; disable application, proxy, CDN, and debug-body caching. Do not persist query text with sensitive parameters, raw result bodies, or model training data.
9. The separate existing telemetry pipeline may record minimized operational counters only if the caller explicitly selects an existing telemetry action; the read-only query handler itself performs no writes.

## Reusable filter / Layer pattern from supplied screenshots

- Shared filters: compile common predicates/projections once and reuse a reviewed query plan across bounded inputs; avoid N+1 requests.
- Layer class: separate request initialization/validation, forward execution, and result/quality validation. Keep query definitions immutable and versioned. Do not let model output rewrite executable SQL.
- Learning: compare source and result metadata in memory; produce candidate summaries and efficiency metrics. Persist only through a separate approved SEED learning/memory workflow, never through this endpoint.

## Required mapping before a Turso redirect can be enabled

For every logical dataset: source project/schema/table or approved view; target Turso database/table; owner key; field/type mapping; primary/unique key; source watermark; mirror lag threshold; delete/tombstone semantics; RLS/security boundary; allowed query IDs; reconciliation method; rollback route. Unknown mapping means no fallback.

## Acceptance tests

1. Static scan: no INSERT/UPDATE/DELETE/REPLACE/UPSERT/DDL/ATTACH/PRAGMA write operations or caller-controlled SQL.
2. Auth tests: missing, invalid, revoked, wrong-owner and wrong-capability credentials fail closed.
3. Query registry tests: unknown IDs, invalid parameters, overlong queues, duplicate request IDs, invalid cursors and oversized responses rejected.
4. Read-only proof: use a disposable test database and verify row counts/schema/data checksums are unchanged before and after every request.
5. Routing tests: only verified Turso mappings accept fallback; stale watermark, schema mismatch, auth failures and unknown 402 cause must fail closed.
6. Load tests: bounded concurrency, stable connection reuse, queue deadlines, cancellation, backoff, circuit breaker, memory ceiling and deterministic partial responses.
7. Security tests: SQL injection, function-call side effects, tenant/owner boundary, replay, token leakage, logs redaction and no-store headers.
8. Performance tests: compare N+1 baseline against shared-filter/batched query plan using identical fixture; report p50/p95 latency, DB round trips, rows/sec, bytes, peak memory and compute per validated result.
9. Integration: verify PHP version/extensions, Composer lockfile, Turso PHP SDK exact stable version, auth token permissions, actual Turso schema and authenticated network/TLS route. Official Turso PHP docs currently show `turso/libsql`; its SDK is in technical preview, so pin and validate the exact release before production use.

## Rollout gates

- Stage only on the isolated GitHub branch.
- No live 402 rerouting until schema mapping + mirror watermark + owner authorization + rollback route are verified.
- No production deployment until the PHP host is authenticated, Turso read-only behavior is proven, tests pass, resource budget is measured, and rollback is prepared.
- No Supabase RLS/auth changes, credential rotation, paid tier, data deletion, or writes in this workstream.

## Current blockers

1. Turso connected-account/API action unavailable in this session; URL alone is not proof of connectivity.
2. No current PHP host/process/version/Composer inventory.
3. Turso schema, dataset ownership, and mirror watermark not inspected.
4. Primary Supabase 402 response body/quota reason not available from current logs.
5. Supabase project schemas differ; no failover parity established.

## Sources

- Supabase PostgREST and gateway error diagnostics: https://supabase.com/docs/guides/api/rest/postgrest-error-codes
- Supabase Edge Function status codes: https://supabase.com/docs/guides/functions/status-codes
- Supabase connection pooling: https://supabase.com/docs/guides/database/connecting-to-postgres/pooling-and-limits
- Turso official PHP quickstart: https://docs.turso.tech/sdk/php/quickstart
- Turso PHP package is currently described as technical preview: https://packagist.org/packages/turso/libsql
- Turso read-only transaction semantics (verify PHP SDK exposes the same capability before relying on it): https://github.com/tursodatabase/turso/blob/main/docs/manual.md

## Status

DESIGN DOCUMENT COMMITTED TO ISOLATED BRANCH ONLY. No runtime code, database, routing, or deployment changed.
