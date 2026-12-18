# Eden — Collector Integration Notes

**Status date:** 2026-12-18  
**Scope:** Phase 1 foundation, packet contract and connection audit  
**Repository:** CentralCon/qosdatacollector  
**Working branch:** eden/phase-1-packet-v1

## Architecture boundary

Eden state is data, not renderer state. The collector/database owns persistent resident state and milestones. Unity is a client that subscribes to state and renders it. Main3 may publish intelligence-derived updates, but Eden's state API and viewer must remain usable when Main3 is stopped.

The existing heartbeat.py is a Main3/QoS heartbeat client. Its payload reports whether main3.py is running and its endpoint is seed-node-sync. Do not repurpose that heartbeat as Eden's state channel: an Eden resident update must not depend on Main3 being online.

## Phase 1 audit — 2026-12-18

### Repository findings

- qosdatacollector currently contains a metrics collector and a Main3 heartbeat client; no Eden state packet codec or resident state API was present in the inspected root files.
- qos_ui is currently a Create React App shell. No Eden event subscription was identified in its inspected root configuration.
- Existing repository files are preserved. This phase adds new files only.

### Supabase findings

- Development project dqsvalidacddbrnqlxfe is ACTIVE_HEALTHY.
- Existing schemas eden and eden_town are already provisioned. Do not recreate them.
- eden_town already contains residents, zones, idle_sessions, telemetry, comms_messages, local_nodes, and ai_notes.
- Nine zones already exist: Eden, Town Center, Communications Port, Eden School, and School Levels 1–5.
- Current row counts: residents 0, idle_sessions 0, telemetry 0, comms_messages 0, zones 9.
- RLS is enabled on the inspected eden_town tables. No policies were returned for the eden_town schema, so normal anon/authenticated access is not established. Keep database access behind a trusted server-side service; never put a Supabase service-role key in Unity.
- Existing eden.authenticate_service_credential(text,text) is SECURITY INVOKER. Review its implementation and credential lifecycle before using it for the Eden API.
- No Edge Function with an Eden-specific name was present in the function inventory. Existing seed-node-sync remains the Main3 node heartbeat endpoint.
- Supabase advisor returned one unrelated Auth warning: leaked-password protection is disabled.

### Initial status

| Area | Result | Notes |
|---|---|---|
| Development database connection | PASS | Project is active and healthy |
| Eden schema inventory | PASS | Existing schemas and town zones found |
| Resident population | BLOCKED | No resident rows yet |
| State packet API | BLOCKED | No Eden-specific endpoint identified |
| Unity viewer connection | BLOCKED | Local project/device is not currently reachable |
| RLS/API access model | BLOCKED | eden_town has no policies; server-side access contract still needs implementation and tests |

## State packet wire contract — version 1

The codec in eden_packet.py defines a fixed-width binary packet. All multi-byte integers and floats use big-endian (network) byte order. Coordinates are IEEE-754 binary32. UUIDs use their 16-byte network representation.

- Magic: ASCII EDEN.
- Version: unsigned 16-bit integer, currently 1.
- Flags: unsigned 16-bit integer, must be zero in v1.
- Declared packet length: unsigned 32-bit integer, must be 140.
- Sequence: unsigned 64-bit integer, monotonically increasing per resident.
- Model ID: UUID (16 bytes).
- Zone ID: UUID (16 bytes).
- Position: x, y, z (three 32-bit floats).
- Activity code: unsigned 16-bit registry code.
- Energy: unsigned 8-bit integer, valid range 0–100.
- Reserved: one byte, must be zero in v1.
- Milestone ID: UUID (16 bytes); all-zero UUID means no active milestone.
- Rule-set ID: UUID (16 bytes).
- Timestamp: unsigned 64-bit Unix epoch milliseconds.
- Checksum: SHA-256 digest (32 bytes) over the preceding 108 bytes.

| Offset | Width | Field |
|---:|---:|---|
| 0 | 4 | Magic |
| 4 | 2 | Version |
| 6 | 2 | Flags |
| 8 | 4 | Packet length |
| 12 | 8 | Sequence |
| 20 | 16 | Model ID |
| 36 | 16 | Zone ID |
| 52 | 4 | X |
| 56 | 4 | Y |
| 60 | 4 | Z |
| 64 | 2 | Activity code |
| 66 | 1 | Energy percent |
| 67 | 1 | Reserved |
| 68 | 16 | Milestone ID |
| 84 | 16 | Rule-set ID |
| 100 | 8 | Timestamp ms |
| 108 | 32 | SHA-256 checksum |

**Total:** 140 bytes. The SHA-256 checksum detects accidental corruption; it does not authenticate the sender. Sender authentication belongs at the collector/API boundary.

A future packet-format change must increment the version. A v1 decoder must reject unknown versions, non-zero reserved fields, wrong lengths and invalid checksums rather than guessing.

## Message channel contract

The logical channel has three message types, separate from the fixed 140-byte state packet:

- state: carries one v1 packet or a documented future packet version.
- event: carries milestone, zone-entry and communications events with a unique event ID and timestamp.
- command: carries a requested render/move action with an idempotency ID, expiry and target zone/model.

The collector is the authority. Clients subscribe only to authorized zones. Packet batch sizes, per-device rates and stale-sequence rejection must be enforced server-side. A Unity client must not write directly to Supabase using privileged credentials.

## Existing data model alignment

The current town schema has resident identities and zones, plus generic telemetry and communications tables. It does not yet expose a dedicated latest-state packet table or an Eden state ingestion API. Before adding database objects, design the new table against the existing eden_town.residents(id) and eden_town.zones(id) keys, decide whether the table stores only the latest snapshot or a bounded history, and specify retention/rate limits. Avoid duplicating the existing generic telemetry/event storage.

## Change log

### 2026-12-18 — Phase 1 packet codec added

- Added eden_packet.py, a standard-library-only v1 encoder/decoder.
- Added test_eden_packet.py covering round-trip, exact packet size, checksum corruption, wrong length, unknown version, invalid magic, reserved byte, invalid energy, non-finite coordinates and invalid integer types.
- Local validation: python -m unittest -v test_eden_packet.py — 9 tests passed.
- Local validation: python -m py_compile eden_packet.py test_eden_packet.py — passed.
- No database objects, secrets, existing repository files, services or deployments were changed.

## Next steps

1. Review and implement the server-side state API using the existing resident and zone identities, with server-only database credentials and explicit rate/size limits.
2. Add a dedicated current-state persistence model only after the API contract and retention policy are agreed.
3. Add a fake-resident integration test that writes a packet and reads it back through the collector API.
4. Connect the Unity viewer to the collector API; test movement without Main3.
5. Only then proceed to town movement, idle activities, physics/materials and compute-node queueing.

## Current blockers

- Desktop Commander reports LAPTOP-91IK2PGH offline (last seen 73 hours before this audit).
- Gateway server seed-owner-windows has no configured SSH endpoint, so remote execution is blocked.
- Unity project contents and local runtime behavior could not be inspected or tested in this phase.
