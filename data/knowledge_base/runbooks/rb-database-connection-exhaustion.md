---
doc_id: rb-database-connection-exhaustion
title: Database connection pool exhaustion / "too many connections" response
category: database
source: "paraphrased/adapted from durrello/incident-response-runbooks, runbooks/database-connection-exhaustion.md, https://github.com/durrello/incident-response-runbooks/blob/main/runbooks/database-connection-exhaustion.md"
---
1. Confirm the symptom directly against the database rather than trusting application-side
   metrics alone: check current connection counts and connection states (e.g. via PostgreSQL's
   activity view) to see whether the database itself is refusing new connections or returning
   "too many connections" errors.
2. Look specifically for a large number of connections sitting "idle in transaction." That
   pattern is the classic signature of a leak -- a transaction opened by application code and
   never committed or rolled back -- as opposed to genuine traffic-driven load.
3. Narrow down which of a few common root causes applies: no connection pooler sitting in front
   of the database at all; a pooler whose configured pool size, multiplied across every
   application instance/replica, exceeds what the database actually allows; application code
   leaking connections or long-lived transactions; or a real, legitimate spike in concurrent
   traffic.
4. For immediate relief, terminate idle-in-transaction sessions that have been stuck past a safe
   threshold (for example, around ten minutes) and/or restart the specific service instance(s)
   responsible for a suspected leak, to free up headroom quickly while a full fix is worked out.
5. For a durable fix, put a connection pooler in front of the database if one isn't already
   there, and size pools with the whole fleet in mind: total possible connections (replica/
   instance count times per-instance pool size) should stay safely under the database's
   max-connections limit, with margin, not just technically under it.
6. Afterward, alert on pool/connection saturation as a percentage of the limit, not just on a raw
   connection count -- a raw-count alarm tends to fire too late (at small fleet size) or too
   often (at large fleet size) depending on how many instances share the database.
