# Eden State API Design (draft for owner review)

**Status:** DRAFT. Nothing here is deployed. No database objects have been created.
**Builds on:** eden_packet.py (v1, 140 bytes) and EDEN_README.md.

## Goals
- Eden state stays usable when Main3 is stopped.
- The collector/server is the authority. Unity and other clients never hold privileged database credentials.
- Fixed-size, authenticated, rate-limited ingestion.

## Endpoints (proposed)
- POST /eden/v1/state: body is exactly one 140-byte v1 packet (application/octet-stream).
- GET /eden/v1/state/{model_id}: latest accepted state for one resident.
- GET /eden/v1/zones/{zone_id}/state: latest state of residents in a zone the caller is authorized for.
- Event and command message types follow the contract in EDEN_README.md and come after state works.

## Server-side checks, in order
1. Authenticate the sender at the API boundary (the packet checksum is not authentication).
2. Enforce body size equal to 140 bytes, then decode with EdenStatePacket.from_bytes. Reject on any EdenPacketError.
3. Confirm model_id exists in residents and zone_id exists in zones.
4. Reject stale or duplicate sequence numbers per resident.
5. Apply per-device rate limits and a maximum batch size.
6. Persist, then fan out to subscribers of that zone.

## Storage options (owner to decide)
- Option A: Turso libSQL holds latest-state and bounded history for Eden. Supabase keeps residents, zones and ai_notes.
- Option B: Supabase holds everything. Turso is used only as an edge cache.
- Suggested default: Option A. Latest state is a small, write-heavy table (one row per resident), which suits the dedicated 5 GB database and keeps load off the shared project.

## Proposed latest-state table (not created)
- model_id (primary key), zone_id, x, y, z, activity_code, energy_percent, milestone_id, rule_set_id, sequence, timestamp_ms, received_at.
- Optional bounded history table with a retention window, decided with the owner.

## Compute spreading (proposed)
- Stateless API workers behind any server node.
- Shard by model_id so one resident always maps to the same writer, which keeps sequence checks simple.

## Test plan
- Fake-resident round trip: encode a packet, POST it, read it back, compare every field.
- Negative tests: bad checksum, wrong length, unknown version, stale sequence, unknown resident or zone, oversize body, rate-limit trip.
- All tests run without Main3.

## Not done yet
- No deploy, no schema change, no Unity connection.
