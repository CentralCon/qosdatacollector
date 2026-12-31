# SEED Operations Backlog

Last evidence refresh: 2026-12-30 19:50 America/New_York (2026-12-31 00:50 UTC)
Repository: CentralCon/qosdatacollector
Branch: feature/seed-compute-fabric-isolated
Scope: read-only operational review and isolated development planning. No production deployment, schema mutation, credential change, paid compute, or Main3 modification in this run.

## Authority and architecture invariants

- Preserve the single authoritative path: main3.py -> Qbit -> QbitQueueLoop -> QbitDialer -> Cognition/Oracle -> Result -> Memory/Telemetry -> optional DEVHUD.
- No direct QbitDialer bypass; no second runtime.
- Owner node is identity/authority/peripheral node, not heavy compute host; local SEED budget remains 6144 MB.
- Server-first compute; no paid compute. Unknown capabilities remain blocked.
- Preserve equal 50/50 AI-structured and owner-originated input lanes.
- Protected gates remain for credentials, auth/RLS, destructive recovery, device enrollment, live external communications, production deployment, financial commitments, and paid services.

## Evidence snapshot

- iCloud Supabase organization is Free. Primary project `deowrxhwwkqgpocsqknu` reports ACTIVE_HEALTHY; the older project `ekpmvhdsqhwgedkqlfsr` is INACTIVE.
- Hotmail Supabase organization is Free. Project `dqsvalidacddbrnqlxfe` reports ACTIVE_HEALTHY.
- Primary project logs show 29 HTTP 402 responses to `/functions/v1/seed-node-gateway` in the last-24-hour log query: 24 Python urllib/3.12, 3 Windows PowerShell, 1 pg_net, 1 without a user-agent. The logs expose response status but not the response body or quota code. Exact 402 trigger is therefore UNVERIFIED.
- Both ready Gateway server records were tested with read-only health operations. Ubuntu health collector failed; Windows operation timed out and process termination could not be confirmed. No live shell/database/Kubernetes state is verified. `seed-gateway-eu` has no SSH endpoint.
- Owner node registry is DEGRADED; last authenticated heartbeat is 2026-12-05 22:17:19 UTC. The single Main3 lease heartbeat is 2026-12-02 10:42:41 UTC and expired at 10:44:11 UTC. Cached lease state is not live runtime proof.
- Worker tables show 55 queued jobs (oldest 2026-11-05; newest queued 2026-12-14), 4 failed, 6,669 succeeded. Recent `worker_supervisor` and `model_route_auditor` runs execute every 5–10 minutes using `seed_sql_runtime / seed_rule_worker_v1`; this is evidence of rule-worker runs, not proof of live LLM inference.
- Model routes: local Ollama Qwen route is enabled but health UNKNOWN (last check 2026-11-13); compatible API Qwen route is OFFLINE (last check 2026-12-05); OpenAI route is disabled under free-model-only policy.
- Existing primary `seed-model-bridge` Edge Function is version 20 and its code references a Railway private Ollama route. Railway project `SEED Server Development` has no latest deployment for either `ollama` or `seed-server-gateway`; one Ollama replica is listed but no deployment evidence exists. One staged environment patch is present with zero listed changes. Do not use Railway for new compute; remove this legacy dependency only after an alternate route is verified and an isolated code change is tested.
- Existing `seed-php-sql-bridge` in Hotmail Supabase is a Deno/TypeScript Edge Function, not a PHP runtime. It exposes a small read-only action allowlist and validates a hashed token through a database RPC. Treat its name as a legacy label, not proof that a PHP server is running.
- Latest owner-node recovery backup marked verified is 2026-12-04 22:20:44 UTC. Off-device copy and restore test are not verified.
- Six Project Wave sensor integrations are registry-only/planned; no sensor is verified live and microphone/camera consent is not granted.
- Supabase advisor reports leaked-password protection disabled on both active projects. Authentication policy changes are protected and were not made.
- Five finance catalog entries exist. Stripe account selection was not available in this non-interactive run; Stripe test-mode state is not independently reverified.
- Monthly cron `seed-monthly-ops-review` is active at 08:30 UTC on day 1; its 2026-12-01 run succeeded and inserted one task. Annual strategy review cron is active at 13:30 UTC on January 1. Neither January review is claimed executed.

## Prioritized top 15

