# SEED Handoff Notes

**Written:** 2026-12-20 by Claude (voice session with the owner)
**Branch:** eden/phase-1-packet-v1
**Policy:** ADD-ONLY. See AGENTS.md, CLAUDE.md and SEED_AI_CONTRIBUTION_README.md.

## What exists
- data_collector.py: QoS metrics collector (cpu, memory, disk, latency, process count). Optionally publishes a heartbeat.
- heartbeat.py: authenticated Main3 heartbeat client. Reports whether main3.py is running to the seed-node-sync endpoint. Needs SEED_NODE_TOKEN in the environment. Not an Eden channel.
- eden_packet.py and test_eden_packet.py: versioned 140-byte Eden state packet codec with 9 passing tests (added 2026-12-18).
- EDEN_README.md: Phase 1 audit, wire contract and message channel contract. Read it before touching Eden.
- Root README.md is only a title. It was left unchanged under add-only. The owner should approve a replacement.

## Owner decisions (2026-12-20)
- Claude is approved to build Eden on this branch as new files only.
- Eden has its own Turso libSQL database (5 GB). Eden branches off onto it. Compute is spread across the servers.
- Supabase eden_town schema already holds residents, zones, idle_sessions, telemetry, comms_messages, local_nodes and ai_notes. Do not recreate it.
- Deploys, service restarts, production data changes and edits to existing files still need separate explicit approval.
- Credentials stay out of the repo. Use environment variables or the owner's secret store.

## Open questions for the owner
1. Turso vs Supabase: which store is authoritative for latest resident state, and which holds history and telemetry?
2. Where does the state API run (Supabase Edge Function, a server on the compute nodes, or other)?
3. Retention: latest snapshot only, or a bounded history per resident?

## Blockers carried over
- Owner laptop was offline at the 2026-12-18 audit.
- seed-owner-windows gateway has no SSH endpoint configured.
- Unity project could not be inspected.

## Next steps
1. Review docs/EDEN_STATE_API_DESIGN.md and answer the open questions.
2. Implement the API as new files, with a fake-resident round-trip test.
3. Connect the Unity viewer, testing without Main3.
4. Then idle activities, physics rule sets and compute-node queueing.
