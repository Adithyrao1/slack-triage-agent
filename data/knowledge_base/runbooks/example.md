---
doc_id: rb-database-backup-restore
title: Database backup failure / restore verification
category: database
source: "paraphrased from common public SRE on-call runbook structure (e.g. incident-response-runbooks-style playbooks)"
---
1. Confirm scope: identify which database(s)/replica(s) are affected and whether the issue is
   replication lag, a failed backup job, or an active data-loss event. Do not run any destructive
   command (drop, delete, force resync) until scope is confirmed and a second engineer has
   eyes on the terminal/session.
2. Check backup health directly, not just the job's reported status: verify the most recent
   backup artifact actually exists, is non-empty, and is restorable to a scratch instance.
   A backup job "succeeding" is not sufficient evidence that the backup is usable.
3. If backups are stale or broken, identify the most recent trustworthy data source available
   (a healthy replica, a snapshot, a logical dump) and note its exact recency/lag before using it.
4. Freeze writes or fail over application traffic away from the affected database before
   attempting any restore or resync, to avoid compounding data loss.
5. Perform the restore against a non-production target first if at all possible; verify row
   counts / checksums / application-level sanity checks before promoting it to primary.
6. Once restored, re-enable writes gradually and monitor replication lag and error rates before
   declaring the incident resolved.
7. Post-incident: audit why backup verification wasn't already automated and alerting, and
   require a second-person check for any destructive command run against production during
   future incidents.