| # | Priority / work item | Owner / agent | Evidence and status | Validation / acceptance | Approval boundary |
|---:|---|---|---|---|---|
| 1 | Restore owner-node runtime proof | Owner node / runtime auditor | BLOCKED: heartbeat stale since Dec 5; Main3 lease expired Dec 2; registry DEGRADED | Fresh authenticated heartbeat, process identity/start token, single live lease, Qbit/QueueLoop/QbitDialer path, resource gate, sync proof | Read-only diagnostics pre-approved; do not start Main3 below verified memory floor |
| 2 | Diagnose Supabase 402 and safe routing | Database/network | BLOCKED: 29 gateway 402s; both orgs Free; response body/quota code unavailable | Obtain organization usage metric and exact restriction code; confirm all project resources below limits; test authenticated round-trip | No paid upgrade, data deletion, storage mutation, or cross-project write diversion without approval |
| 3 | Restore authenticated server communications | Network/resilience | BLOCKED: Ubuntu health collector failed; Windows timed out; EU endpoint incomplete | Verify overlay route, SSH host key, authenticated handshake, TLS/API and bounded read-only health query | No network/credential/host-key changes without specific approval |
| 4 | Verify PHP gateway and per-server SQL adapters | Engineering / database_network | PARTIAL: Deno Edge Function named seed-php-sql-bridge exists; no live PHP process or SQL adapters verified | Inspect actual PHP host and each database engine/schema; parameterized allowlisted read tests per server | No credentials, SQL writes, migrations or RLS changes |
| 5 | Drain and supervise stale worker queue safely | Worker supervisor / COO | BLOCKED: 55 queued, 4 failed; 6,669 succeeded; oldest queued Nov 5 | Classify by task/agent/age, prove claim leases and monitor coverage, retry only policy-eligible idempotent jobs | No bulk retry, deletion, or queue rewrite |
| 6 | Verify real Qwen/server model inference | Model operations / model_route_auditor | BLOCKED: local Qwen stale UNKNOWN; server Qwen OFFLINE; OpenAI disabled | Fresh authenticated probe through model bridge with Qbit/Track correlation and recorded result/latency | No paid or external inference; no direct model bypass |
| 7 | Remove legacy Railway model dependency from active route | Model operations / engineering | BLOCKED: model bridge code references Railway Ollama; Railway services have no latest deployments | Stage alternate server route, prove health and inference, update only isolated branch, test rollback | No Railway redeploy, no production route switch until all gates pass |
| 8 | Verify Ghost Protocol backup and off-device recovery | Infrastructure/storage | PARTIAL: latest verified owner recovery backup Dec 4; off-device copy/restore unknown | Hash/manifest inventory, independent copy verification, isolated restore test | No G: repair/format/overwrite; no destructive restore |
| 9 | Verify server compute and Kubernetes capability | Infrastructure / engineering | BLOCKED: server SSH health failed; cluster endpoint/version unknown | Authenticated host inventory, container runtime, kube API/version, node capacity, namespace dry-run | No cluster changes or paid capacity |
| 10 | Map Qbit-to-Main3 integration contract | Engineering & Architecture | BLOCKED: Main3 source/runtime not reachable in this run | Read exact Main3/Qbit/QbitDialer interfaces and build typed adapter tests in isolation | Main3 remains untouched until isolated tests pass |
| 11 | Validate HIVE vote enforcement | Governance / quality auditor | UNVERIFIED: governance votes table empty; dispatcher enforcement not proven | Test 3-of-5 distinct eligible seats, recusals, protected-gate denials and audit trail | No policy/authority changes without owner gate |
| 12 | Establish independent TLLA research and learning instances | Research / model identity auditor | NOT DEPLOYED: temporal learning lead/trainee identities proposed, offline, untested | Verify distinct artifacts/runtime IDs, separate queues, held-out transfer tests and provenance | No self-granted permissions; model identity cannot rely on self-report |
| 13 | Calibrate Project Wave sensors | R&D / sensor privacy reviewer | NOT DEPLOYED: six registry-only planned integrations; consent not granted | Inventory actual sensor passbands, calibration, metadata and opt-in test fixtures | Device enrollment and raw media capture require explicit consent |
| 14 | Review Supabase Auth security warning | Security & Privacy | WARNING: leaked-password protection disabled on both active projects | Table/auth-purpose review, test impact and document exact policy change proposal | Auth/RLS changes require specific owner approval |
| 15 | Restore end-to-end observability and DEVHUD readiness | Quality / telemetry | BLOCKED: no fresh owner telemetry; DEVHUD optional and UI-last | Verify event lineage, timestamps, queue metrics, route metrics and headless-safe UI attachment to single runtime | No second runtime or broad telemetry exposure |

## Daily run disposition

- Completed: fresh Supabase project/organization inventory, Edge Function inventory and source inspection, primary-project 402 log query, owner registry/heartbeat/lease/worker/model/backup/sensor queries, read-only Gateway health attempts, Railway deployment-state inspection, GitHub branch and backlog verification.
- Failed: Ubuntu health collector; Windows health operation timed out with termination unconfirmed.
- Blocked: live owner node, server shell, Kubernetes, per-server SQL, actual model inference, off-device restore, Stripe account state.
- Unchanged/protected: no production writes, no Main3 changes, no auth/RLS changes, no credential changes, no data cleanup, no Railway deployment, no paid compute, no device enrollment.
- Next review: monthly readiness review 2027-01-01 08:30 UTC; annual strategy/architecture/security/backup/capacity/communications/governance review 2027-01-01 13:30 UTC. Existing active cron registrations are the source of schedule truth.


## Additional 402 source analysis (2026-12-30)

The deployed primary `seed-node-gateway` Edge Function version 32 source was inspected. Its source contains no literal HTTP 402 response path. Its `backup_init` action is explicitly fail-closed and returns HTTP 423 while archive writes are disabled; this is separate from the observed 402 responses. Therefore the 402 is not explained by an explicit 402 branch in this handler. A Supabase platform/Fair Use restriction or upstream gateway response remains plausible, but the exact cause is UNVERIFIED because the log record contains only status metadata, not the response body or quota code. Supabase's current KB states that HTTP 402 can reflect Fair Use restrictions and that all organization resources must be under tier limits before restrictions are lifted. No billing upgrade, storage deletion, or cross-project write diversion was performed.

## 2026-12-31 — Owner-originated read-only Turso/PHP routing work

Original owner wording (preserved verbatim):
> "Redirect 402 , use Turso, with open PHP to SQL, put a long que request, that reads not store and redirect, learn and compile more efficient."

- Lane: B — owner-originated spontaneous/creative input (50/50 intake policy).
- Related lane A work: query-plan design, gateway security, batching, freshness checks and acceptance tests.
- Design record: `docs/architecture/SEED-READ-ONLY-TURSO-PHP-GATEWAY.md`.
- Evidence: primary iCloud Supabase `deowrxhwwkqgpocsqknu` ACTIVE_HEALTHY; Hotmail Supabase `dqsvalidacddbrnqlxfe` ACTIVE_HEALTHY; older iCloud project `ekpmvhdsqhwgedkqlfsr` INACTIVE. Primary gateway log query showed 29 HTTP 402 responses in the previous 24-hour window, but response body and exact quota/restriction code are absent.
- Schema evidence: read-only information_schema inventories were obtained for both active Supabase projects. Their visible table families and columns differ; no schema parity or Turso mirror freshness is established.
- Existing Hotmail `seed-php-sql-bridge` v3 is Deno/TypeScript, not PHP. It only permits `health`, `status`, `pipeline.status`, and `brain.snapshot`, authenticates via the existing credential RPC, and requires a registered Main3 authority node. Do not treat it as a general PHP SQL gateway or bypass its allowlist.
- Turso: no connected Turso action or live authenticated database probe was available in this run. Existing URL is not proof of connectivity or mirror contents.
- Decision: design a bounded, sequential, parameterized, fixed-query-ID read-only queue; compile/compare in memory; return `Cache-Control: no-store`; no query/result persistence from this endpoint. Turso fallback is permitted only for a dataset with verified ownership, schema mapping, watermark/freshness, and independent authorization. Never redirect 401/403 around authentication.
- Implementation status: DESIGN DOCUMENT COMMITTED to `feature/seed-compute-fabric-isolated`; no PHP runtime code deployed, no Supabase/Turso data changed, no credentials or RLS changed, no production routing changed.
- Next owner/agent: Engineering & Architecture + Database/Network.
- Dependencies: authenticated Turso connection/token scope; actual PHP host and PHP/Composer inventory; Turso schema; per-dataset source-to-target mapping and freshness watermark; exact 402 response cause.
- Validation: static read-only SQL allowlist; before/after row-count and checksum invariance; auth/owner/revocation tests; stale-mirror fail-closed tests; bounded queue/load tests; p50/p95 latency and query round-trip comparison; TLS and rollback verification.
- Approval boundary: read-only discovery and isolated branch work pre-approved. Production 402 rerouting, schema/RLS changes, credential changes, writes, paid services, and production deployment remain gated.

### New / updated priorities

1. Obtain exact 402 cause from gateway response headers/body and Supabase organization usage; no assumption that every 402 is a storage quota.
2. Establish authenticated Turso connectivity and inspect actual schema without writing.
3. Inventory PHP host, PHP version, extensions, Composer and deployment boundary.
4. Build fixed query registry and read-only request validator on isolated branch.
5. Map each candidate dataset and prove mirror watermark/freshness before fallback.
6. Benchmark shared filters and bounded queue batches against N+1 baseline.
7. Prove no-store behavior and unchanged source/target data checksums.
8. Stage routing proposal with fail-closed handling and rollback; do not enable production redirect until all gates pass.

